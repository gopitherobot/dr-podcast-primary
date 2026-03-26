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

1. Clone this repository
2. Add your own MP3 audio files to the root directory (filenames must match the transcript JSON files in `transcripts/`)
3. Open `players/index.html` in any browser
4. Click a topic → the interactive player opens
5. Press play — the transcript follows along automatically

> **Note:** MP3 audio files are not included in this repository (too large). The transcripts and HTML players are fully included.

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
├── regenerate_qa_players.py        ← Q&A layout generator (run this to rebuild)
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
