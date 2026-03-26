"""
Regenerate interactive HTML players with proper Q&A exam conversation layout.

Reads existing timed JSON transcripts and produces styled HTML players where:
  - Examiner questions are displayed as prominent question cards
  - Student answers are displayed as structured answer blocks (each sentence clickable)
  - Timestamps are preserved on every element for click-to-seek
  - Auto-highlight follows audio playback
"""

import json
import re
from pathlib import Path

BASE_DIR    = Path(r"C:\Users\Admin\Downloads\Dr Podcast\Primary")
TRANS_DIR   = BASE_DIR / "transcripts"
PLAYERS_DIR = BASE_DIR / "players"
PLAYERS_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Segment classification
# ---------------------------------------------------------------------------

QUESTION_STARTERS = (
    "what ", "how ", "why ", "which ", "who ", "where ", "when ",
    "describe ", "define ", "explain ", "classify ", "list ", "name ",
    "compare ", "contrast ", "outline ", "give ", "discuss ", "draw ",
    "can you ", "tell me ", "would you ", "could you ",
)

SKIP_PHRASES = (
    "just a quick reminder",
    "illegal to copy",
    "dr. podcast ltd",
    "property of dr. podcast",
    "pass it on",
    "this audio material",
)


def classify(text: str) -> str:
    t = text.strip()
    if not t:
        return "skip"
    tl = t.lower()
    if any(p in tl for p in SKIP_PHRASES):
        return "skip"
    if t.endswith("?"):
        return "question"
    if len(t) < 130 and tl.startswith(QUESTION_STARTERS):
        return "question"
    return "answer"


def group_segments(segments: list[dict]) -> list[dict]:
    """
    Return list of blocks:
      {'type': 'preamble'|'question'|'answer', 'segments': [...]}
    """
    blocks = []
    seen_first_question = False

    for seg in segments:
        kind = classify(seg["text"])
        if kind == "skip":
            continue

        if kind == "question":
            seen_first_question = True
            # Merge into previous question block only if it has no answer yet
            if blocks and blocks[-1]["type"] == "question":
                blocks[-1]["segments"].append(seg)
            else:
                blocks.append({"type": "question", "segments": [seg]})

        elif kind == "answer":
            if not seen_first_question:
                # Before the first question: preamble / intro
                if blocks and blocks[-1]["type"] == "preamble":
                    blocks[-1]["segments"].append(seg)
                else:
                    blocks.append({"type": "preamble", "segments": [seg]})
            else:
                if blocks and blocks[-1]["type"] == "answer":
                    blocks[-1]["segments"].append(seg)
                else:
                    blocks.append({"type": "answer", "segments": [seg]})

    return blocks


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fmt_time(s: float) -> str:
    m = int(s) // 60
    sec = int(s) % 60
    return f"{m}:{sec:02d}"


def seg_span(seg: dict, extra_class: str = "") -> str:
    cls = f"segment {extra_class}".strip()
    return (
        f'<span class="{cls}" data-start="{seg["start"]}" data-end="{seg["end"]}" '
        f'title="{fmt_time(seg["start"])}">{esc(seg["text"].strip())} </span>'
    )


def render_preamble_block(block: dict) -> str:
    inner = "".join(seg_span(s) for s in block["segments"])
    return f'<div class="preamble-block">{inner}</div>\n'


def render_question_block(block: dict, q_num: int) -> str:
    segs = block["segments"]
    first_start = segs[0]["start"]
    spans = "".join(seg_span(s, "q-seg") for s in segs)
    return (
        f'<div class="qa-pair">\n'
        f'  <div class="q-block" data-start="{first_start}" onclick="seekTo({first_start})">\n'
        f'    <div class="q-label">Q{q_num}</div>\n'
        f'    <div class="q-body">{spans}</div>\n'
        f'  </div>\n'
    )


def render_answer_block(block: dict) -> str:
    items = []
    for seg in block["segments"]:
        items.append(
            f'    <li>{seg_span(seg, "a-seg")}</li>'
        )
    inner = "\n".join(items)
    return (
        f'  <div class="a-block">\n'
        f'    <div class="a-label">A</div>\n'
        f'    <ul class="a-body">\n{inner}\n    </ul>\n'
        f'  </div>\n'
        f'</div>\n'
    )


# ---------------------------------------------------------------------------
# Full HTML template
# ---------------------------------------------------------------------------

HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  :root {{
    --q-bg:       #1e3a5f;
    --q-text:     #ffffff;
    --q-label:    #60a5fa;
    --a-bg:       #ffffff;
    --a-border:   #e2e8f0;
    --a-label:    #059669;
    --active-q:   #2563eb;
    --active-a:   #dbeafe;
    --hover-a:    #f0fdf4;
    --accent:     #2563eb;
    --body-bg:    #f1f5f9;
    --pre-bg:     #fef9c3;
    --pre-border: #fcd34d;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--body-bg);
    color: #1e293b;
    display: flex;
    flex-direction: column;
    height: 100vh;
    overflow: hidden;
  }}

  /* ── Header ── */
  .header {{
    background: #0f172a;
    border-bottom: 3px solid var(--accent);
    padding: 12px 20px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
  }}
  .header-left {{ flex: 1; min-width: 200px; }}
  .header h1 {{
    font-size: 1rem;
    font-weight: 700;
    color: #f1f5f9;
    margin-bottom: 4px;
    letter-spacing: 0.01em;
  }}
  .header-sub {{
    font-size: 0.72rem;
    color: #94a3b8;
    font-style: italic;
  }}
  audio {{
    height: 36px;
    accent-color: var(--accent);
    flex-shrink: 0;
  }}
  .back-link {{
    font-size: 0.8rem;
    color: #94a3b8;
    text-decoration: none;
    white-space: nowrap;
  }}
  .back-link:hover {{ color: #60a5fa; }}

  /* ── Toolbar ── */
  .toolbar {{
    background: #1e293b;
    padding: 7px 20px;
    display: flex;
    align-items: center;
    gap: 16px;
    flex-shrink: 0;
    border-bottom: 1px solid #334155;
  }}
  .toolbar input {{
    flex: 1;
    max-width: 380px;
    padding: 5px 11px;
    border: 1px solid #475569;
    border-radius: 6px;
    background: #0f172a;
    color: #e2e8f0;
    font-size: 0.83rem;
    outline: none;
  }}
  .toolbar input:focus {{ border-color: var(--accent); }}
  .toolbar input::placeholder {{ color: #64748b; }}
  .stats {{
    font-size: 0.72rem;
    color: #64748b;
    white-space: nowrap;
  }}

  /* ── Scroll area ── */
  .scroll-area {{
    flex: 1;
    overflow-y: auto;
    padding: 20px;
  }}
  .scroll-area::-webkit-scrollbar {{ width: 6px; }}
  .scroll-area::-webkit-scrollbar-track {{ background: transparent; }}
  .scroll-area::-webkit-scrollbar-thumb {{ background: #cbd5e1; border-radius: 3px; }}

  /* ── Preamble ── */
  .preamble-block {{
    background: var(--pre-bg);
    border-left: 4px solid var(--pre-border);
    border-radius: 0 8px 8px 0;
    padding: 12px 16px;
    margin-bottom: 20px;
    font-size: 0.88rem;
    color: #78350f;
    font-style: italic;
    line-height: 1.7;
  }}

  /* ── Q&A pair ── */
  .qa-pair {{
    margin-bottom: 20px;
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08);
  }}

  /* Question block */
  .q-block {{
    background: var(--q-bg);
    padding: 14px 18px;
    display: flex;
    gap: 14px;
    align-items: flex-start;
    cursor: pointer;
    transition: background 0.15s;
  }}
  .q-block:hover {{ background: #1d4ed8; }}
  .q-block.q-active {{ background: var(--active-q); }}
  .q-label {{
    font-size: 0.7rem;
    font-weight: 700;
    color: var(--q-label);
    background: rgba(96,165,250,0.15);
    border: 1px solid rgba(96,165,250,0.3);
    border-radius: 5px;
    padding: 3px 7px;
    white-space: nowrap;
    margin-top: 2px;
    letter-spacing: 0.05em;
  }}
  .q-body {{
    flex: 1;
    font-size: 0.97rem;
    font-weight: 600;
    color: var(--q-text);
    line-height: 1.55;
  }}

  /* Answer block */
  .a-block {{
    background: var(--a-bg);
    border: 1px solid var(--a-border);
    border-top: none;
    padding: 14px 18px 14px 18px;
    display: flex;
    gap: 14px;
    align-items: flex-start;
  }}
  .a-label {{
    font-size: 0.7rem;
    font-weight: 700;
    color: var(--a-label);
    background: #d1fae5;
    border: 1px solid #6ee7b7;
    border-radius: 5px;
    padding: 3px 9px;
    white-space: nowrap;
    margin-top: 2px;
    letter-spacing: 0.05em;
  }}
  .a-body {{
    flex: 1;
    list-style: none;
    padding: 0;
  }}
  .a-body li {{
    padding: 4px 0 4px 14px;
    border-left: 3px solid transparent;
    line-height: 1.7;
    font-size: 0.92rem;
    color: #1e293b;
    border-radius: 0 4px 4px 0;
    transition: background 0.15s;
  }}
  .a-body li:not(:last-child) {{
    border-bottom: 1px solid #f1f5f9;
  }}

  /* ── Segments (clickable spans) ── */
  .segment {{ cursor: pointer; border-radius: 3px; }}
  .q-seg:hover {{ background: rgba(255,255,255,0.15); border-radius: 3px; }}
  .a-seg:hover {{ background: #eff6ff; }}
  .segment.active {{
    background: #bfdbfe;
    outline: 2px solid #3b82f6;
    outline-offset: 1px;
    border-radius: 3px;
  }}
  .a-body li.li-active {{
    background: var(--active-a);
    border-left-color: var(--accent);
  }}
  .segment.search-match {{ background: #fef9c3; }}
  .segment.search-current {{ background: #fde047; outline: 2px solid #ca8a04; }}
</style>
</head>
<body>

<div class="header">
  <div class="header-left">
    <h1>{title}</h1>
    <div class="header-sub">Primary FRCA &mdash; Exam Viva Simulation &mdash; Click any phrase to seek</div>
  </div>
  <audio id="audio" src="{audio_src}" controls preload="metadata"></audio>
  <a class="back-link" href="index.html">&#8592; All Topics</a>
</div>

<div class="toolbar">
  <input type="text" id="search" placeholder="Search transcript… (Enter = next match)">
  <span class="stats" id="stats">{q_count} questions &nbsp;|&nbsp; {seg_count} segments &nbsp;|&nbsp; <span id="dur">loading…</span></span>
</div>

<div class="scroll-area" id="scroll-area">
{body_html}
</div>

<script>
const audio = document.getElementById('audio');
const allSegs = Array.from(document.querySelectorAll('.segment'));
let activeSegEl = null;
let searchMatches = [];
let searchIdx = 0;

// Duration
audio.addEventListener('loadedmetadata', () => {{
  const m = Math.floor(audio.duration / 60);
  const s = Math.floor(audio.duration % 60).toString().padStart(2,'0');
  document.getElementById('dur').textContent = m + ':' + s;
}});

// Seek
function seekTo(t) {{
  audio.currentTime = t;
  audio.play();
}}

// Q block click (whole card)
document.querySelectorAll('.q-block').forEach(q => {{
  q.addEventListener('click', e => {{
    if (!e.target.classList.contains('segment')) {{
      seekTo(parseFloat(q.dataset.start));
    }}
  }});
}});

// Segment click
allSegs.forEach(s => {{
  s.addEventListener('click', e => {{
    e.stopPropagation();
    seekTo(parseFloat(s.dataset.start));
  }});
}});

// Highlight active segment during playback
audio.addEventListener('timeupdate', () => {{
  const t = audio.currentTime;
  let found = null;
  for (let i = allSegs.length - 1; i >= 0; i--) {{
    if (parseFloat(allSegs[i].dataset.start) <= t) {{
      found = allSegs[i];
      break;
    }}
  }}
  if (found && found !== activeSegEl) {{
    if (activeSegEl) {{
      activeSegEl.classList.remove('active');
      const pli = activeSegEl.closest('li');
      if (pli) pli.classList.remove('li-active');
      const pq = activeSegEl.closest('.q-block');
      if (pq) pq.classList.remove('q-active');
    }}
    found.classList.add('active');
    const li = found.closest('li');
    if (li) li.classList.add('li-active');
    const qb = found.closest('.q-block');
    if (qb) qb.classList.add('q-active');
    activeSegEl = found;
    if (!document.getElementById('search').value) {{
      found.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
    }}
  }}
}});

// Search
const searchInput = document.getElementById('search');
searchInput.addEventListener('input', runSearch);
searchInput.addEventListener('keydown', e => {{
  if (e.key === 'Enter' && searchMatches.length) {{
    searchMatches[searchIdx].classList.remove('search-current');
    searchIdx = (searchIdx + 1) % searchMatches.length;
    const el = searchMatches[searchIdx];
    el.classList.add('search-current');
    el.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
  }}
}});

function runSearch() {{
  const q = searchInput.value.trim().toLowerCase();
  allSegs.forEach(s => s.classList.remove('search-match', 'search-current'));
  searchMatches = [];
  if (!q) return;
  allSegs.forEach(s => {{
    if (s.textContent.toLowerCase().includes(q)) {{
      s.classList.add('search-match');
      searchMatches.push(s);
    }}
  }});
  if (!searchMatches.length) return;
  searchIdx = 0;
  searchMatches[0].classList.add('search-current');
  searchMatches[0].scrollIntoView({{ behavior: 'smooth', block: 'center' }});
}}
</script>
</body>
</html>
"""

INDEX_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Primary FRCA — Viva Exam Player</title>
<style>
  :root {{ --accent: #2563eb; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: #0f172a;
    color: #e2e8f0;
    min-height: 100vh;
    padding: 32px 24px;
  }}
  .top-header {{
    text-align: center;
    margin-bottom: 36px;
  }}
  .top-header h1 {{
    font-size: 1.6rem;
    color: #f1f5f9;
    font-weight: 800;
    letter-spacing: -0.02em;
    margin-bottom: 6px;
  }}
  .top-header p {{
    font-size: 0.85rem;
    color: #64748b;
  }}
  .filter-wrap {{
    max-width: 480px;
    margin: 0 auto 32px;
  }}
  .filter-wrap input {{
    width: 100%;
    padding: 10px 16px;
    border: 1px solid #334155;
    border-radius: 8px;
    background: #1e293b;
    color: #e2e8f0;
    font-size: 0.9rem;
    outline: none;
  }}
  .filter-wrap input:focus {{ border-color: var(--accent); }}
  .filter-wrap input::placeholder {{ color: #475569; }}
  .category {{ margin-bottom: 36px; }}
  .cat-header {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 14px;
  }}
  .cat-header h2 {{
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    font-weight: 700;
    color: #94a3b8;
  }}
  .cat-line {{
    flex: 1;
    height: 1px;
    background: #1e293b;
  }}
  .cat-dot {{
    width: 10px; height: 10px;
    border-radius: 50%;
    flex-shrink: 0;
  }}
  .cat-pharm .cat-dot {{ background: #f59e0b; }}
  .cat-phys .cat-dot  {{ background: #10b981; }}
  .cat-physl .cat-dot {{ background: #6366f1; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
    gap: 10px;
  }}
  .card {{
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 12px 16px;
    text-decoration: none;
    color: #cbd5e1;
    font-size: 0.85rem;
    line-height: 1.4;
    display: block;
    transition: border-color 0.15s, color 0.15s, transform 0.1s;
  }}
  .card:hover {{
    border-color: var(--accent);
    color: #93c5fd;
    transform: translateY(-1px);
  }}
  .card.hidden {{ display: none; }}
  .card-prefix {{
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 4px;
  }}
  .cat-pharm .card-prefix {{ color: #f59e0b; }}
  .cat-phys .card-prefix  {{ color: #10b981; }}
  .cat-physl .card-prefix {{ color: #818cf8; }}
</style>
</head>
<body>
<div class="top-header">
  <h1>Primary FRCA — Viva Exam Player</h1>
  <p>Interactive audio + transcript. Click any phrase to jump to that moment in the recording.</p>
</div>

<div class="filter-wrap">
  <input type="text" id="filter" placeholder="Filter topics…" oninput="filterCards(this.value)">
</div>

{categories_html}

<script>
function filterCards(q) {{
  q = q.toLowerCase();
  document.querySelectorAll('.card').forEach(c => {{
    c.classList.toggle('hidden', q && !c.textContent.toLowerCase().includes(q));
  }});
}}
</script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Build one player
# ---------------------------------------------------------------------------

def build_player(mp3_path: Path, segments: list[dict]) -> str:
    blocks = group_segments(segments)

    title_raw = mp3_path.stem.replace("PrimFRCA", "")
    for cat in ("Pharmacology", "Physics", "Physiology"):
        title_raw = title_raw.replace(cat, cat + " — ")
    title = title_raw.replace("_", " ").strip(" —").strip()

    audio_src = f"../{mp3_path.name}"

    q_count   = sum(1 for b in blocks if b["type"] == "question")
    seg_count = sum(len(b["segments"]) for b in blocks)

    # Build body HTML
    body_parts = []
    q_num = 0
    i = 0
    while i < len(blocks):
        block = blocks[i]
        if block["type"] == "preamble":
            body_parts.append(render_preamble_block(block))
            i += 1
        elif block["type"] == "question":
            q_num += 1
            html = render_question_block(block, q_num)
            # Look ahead for the answer
            if i + 1 < len(blocks) and blocks[i+1]["type"] == "answer":
                html += render_answer_block(blocks[i+1])
                i += 2
            else:
                html += "</div>\n"  # close qa-pair without answer
                i += 1
            body_parts.append(html)
        else:
            # Standalone answer (no preceding question) — treat as preamble
            body_parts.append(render_preamble_block(block))
            i += 1

    body_html = "".join(body_parts)

    return HTML_TEMPLATE.format(
        title=title,
        audio_src=audio_src,
        q_count=q_count,
        seg_count=seg_count,
        body_html=body_html,
    )


# ---------------------------------------------------------------------------
# Build index
# ---------------------------------------------------------------------------

def build_index(mp3_files: list[Path]) -> str:
    cats = {"Pharmacology": [], "Physics": [], "Physiology": [], "Other": []}
    for mp3 in mp3_files:
        placed = False
        for cat in ("Pharmacology", "Physics", "Physiology"):
            if cat in mp3.stem:
                cats[cat].append(mp3)
                placed = True
                break
        if not placed:
            cats["Other"].append(mp3)

    cat_css = {
        "Pharmacology": ("cat-pharm", "Pharmacology"),
        "Physics":      ("cat-phys",  "Physics"),
        "Physiology":   ("cat-physl", "Physiology"),
        "Other":        ("cat-pharm", "Other"),
    }

    parts = []
    for cat in ("Pharmacology", "Physics", "Physiology", "Other"):
        files = sorted(cats[cat])
        if not files:
            continue
        css_class, label = cat_css[cat]
        cards = []
        for mp3 in files:
            stem = mp3.stem.replace("PrimFRCA", "").replace(cat, "").replace("_", " ").strip()
            player = mp3.stem + ".html"
            cards.append(
                f'<a class="card" href="{player}">'
                f'<div class="card-prefix">{label}</div>'
                f'{stem}</a>'
            )
        parts.append(
            f'<div class="category {css_class}">\n'
            f'<div class="cat-header">'
            f'<div class="cat-dot"></div>'
            f'<h2>{label}</h2>'
            f'<div class="cat-line"></div>'
            f'</div>\n'
            f'<div class="grid">\n' + "\n".join(cards) + "\n</div>\n</div>"
        )

    return INDEX_TEMPLATE.format(categories_html="\n".join(parts))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    mp3_files = sorted(BASE_DIR.glob("*.mp3"))
    print(f"Found {len(mp3_files)} MP3 files.\n")

    generated = 0
    skipped   = 0

    for i, mp3 in enumerate(mp3_files, 1):
        json_path = TRANS_DIR / (mp3.stem + ".json")
        if not json_path.exists():
            print(f"[{i}/{len(mp3_files)}] SKIP (no transcript): {mp3.name}")
            skipped += 1
            continue

        segments = json.loads(json_path.read_text(encoding="utf-8"))
        html     = build_player(mp3, segments)
        out      = PLAYERS_DIR / (mp3.stem + ".html")
        out.write_text(html, encoding="utf-8")
        generated += 1
        print(f"[{i}/{len(mp3_files)}] OK: {mp3.stem}")

    # Index
    index_html = build_index(mp3_files)
    (PLAYERS_DIR / "index.html").write_text(index_html, encoding="utf-8")

    print(f"\nDone — {generated} players regenerated, {skipped} skipped.")
    print(f"Open: {PLAYERS_DIR / 'index.html'}")


if __name__ == "__main__":
    main()
