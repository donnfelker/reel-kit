"""Whisper JSON (word timestamps) -> <stem>.words.json (word-level, for the agent) + <stem>.transcript.md (readable).
Usage: python3 transcript.py transcripts/IMG_1234.json [--pause 0.6]
Thin wrapper: the code lives in skills/reel-kit/reelkit/transcript.py (reelkit words <json>).
"""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "reel-kit"))
from reelkit.transcript import write

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("--pause", type=float, default=0.6)
a = ap.parse_args()
write(a.src, a.pause)
