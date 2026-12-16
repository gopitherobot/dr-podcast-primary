# Primary FRCA — Interactive Podcast Player

An interactive web-based audio player with synchronized, clickable transcripts for the **Primary FRCA** (Fellowship of the Royal Colleges of Anaesthetists) podcast revision series.

## What This Is

The Primary FRCA oral exam is a clinical viva — examiners ask questions and candidates give structured answers. This project takes the Dr. Podcast audio series and turns it into an **interactive study tool** where:

- Every phrase in the transcript is **clickable** — clicking jumps the audio to that exact moment
- The **current phrase auto-highlights** and scrolls into view as the audio plays
- Content is laid out as a **Q&A exam conversation** — examiner questions (navy cards) and candidate answers (structured bullet points)
- A **search bar** lets you find any topic or term instantly

## Topics Covered (90 files)

### Pharmacology (30 topics)
- Agonists & Antagonists, Analgesics, ANS & Adrenergic Receptors
- Benzodiazepines, Drug Interactions, Inhalational Agents
- Local Anaesthetics, MAC, Neuromuscular Blocking Agents
- Pharmacokinetics, Propofol & Thiopentone, Suxamethonium
- and more…

### Physics (30 topics)
- Blood Pressure & Cardiac Output Measurement
- Breathing Systems, Capnography, Electrical Safety
- Gas Laws, Pulse Oximetry, Resonance & Damping
- Temperature, Ultrasound, Vaporisers
- and more…

### Physiology (30 topics)
- Acid-Base, Action Potentials, Cardiac Cycle
- Cerebral & Coronary Circulation, Fluid Balance
- Lung Volumes, Neuromuscular Junction, Renal Physiology
- Oxyhaemoglobin Dissociation Curve, Spinal Cord
- and more…

## How to Use

1. Open the live site: https://gopitherobot.github.io/dr-podcast-primary/players/ (or clone and open `players/index.html`)
4. Click a topic → the interactive player opens
5. Press play — the transcript follows along automatically

> The MP3 audio files are included at the repository root.

## Project Structure

```
├── players/
│   ├── index.html                  ← Start here
│   └── PrimFRCA*.html              ← One player per topic (90 files)
├── transcripts/
│   ├── *.json                      ← Timed segments (start/end/text)
│   └── *.txt                       ← Plain text transcripts
├── transcribe_all.py               ← Whisper transcription script
├── generate_interactive_players.py ← First-pass player generator
├── regenerate_qa_players.py        ← old v1 generator (superseded by tools/build.py)
└── Primary FRCA_Complete_Revision_Guide.pdf
```

## Regenerating Players

If you want to rebuild all HTML players from the transcripts:

```bash
pip install faster-whisper imageio-ffmpeg
python regenerate_qa_players.py
```

To re-transcribe audio with timestamps:

```bash
python transcribe_all.py
```

## Tech Stack

- **Transcription:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (OpenAI Whisper, base.en model)
- **Players:** Pure HTML/CSS/JS — no dependencies, works offline
- **Audio sync:** HTML5 `<audio>` `timeupdate` event with `data-start`/`data-end` attributes

## Player features (v2)

- **Viva Q&A layout**: the transcript is split into examiner questions and candidate answers at sentence level. Click any sentence to jump the audio there.
- **Revision notes tab** and a **downloadable PDF** per topic (notes + complete transcript), where notes exist.
- **Resume** where you stopped, a **listened ✓** on each topic, and progress per category on the index page.
- **Speed** 0.75–2×, **±15 s** skip, **autoplay next topic**, previous/next links.
- **Lock-screen and headphone controls** (Media Session).
- **Auto-scroll toggle**: auto-scroll also pauses for 8 s whenever you scroll yourself.
- **Practice mode**: blurs the answers so you can answer out loud first.
- **Keyboard**: Space play/pause · ←/→ 5 s (Shift 30 s) · [ ] speed · / search · n/p next/previous topic.

Progress is stored in your browser only (localStorage).

## Rebuilding

```
python3 tools/build.py          # rebuild all player pages + index
python3 tools/build.py --pdf    # also render pdf/<slug>.pdf (needs pandoc + Chrome/Chromium)
```

- `data/topics.json`: topic list (slug, audio file, category, title)
- `data/segments/<slug>.json`: timed Whisper segments
- `notes/<slug>.md`: revision notes (Markdown)
- `tools/corrections.py`: fixes for Whisper mis-hearings of medical terms
- `tools/recut.py`: sentence timing + examiner-question detection
