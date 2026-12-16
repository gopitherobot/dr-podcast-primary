"""Re-cut Whisper segments into sentence-level units and examiner-question / answer blocks."""
import re

IMPERATIVE = re.compile(r"^(tell me|describe|explain|list|draw|talk me through|take me through|walk me through|outline|define|classify|discuss|give me|name|how about|what about|can you|could you|would you|summari[sz]e|compare|sketch|write out)\b", re.I)
QWORD = re.compile(r"^(what|how|why|which|when|where|who|is|are|do|does|can|could|would|tell me|describe|explain|define|list|draw|discuss|classify|outline|name)\b", re.I)
ABBREV = re.compile(r'^(e\.g\.|i\.e\.|dr\.|vs\.|approx\.|etc\.|mr\.|mrs\.|st\.)$', re.I)
MAX_WORDS = 60

def words_with_times(segs):
    out = []
    for si, s in enumerate(segs):
        toks = s['text'].strip().split()
        if not toks: continue
        total = sum(len(t) + 1 for t in toks)
        dur = max(s['end'] - s['start'], 0.01)
        pos = 0
        for wi, t in enumerate(toks):
            out.append((t, s['start'] + dur * pos / total, si, wi == len(toks) - 1))
            pos += len(t) + 1
    return out

def punctuation_ratio(segs):
    w = ' '.join(s['text'] for s in segs).split()
    return sum(1 for x in w if re.search(r'[.?!]$', x)) / max(len(w), 1)

def sentences(segs):
    words = words_with_times(segs)
    sents, cur = [], []
    for i, (w, t, si, seg_last) in enumerate(words):
        cur.append((w, t))
        nxt = words[i + 1][0] if i + 1 < len(words) else ''
        end = False
        if re.search(r'\?["”)]?$', w):
            end = True
        elif re.search(r'[.!]["”)]?$', w) and not ABBREV.match(w) and (not nxt or nxt[0].isupper() or nxt[0].isdigit()):
            end = True
        elif seg_last and len(cur) >= MAX_WORDS:
            end = True                      # unpunctuated run: fall back to Whisper segment boundary
        if end:
            sents.append(cur); cur = []
    if cur: sents.append(cur)
    res = []
    for k, s in enumerate(sents):
        start = s[0][1]
        end = sents[k + 1][0][1] if k + 1 < len(sents) else segs[-1]['end']
        txt = ' '.join(w for w, _ in s)
        res.append(dict(text=txt[0].upper() + txt[1:], start=round(start, 2), end=round(end, 2)))
    return res

def segment_units(segs):
    """For unpunctuated transcripts: Whisper segments, split after any '?'."""
    out = []
    for s in segs:
        parts = re.split(r'(?<=\?)\s+', s['text'].strip())
        total = sum(len(p) + 1 for p in parts); pos = 0
        dur = s['end'] - s['start']
        for p in parts:
            if not p: continue
            st = s['start'] + dur * pos / total
            pos += len(p) + 1
            out.append(dict(text=p[0].upper() + p[1:], start=round(st, 2), end=round(s['start'] + dur * pos / total, 2)))
    return out

def is_question(text, loose=False):
    t = text.strip()
    n = len(t.split())
    if t.endswith('?') and n >= 3: return True
    if IMPERATIVE.match(t) and n <= 30 and not re.match(r'^(name|list)\s+(is|of)\b', t, re.I): return True
    return False

def recut(segs):
    """Returns dict(intro=[unit], qa=[dict(q=[unit], a=[unit])])."""
    loose = punctuation_ratio(segs) < 0.04
    units = segment_units(segs) if loose else sentences(segs)
    intro, qa = [], []
    for u in units:
        if is_question(u['text'], loose):
            if qa and not qa[-1]['a']:
                qa[-1]['q'].append(u)
            else:
                qa.append(dict(q=[u], a=[]))
        else:
            (qa[-1]['a'] if qa else intro).append(u)
    return dict(intro=intro, qa=qa)
