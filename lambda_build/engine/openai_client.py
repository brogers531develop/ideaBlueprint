import os
from openai import OpenAI

def get_client() -> OpenAI:
    # SDK reads OPENAI_API_KEY automatically, but explicit is fine
    return OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def get_model() -> str:
    return os.environ.get("OPENAI_MODEL", "gpt-5.2")
