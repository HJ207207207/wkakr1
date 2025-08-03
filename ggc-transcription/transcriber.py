import speech_recognition as sr
import os
from pathlib import Path
from pydub import AudioSegment

class Transcriber:
    def __init__(self, model_size='base'):
        """Initialize Speech Recognition"""
        self.recognizer = sr.Recognizer()
    
    def transcribe(self, audio_path, language='ko', member_name=None):
        """Transcribe audio file to text"""
        try:
            # Convert audio to proper format if needed
            audio_path = Path(audio_path)
            
            # Load audio file
            audio = AudioSegment.from_wav(str(audio_path))
            
            # Split into 30-second chunks (Google's limit is ~1 minute)
            chunk_length_ms = 30000  # 30 seconds
            chunks = []
            
            for i in range(0, len(audio), chunk_length_ms):
                chunk = audio[i:i + chunk_length_ms]
                chunks.append(chunk)
            
            # Transcribe each chunk
            all_text = []
            segments = []
            
            for i, chunk in enumerate(chunks):
                # Save chunk temporarily
                chunk_path = f"{audio_path}.chunk_{i}.wav"
                chunk.export(chunk_path, format='wav')
                
                try:
                    # Use speech recognition on chunk
                    with sr.AudioFile(chunk_path) as source:
                        audio_data = self.recognizer.record(source)
                    
                    # Try Google Speech Recognition
                    try:
                        chunk_text = self.recognizer.recognize_google(audio_data, language='ko-KR')
                        all_text.append(chunk_text)
                        
                        # Add segment
                        start_time = (i * chunk_length_ms) / 1000
                        end_time = min(((i + 1) * chunk_length_ms) / 1000, len(audio) / 1000)
                        segments.append({
                            'start': start_time,
                            'end': end_time,
                            'text': chunk_text
                        })
                        
                    except sr.UnknownValueError:
                        # Silent chunk, skip
                        pass
                    except sr.RequestError as e:
                        all_text.append(f"[청크 {i+1} 오류: {e}]")
                    
                finally:
                    # Clean up chunk file
                    if os.path.exists(chunk_path):
                        os.remove(chunk_path)
            
            # Combine all text
            full_text = " ".join(all_text) if all_text else "[음성을 인식할 수 없습니다]"
            
            # Apply corrections if member name is provided
            if member_name and full_text:
                full_text = self._apply_word_corrections(full_text, member_name)
            
            # Add line breaks after sentences
            full_text = self._add_line_breaks(full_text)
            
            return {
                'text': full_text,
                'segments': segments,
                'language': language
            }
            
        except Exception as e:
            raise Exception(f"Failed to transcribe audio: {str(e)}")
    
    def save_transcript(self, transcript, output_path, format='txt'):
        """Save transcript to file"""
        try:
            output_path = Path(output_path)
            
            if format == 'txt':
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(transcript['text'])
            
            elif format == 'srt':
                srt_content = self._generate_srt(transcript['segments'])
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(srt_content)
            
            elif format == 'vtt':
                vtt_content = self._generate_vtt(transcript['segments'])
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(vtt_content)
            
            return output_path
            
        except Exception as e:
            raise Exception(f"Failed to save transcript: {str(e)}")
    
    def _generate_srt(self, segments):
        """Generate SRT format subtitles"""
        srt_lines = []
        
        for i, segment in enumerate(segments, 1):
            start_time = self._format_time(segment['start'], 'srt')
            end_time = self._format_time(segment['end'], 'srt')
            text = segment['text'].strip()
            
            srt_lines.append(f"{i}")
            srt_lines.append(f"{start_time} --> {end_time}")
            srt_lines.append(text)
            srt_lines.append("")
        
        return '\n'.join(srt_lines)
    
    def _generate_vtt(self, segments):
        """Generate WebVTT format subtitles"""
        vtt_lines = ["WEBVTT", ""]
        
        for segment in segments:
            start_time = self._format_time(segment['start'], 'vtt')
            end_time = self._format_time(segment['end'], 'vtt')
            text = segment['text'].strip()
            
            vtt_lines.append(f"{start_time} --> {end_time}")
            vtt_lines.append(text)
            vtt_lines.append("")
        
        return '\n'.join(vtt_lines)
    
    def _format_time(self, seconds, format_type):
        """Format time for SRT or VTT"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        
        if format_type == 'srt':
            return f"{hours:02d}:{minutes:02d}:{secs:06.3f}".replace('.', ',')
        else:  # vtt
            return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
    
    def _apply_word_corrections(self, text, member_name):
        """Apply word-level corrections based on context"""
        # Common misrecognitions for Korean names
        corrections = {
            # These will be populated based on common patterns
        }
        
        # If member name is known, add specific corrections
        if member_name:
            # Extract last name from member name (e.g., "김호겸의원" -> "김")
            last_name = member_name[0] if member_name else ""
            
            # Add common misrecognitions for the member's name
            if last_name:
                # Common misrecognitions for Korean last names
                name_corrections = {
                    '김': ['킴', '김', '검'],
                    '이': ['리', '일', '의'],
                    '박': ['팍', '백', '밖'],
                    '최': ['쵀', '췌', '체'],
                    '정': ['중', '증', '점'],
                    '강': ['광', '감', '간'],
                    '조': ['초', '좋', '죠'],
                    '윤': ['윰', '융', '운'],
                    '장': ['잔', '짱', '창'],
                    '임': ['임', '님', '입']
                }
                
                if last_name in name_corrections:
                    for wrong in name_corrections[last_name]:
                        text = text.replace(wrong + '의원', member_name)
                        text = text.replace(wrong + ' 의원', member_name)
        
        # Apply general word-level corrections
        word_corrections = {
            '의회': ['이회', '이해', '의헤'],
            '위원회': ['이원회', '위언회', '윈회'],
            '위원장': ['이원장', '위언장', '원장'],
            '의원': ['이원', '의언', '이언'],
            '도의원': ['도이원', '도의언'],
            '경기도': ['경기도', '경기두', '경기더'],
            '안건': ['안간', '안껀', '안견'],
            '회의': ['회이', '회의', '회에'],
            '발언': ['발연', '발안', '발언'],
            '질문': ['질문', '지문', '질은'],
            '답변': ['답변', '답번', '답언']
        }
        
        # Apply corrections word by word
        words = text.split()
        corrected_words = []
        
        for word in words:
            corrected = word
            for correct, wrongs in word_corrections.items():
                for wrong in wrongs:
                    if wrong in word:
                        corrected = word.replace(wrong, correct)
                        break
            corrected_words.append(corrected)
        
        return ' '.join(corrected_words)
    
    def _add_line_breaks(self, text):
        """Add line breaks after sentences"""
        # Korean sentence endings
        sentence_endings = ['다.', '까.', '요.', '죠.', '니다.', '니까.', '습니다.', '습니까.', '시오.', '세요.', '네요.']
        
        # Add line breaks after sentence endings
        for ending in sentence_endings:
            text = text.replace(ending + ' ', ending + '\n')
            # Handle case where sentence is at the end
            if text.endswith(ending):
                text = text + '\n'
        
        # Remove multiple consecutive line breaks
        while '\n\n\n' in text:
            text = text.replace('\n\n\n', '\n\n')
        
        return text.strip()