import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
UPLOAD_FOLDER = BASE_DIR / 'downloads'
TRANSCRIPTS_FOLDER = BASE_DIR / 'transcripts'

UPLOAD_FOLDER.mkdir(exist_ok=True)
TRANSCRIPTS_FOLDER.mkdir(exist_ok=True)

GGC_BASE_URL = 'https://kms.ggc.go.kr'
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

# API Configuration
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
TRANSCRIPTION_API = os.getenv('TRANSCRIPTION_API', 'whisper')  # 'google' or 'whisper'

# Validate configuration
if TRANSCRIPTION_API == 'whisper' and not OPENAI_API_KEY:
    print("Warning: OPENAI_API_KEY not set. Falling back to Google Speech Recognition.")
    TRANSCRIPTION_API = 'google'