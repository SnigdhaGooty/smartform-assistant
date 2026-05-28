#!/usr/bin/env python3
"""Test LLM directly to see if it's returning empty responses."""
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from tests import ROOT

load_dotenv(ROOT / ".env")

llm = ChatOpenAI(
    api_key=os.getenv("SARVAM_API_KEY"),
    base_url="https://api.sarvam.ai/v1",
    model="sarvam-m",
    temperature=0,
    max_tokens=150,
)

print("Testing LLM direct response...")
print("=" * 60)

print("\n[Test 1] Simple English prompt")
response1 = llm.invoke("Say 'Hello World' in response.")
print(f"Response: {response1.content!r}")

print("\n[Test 2] Telugu instruction")
response2 = llm.invoke("Respond in Telugu saying 'Hello, how are you?'")
print(f"Response: {response2.content!r}")

print("\n[Test 3] Complex form instruction")
instruction = (
    "ALWAYS respond in Telugu ONLY. First, warmly acknowledge the user's answer in ONE sentence. "
    "Then, immediately ask the next question: '?? ???? ???? ?????? (DD/MM/YYYY)'. "
    "Respond with BOTH the acknowledgement and the question — never leave either out."
)
response3 = llm.invoke(instruction)
print(f"Response: {response3.content!r}")
print(f"Response length: {len(response3.content)}")
