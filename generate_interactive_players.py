"""
Generate interactive HTML audio players with synchronized, clickable transcripts.

Steps:
  1. Re-transcribes each MP3 using faster-whisper, saving timed segments as JSON.
     (Skips files already transcribed with timestamps.)
  2. Generates one self-contained HTML player per MP3.
  3. Generates an index.html linking all players.

Output:
  transcripts/<stem>.json   — timed segment data
  players/<stem>.html       — interactive player
  players/index.html        — topic index
"""

import os
import json
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(r"C:\Users\Admin\Downloads\Dr Podcast\Primary")
TRANSCRIPT_DIR = BASE_DIR / "transcripts"
PLAYERS_DIR = BASE_DIR / "players"
TRANSCRIPT_DIR.mkdir(exist_ok=True)
PLAYERS_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# FFmpeg via imageio_ffmpeg
# ---------------------------------------------------------------------------
try:
    import imageio_ffmpeg
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    os.environ["PATH"] = str(Path(ffmpeg_path).parent) + os.pathsep + os.environ.get("PATH", "")
    os.environ["FFMPEG_BINARY"] = ffmpeg_path
    print(f"FFmpeg: {ffmpeg_path}")
except Exception as e:
    print(f"Warning: Could not set ffmpeg path: {e}")

# ---------------------------------------------------------------------------
# Step 1 — Timed transcription
# ---------------------------------------------------------------------------
def transcribe_with_timestamps(mp3_path: Path, model) -> list[dict]:
    """Return list of {start, end, text} dicts."""
    segments, _ = model.transcribe(
        str(mp3_path),
        beam_size=5,
        language="en",
        word_timestamps=False,
    )
    return [{"start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip()}
            for s in segments]


def ensure_timed_transcripts(mp3_files):
    missing = [f for f in mp3_files
               if not (TRANSCRIPT_DIR / (f.stem + ".json")).exists()]

    if not missing:
        print("All timed transcripts already exist. Skipping transcription.\n")
        return

    print(f"Loading Whisper model (base.en) — need to transcribe {len(missing)} file(s)...")
    from faster_whisper import WhisperModel
    model = WhisperModel("base.en", device="cpu", compute_type="int8")
    print("Model loaded.\n")

    total = len(mp3_files)
    for i, mp3 in enumerate(mp3_files, 1):
        json_path = TRANSCRIPT_DIR / (mp3.stem + ".json")
        if json_path.exists():
            print(f"[{i}/{total}] SKIP (exists): {mp3.name}")
            continue
        print(f"[{i}/{total}] Transcribing: {mp3.name}")
        try:
            segs = transcribe_with_timestamps(mp3, model)
            json_path.write_text(json.dumps(segs, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"         -> {len(segs)} segments saved")
        except Exception as e:
            print(f"         -> ERROR: {e}")

# ---------------------------------------------------------------------------
# Step 2 — HTML player generation
# ---------------------------------------------------------------------------
PLAYER_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  :root {{
    --accent: #2563eb;
    --active-bg: #dbeafe;
    --active-border: #2563eb;
    --hover-bg: #f0f9ff;
    --text: #1e293b;
    --muted: #64748b;
    --bg: #f8fafc;
    --panel: #ffffff;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    display: flex;
    flex-direction: column;
    height: 100vh;
    overflow: hidden;
  }}

  /* ── Header ── */
  .header {{
    background: var(--panel);
    border-bottom: 1px solid #e2e8f0;
    padding: 12px 20px;
    flex-shrink: 0;
  }}
  .header h1 {{
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--accent);
    margin-bottom: 10px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .audio-bar {{
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }}
  audio {{
    flex: 1;
    min-width: 200px;
    height: 36px;
    accent-color: var(--accent);
  }}
  .back-link {{
    font-size: 0.8rem;
    color: var(--muted);
    text-decoration: none;
    white-space: nowrap;
  }}
  .back-link:hover {{ color: var(--accent); }}

  /* ── Stats bar ── */
  .stats {{
    background: var(--panel);
    border-bottom: 1px solid #e2e8f0;
    padding: 6px 20px;
    font-size: 0.75rem;
    color: var(--muted);
    flex-shrink: 0;
    display: flex;
    gap: 20px;
  }}

  /* ── Search bar ── */
  .search-bar {{
    background: var(--panel);
    border-bottom: 1px solid #e2e8f0;
    padding: 8px 20px;
    flex-shrink: 0;
  }}
  .search-bar input {{
    width: 100%;
    padding: 6px 12px;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    font-size: 0.85rem;
    outline: none;
  }}
  .search-bar input:focus {{ border-color: var(--accent); }}

  /* ── Transcript ── */
  .transcript-container {{
    flex: 1;
    overflow-y: auto;
    padding: 16px 20px 40px;
  }}
  .segment {{
    display: inline;
    cursor: pointer;
    padding: 2px 4px;
    border-radius: 3px;
    line-height: 1.85;
    font-size: 0.95rem;
    transition: background 0.15s;
    border-left: 3px solid transparent;
  }}
  .segment:hover {{
    background: var(--hover-bg);
  }}
  .segment.active {{
    background: var(--active-bg);
    border-left-color: var(--active-border);
    font-weight: 500;
  }}
  .segment.highlight {{
    background: #fef9c3;
  }}

  /* ── Scrollbar ── */
  .transcript-container::-webkit-scrollbar {{ width: 6px; }}
  .transcript-container::-webkit-scrollbar-track {{ background: transparent; }}
  .transcript-container::-webkit-scrollbar-thumb {{ background: #cbd5e1; border-radius: 3px; }}
</style>
</head>
<body>

<div class="header">
  <h1>{title}</h1>
  <div class="audio-bar">
    <audio id="audio" src="{audio_src}" controls preload="metadata"></audio>
    <a class="back-link" href="index.html">&#8592; All Topics</a>
  </div>
</div>

<div class="stats">
  <span id="stat-duration">Duration: loading…</span>
  <span>{seg_count} segments</span>
  <span>Click any phrase to jump there</span>
</div>

<div class="search-bar">
  <input type="text" id="search" placeholder="Search transcript… (Enter = next match)" />
</div>

<div class="transcript-container" id="transcript">
{segments_html}
</div>

<script>
const audio = document.getElementById('audio');
const segments = document.querySelectorAll('.segment');
let currentActive = null;
let searchMatches = [];
let searchIdx = 0;

// Show duration once metadata loaded
audio.addEventListener('loadedmetadata', () => {{
  const m = Math.floor(audio.duration / 60);
  const s = Math.floor(audio.duration % 60).toString().padStart(2, '0');
  document.getElementById('stat-duration').textContent = `Duration: ${{m}}:${{s}}`;
}});

// Seek on click
segments.forEach(seg => {{
  seg.addEventListener('click', () => {{
    audio.currentTime = parseFloat(seg.dataset.start);
    audio.play();
  }});
}});

// Highlight active segment during playback
audio.addEventListener('timeupdate', () => {{
  const t = audio.currentTime;
  let found = null;
  for (let i = segments.length - 1; i >= 0; i--) {{
    if (parseFloat(segments[i].dataset.start) <= t) {{
      found = segments[i];
      break;
    }}
  }}
  if (found && found !== currentActive) {{
    if (currentActive) currentActive.classList.remove('active');
    found.classList.add('active');
    currentActive = found;
    // Auto-scroll — only if not searching
    if (!document.getElementById('search').value) {{
      found.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
    }}
  }}
}});

// Search
function doSearch() {{
  const q = document.getElementById('search').value.trim().toLowerCase();
  // Clear previous highlights
  segments.forEach(s => s.classList.remove('highlight'));
  searchMatches = [];
  if (!q) return;

  segments.forEach(s => {{
    if (s.textContent.toLowerCase().includes(q)) {{
      s.classList.add('highlight');
      searchMatches.push(s);
    }}
  }});

  if (searchMatches.length === 0) return;
  searchIdx = 0;
  searchMatches[0].scrollIntoView({{ behavior: 'smooth', block: 'center' }});
}}

document.getElementById('search').addEventListener('input', doSearch);
document.getElementById('search').addEventListener('keydown', e => {{
  if (e.key === 'Enter' && searchMatches.length > 0) {{
    searchIdx = (searchIdx + 1) % searchMatches.length;
    searchMatches[searchIdx].scrollIntoView({{ behavior: 'smooth', block: 'center' }});
  }}
}});
</script>
</body>
</html>
"""


def fmt_time(seconds: float) -> str:
    m = int(seconds) // 60
    s = int(seconds) % 60
    return f"{m}:{s:02d}"


def make_player_html(mp3_path: Path, segments: list[dict]) -> str:
    # Audio src relative to players/ directory
    audio_src = f"../{mp3_path.name}"

    # Human-readable title from stem
    title = mp3_path.stem.replace("PrimFRCA", "").replace("_", " ").strip()

    # Build segment spans (inline, no line breaks between them — flows as prose)
    parts = []
    for seg in segments:
        text = seg["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        time_label = fmt_time(seg["start"])
        parts.append(
            f'<span class="segment" data-start="{seg["start"]}" data-end="{seg["end"]}" '
            f'title="{time_label}">{text} </span>'
        )
    segments_html = "\n".join(parts)

    return PLAYER_TEMPLATE.format(
        title=title,
        audio_src=audio_src,
        seg_count=len(segments),
        segments_html=segments_html,
    )


# ---------------------------------------------------------------------------
# Step 3 — Index page
# ---------------------------------------------------------------------------
INDEX_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Primary FRCA — Interactive Podcast Player</title>
<style>
  :root {{ --accent: #2563eb; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: #f8fafc;
    color: #1e293b;
    padding: 24px;
  }}
  h1 {{
    font-size: 1.5rem;
    color: var(--accent);
    margin-bottom: 6px;
  }}
  .subtitle {{
    font-size: 0.85rem;
    color: #64748b;
    margin-bottom: 24px;
  }}
  .search-wrap {{
    margin-bottom: 20px;
  }}
  .search-wrap input {{
    padding: 8px 14px;
    width: 100%;
    max-width: 400px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    font-size: 0.9rem;
    outline: none;
  }}
  .search-wrap input:focus {{ border-color: var(--accent); }}
  .category {{ margin-bottom: 28px; }}
  .category h2 {{
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94a3b8;
    margin-bottom: 10px;
    padding-bottom: 4px;
    border-bottom: 1px solid #e2e8f0;
  }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 10px;
  }}
  .card {{
    background: #fff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 12px 16px;
    text-decoration: none;
    color: #1e293b;
    transition: border-color 0.15s, box-shadow 0.15s;
    display: block;
    font-size: 0.88rem;
    line-height: 1.4;
  }}
  .card:hover {{
    border-color: var(--accent);
    box-shadow: 0 2px 8px rgba(37,99,235,0.12);
    color: var(--accent);
  }}
  .card.hidden {{ display: none; }}
</style>
</head>
<body>
<h1>Primary FRCA — Interactive Podcast Player</h1>
<p class="subtitle">Click any topic to open the interactive transcript player. Phrases are clickable — they seek the audio to that moment.</p>

<div class="search-wrap">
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


def make_index_html(mp3_files: list[Path]) -> str:
    # Group by category
    categories = {}
    for mp3 in mp3_files:
        stem = mp3.stem
        if "Pharmacology" in stem:
            cat = "Pharmacology"
        elif "Physics" in stem:
            cat = "Physics"
        elif "Physiology" in stem:
            cat = "Physiology"
        else:
            cat = "Other"
        categories.setdefault(cat, []).append(mp3)

    parts = []
    for cat in sorted(categories):
        cards = []
        for mp3 in sorted(categories[cat]):
            label = mp3.stem.replace("PrimFRCA", "").replace(cat, "").replace("_", " ").strip()
            player_file = mp3.stem + ".html"
            cards.append(f'<a class="card" href="{player_file}">{label}</a>')
        parts.append(
            f'<div class="category">\n'
            f'<h2>{cat}</h2>\n'
            f'<div class="grid">\n' + "\n".join(cards) + "\n</div>\n</div>"
        )

    return INDEX_TEMPLATE.format(categories_html="\n".join(parts))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    mp3_files = sorted(BASE_DIR.glob("*.mp3"))
    print(f"Found {len(mp3_files)} MP3 files.\n")

    # 1. Transcribe (with timestamps) any missing files
    ensure_timed_transcripts(mp3_files)

    # 2. Generate HTML players
    generated = 0
    skipped = 0
    for mp3 in mp3_files:
        json_path = TRANSCRIPT_DIR / (mp3.stem + ".json")
        html_path = PLAYERS_DIR / (mp3.stem + ".html")

        if not json_path.exists():
            print(f"SKIP (no timed transcript): {mp3.name}")
            skipped += 1
            continue

        segs = json.loads(json_path.read_text(encoding="utf-8"))
        html = make_player_html(mp3, segs)
        html_path.write_text(html, encoding="utf-8")
        generated += 1

    print(f"\nPlayers generated: {generated}  |  Skipped: {skipped}")

    # 3. Generate index
    index_html = make_index_html(mp3_files)
    index_path = PLAYERS_DIR / "index.html"
    index_path.write_text(index_html, encoding="utf-8")
    print(f"Index page: {index_path}")
    print(f"\nDone! Open this file in your browser:\n  {index_path}")


if __name__ == "__main__":
    main()
