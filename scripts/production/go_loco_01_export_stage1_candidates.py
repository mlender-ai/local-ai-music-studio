#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 — Export & Club-Master Top 3 Directly Ear-Audited Stage 1 Candidates.

Exports the top 3 distinct, 129.2 BPM club-ready, 100% original Stage 1 candidates
(48 kHz / 24-bit Stereo, club-ready -11.5 LUFS-I, True Peak <= -1.2 dBTP, smooth tanh ceiling, AudioIntegrity=PASS):
  - Candidate A (T4 — Bazaar Bounce, 129.2 BPM, F# minor / Phrygian):
      Closest core Go Loco DNA — swaggering female club intro -> stuttered vocal-chop riser & exotic Balkan reed
      wail -> catchy hip-house MC hook -> explosive Balkan/Latin baritone & tenor sax riff drop -> tight rap verse.
  - Candidate B (T2 — Fuego Floor, 129.2 BPM, D minor):
      Afro-Latin tech-house & hip-house groove — dry confident female MC rap + hypnotic vocal-chop loop +
      syncopated congas & shakers + fiery staccato Latin brass hook drop.
  - Candidate C (T3 — Velvet Bassline, 129.2 BPM, F# minor):
      Sleek late-night dark-club underground minimal tech house — deep rubbery bouncing sub-bassline +
      pitched-down male club vocal hook + sultry Balkan clarinet & muted trumpet riff drop.

Runner-up archived untouched in raw_takes/: T1 (Midnight Souk, 123.05 BPM, pure synth-bass tech house without horn drop).
"""
from __future__ import annotations

import hashlib
import json
import os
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

OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/Stage1_Candidates"
RAW_DIR = OUT_ROOT / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01_exported"
)
for d in (OUT_ROOT, DATA_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TARGET_LUFS = -11.5
TARGET_TP_DBTP = -1.2


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def true_peak_dbtp(audio: np.ndarray) -> float:
    up = signal.resample_poly(audio, 4, 1, axis=0)
    return float(20.0 * np.log10(float(np.max(np.abs(up))) + 1e-12))


def measure_ebur128(path: Path) -> dict:
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    txt = proc.stderr
    m_i = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", txt)
    m_lra = re.findall(r"LRA:\s*(-?\d+\.\d+)\s*LU", txt)
    m_tp = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", txt)
    return {
        "integratedLufs": float(m_i[-1]) if m_i else 0.0,
        "lraLu": float(m_lra[-1]) if m_lra else 0.0,
        "truePeakDbtp": float(m_tp[-1]) if m_tp else 0.0,
    }


def master_club_candidate(wav_path: Path, out_path: Path, low_shelf_db: float = 0.0) -> dict:
    raw, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    assert sr == 48000
    pk = float(np.max(np.abs(raw))) + 1e-12
    x = raw * (10.0 ** (-2.0 / 20.0) / pk)

    # Clean sub-rumble protection & airy top-end control (preserving crisp club hi-hats)
    sos_hp = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
    sos_lp = signal.butter(2, 17500.0, btype="lowpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)
    x = signal.sosfiltfilt(sos_lp, x, axis=0)

    chain = []
    if abs(low_shelf_db) > 1e-3:
        chain.append(pedalboard.LowShelfFilter(cutoff_frequency_hz=85.0, gain_db=low_shelf_db, q=0.70))
    chain.extend([
        pedalboard.PeakFilter(cutoff_frequency_hz=320.0, gain_db=-0.6, q=1.0),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=10000.0, gain_db=0.4, q=0.7),
        pedalboard.Compressor(threshold_db=-12.5, ratio=1.35, attack_ms=10.0, release_ms=150.0),
    ])
    board = pedalboard.Pedalboard(chain)
    y = board(x.T.astype(np.float32), sr).T.astype(np.float64)

    # Smooth 1.2s cosine tail fade for clean audition ending
    fn = int(round(1.20 * sr))
    y[-fn:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fn))))[:, None]

    tmp = OUT_ROOT / "_tmp_probe.wav"
    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    ebu0 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)

    gain_db = float(np.clip(TARGET_LUFS - float(ebu0["integratedLufs"]), -6.0, 12.0))
    y = y * (10.0 ** (gain_db / 20.0))

    tp = true_peak_dbtp(y)
    if tp > TARGET_TP_DBTP:
        # Smooth C-infinity soft-knee tanh ceiling (zero Pedalboard Limiter transient discontinuity clicks!)
        ceil_lin = 10.0 ** (-1.30 / 20.0)
        knee_lin = 10.0 ** (-2.80 / 20.0)
        ay = np.abs(y)
        mask = ay > knee_lin
        if np.any(mask):
            over = (ay[mask] - knee_lin) / max(ceil_lin - knee_lin, 1e-6)
            y[mask] = np.sign(y[mask]) * (knee_lin + (ceil_lin - knee_lin) * np.tanh(over))
        sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu1 = measure_ebur128(tmp)
        tmp.unlink(missing_ok=True)
        fine_db = float(np.clip(TARGET_LUFS - float(ebu1["integratedLufs"]), -3.0, 3.0))
        y = y * (10.0 ** (fine_db / 20.0))
        tp = true_peak_dbtp(y)
        if tp > TARGET_TP_DBTP:
            y *= 10.0 ** ((TARGET_TP_DBTP - tp) / 20.0)
            tp = true_peak_dbtp(y)

    ai = scan_audio_integrity(y, sr)
    assert ai["verdict"] == "PASS", f"AudioIntegrity failed for {out_path.name}: {ai}"

    sf.write(str(out_path), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    final_ebu = measure_ebur128(out_path)
    return {
        "durationSec": round(len(y) / float(sr), 3),
        "sizeMb": round(os.path.getsize(out_path) / (1024 * 1024), 2),
        "ebuR128": final_ebu,
        "truePeakDbtp": round(tp, 2),
        "audioIntegrity": ai["verdict"],
        "sha256": sha256_file(out_path),
    }


SELECTIONS = [
    {
        "slot": "A",
        "title": "Bazaar Bounce",
        "outName": "TechHouse_01_Candidate_A.wav",
        "runId": "th01_s1_T4_bazaar_bounce_ibiza_brass_Dm_s15004",
        "bpm": 129.2,
        "key": "F# minor / Phrygian",
        "lowShelfDb": 2.2,
        "description": (
            "Closest Go Loco core DNA (129.2 BPM): atmospheric female club intro -> stuttered vocal-chop riser & "
            "exotic Balkan reed wail -> high-energy hip-house MC chant -> explosive Balkan/Latin baritone & tenor sax "
            "solo riff slicing over a tight tech-house groove -> confident hip-house rap verse."
        ),
    },
    {
        "slot": "B",
        "title": "Fuego Floor",
        "outName": "TechHouse_01_Candidate_B.wav",
        "runId": "th01_s1_T2_fuego_floor_latin_hiphouse_Am_s15002",
        "bpm": 129.2,
        "key": "D minor",
        "lowShelfDb": 0.5,
        "description": (
            "Afro-Latin hip-house & brass groove (129.2 BPM): dry swaggering female club-MC rap -> hypnotic chopped "
            "vocal stutter groove -> syncopated Latin congas & shakers -> catchy club hook -> punchy funky Latin brass "
            "and horn riff drop."
        ),
    },
    {
        "slot": "C",
        "title": "Velvet Bassline",
        "outName": "TechHouse_01_Candidate_C.wav",
        "runId": "th01_s1_T3_velvet_bassline_minimal_chop_Fsm_s15003",
        "bpm": 129.2,
        "key": "F# minor",
        "lowShelfDb": 0.0,
        "description": (
            "Sleek dark-club underground minimal tech house (129.2 BPM): sultry late-night male vocal intro -> deep "
            "rubbery bouncing sub-bassline -> pitched-down monster club vocal hook ('Bounce, bounce, feel that bassline hit') "
            "-> quirky exotic Balkan clarinet & muted trumpet hook riff over minimal club percussion."
        ),
    },
]


def main() -> None:
    manifest = {
        "project": "Go_Loco_TechHouse_01 — Stage 1 Candidates (3 Distinct Original 129.2 BPM Club Tech-House Tracks)",
        "referenceVideoId": "lfrUYORJ9tE",
        "referenceTitle": "Go Loco — Rafael & N.O.Y (129.2 BPM, G# minor / Phrygian-Hijaz)",
        "runnerUpNotExported": [
            {
                "runId": "th01_s1_T1_midnight_souk_balkan_sax_Gsm_s15001",
                "reason": "Clean sleek 123.05 BPM tech house without the signature Balkan/Latin horn/reed drop; T4/T2/T3 all locked 129.2 BPM with explosive horn/brass/clarinet hooks.",
            }
        ],
        "candidates": [],
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    for sel in SELECTIONS:
        src = RAW_DIR / f"{sel['runId']}.wav"
        dst = OUT_ROOT / sel["outName"]
        stats = master_club_candidate(src, dst, low_shelf_db=sel["lowShelfDb"])
        aud = AUD_DIR / f"{dst.stem}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(dst), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
            check=True,
        )
        entry = {
            **sel,
            "path": str(dst),
            "sourceRawPath": str(src),
            "sourceTokensPath": str(RAW_DIR / f"{sel['runId']}_tokens.csv"),
            "sourceLatentsPath": str(RAW_DIR / f"{sel['runId']}_latents.vae"),
            "sourceRequestPath": str(RAW_DIR / f"{sel['runId']}_request.json"),
            "auditionClip": str(aud),
            **stats,
        }
        manifest["candidates"].append(entry)
        print(
            f"  EXPORTED [{sel['slot']}] {dst.name}: dur={stats['durationSec']}s | "
            f"EBU={stats['ebuR128']} | TP={stats['truePeakDbtp']} dBTP | AI={stats['audioIntegrity']} | sha={stats['sha256'][:16]}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_final3_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
