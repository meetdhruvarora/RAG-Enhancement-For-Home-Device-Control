import os
from openai import OpenAI

try:
    from config import OPENAI_API_KEY  # fallback if env not set
except ImportError:
    OPENAI_API_KEY = None


def main():
    api_key = os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is not set in environment or config.py.")

    client = OpenAI(api_key=api_key)
    response = client.models.list()

    print("Available OpenAI models for this API key:")
    for model in response.data:
        print(f"- {model.id}")


if __name__ == "__main__":
    main()

