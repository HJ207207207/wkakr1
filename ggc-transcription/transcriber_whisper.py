import os
from pathlib import Path
from pydub import AudioSegment
from openai import OpenAI
import tempfile
import time

class WhisperTranscriber:
    def __init__(self, api_key=None):
        """Initialize OpenAI Whisper API client"""
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or pass api_key parameter.")
        
        self.client = OpenAI(api_key=self.api_key)
        self.max_file_size = 25 * 1024 * 1024  # 25MB limit
    
    def transcribe(self, audio_path, language='ko', member_name=None, progress_callback=None):
        """Transcribe audio file using OpenAI Whisper API"""
        try:
            audio_path = Path(audio_path)
            
            # Check file size
            file_size = audio_path.stat().st_size
            file_size_mb = file_size / (1024 * 1024)
            
            if progress_callback:
                progress_callback('checking', f'파일 크기 확인 중... ({file_size_mb:.1f}MB)')
            
            if file_size > self.max_file_size:
                # Split into smaller chunks if file is too large
                return self._transcribe_large_file(audio_path, language, member_name, progress_callback)
            
            # Direct transcription for smaller files
            if progress_callback:
                progress_callback('uploading', f'오디오 파일 준비 중... ({file_size_mb:.1f}MB)')
            
            # Open file and immediately update to processing
            with open(audio_path, 'rb') as audio_file:
                # Update to processing BEFORE the API call
                if progress_callback:
                    progress_callback('processing', f'Whisper API로 업로드 시작... ({file_size_mb:.1f}MB)')
                    time.sleep(0.1)  # Small delay to ensure UI updates
                    progress_callback('processing', f'Whisper API 처리 중... (예상 시간: {int(file_size_mb * 4)}초~{int(file_size_mb * 8)}초)')
                
                # This is where the actual upload and processing happens
                start_time = time.time()
                transcript = self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language=language,
                    response_format="verbose_json"
                )
                
                # Log actual processing time
                elapsed_time = time.time() - start_time
                if progress_callback:
                    progress_callback('processing', f'API 처리 완료! (소요 시간: {elapsed_time:.1f}초)')
            
            if progress_callback:
                progress_callback('analyzing', '응답 분석 중...')
            
            # Process segments
            segments = []
            
            
            if hasattr(transcript, 'segments') and transcript.segments:
                try:
                    total_segments = len(transcript.segments)
                    
                    if progress_callback:
                        progress_callback('segments', f'세그먼트 처리 시작... (총 {total_segments}개)')
                    
                    # Skip segment processing if too many segments
                    if total_segments > 500:
                        if progress_callback:
                            progress_callback('segments', f'세그먼트가 너무 많아 스킵합니다 ({total_segments}개)')
                    else:
                        # Determine update frequency based on total segments
                        update_frequency = max(1, min(5, total_segments // 10))  # Update every 10% or at least every 5
                        
                        for i, seg in enumerate(transcript.segments):
                            try:
                                # Handle both dict and object formats
                                if isinstance(seg, dict):
                                    segments.append({
                                        'start': seg.get('start', 0),
                                        'end': seg.get('end', 0),
                                        'text': seg.get('text', '')
                                    })
                                else:
                                    # Object format
                                    segments.append({
                                        'start': getattr(seg, 'start', 0),
                                        'end': getattr(seg, 'end', 0),
                                        'text': getattr(seg, 'text', '')
                                    })
                                
                                # Update progress more frequently
                                if progress_callback and (i % update_frequency == 0 or i == total_segments - 1):
                                    progress_callback('segments', f'세그먼트 처리 중... ({i+1}/{total_segments})')
                            except Exception as e:
                                print(f"Error processing segment {i}: {str(e)}")
                                continue
                except Exception as e:
                    print(f"Error in segment processing: {str(e)}")
                    if progress_callback:
                        progress_callback('segments', '세그먼트 처리 중 오류 발생')
            else:
                if progress_callback:
                    progress_callback('segments', '세그먼트 정보 없음')
            
            # Get full text
            full_text = transcript.text
            
            # Apply corrections if member name is provided
            if member_name and full_text:
                word_count = len(full_text.split())
                if progress_callback:
                    if word_count > 10000:
                        progress_callback('correcting', f'단어 보정 중... (빠른 모드, {word_count}개 단어)')
                    else:
                        progress_callback('correcting', f'단어 보정 중... ({member_name} 기준, {word_count}개 단어)')
                full_text = self._apply_word_corrections(full_text, member_name)
            
            # Add line breaks after sentences
            if progress_callback:
                progress_callback('formatting', '문장 포맷팅 중...')
            full_text = self._add_line_breaks(full_text)
            
            return {
                'text': full_text,
                'segments': segments,
                'language': language
            }
            
        except Exception as e:
            raise Exception(f"Failed to transcribe audio with Whisper: {str(e)}")
    
    def _transcribe_large_file(self, audio_path, language='ko', member_name=None, progress_callback=None):
        """Handle large files by splitting them"""
        try:
            # Load audio file
            audio = AudioSegment.from_file(str(audio_path))
            
            # Split into 10-minute chunks (well below 25MB limit)
            chunk_length_ms = 10 * 60 * 1000  # 10 minutes
            chunks = []
            
            for i in range(0, len(audio), chunk_length_ms):
                chunk = audio[i:i + chunk_length_ms]
                chunks.append(chunk)
            
            # Transcribe each chunk
            all_text = []
            all_segments = []
            
            for i, chunk in enumerate(chunks):
                # Save chunk temporarily
                with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as tmp_file:
                    chunk_path = tmp_file.name
                    chunk.export(chunk_path, format='mp3')
                
                try:
                    # Transcribe chunk
                    with open(chunk_path, 'rb') as audio_file:
                        transcript = self.client.audio.transcriptions.create(
                            model="whisper-1",
                            file=audio_file,
                            language=language,
                            response_format="verbose_json"
                        )
                    
                    all_text.append(transcript.text)
                    
                    # Adjust segment timestamps (skip if too many)
                    if hasattr(transcript, 'segments') and len(all_segments) < 500:
                        time_offset = (i * chunk_length_ms) / 1000
                        for seg in transcript.segments:
                            try:
                                if isinstance(seg, dict):
                                    all_segments.append({
                                        'start': seg.get('start', 0) + time_offset,
                                        'end': seg.get('end', 0) + time_offset,
                                        'text': seg.get('text', '')
                                    })
                                else:
                                    all_segments.append({
                                        'start': getattr(seg, 'start', 0) + time_offset,
                                        'end': getattr(seg, 'end', 0) + time_offset,
                                        'text': getattr(seg, 'text', '')
                                    })
                            except Exception:
                                continue
                    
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
                'segments': all_segments,
                'language': language
            }
            
        except Exception as e:
            raise Exception(f"Failed to transcribe large file: {str(e)}")
    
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
        """Apply word-level corrections based on context - enhanced version"""
        
        if not text:
            return text
        
        # Skip word correction for very long texts (over 10000 words)
        words = text.split()
        total_words = len(words)
        
        if total_words > 10000:
            # For very long texts, only do phrase-level corrections
            return self._apply_phrase_corrections(text)
        
        # Apply corrections if member name is provided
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
    
    def _apply_phrase_corrections(self, text):
        """Apply phrase-level corrections only (for very long texts)"""
        # Just do basic phrase replacements
        phrase_corrections = {
            '이원님': '의원님',
            '위언장님': '위원장님',
            '경기두': '경기도',
            '도이원': '도의원'
        }
        
        for wrong, correct in phrase_corrections.items():
            text = text.replace(wrong, correct)
        
        return text
    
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