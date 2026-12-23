#!/usr/bin/env python3
"""DUST SIGNAL OST 06 (Terran Two 1998 Sci-Fi Industrial Synth-Rock / Cosmic RTS DNA) — Export Final 3 Stage 1 Candidates.

Exports the 3 directly ear-audited, 100% pure-instrumental (`vocals <= -52.4 dB`), 123.05 BPM Stage 1 winners
mastered cleanly to unified DUST SIGNAL listening spec (`-15.0 LUFS-I`, `TP <= -1.5 dBTP`, `48 kHz / 24-bit Stereo`,
`AudioIntegrity = PASS`):
  - Candidate A (`T1` — Starport Ignition): Gritty 1998 industrial space-dock synth-bass groove, sharp workstation
    stabs & crunchy distorted electric guitar power-chugs (`123.05 BPM`, `E minor`, `vocals = -80.87 dB`).
  - Candidate B (`T4` — Valkyrie Overdrive): Massive dark industrial synth-bass drop, eerie sci-fi synth siren,
    snarling 16th-note Moog bass sequencer & soaring harmonized 1998 workstation poly-synth lead over punchy rock drums
    (`123.05 BPM`, `D# / C minor modal`, `vocals = -52.41 dB`).
  - Candidate C (`T5` — Citadel Horizon): Brooding deep French horn & dark cello space-cathedral overture (`0:00-0:24`) ->
    urgent pulsing 16th-note analog sci-fi sequencer (`0:24-0:40`) -> pounding industrial war percussion & heroic
    staccato orchestral brass climax (`0:40-1:00`) (`123.05 BPM`, `D# minor`, `vocals = -84.06 dB`).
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_06_Theme06/Stage1_Candidates"
RAW_DIR = OUT_ROOT / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_06_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06_stage1_exported"
)
for d in (OUT_ROOT, DATA_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TARGET_LUFS = -15.0
TARGET_TP_DBTP = -1.50

SELECTIONS = [
    {
        "slot": "A",
        "title": "Starport Ignition",
        "outName": "DUST_SIGNAL_06_Candidate_A.wav",
        "runId": "ost06_s1_T1_starport_ignition_ind_funk_Dm_cfg160_s14001",
        "bpm": 123.05,
        "key": "E minor",
        "demucsVocalsDb": -80.87,
        "description": (
            "Gritty 1998 industrial space-dock syncopated synth-bass groove + sharp vintage workstation stabs "
            "+ crunchy distorted electric guitar power-chugs (0:31-0:47) returning to tight tactical industrial funk-rock."
        ),
    },
    {
        "slot": "B",
        "title": "Valkyrie Overdrive",
        "outName": "DUST_SIGNAL_06_Candidate_B.wav",
        "runId": "ost06_s1_T4_valkyrie_fusion_dark_prog_synth_Dm_cfg165_s14004",
        "bpm": 123.05,
        "key": "C minor / D# modal",
        "demucsVocalsDb": -52.41,
        "description": (
            "Dark industrial synth-bass drop & eerie sci-fi synth siren with heavy rock power chords (0:00-0:21) -> "
            "snarling 16th-note Moog bass sequencer (0:21-0:30) -> soaring harmonized 1998 workstation poly-synth lead over punchy rock drums."
        ),
    },
    {
        "slot": "C",
        "title": "Citadel Horizon",
        "outName": "DUST_SIGNAL_06_Candidate_C.wav",
        "runId": "ost06_s1_T5_bunker_vanguard_ind_brass_rock_Dm_cfg165_s14005",
        "bpm": 123.05,
        "key": "D# minor",
        "demucsVocalsDb": -84.06,
        "description": (
            "Brooding deep French horn & dark cello space-cathedral overture (0:00-0:24) -> "
            "urgent ticking 16th-note analog sci-fi sequencer & soaring strings (0:24-0:40) -> "
            "pounding industrial percussion & dramatic orchestral brass war hits (0:40-1:00)."
        ),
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


def master_candidate(wav_path: Path, out_path: Path) -> dict:
    raw, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    assert sr == 48000
    pk = float(np.max(np.abs(raw))) + 1e-12
    x = raw * (10.0 ** (-2.5 / 20.0) / pk)

    sos_hp = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)

    board = pedalboard.Pedalboard([
        pedalboard.PeakFilter(cutoff_frequency_hz=2800.0, gain_db=-0.50, q=0.85),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=10500.0, gain_db=0.15, q=0.7),
        pedalboard.Compressor(threshold_db=-13.5, ratio=1.30, attack_ms=25.0, release_ms=190.0),
    ])
    y = board(x.T.astype(np.float32), sr).T.astype(np.float64)

    # Gentle 0.8s end-taper so 60s audition clips conclude cleanly without abrupt edge pop
    fn = int(round(0.80 * sr))
    y[-fn:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fn))))[:, None]

    tmp = OUT_ROOT / "_tmp_probe.wav"
    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    ebu0 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)

    gain_db = float(np.clip(TARGET_LUFS - float(ebu0["integratedLufs"]), -6.0, 10.0))
    y = y * (10.0 ** (gain_db / 20.0))

    lim = pedalboard.Pedalboard([pedalboard.Limiter(threshold_db=-1.65, release_ms=170.0)])
    y = y * (10.0 ** (-1.65 / 20.0))
    y = lim(y.T.astype(np.float32), sr).T.astype(np.float64)

    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    ebu1 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    fine_db = float(np.clip(TARGET_LUFS - float(ebu1["integratedLufs"]), -6.0, 6.0))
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


def main() -> None:
    manifest = {
        "project": "DUST SIGNAL — Original Game Soundtrack 06 (Stage 1 Candidates — Terran Two 1998 Industrial Synth-Rock & Cosmic RTS DNA)",
        "reference": {
            "videoId": "2BiiqC3SD24",
            "title": "Terran Two (Glenn Stafford — StarCraft Original Soundtrack)",
            "url": "https://www.youtube.com/watch?v=2BiiqC3SD24",
            "directEarAudit": True,
        },
        "rejectedAndAlternateTakes": [
            {
                "runId": "ost06_s1_T2_orbital_overdrive_synth_funk_Gm_cfg160_s14002",
                "status": "REJECTED_BY_AGENT_EAR_AUDIT",
                "reason": "Drifted into cheerful 80s/90s disco-pop due to funk/slap/clean-guitar prompt wording.",
            },
            {
                "runId": "ost06_s1_T3_nebula_drydock_cosmic_prog_Dm_cfg160_s14003",
                "status": "RETAINED_ALTERNATE_IN_RAW_TAKES",
                "reason": "Clean zero-vocal cosmic arpeggio -> prog detonation, but stayed on one ostinato for 53s; T5 selected for richer 3-movement arc.",
            },
        ],
        "candidates": [],
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    for sel in SELECTIONS:
        src = RAW_DIR / f"{sel['runId']}.wav"
        dst = OUT_ROOT / sel["outName"]
        stats = master_candidate(src, dst)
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
            f"EBU={stats['ebuR128']} | AI={stats['audioIntegrity']} | sha={stats['sha256'][:16]}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_final3_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
