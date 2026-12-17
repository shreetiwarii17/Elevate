"""Load the synthetic data into Hindsight, one memory bank per creator.

Usage:
    python load_data.py ananya rohan meera   (only these creators)
    python load_data.py all                  (every creator)
"""
import csv
import os
import sys
from pathlib import Path

from hindsight_client import Hindsight

HERE = Path(__file__).parent


def read(name):
    with open(HERE / name, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def history(creator, posts, messages, edits):
    name = creator["creator"]
    lines = [f"SYNTHETIC DEMO DATA. Creator {name}: {creator['genre']} on {creator['platform']}. "
             f"Tone: {creator['tone']}. Goal: {creator['goal']}. Audience: {creator['audience']}."]
    lines += [f"{p['date']} {p['time']}, {p['title']}: {p['views']} views, {p['likes']} likes, "
              f"{p['comments']} comments, {p['results']} {p['result_type']}."
              for p in posts if p["creator"] == name]
    lines += [f"{m['type']} from {m['person']} ({m['history']}): {m['message']}"
              for m in messages if m["creator"] == name]
    lines += [f"Creator {e['outcome']} {e['what']} because {e['reason']}."
              for e in edits if e["creator"] == name]
    return "\n".join(lines)


def main():
    creators = {c["creator"]: c for c in read("creators.csv")}
    wanted = list(creators) if sys.argv[1:] == ["all"] else sys.argv[1:]
    unknown = [n for n in wanted if n not in creators]
    if not wanted or unknown:
        sys.exit(f"{__doc__}\nCreators: {', '.join(creators)}")

    posts, messages, edits = read("posts.csv"), read("interactions.csv"), read("edits.csv")
    memory = Hindsight(base_url=os.environ["HINDSIGHT_URL"],
                       api_key=os.environ["HINDSIGHT_API_KEY"])
    try:
        for name in wanted:
            bank = f"creator-{name}"
            memory.create_bank(bank_id=bank)
            # A fixed document_id means running this again does not duplicate data.
            memory.retain(bank_id=bank, document_id=f"demo-{name}",
                          content=history(creators[name], posts, messages, edits))
            print("Loaded", name)
    finally:
        memory.close()


if __name__ == "__main__":
    main()
