from pydub import AudioSegment
import os
from pathlib import Path
import time

class AudioProcessor:
    def __init__(self):
        self.supported_formats = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
    
    def extract_audio(self, video_path, output_path=None, optimize_for_whisper=True):
        """Extract audio from video file with optimization for Whisper"""
        try:
            start_time = time.time()
            video_path = Path(video_path)
            
            if output_path is None:
                output_path = video_path.with_suffix('.mp3' if optimize_for_whisper else '.wav')
            
            print(f"[AudioProcessor] Loading video: {video_path}")
            audio = AudioSegment.from_file(str(video_path))
            original_duration = len(audio) / 1000  # in seconds
            
            if optimize_for_whisper:
                # Whisper works best with 16kHz mono audio
                print(f"[AudioProcessor] Optimizing for Whisper (16kHz, mono)")
                
                # Convert to mono and 16kHz
                audio = audio.set_channels(1).set_frame_rate(16000)
                
                # Normalize audio level for better recognition
                print(f"[AudioProcessor] Normalizing audio level")
                target_dBFS = -20.0
                change_in_dBFS = target_dBFS - audio.dBFS
                if abs(change_in_dBFS) > 1:  # Only normalize if needed
                    audio = audio.apply_gain(change_in_dBFS)
                
                # Export as MP3 with lower bitrate for faster upload
                print(f"[AudioProcessor] Exporting as MP3 (64kbps)")
                audio.export(str(output_path), format='mp3', bitrate='64k')
                
                # Log optimization results
                original_size = os.path.getsize(video_path) / (1024 * 1024)
                optimized_size = os.path.getsize(output_path) / (1024 * 1024)
                elapsed = time.time() - start_time
                
                print(f"[AudioProcessor] Optimization complete:")
                print(f"  - Duration: {original_duration:.1f}s")
                print(f"  - Size: {original_size:.1f}MB → {optimized_size:.1f}MB ({(1-optimized_size/original_size)*100:.1f}% reduction)")
                print(f"  - Processing time: {elapsed:.1f}s")
            else:
                # Original behavior - WAV format with 16kHz mono
                audio = audio.set_frame_rate(16000).set_channels(1)
                audio.export(str(output_path), format='wav')
            
            return output_path
            
        except Exception as e:
            raise Exception(f"Failed to extract audio: {str(e)}")
    
    def split_audio(self, audio_path, chunk_length_ms=300000):
        """Split audio into chunks (default 5 minutes)"""
        try:
            audio = AudioSegment.from_wav(audio_path)
            chunks = []
            
            for i in range(0, len(audio), chunk_length_ms):
                chunk = audio[i:i + chunk_length_ms]
                chunk_path = f"{audio_path}.chunk_{i//chunk_length_ms}.wav"
                chunk.export(chunk_path, format='wav')
                chunks.append(chunk_path)
            
            return chunks
            
        except Exception as e:
            raise Exception(f"Failed to split audio: {str(e)}")