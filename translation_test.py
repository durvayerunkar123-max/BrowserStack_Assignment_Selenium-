import os
import requests
from dotenv import load_dotenv


# Load variables from .env
load_dotenv()

RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

if not RAPIDAPI_KEY:
    raise ValueError(
        "RAPIDAPI_KEY was not found in the .env file."
    )


def translate_to_english(spanish_text):

    url = (
        "https://rapid-translate-multi-traduction."
        "p.rapidapi.com/t"
    )

    payload = {
        "from": "es",
        "to": "en",
        "q": [spanish_text]
    }

    headers = {
        "Content-Type": "application/json",
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host":
            "rapid-translate-multi-traduction.p.rapidapi.com"
    }

    response = requests.post(
        url,
        json=payload,
        headers=headers,
        timeout=30
    )

    # Show status without exposing the API key
    print("API Status Code:", response.status_code)

    if response.status_code != 200:
        raise RuntimeError(
            f"Translation API failed.\n"
            f"Status Code: {response.status_code}\n"
            f"Response: {response.text}"
        )

    data = response.json()

    if not isinstance(data, list) or not data:
        raise RuntimeError(
            f"Unexpected API response: {data}"
        )

    return data[0]


# ---------------------------------------------------------
# TEST
# ---------------------------------------------------------

if __name__ == "__main__":

    spanish_title = "La importancia de la educación"

    print("=" * 60)
    print("TRANSLATION API TEST")
    print("=" * 60)

    print("\nSpanish:")
    print(spanish_title)

    english_title = translate_to_english(
        spanish_title
    )

    print("\nEnglish:")
    print(english_title)

    print("\nPASS: Translation API is working.")