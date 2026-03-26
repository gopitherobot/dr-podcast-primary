"""
Transcribe all Primary FRCA MP3 podcasts using faster-whisper.
Saves each transcript as a .txt file alongside the MP3.
"""

import os
import sys
import json
from pathlib import Path

# Set ffmpeg path via imageio_ffmpeg
try:
    import imageio_ffmpeg
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    ffmpeg_dir = str(Path(ffmpeg_path).parent)
    os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
    os.environ["FFMPEG_BINARY"] = ffmpeg_path
    print(f"FFmpeg found at: {ffmpeg_path}")
except Exception as e:
    print(f"Warning: Could not set ffmpeg path: {e}")

from faster_whisper import WhisperModel

AUDIO_DIR = Path(r"C:\Users\Admin\Downloads\Dr Podcast\Primary")
OUTPUT_DIR = AUDIO_DIR / "transcripts"
OUTPUT_DIR.mkdir(exist_ok=True)

# Use base.en model for good speed/accuracy balance on English medical audio
print("Loading Whisper model (base.en)...")
model = WhisperModel("base.en", device="cpu", compute_type="int8")
print("Model loaded.")

mp3_files = sorted(AUDIO_DIR.glob("*.mp3"))
print(f"\nFound {len(mp3_files)} MP3 files to transcribe.\n")

results = {}

for i, mp3_path in enumerate(mp3_files, 1):
    out_path = OUTPUT_DIR / (mp3_path.stem + ".txt")

    if out_path.exists():
        print(f"[{i}/{len(mp3_files)}] SKIP (exists): {mp3_path.name}")
        with open(out_path, "r", encoding="utf-8") as f:
            results[mp3_path.stem] = f.read()
        continue

    print(f"[{i}/{len(mp3_files)}] Transcribing: {mp3_path.name}")

    try:
        segments, info = model.transcribe(str(mp3_path), beam_size=5, language="en")
        text_parts = []
        for seg in segments:
            text_parts.append(seg.text.strip())
        full_text = " ".join(text_parts)

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(full_text)

        results[mp3_path.stem] = full_text
        print(f"   -> Done ({len(full_text)} chars)")

    except Exception as e:
        print(f"   -> ERROR: {e}")
        results[mp3_path.stem] = f"[Transcription error: {e}]"

# Save combined JSON for next step
json_path = OUTPUT_DIR / "all_transcripts.json"
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f"\nAll done! Transcripts saved to: {OUTPUT_DIR}")
print(f"Combined JSON: {json_path}")
