#!/usr/bin/env python3
"""Test that invalid inputs trigger clarification prompt instead of being accepted."""
from agent.chains import SmartFormAgent

print("Testing invalid input handling...")
print("=" * 70)

agent = SmartFormAgent("ration_card", "Telugu")

test_flow = [
    ("Navya", "Full name - valid input"),
    ("15/04/2006", "Date of birth - valid input"),
    ("female", "Gender - valid input"),
    ("xx", "Father name - INVALID input (should trigger clarification)"),
]

print(f"Form: {agent.form_name}")
print(f"Language: Telugu")
print("\n" + "-" * 70)

for user_input, description in test_flow:
    print(f"\n[Input: {user_input}] - {description}")

    response, form_state = agent.chat(user_input)

    if not response.strip():
        print("WARNING: Response is EMPTY!")
    else:
        display_response = response[:100] + "..." if len(response) > 100 else response
        print(f"[Response]: {display_response}")

    if agent.field_moved:
        print(f"Status: ACCEPTED - Field moved to index {agent.current_field_index}")
    else:
        print(f"Status: REJECTED - Still on field {agent.current_field_index}")
        if agent.last_error:
            print(f"Error: {agent.last_error}")

    print(f"Form State: {form_state}")
    print("-" * 70)

print("\nTest complete!")
print("\nExpected behavior:")
print("  - First 3 inputs: Should be ACCEPTED")
print("  - 4th input (xx): Should be REJECTED with clarification prompt")
