"""
build_flashcards.py
Turns a transcript into a study set, cleans mis-heard words, and maintains
a master list across all sets.

Usage:
    python build_flashcards.py transcript.json group-4a
        -> writes sets/group-4a.json  and updates master.json

Word cleanup:
    - corrections.json persists all fixes and is auto-applied on every run.
    - Any word not found in words.txt (English wordlist, auto-downloaded) is
      flagged; you're prompted for the correct spelling, which is remembered.
"""
import difflib, json, os, re, sys, urllib.request

INTRO_SPLIT = re.compile(r"(?=The\s+(?:first|next)\s+word\b)", re.IGNORECASE)
WORD_INTRO = re.compile(
    r"The\s+(?:first|next)\s+word[^.]*?\bis\s+(?:a\s+)?([a-zA-Z\-']+)", re.IGNORECASE
)
MEANS = re.compile(r"\bwhich means\s+(.+?)(?:\.|$)", re.IGNORECASE)
SYNONYMS = re.compile(r"\bsynonyms are\s+(.+?)(?:\.|$)", re.IGNORECASE)

CORRECTIONS_FILE = "corrections.json"
WORDLIST_FILE = "words.txt"
WORDLIST_URL = "https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt"
MASTER_FILE = os.path.join("sets", "master.json")

FLAT_DEF = re.compile(
    r"\b([a-zA-Z][a-zA-Z\-']{2,})\s+(?:means|refers to|has two mee?[ta]ings)\b", re.I)
SKIP = {"which", "something", "someone", "somebody", "that", "this", "one",
        "what", "word", "also", "they", "you", "there", "it"}


# ---------- word cleanup ----------

def load_cues(path):
    """Read transcript.json, or a plain .txt transcript pasted from any video."""
    with open(path, encoding="utf-8-sig") as f:
        raw = f.read()
    if path.lower().endswith(".json"):
        return json.loads(raw)
    cues, time = [], None
    for line in raw.splitlines():
        m = re.match(r"\s*((?:\d+:)?\d{1,2}:\d{2})\b\s*(.*)", line)      # "1:05" or "1:05 some text"
        if m:
            time, line = m.groups()
        if re.fullmatch(r"\s*(\d+ (hour|minute|second)s?[, ]*)+", line):  # spoken-style timestamp
            continue
        if line.strip():
            cues.append({"index": len(cues), "time": time, "text": line.strip()})
    if not cues:
        sys.exit(f"{path} has no text in it.")
    return cues


def load_corrections():
    if os.path.exists(CORRECTIONS_FILE):
        with open(CORRECTIONS_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_corrections(corr):
    with open(CORRECTIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(corr, f, indent=2, ensure_ascii=False, sort_keys=True)


def load_wordlist():
    if not os.path.exists(WORDLIST_FILE):
        print("Downloading English wordlist (one time)...")
        try:
            urllib.request.urlretrieve(WORDLIST_URL, WORDLIST_FILE)
        except Exception as e:
            print(f"  Couldn't download wordlist ({e}); skipping spell-check.")
            return None
    with open(WORDLIST_FILE, encoding="utf-8") as f:
        return set(w.strip().lower() for w in f)


def clean_word(word, corrections, wordlist):
    """Apply saved corrections; if still not a real word, ask and remember."""
    key = word.lower()
    if key in corrections:
        return corrections[key]
    if wordlist is None or key in wordlist:
        return word
    suggestions = difflib.get_close_matches(key, wordlist, n=5, cutoff=0.6)
    print(f'\n"{word}" is not in the dictionary (likely a caption error).')
    if suggestions:
        print("  Suggestions:", ", ".join(suggestions))
    if sys.stdin.isatty():
        fix = input("  Correct spelling (Enter to keep as-is): ").strip()
    else:
        fix = ""
    result = fix.capitalize() if fix else word
    corrections[key] = result          # remembered for every future set
    return result

# ----- fallback parser -----
def _stream(cues):
    stream, offsets = "", []
    for cue in cues:
        offsets.append((len(stream), cue["index"], cue.get("time")))
        stream += cue["text"].strip() + " "

    def cue_at(pos):
        for start, idx, time in reversed(offsets):
            if pos >= start:
                return idx, time
        return offsets[0][1], offsets[0][2]
    return stream, cue_at


def build_cards_flat(cues, set_name):
    """For transcripts shaped '<word> means <definition>' with no intro phrases."""
    stream, cue_at = _stream(cues)
    hits = []
    for m in FLAT_DEF.finditer(stream):
        word = m.group(1)
        if word.lower() in SKIP:                      # "aloof which means" -> aloof
            p = re.search(r"([a-zA-Z\-']+)\s*$", stream[:m.start(1)])
            if not p or p.group(1).lower() in SKIP:
                continue
            word, start = p.group(1), p.start(1)
        else:
            start = m.start(1)
        hits.append((start, word, m.end()))

    cards = []
    for i, (start, word, def_start) in enumerate(hits):
        end = hits[i + 1][0] if i + 1 < len(hits) else len(stream)
        body = re.sub(r"\s+", " ", stream[def_start:end])
        body = re.sub(r"\byou know,?\s*", "", body, flags=re.I).strip(" .,")
        first, _, rest = body.partition(". ")
        idx, time = cue_at(start)
        cards.append({"front": word.strip(",.").capitalize(), "back": first.strip(" .,"),
                      "synonyms": [], "notes": rest.strip(" .,"), "set": set_name,
                      "time": time, "source_cue": idx})
    return cards

# ---------- parsing ----------

def build_cards(cues, set_name):
    stream, offsets = "", []
    for cue in cues:
        offsets.append((len(stream), cue["index"], cue.get("time")))
        stream += cue["text"].strip() + " "

    def cue_at(pos):
        for start, idx, time in reversed(offsets):
            if pos >= start:
                return idx, time
        return offsets[0][1], offsets[0][2]

    cards, pos = [], 0
    for seg in INTRO_SPLIT.split(stream):
        seg_start, pos = pos, pos + len(seg)
        m = WORD_INTRO.search(seg)
        if not m:
            continue
        idx, time = cue_at(seg_start)
        card = {"front": m.group(1).strip(",.").capitalize(), "back": "",
                "synonyms": [], "notes": "", "set": set_name,
                "time": time, "source_cue": idx}
        d = MEANS.search(seg)
        if d:
            card["back"] = d.group(1).strip()
        s = SYNONYMS.search(seg)
        if s:
            syns = re.split(r",\s*|\s+or\s+|\s+and\s+", s.group(1))
            card["synonyms"] = [w.strip(" .") for w in syns if w.strip(" .")]
        leftover = seg
        for u in (m.group(0), d.group(0) if d else "", s.group(0) if s else ""):
            if u:
                leftover = leftover.replace(u, "")
        card["notes"] = re.sub(r"\s+", " ", leftover).strip(" .,")
        cards.append(card)
    return cards


def clean_cards(cards, corrections, wordlist):
    for c in cards:
        c["front"] = clean_word(c["front"], corrections, wordlist)
        c["synonyms"] = [
            clean_word(s, corrections, wordlist) if " " not in s
            else corrections.get(s.lower(), s)          # phrases: corrections only
            for s in c["synonyms"]
        ]
    return cards

def _in_order_mask(keys):
    """Longest non-decreasing subsequence -> True for cards that fit the sequence."""
    n = len(keys)
    if not n:
        return []
    best, prev = [1] * n, [-1] * n
    for i in range(n):
        for j in range(i):
            if keys[j] <= keys[i] and best[j] + 1 > best[i]:
                best[i], prev[i] = best[j] + 1, j
    i = max(range(n), key=lambda k: best[k])
    mask = [False] * n
    while i != -1:
        mask[i], i = True, prev[i]
    return mask

def check_order(cards, corrections, wordlist):
    """Flag cards that break alphabetical order; offer to fix, keep, or drop."""
    keys = [c["front"].lower() for c in cards]
    mask = _in_order_mask(keys)
    bad = [i for i, ok in enumerate(mask) if not ok]
    if not bad:
        return cards

    drop = set()
    for i in bad:
        before = next((cards[j]["front"] for j in range(i - 1, -1, -1) if mask[j]), "-")
        after = next((cards[j]["front"] for j in range(i + 1, len(cards)) if mask[j]), "-")
        print(f'\nOut of alphabetical order: "{cards[i]["front"]}"  (between {before} and {after})')
        if wordlist:
            near = [w for w in difflib.get_close_matches(keys[i], wordlist, n=8, cutoff=0.5)
                    if before.lower() <= w <= after.lower() or "-" in (before, after)]
            if near:
                print("  Suggestions in range:", ", ".join(near[:5]))
        if not sys.stdin.isatty():
            continue
        fix = input("  Correct spelling (Enter=keep, d=drop card): ").strip()
        if fix.lower() == "d":
            drop.add(i)
        elif fix:
            if not wordlist or keys[i] not in wordlist:   # never remap a real word everywhere
                corrections[keys[i]] = fix.capitalize()
            cards[i]["front"] = fix.capitalize()
    return [c for i, c in enumerate(cards) if i not in drop]


# ---------- master list ----------

def update_master(cards):
    master = []
    if os.path.exists(MASTER_FILE):
        with open(MASTER_FILE, encoding="utf-8") as f:
            master = json.load(f)
    known = {c["front"].lower() for c in master}
    added = 0
    for c in cards:
        if c["front"].lower() not in known:
            master.append(c)
            known.add(c["front"].lower())
            added += 1
    master.sort(key=lambda c: c["front"].lower())
    with open(MASTER_FILE, "w", encoding="utf-8") as f:
        json.dump(master, f, indent=2, ensure_ascii=False)
    return added, len(master)


# ---------- main ----------

def main():
    if len(sys.argv) < 3:
        sys.exit("Usage: python build_flashcards.py <transcript.json or .txt> <set-name>")
    src, set_name = sys.argv[1], sys.argv[2]
    if set_name.lower() == "master":
        sys.exit('"master" is reserved — pick another set name (e.g. group-4b).')

    os.makedirs("sets", exist_ok=True)   # master.json now lives here too

    cues = load_cues(src)

    corrections = load_corrections()
    wordlist = load_wordlist()

    cards = build_cards(cues, set_name)
    if len(cards) < 3:
        print("Few intro-phrase matches; using flat '<word> means ...' parser.")
        cards = build_cards_flat(cues, set_name)
    cards = clean_cards(cards, corrections, wordlist)
    cards = check_order(cards, corrections, wordlist)
    save_corrections(corrections)

    set_path = os.path.join("sets", f"{set_name}.json")
    with open(set_path, "w", encoding="utf-8") as f:
        json.dump(cards, f, indent=2, ensure_ascii=False)

    added, total = update_master(cards)
    print(f"\nWrote {len(cards)} cards to {set_path}")
    print(f"Master list: +{added} new, {total} total ({MASTER_FILE})")
    flagged = [c["front"] for c in cards if not c["back"] or not c["synonyms"]]
    if flagged:
        print("Review (missing definition or synonyms):", ", ".join(flagged))


if __name__ == "__main__":
    main()