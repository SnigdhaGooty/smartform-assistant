# test_sarvam.py
from pathlib import Path

import numpy as np
import scipy.io.wavfile as wav
import sounddevice as sd

from services.sarvam import transcribe_audio

AUDIO_FILE = Path(__file__).parent / "test_audio.wav"

print("Recording for 5 seconds... Speak now!")
sample_rate = 16000
duration = 5
recording = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype="int16")
sd.wait()
wav.write(str(AUDIO_FILE), sample_rate, recording)
print("Recording done. Transcribing...")

result = transcribe_audio(str(AUDIO_FILE))
print(f"Transcription: {result}")
