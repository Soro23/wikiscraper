from groq import Groq
import database
from config import GROQ_API_KEY

_client = None


def _get_client():
    global _client
    if _client is None:
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY no está configurada en el fichero .env")
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


def translate_to_spanish(text):
    """Translate text to Spanish using Groq (Llama 3.3 70B)."""
    if not text or not text.strip():
        return text

    client = _get_client()

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Eres un traductor profesional. "
                        "Traduce al español el texto que recibes de forma precisa y natural. "
                        "Devuelve ÚNICAMENTE el texto traducido, sin explicaciones ni notas."
                    )
                },
                {
                    "role": "user",
                    "content": text[:6000]  # Groq context limit per request
                }
            ],
            temperature=0.1,
            max_tokens=4096
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        print(f"Translation error: {e}")
        return text


def translate_page_content(page_url):
    """Translate title and content of a stored page to Spanish."""
    page = database.get_page_by_url(page_url)
    if not page or page.get("translated"):
        return page

    translated_title = translate_to_spanish(page.get("title", ""))
    translated_content = translate_to_spanish(page.get("content", ""))

    updated = {
        **page,
        "title": translated_title,
        "content": translated_content,
        "translated": True,
        "original_language": "en",
        "target_language": "es"
    }
    database.insert_page(updated)
    return updated
