#!/usr/bin/env python3
"""Debug empty responses issue."""
import os
import sys

from dotenv import load_dotenv

from tests import ROOT

load_dotenv(ROOT / ".env")

if not os.getenv("SARVAM_API_KEY"):
    print("ERROR: SARVAM_API_KEY not set in .env")
    sys.exit(1)

from agent.chains import SmartFormAgent

print("=" * 60)
print("Testing SmartFormAgent Response Generation")
print("=" * 60)

agent = SmartFormAgent("ration_card", "Telugu")

print("\n[TURN 1] Sending: ?? ???? ????")
print("-" * 40)
try:
    reply, state = agent.chat("?? ???? ????")
    print(f"Response: {reply!r}")
    print(f"Response empty? {not reply or not reply.strip()}")
    print(f"Form state: {state}")
    print(f"Current field index: {agent.current_field_index}")
except Exception as e:
    print(f"ERROR: {e}")
    import traceback

    traceback.print_exc()

if agent.current_field:
    print(f"\n[TURN 2] Current field: {agent.current_field['id']}")
    print("Sending: 01/01/1990")
    print("-" * 40)
    try:
        reply2, state2 = agent.chat("01/01/1990")
        print(f"Response: {reply2!r}")
        print(f"Response empty? {not reply2 or not reply2.strip()}")
        print(f"Form state: {state2}")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback

        traceback.print_exc()
