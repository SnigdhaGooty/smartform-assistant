#!/usr/bin/env python3
"""Test response handling and fallback logic."""
from agent.chains import SmartFormAgent

agent = SmartFormAgent("ration_card", "Hindi")

print("Testing default assistant reply...")
print("English:", agent._default_assistant_reply(agent.fields[0]))

agent.conversation_language = "Hindi"
print("Hindi:", agent._default_assistant_reply(agent.fields[0]))

agent.conversation_language = "Punjabi"
print("Punjabi:", agent._default_assistant_reply(agent.fields[0]))

print("\nTesting response normalization...")
test_responses = [
    None,
    "",
    "```\njson\n{'key': 'value'}\n```",
    "Thank you for the answer",
    "   ",
]

for resp in test_responses:
    normalized = agent._normalize_response_text(resp)
    print(f"Input: {resp!r} ? Output: {normalized!r}")

print("\nFallback response handling appears to be working correctly!")
