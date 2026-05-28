import requests
import os
from dotenv import load_dotenv

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")

LANGUAGE_CODE_MAP = {
    "English": "en-IN",
    "Hindi": "hi-IN",
    "Punjabi": "pa-IN",
    "Telugu": "te-IN",
    "Kannada": "kn-IN",
    "Tamil": "ta-IN",
    "Malayalam": "ml-IN",
}

def transcribe_audio(audio_path, selected_language="English"):
    """
    Send audio file to Sarvam AI and return transcribed text.
    Supports Indian languages including Hindi, Telugu, Kannada, Tamil etc.
    """
    url = "https://api.sarvam.ai/speech-to-text"

    with open(audio_path, "rb") as audio_file:
        files = {"file": (os.path.basename(audio_path), audio_file, "audio/wav")}
        headers = {"api-subscription-key": SARVAM_API_KEY}
        language_code = LANGUAGE_CODE_MAP.get(selected_language, "unknown")
        payload = {
            "model": "saarika:v2.5",
            "language_code": language_code,
        }

        response = requests.post(url, headers=headers, files=files, data=payload)

    if response.status_code == 200:
        result = response.json()
        transcript = result.get("transcript", "").strip()
        return transcript
    else:
        print(f"Sarvam API error: {response.status_code} — {response.text}")
        return None