#!/usr/bin/env python3
"""Integration test: Full chat flow with Sarvam responses."""
from agent.chains import SmartFormAgent

print("Starting SmartFormAgent chat integration test...")
print("=" * 70)

agent = SmartFormAgent("ration_card", "English")

user_inputs = [
    "Rajesh Kumar",
    "15/06/1985",
]

print(f"\nForm: {agent.form_name}")
print(f"Language: English")
print(f"Starting Field: {agent.current_field['question']}")
print("\n" + "-" * 70)

for i, user_input in enumerate(user_inputs, 1):
    print(f"\n[User Input {i}]: {user_input}")

    response, form_state = agent.chat(user_input)

    print(f"[Agent Response]: {response}")
    print(f"[Response Length]: {len(response)} chars")

    if response.strip():
        print("? Response is NOT empty")
    else:
        print("? Response is EMPTY - This is the bug!")

    print(f"[Form State]: {form_state}")
    print(f"[Current Field Index]: {agent.current_field_index}")
    print("-" * 70)

print("\n? Integration test complete!")
print("If all responses above are non-empty, the bug is FIXED!")
