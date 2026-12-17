"""Memory tool used by the CreatorMind agents.

Usage:
    python memory_tool.py recall  <creator> "<question>"
    python memory_tool.py retain  <creator> "<fact>"
    python memory_tool.py reflect <creator> "<question>"
"""
import os
import re
import sys

from hindsight_client import Hindsight

ACTIONS = ("recall", "retain", "reflect")


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ACTIONS:
        sys.exit(__doc__)
    action, creator, text = sys.argv[1], sys.argv[2].lower(), sys.argv[3].strip()
    if not re.fullmatch(r"[a-z0-9_-]{2,30}", creator):
        sys.exit("Creator name must be 2-30 letters, numbers, - or _ (no spaces).")
    if not text:
        sys.exit("Text cannot be empty.")

    url = os.environ.get("HINDSIGHT_URL")
    key = os.environ.get("HINDSIGHT_API_KEY")
    if not url or not key:
        sys.exit("Set HINDSIGHT_URL and HINDSIGHT_API_KEY first.")

    memory = Hindsight(base_url=url, api_key=key)
    bank = f"creator-{creator}"  # one isolated memory bank per creator
    try:
        memory.create_bank(bank_id=bank)
        if action == "retain":
            memory.retain(bank_id=bank, content=text)
            print("Saved")
        elif action == "reflect":
            print(memory.reflect(bank_id=bank, query=text).text)
        else:
            results = memory.recall(bank_id=bank, query=text).results
            print("\n".join(r.text for r in results) or "No memory yet for this creator.")
    except Exception as error:
        sys.exit(f"Memory request failed: {type(error).__name__}: {str(error)[:300]}")
    finally:
        memory.close()


if __name__ == "__main__":
    main()
