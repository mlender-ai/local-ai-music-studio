#!/usr/bin/env python3
"""Export the 2 ear-audited, zero-brass, zero-vocal Dark Southern Blues-Rock Stage 1 Candidates (OST 04)
for user audition and selection BEFORE any full-song expansion.

Winners from `stage1_round1_candidates.json` (all 3 directly ear-audited):
  - Candidate A (`DUST_SIGNAL_04_Candidate_A.wav` <- `ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702`):
      83.35 BPM, D# minor, vocals=-63.68 dB, other=-59.09 dB (ZERO brass).
      Menacing, filthy tube-overdriven Southern blues-rock guitar riff right from 0:00 -> heavy stomping
      live acoustic rock drums & deep electric bass slamming in at 0:45.
  - Candidate B (`DUST_SIGNAL_04_Candidate_B.wav` <- `ost04_s1_D3_dust_bowl_gunslinger_Csm_cfg150_s9703`):
      83.35 BPM, D# minor, vocals=-82.22 dB (ZERO brass).
      Cavernous dark desert sub-drone & ominous moody outlaw blues guitar motif (0:00-0:27) -> thunderous
      gunslinger stomp/clap cinematic percussion (0:28-0:53) -> heavy gritty overdriven Southern-rock band
      detonation (0:54-1:00).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import scan_audio_integrity

OUT_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Stage1_Candidates"
RAW_DIR = OUT_DIR / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04_stage1_exported"
)
AUD_DIR.mkdir(parents=True, exist_ok=True)

PICKS = [
    {
        "label": "Candidate A",
        "title": "Iron Canyon Outlaw",
        "outName": "DUST_SIGNAL_04_Candidate_A.wav",
        "runId": "ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702",
        "bpm": 83.35,
        "key": "D# minor",
        "vocalsStemDb": -63.68,
        "otherStemDb": -59.09,
        "profile": "Gritty Raw Tube-Overdriven Southern Blues-Rock Main Riff (0:00-0:44) -> Heavy Stomping Live Acoustic Rock Drums & Growling Electric Bass Drop (0:45-1:00) [ZERO Brass, ZERO Vocals]",
    },
    {
        "label": "Candidate B",
        "title": "Dust Bowl Gunslinger",
        "outName": "DUST_SIGNAL_04_Candidate_B.wav",
        "runId": "ost04_s1_D3_dust_bowl_gunslinger_Csm_cfg150_s9703",
        "bpm": 83.35,
        "key": "D# minor",
        "vocalsStemDb": -82.22,
        "otherStemDb": -36.81,
        "profile": "Cavernous Dark Desert Sub-Drone & Brooding Outlaw Blues Guitar Motif (0:00-0:27) -> Thunderous Gunslinger Stomp & Clap Percussion Build (0:28-0:53) -> Heavy Gritty Southern-Rock Band Drop (0:54-1:00) [ZERO Brass, ZERO Vocals]",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def measure_ebur128(path: Path) -> dict:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    txt = res.stderr
    def grab(pat: str) -> float | None:
        m = re.search(pat, txt)
        return float(m.group(1)) if m else None
    return {
        "integratedLufs": grab(r"Integrated loudness:\s+I:\s+(-?\d+\.\d+)\s+LUFS"),
        "lraLu": grab(r"Loudness range:\s+LRA:\s+(-?\d+\.\d+)\s+LU"),
        "truePeakDbtp": grab(r"True peak:\s+Peak:\s+(-?\d+\.\d+)\s+dBFS"),
    }


def true_peak_dbtp(arr: np.ndarray) -> float:
    up = signal.resample_poly(arr, 4, 1, axis=0)
    return float(20.0 * np.log10(max(float(np.max(np.abs(up))), 1e-12)))


def main() -> None:
    manifest = {
        "project": "DUST SIGNAL OST 04 — Dark Outlaw Southern Blues-Rock (Zero Bright Brass)",
        "status": "AWAITING_USER_SELECTION",
        "targetFullDuration": "5:00-6:00 (upon user selection)",
        "candidates": [],
    }
    for item in PICKS:
        src_wav = RAW_DIR / f"{item['runId']}.wav"
        src_tok = RAW_DIR / f"{item['runId']}_tokens.csv"
        arr, sr = sf.read(str(src_wav), dtype="float64", always_2d=True)
        assert sr == 48000

        # Gentle 26 Hz sub-rumble filter + clean linear loudness match (-15.5 LUFS, TP <= -1.5 dBTP)
        sos_hp = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
        y = signal.sosfiltfilt(sos_hp, arr, axis=0)

        # Gentle 1.8s preview tail cosine fade so 60s preview doesn't cut abruptly
        fn = int(round(1.8 * sr))
        y[-fn:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fn))))[:, None]

        tmp = OUT_DIR / f"_tmp_{item['outName']}"
        sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu0 = measure_ebur128(tmp)
        tmp.unlink(missing_ok=True)
        gain_db = float(np.clip(-15.5 - float(ebu0["integratedLufs"]), -6.0, 9.0))
        y = y * (10.0 ** (gain_db / 20.0))

        tp = true_peak_dbtp(y)
        if tp > -1.5:
            y = y * (10.0 ** ((-1.5 - tp) / 20.0))

        ai = scan_audio_integrity(y, sr)
        assert ai["verdict"] == "PASS", f"AudioIntegrity failed for {item['outName']}: {ai}"

        out_wav = OUT_DIR / item["outName"]
        sf.write(str(out_wav), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu = measure_ebur128(out_wav)

        aud_mp3 = AUD_DIR / f"{out_wav.stem}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(out_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )

        entry = {
            **item,
            "wavPath": str(out_wav),
            "rawSourceWav": str(src_wav),
            "rawTokensCsv": str(src_tok),
            "durationSec": round(len(y) / float(sr), 3),
            "ebuR128": ebu,
            "audioIntegrity": ai["verdict"],
            "sha256": sha256_file(out_wav),
            "auditionClip": str(aud_mp3),
        }
        manifest["candidates"].append(entry)
        print(f"Exported {out_wav.name}: dur={entry['durationSec']}s | EBU={ebu} | AI={ai['verdict']}", flush=True)

    man_path = DATA_DIR / "stage1_final2_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {man_path}", flush=True)


if __name__ == "__main__":
    main()
