#!/usr/bin/env python3
"""Test the fix for <think> tag stripping."""
from agent.chains import SmartFormAgent

agent = SmartFormAgent("ration_card", "Telugu")

test_responses = [
    '<think>\nOkay, the user wants me to say "Hello World". Let me start by understanding the request.\n</think>\n\nHello World! ??',
    '<think>Some reasoning here</think>\n\nActual response here',
    '<think>\nMultiple\nLines\n</think>\n\nThe answer is 42',
    'Simple response without think tags',
    None,
    '',
]

print("Testing _normalize_response_text() with Sarvam responses:")
print("=" * 70)

for resp in test_responses:
    normalized = agent._normalize_response_text(resp)
    print(f"\nInput: {resp!r}")
    print(f"Output: {normalized!r}")
    if normalized:
        print("? Contains actual content")
    else:
        print("? Empty after normalization")

print("\n" + "=" * 70)
print("Fix verification complete!")
