import os
from pathlib import Path
from typing import List, Dict
from dotenv import load_dotenv

from openai import OpenAI
from google import genai
from .cost_tracker import calculate_cost
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

import time


# Load .env from project root (works regardless of cwd)
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

# Read configuration from .env file
PROVIDER = os.getenv("PROVIDER", "openai").lower()
MODEL = os.getenv("MODEL", "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

TIMEOUT = 60

Message = Dict[str, str]

def chat(messages:List[Message]) -> Dict:
    print("PROVIDER=", PROVIDER)
    start_time = time.time()

    """Send messages to LLM and return response text."""
    if not messages:
        raise ValueError("Message cannot be empty")
    elif PROVIDER == "openai":
        response= _call_openai(messages)
    elif PROVIDER == "google":
        response= _call_gemini(messages)
    else:
        raise NotImplementedError(f"Unknown provider {PROVIDER}")

    duration_ms = int(time.time() - start_time) *1000

    ##Estimate tokens consumed
    prompt_text=' '.join ((m['content'] for m in messages))
    prompt_tokens = len(prompt_text) // 4
    response_tokens = len(response) // 4

    cost=calculate_cost(PROVIDER,MODEL,prompt_tokens, response_tokens)

    ##return a dictionary with both response text and the meta data about cost,tokens consumed
    return {
        "response": response,
        "metadata": {
            "provider": PROVIDER,
            "model": MODEL,
            "prompt_tokens": prompt_tokens,
            "response_tokens": response_tokens,
            "total_tokens": prompt_tokens + response_tokens,
            "duration_secs": duration_ms,
            "cost_usd": cost
        }
    }

def _call_openai(messages: List[Message]) -> str:
    """Call OpenAI API."""
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not set in .env")

    client = OpenAI(api_key=OPENAI_API_KEY, timeout=TIMEOUT)
    response = client.chat.completions.create(
        model=MODEL, messages=messages, temperature=0
    )
    return response.choices[0].message.content

def _call_gemini(messages: List[Message]) -> str:
    """Call Google API."""
    if not GOOGLE_API_KEY:
        raise ValueError("GOOGLE_API_KEY not set in .env")

    client=genai.Client(api_key=GOOGLE_API_KEY)

    system_text = ""
    contents = []

    for msg in messages:
        if msg["role"] == "system":
            system_text = msg["content"]
        elif msg["role"] == "user":
            contents.append({"role": "user", "parts": [{"text": msg["content"]}]})
        elif msg["role"] == "assistant":
            contents.append({"role": "model", "parts": [{"text": msg["content"]}]})
    print(contents)

    config= genai.types.GenerateContentConfig(
        temperature=0,
        system_instruction=system_text if system_text else "None",
    )

    response =client.models.generate_content(model=MODEL, config=config,contents=contents)

    return response.text


def get_langchain_llm():

    print("From LLM Client: PROVIDER=", PROVIDER)

    if PROVIDER == "openai":
        return  ChatOpenAI(
            model=MODEL,
            temperature=0,
            api_key=OPENAI_API_KEY)

    elif PROVIDER == "google":
        return ChatGoogleGenerativeAI(model=MODEL, temperature=0,api_key=GOOGLE_API_KEY)
    else:
        raise ValueError(f"Unsupported provider: {PROVIDER}")
