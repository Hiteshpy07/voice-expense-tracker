import os
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()

client = SarvamAI(
    api_subscription_key=os.environ["SARVAM_API_KEY"]
)

try:
    with open("output/odia_test.wav", "rb") as audio_file:
        response = client.speech_to_text.transcribe(
            file=audio_file,
            model="saaras:v4",
            mode="codemix",        # use "transcribe" for pure Odia, or "codemix" for Odia + English shop terms
            language_code="od-IN",
            keyterms=["Hisabi", "Hitesh", "Rajesh", "PhonePe"],  # optional bias terms (saaras:v4 only)
        )
    print("Transcript:", response.transcript)
    print("Language:", response.language_code)
except Exception as e:
    print(f"Error: {e}")