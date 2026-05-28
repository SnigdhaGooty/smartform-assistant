#!/usr/bin/env python3
"""Quick test: Check clarification_needed handling."""
from agent.chains import SmartFormAgent

agent = SmartFormAgent("ration_card", "English")

agent.form_state = {"full_name": "Navya", "date_of_birth": "15/04/2006", "gender": "female"}
agent.current_field_index = 3

print(f"Current field: {agent.current_field['question']}")
print("\nTesting invalid input 'xx'...")

response, form_state = agent.chat("xx")

print(f"\nResponse: {response}")
print(f"Field moved: {agent.field_moved}")
print(f"Current field index: {agent.current_field_index}")

if not agent.field_moved:
    print("\n? CORRECT: Invalid input rejected, field not advanced")
else:
    print("\n? ERROR: Invalid input accepted, field advanced (BUG!)")
