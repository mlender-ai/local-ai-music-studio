#!/usr/bin/env python3
"""Export all 3 ear-verified 60s OST 03 Stage 1 candidates as clean 48 kHz / 24-bit Stereo WAVs (-15.0 LUFS-I)."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pedalboard
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import scan_audio_integrity

OUT_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03/Stage1_Candidates"
RAW_DIR = OUT_DIR / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"

CANDIDATES = [
    {
        "label": "Candidate A",
        "outName": "DUST_SIGNAL_03_Candidate_A.wav",
        "runId": "ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101",
        "bpm": 89.1,
        "key": "A minor Dorian",
        "profile": "Space-Western Clean Electric Guitar Arpeggio (0:00-0:37) -> Warm Frontier Pad & Cello Swell -> Steady Live Rock Drums & Electric Bass Entry (0:47)",
    },
    {
        "label": "Candidate B",
        "outName": "DUST_SIGNAL_03_Candidate_B.wav",
        "runId": "ost03_s1_B1_frontier_baritone_brass_march_Em_cfg150_s8102",
        "bpm": 103.36,
        "key": "E minor Dorian",
        "profile": "Heroic Solo French Horn & Trumpet Call over Cosmic Strings (0:00-0:19) -> Urgent Staccato Cello Ostinato -> Soaring Full Symphonic Brass & Orchestra + Rock Drums/Guitar Explosion (0:47)",
    },
    {
        "label": "Candidate C",
        "outName": "DUST_SIGNAL_03_Candidate_C.wav",
        "runId": "ost03_s1_C1_outlaw_convoy_rock_strings_Gm_cfg150_s8103",
        "bpm": 89.1,
        "key": "G minor Dorian",
        "profile": "Dusty Outlaw Twangy Slide & Clean Space-Western Guitar Solo over Desert Drone (0:00-0:35) -> Booming Swell into Swaggering Gritty Southern-Rock Guitar Riff & Heavy Stomping Live Drums (0:36-1:00)",
    },
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def ebu(p: Path) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, check=True)
    t = r.stderr
    g = lambda pat: float(re.search(pat, t).group(1))
    return {
        "integratedLufs": g(r"Integrated loudness:\s+I:\s+(-?\d+\.\d+)\s+LUFS"),
        "lraLu": g(r"Loudness range:\s+LRA:\s+(-?\d+\.\d+)\s+LU"),
        "truePeakDbtp": g(r"True peak:\s+Peak:\s+(-?\d+\.\d+)\s+dBFS"),
    }


def true_peak(arr: np.ndarray) -> float:
    up = signal.resample_poly(arr, 4, 1, axis=0)
    return float(20.0 * np.log10(max(float(np.max(np.abs(up))), 1e-12)))


def main() -> None:
    manifest = {"status": "AWAITING_USER_SELECTION", "targetFullDuration": "5:00-6:00", "candidates": []}
    for c in CANDIDATES:
        src = RAW_DIR / f"{c['runId']}.wav"
        arr, sr = sf.read(str(src), dtype="float64", always_2d=True)
        assert sr == 48000
        # Gentle 26 Hz high-pass + smooth 1.5s end fade + exact -15.0 LUFS-I / TP <= -1.3 dBTP
        sos = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
        y = signal.sosfiltfilt(sos, arr, axis=0)
        board = pedalboard.Pedalboard([pedalboard.Compressor(threshold_db=-12.0, ratio=1.25, attack_ms=30.0, release_ms=220.0)])
        y = board(y.T.astype(np.float32), sr).T.astype(np.float64)

        fade_n = int(1.5 * sr)
        y[-fade_n:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n))))[:, None]

        tmp = OUT_DIR / f"_tmp_{c['outName']}"
        sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        e0 = ebu(tmp)
        tmp.unlink(missing_ok=True)
        y *= 10.0 ** (float(np.clip(-15.0 - e0["integratedLufs"], -6.0, 12.0)) / 20.0)
        tp = true_peak(y)
        if tp > -1.3:
            y *= 10.0 ** ((-1.3 - tp) / 20.0)
            tp = true_peak(y)

        ai = scan_audio_integrity(y, sr)
        assert ai["verdict"] == "PASS", (c["label"], ai)
        out_p = OUT_DIR / c["outName"]
        sf.write(str(out_p), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        e1 = ebu(out_p)
        print(f"Exported {c['label']} -> {out_p.name} | dur={len(y)/sr:.2f}s | EBU={e1} | AI={ai['verdict']}", flush=True)
        manifest["candidates"].append({
            **c,
            "wavPath": str(out_p),
            "rawSourceWav": str(src),
            "rawTokensCsv": str(RAW_DIR / f"{c['runId']}_tokens.csv"),
            "durationSec": round(len(y) / float(sr), 3),
            "ebuR128": e1,
            "audioIntegrity": ai["verdict"],
            "sha256": sha256_file(out_p),
        })

    mp = DATA_DIR / "stage1_final3_manifest.json"
    mp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {mp}", flush=True)


if __name__ == "__main__":
    main()
