
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# Load backend/.env explicitly
load_dotenv(Path(__file__).parent / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: Gemini API key not found.")
    raise SystemExit

print("API key loaded successfully.")

try:
    client = genai.Client(api_key=api_key)

    print("Sending test request to Gemini...")

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Explain artificial intelligence in two sentences."
    )

    print("\nGemini response:")
    print(response.text)

except Exception as error:
    print("\nGemini test failed:")
    print(type(error).__name__)
    print(repr(error))
