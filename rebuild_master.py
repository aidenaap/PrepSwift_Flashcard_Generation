"""
rebuild_master.py
Rebuilds sets/master.json from every other file in sets/, re-applying corrections.json.

Usage:
    python rebuild_master.py           # corrections only (no prompts)
    python rebuild_master.py --spell   # also spell-check new/unknown words
"""
import json, os, sys
from build_flashcards import (
    load_corrections, save_corrections, load_wordlist, clean_cards, MASTER_FILE
)

SETS_DIR = "sets"


def load_sets():
    cards = []
    for name in sorted(os.listdir(SETS_DIR)):
        if not name.endswith(".json") or name == os.path.basename(MASTER_FILE):
            continue
        with open(os.path.join(SETS_DIR, name), encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            print(f"  Skipping {name} (not a card list).")
            continue
        for c in data:
            c.setdefault("set", name[:-5])
        cards.extend(data)
        print(f"  {name}: {len(data)} cards")
    return cards


def dedupe(cards):
    merged = {}
    for c in cards:
        key = c["front"].lower()
        if key not in merged:
            merged[key] = c
        else:
            for field in ("back", "synonyms", "notes"):
                if not merged[key].get(field) and c.get(field):
                    merged[key][field] = c[field]
    return sorted(merged.values(), key=lambda c: c["front"].lower())


def main():
    if not os.path.isdir(SETS_DIR):
        sys.exit("No sets/ directory found.")
    corrections = load_corrections()
    wordlist = load_wordlist() if "--spell" in sys.argv else None

    raw = load_sets()
    if not raw:
        sys.exit("No set files found — nothing to rebuild.")

    cards = clean_cards(raw, corrections, wordlist)
    save_corrections(corrections)
    master = dedupe(cards)

    with open(MASTER_FILE, "w", encoding="utf-8") as f:
        json.dump(master, f, indent=2, ensure_ascii=False)
    print(f"\nRebuilt {MASTER_FILE}: {len(master)} unique / {len(cards)} total cards")


if __name__ == "__main__":
    main()