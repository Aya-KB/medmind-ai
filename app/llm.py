import os
import json
import re
from dotenv import load_dotenv
from groq import Groq

load_dotenv(override=True)
client = Groq(api_key=os.environ["GROQ_API_KEY"])
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def chat_json(system: str, messages: list):
    """Appelle le LLM et renvoie un dict JSON, ou None en cas d'échec."""
    try:
        resp = client.chat.completions.create(
            model=MODEL,
            temperature=0,
            messages=[{"role": "system", "content": system}] + messages,
        )
        m = re.search(r"\{.*\}", resp.choices[0].message.content, re.DOTALL)
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None
