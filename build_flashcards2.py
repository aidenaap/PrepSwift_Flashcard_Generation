"""
build_flashcards.py  (v2 — anti-skip parser)

Usage:
    python build_flashcards2.py transcript.json group_11 [--expect 30] [--report]
"""
import difflib, json, os, re, sys, urllib.request
from collections import Counter
from build_flashcards import load_cues

CORRECTIONS_FILE = "corrections.json"
WORDLIST_FILE = "words.txt"
WORDLIST_URL = "https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt"
MASTER_FILE = os.path.join("sets", "master.json")

# ---------- v2 anchor patterns ----------
ORD = r"(?:first|next|second|third|fourth|fifth|last|final|(?:second|third|fourth)\s+to\s+last)"
INTRO_ANCHORS = [
    re.compile(rf"(?:the\s+)?(?:very\s+)?{ORD}\s+(?:word|one)\b[^.?!]{{0,40}}?\bis\s+"
               r"(?:to\s+|an?\s+|the\s+)?([A-Za-z][A-Za-z\-']{2,})", re.I),
    re.compile(rf"(?:the\s+)?{ORD}\s+(?:word|one)\s*[,.:]+\s*"
               r"(?:to\s+|an?\s+)?([A-Za-z][A-Za-z\-']{2,})", re.I),
    re.compile(r"\b(?:moving on to|move on to|starting with|let's (?:do|talk about))\s+"
               r"(?:to\s+|an?\s+)?([A-Za-z][A-Za-z\-']{2,})", re.I),
]
DEF_ANCHOR = re.compile(
    r"\b(?:to\s+)?([A-Za-z][A-Za-z\-']{3,})\s+"
    r"(?:means|literally means|refers to|is defined as|can (?:also )?mean|"
    r"has (?:a couple|two|three|multiple)\s+(?:of\s+)?(?:different\s+)?"
    r"(?:mee?[ta]ings?|definitions?|senses|uses))\b", re.I)

MEANS = re.compile(r"\b(?:which |it |that )?means?\s+(.+?)(?:\.|$)", re.I)
SYNONYMS = re.compile(
    r"\b(?:some\s+)?(?:GRE\s+)?synonyms?\s+(?:are|is|include)\s+(.{3,120}?)"
    r"(?=\.\s+[A-Z][a-z]+\s+(?:\w+\s+){2}|$)", re.I)   # speaker often uses '.' as a comma
ASIDE = re.compile(r"(?:so\s+)?(?:think about|imagine|you know|again|like)\b", re.I)
COUNT_HINT = re.compile(r"\ball\s+(\d{1,3})\s+of\s+them\b", re.I)

STOP = set("""which something someone somebody that this one what word words also they you there it its
he she we i the a an and but so or means meaning think thing things really just kind like about because
basically obviously essentially actually again here then now next first last final other another some
most much very not never always often sometimes usually typically maybe might would could should will
can may form noun verb adjective adverb synonym synonyms example sentence video group vocab vocabulary
gre people person good bad great little lot definition definitions opposite comes come see seen know
going gonna get does when where who why how if than them their his her him my me your our us all any
both each few more no nor only own same too up out off over under use used using take make made give
given say said says goes go went put pretty big new old long right left way time times day year yeah
okay alright uh um oh of in on to for with from by at as is are was were be been being has have had do
did remember guys everybody today""".split())


# ---------- word cleanup (unchanged) ----------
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
        try:
            urllib.request.urlretrieve(WORDLIST_URL, WORDLIST_FILE)
        except Exception as e:
            print(f"  Couldn't download wordlist ({e}); skipping spell-check.")
            return None
    with open(WORDLIST_FILE, encoding="utf-8") as f:
        return set(w.strip().lower() for w in f)


def clean_word(word, corrections, wordlist):
    key = word.lower()
    if key in corrections:
        return corrections[key]
    if wordlist is None or key in wordlist:
        return word
    sugg = difflib.get_close_matches(key, wordlist, n=5, cutoff=0.6)
    print(f'\n"{word}" is not in the dictionary (likely a caption error).')
    if sugg:
        print("  Suggestions:", ", ".join(sugg))
    fix = input("  Correct spelling (Enter to keep as-is): ").strip() if sys.stdin.isatty() else ""
    result = fix.capitalize() if fix else word
    corrections[key] = result
    return result


# ---------- stream ----------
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


# ---------- v2 anchor collection ----------
def collect_anchors(stream):
    """All plausible headword positions, from strongest cue to weakest."""
    hits = {}
    for tier, rx in enumerate(INTRO_ANCHORS, 1):
        for m in rx.finditer(stream):
            w = m.group(1)
            if w.lower() in STOP:
                continue
            hits.setdefault(m.start(1), (w, m.end(), tier))
    for m in DEF_ANCHOR.finditer(stream):
        w = m.group(1)
        if w.lower() in STOP:
            continue
        hits.setdefault(m.start(1), (w, m.end(), 4))
    return [(p, *hits[p]) for p in sorted(hits)]


def _lis_mask(keys):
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


def dedupe(anchors, prox=0):
    """Merge repeats and mis-hearings of one word ('Oba'/'obeyance', 'droll'/'dull').

    prox = char distance below which two anchors must be the same word; scaled to
    the pace of the video so dense 30-in-5-minutes transcripts aren't over-merged.
    """
    out = []
    for a in anchors:
        near = a[0] - out[-1][0] < prox if out else False
        alike = out and difflib.SequenceMatcher(None, a[1].lower(), out[-1][1].lower()).ratio() > .45
        if out and (a[1].lower() == out[-1][1].lower() or (near and alike)):
            word = max(out[-1][1], a[1], key=len)       # longer spelling is the safer bet
            out[-1] = (out[-1][0], word, min(out[-1][2], a[2]), min(out[-1][3], a[3]))
            continue
        out.append(a)
    return out


TOKEN = re.compile(r"[A-Za-z][A-Za-z\-']{3,}")


def recover_gaps(stream, spine, pace, wordlist=None):
    """Headwords with no usable anchor: repeated, alphabetically in-range tokens."""
    limit = pace * 1.8                       # only spans big enough to hide a word
    found = []
    bounds = [("", 0)] + [(w.lower(), p) for p, w, *_ in spine] + [("zzzz", len(stream))]
    for (lo, lo_p), (hi, hi_p) in zip(bounds, bounds[1:]):
        span = stream[lo_p:hi_p]
        if len(span) < limit:                     # normal spacing -> nothing was skipped
            continue
        counts = Counter(t.lower() for t in TOKEN.findall(span))
        need = 1 if len(span) > limit * 1.6 else 2   # huge gap: accept a single mention
        cands = [w for w, n in counts.items()
                 if n >= need and len(w) > 4 and w not in STOP and lo < w < hi
                 and w[:3] != lo[:3] and w[:3] != hi[:3]        # not a variant of a neighbour
                 and (wordlist is None or w in wordlist)]
        cands.sort(key=lambda w: (-counts[w], -len(w)))
        cands = cands[:max(1, int(len(span) // limit))]
        for w in cands:
            m = re.search(rf"\b{re.escape(w)}\b", span, re.I)
            found.append((lo_p + m.start(), m.group(0), lo_p + m.end(), 5))
    return found


def repair_split(anchors, stream, wordlist):
    """'a bound means' -> abound: re-join a word the captions split in two."""
    if not wordlist:
        return anchors
    out = []
    for pos, word, dend, tier in anchors:
        m = re.search(r"([A-Za-z]{1,3})\s+$", stream[max(0, pos - 6):pos])
        if m and word.lower() not in wordlist:
            joined = (m.group(1) + word).lower()
            if joined in wordlist:
                pos, word = pos - len(m.group(1)) - 1, m.group(1) + word
        elif m and (m.group(1) + word).lower() in wordlist and word.lower() in wordlist:
            pass                                   # ambiguous; leave the caption alone
        out.append((pos, word, dend, tier))
    return out


def second_chance(spine, rejects, stream, wordlist):
    """Re-test anchors the order check threw out; a caption split is often the cause."""
    dropped = []
    for pos, word, dend, tier in rejects:
        lo = max([a[1].lower() for a in spine if a[0] < pos], default="")
        hi = min([a[1].lower() for a in spine if a[0] > pos], default="zzzz")
        m = re.search(r"\b([A-Za-z]{1,3})\s+$", stream[max(0, pos - 6):pos])
        joined = (m.group(1) + word) if m else ""
        if joined and (not wordlist or joined.lower() in wordlist) and lo < joined.lower() < hi:
            spine.append((pos - len(m.group(1)) - 1, joined, dend, tier))
        else:
            dropped.append(word)
    spine.sort()
    return spine, dropped


def build_cards(cues, set_name, expect=30, report=False, wordlist=None):
    stream, cue_at = _stream(cues)
    pace = len(stream) / max(expect, 1)       # chars of speech per word, this video
    anchors = dedupe(repair_split(collect_anchors(stream), stream, wordlist), prox=pace * 0.45)

    mask = _lis_mask([w.lower() for _, w, *_ in anchors])   # alphabetical spine
    spine = [a for a, ok in zip(anchors, mask) if ok]
    rejects = [a for a, ok in zip(anchors, mask) if not ok]
    spine, dropped = second_chance(spine, rejects, stream, wordlist)

    extra = recover_gaps(stream, spine, pace)
    if extra:
        spine = dedupe(sorted(spine + extra), prox=pace * 0.45)
        spine = [a for a, ok in zip(spine, _lis_mask([w.lower() for _, w, *_ in spine])) if ok]

    cards = []
    for i, (start, word, def_start, tier) in enumerate(spine):
        end = spine[i + 1][0] if i + 1 < len(spine) else len(stream)
        body = re.sub(r"\s+", " ", stream[def_start:end])
        body = re.sub(r"\b(you know|uh|um),?\s*", "", body, flags=re.I).strip(" .,")
        syn = SYNONYMS.search(body)
        synonyms = []
        if syn:
            parts = re.split(r"[,.]\s*|\s+or\s+|\s+and\s+", syn.group(1))
            synonyms = [w for w in (p.strip(" .") for p in parts)
                        if w and len(w.split()) <= 2]      # drop stray commentary
            body = body.replace(syn.group(0), " ")
        d = MEANS.search(body)
        back = d.group(1) if d else next(
            (x for x in body.split(".")                       # skip "think about..." asides
             if x.strip() and not ASIDE.match(x.strip())), body.split(".")[0])
        back = back.strip(" .,")
        notes = re.sub(r"\s+", " ", body.replace(d.group(0), "") if d else body)
        notes = re.split(rf"(?:the\s+)?(?:very\s+)?{ORD}\s+(?:word|one)\b", notes, flags=re.I)[0]
        notes = notes.strip(" .,")
        idx, time = cue_at(start)
        cards.append({"front": word.strip(",.").capitalize(), "back": back,
                      "synonyms": synonyms, "notes": notes[:400], "set": set_name,
                      "time": time, "source_cue": idx, "confidence": tier})

    if report or (expect and len(cards) != expect):
        print(f"\nParsed {len(cards)} cards" + (f" (expected {expect})" if expect else ""))
        if dropped:
            print("  Rejected (out of alphabetical order):", ", ".join(dropped))
        audit_gaps(cards, stream, spine)
    return cards


def audit_gaps(cards, stream, spine):
    """Print any span between two cards that looks big enough to hide a word."""
    for i in range(len(spine) - 1):
        span = stream[spine[i][2]:spine[i + 1][0]]
        if len(span) > 700:  # noqa
            print(f'  Possible skip between "{cards[i]["front"]}" and '
                  f'"{cards[i+1]["front"]}" ({len(span)} chars): {span[:160]}...')


def clean_cards(cards, corrections, wordlist):
    for c in cards:
        c["front"] = clean_word(c["front"], corrections, wordlist)
        syns = []
        for s in c["synonyms"]:                 # captions drop commas: "exuberant ebullient"
            bits = s.split()
            syns += bits if (len(bits) == 2 and wordlist
                             and all(b.lower() in wordlist for b in bits)) else [s]
        c["synonyms"] = [clean_word(x, corrections, wordlist) if " " not in x
                         else corrections.get(x.lower(), x) for x in syns]
    return cards


def update_master(cards):
    master = []
    if os.path.exists(MASTER_FILE):
        with open(MASTER_FILE, encoding="utf-8") as f:
            master = json.load(f)
    known = {c["front"].lower() for c in master}
    added = 0
    for c in cards:
        if c["front"].lower() not in known:
            master.append(c); known.add(c["front"].lower()); added += 1
    master.sort(key=lambda c: c["front"].lower())
    with open(MASTER_FILE, "w", encoding="utf-8") as f:
        json.dump(master, f, indent=2, ensure_ascii=False)
    return added, len(master)


def main():
    if len(sys.argv) < 3:
        sys.exit("Usage: python build_flashcards2.py <transcript.json or .txt> <set-name> [--expect N] [--report]")
    src, set_name = sys.argv[1], sys.argv[2]
    if set_name.lower() == "master":
        sys.exit('"master" is reserved. Pick another set name (e.g. group_5).')
    expect = int(sys.argv[sys.argv.index("--expect") + 1]) if "--expect" in sys.argv else None
    report = "--report" in sys.argv
    os.makedirs("sets", exist_ok=True)
    cues = load_cues(src)
    if expect is None:
        m = COUNT_HINT.search(" ".join(c["text"] for c in cues[:4]))
        expect = int(m.group(1)) if m else 30
    corrections, wordlist = load_corrections(), load_wordlist()
    cards = build_cards(cues, set_name, expect, report, wordlist)
    cards = clean_cards(cards, corrections, wordlist)
    save_corrections(corrections)
    path = os.path.join("sets", f"{set_name}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cards, f, indent=2, ensure_ascii=False)
    added, total = update_master(cards)
    print(f"\nWrote {len(cards)} cards to {path}\nMaster: +{added} new, {total} total")


if __name__ == "__main__":
    main()