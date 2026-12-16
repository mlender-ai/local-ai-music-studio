#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' REVISION 02 — Finalize 3 Audition-Ready Stage 1 Candidates (A, B, C).

Exports ONLY the 3 standalone 30-45s WAV candidates requested in Section 10 (matched to -15.0 LUFS-I,
TP <= -1.25 dBTP, 48 kHz / 24-bit Stereo, clean 1.2s cosine fade-out so no clip ends abruptly),
preserving rejected Rev1 untouched and keeping each winner's full YuE2 semantic tokens & VAE latents
ready for sequential expansion ONLY after user selection:
  - Orbital_Vanguard_Rev2_Candidate_A.wav  (from ov02_rev2_A4b @ Bar 5 downbeat 7.92..42.00s -> 34.08s; breakbeat hits at 7.4s!)
  - Orbital_Vanguard_Rev2_Candidate_B.wav  (from ov02_rev2_B3  @ 0.00..42.00s -> 42.00s; industrial perc at 3.5s & 8.0s!)
  - Orbital_Vanguard_Rev2_Candidate_C.wav  (from ov02_rev2_C3  @ 0.00..42.00s -> 42.00s; breakbeat hits at 7.8s!)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import pedalboard
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import scan_audio_integrity

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard"
REV2_DIR = OUT_ROOT / "Rev2_Stage1_Candidates"
RAW_DIR = REV2_DIR / "raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev2_final3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
AUD_DIR.mkdir(parents=True, exist_ok=True)

TARGET_LUFS = -15.0
TARGET_TP = -1.25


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


def master_preview(arr: np.ndarray, sr: int, start_sec: float, end_sec: float) -> tuple[np.ndarray, dict]:
    i0 = int(round(start_sec * sr))
    i1 = min(len(arr), int(round(end_sec * sr)))
    x = arr[i0:i1].copy()

    # Clean 15ms zero-click entry if trimmed past 0.0s, plus gentle 1.2s cosine preview fade-out
    if i0 > 0:
        ni = int(round(0.015 * sr))
        x[:ni] *= np.sin(np.linspace(0.0, 0.5 * np.pi, ni))[:, None]
    nf = int(round(1.2 * sr))
    x[-nf:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, nf))))[:, None]

    # Transparent headroom + 28 Hz HPF + matched -15.0 LUFS-I / TP <= -1.25 dBTP
    pk = float(np.max(np.abs(x))) + 1e-12
    x = x * (10.0 ** (-2.5 / 20.0) / pk)
    sos_hp = signal.butter(2, 28.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)

    tmp = REV2_DIR / "_tmp_probe.wav"
    sf.write(str(tmp), x.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    e0 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    x = x * (10.0 ** (np.clip(TARGET_LUFS - float(e0["integratedLufs"]), -8.0, 10.0) / 20.0))

    lim = pedalboard.Pedalboard([pedalboard.Limiter(threshold_db=-1.50, release_ms=140.0)])
    x = x * (10.0 ** (-1.50 / 20.0))
    x = lim(x.T.astype(np.float32), sr).T.astype(np.float64)

    sf.write(str(tmp), x.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    e1 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    x = x * (10.0 ** (np.clip(TARGET_LUFS - float(e1["integratedLufs"]), -6.0, 6.0) / 20.0))

    tp = true_peak_dbtp(x)
    if tp > TARGET_TP:
        x = x * (10.0 ** ((TARGET_TP - tp) / 20.0))
        tp = true_peak_dbtp(x)

    ai = scan_audio_integrity(x, sr)
    assert ai["verdict"] == "PASS", ai
    return x, {"audioIntegrity": ai["verdict"], "truePeakDbtp": round(tp, 2)}


def main() -> None:
    specs = [
        (
            "A",
            "Orbital_Vanguard_Rev2_Candidate_A.wav",
            "ov02_rev2_A4b_dark_beat1_keys_bass_drums_cfg175_s6402",
            7.92,   # Exact Bar 5 downbeat -> moving synth bass at 0:00, crisp syncopated breakbeat slams in at 0:07.4!
            42.00,
            "Pure 1990s sci-fi RTS electronic keyboard lead + moving analog synth bass + punchy syncopated electronic breakbeat drums (no orchestra)",
        ),
        (
            "B",
            "Orbital_Vanguard_Rev2_Candidate_B.wav",
            "ov02_rev2_B3_dark_rts_keys_synthbrass_cfg175_s6302",
            0.00,
            42.00,
            "Dark 1990s industrial electronic breakbeat + gritty resonant analog/FM synth keyboard lead trading sharp call-and-response with punchy synth brass",
        ),
        (
            "C",
            "Orbital_Vanguard_Rev2_Candidate_C.wav",
            "ov02_rev2_C3_dark_rts_keys_horn_cello_cfg170_s6303",
            0.00,
            42.00,
            "Dark 1990s electronic RTS keyboard lead + syncopated breakbeat drums + synth bass with restrained heroic French horn and low string accompaniment",
        ),
    ]

    summary = []
    for slot, out_name, run_id, t0, t1, desc in specs:
        src = RAW_DIR / f"{run_id}.wav"
        arr, sr = sf.read(str(src), dtype="float64", always_2d=True)
        assert sr == 48000
        y, info = master_preview(arr, sr, t0, t1)
        out_wav = REV2_DIR / out_name
        sf.write(str(out_wav), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu = measure_ebur128(out_wav)

        # Measure BPM and verify 1st-10s drum presence on final exported WAV via Demucs
        y22 = librosa.resample(y[int(1.0 * sr) : int((len(y) / sr - 1.5) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
        tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
        bpm = round(float(np.atleast_1d(tempo)[0]), 2)

        sep_dir = REV2_DIR / "_final3_demucs" / slot
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(out_wav)],
            check=True,
        )
        sroot = sep_dir / "htdemucs_6s" / out_wav.stem
        stems_10, stems_full = {}, {}
        for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
            sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
            stems_10[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sa[: int(10.0 * ssr)] ** 2) + 1e-12))), 2)
            stems_full[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sa[: -int(1.5 * ssr)] ** 2) + 1e-12))), 2)

        aud_mp3 = AUD_DIR / f"{out_wav.stem}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(out_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )

        rec = {
            "candidate": slot,
            "fileName": out_name,
            "path": str(out_wav),
            "sourceRunId": run_id,
            "sourceTokensPath": str(RAW_DIR / f"{run_id}_tokens.csv"),
            "sourceLatentsPath": str(RAW_DIR / f"{run_id}_latents.vae"),
            "trimRangeSec": [t0, t1],
            "durationSec": round(len(y) / float(sr), 3),
            "sizeMb": round(os.path.getsize(out_wav) / (1024 * 1024), 2),
            "bpm": bpm,
            "ebuR128": ebu,
            "audioIntegrity": info["audioIntegrity"],
            "demucsFirst10sDb": stems_10,
            "demucsFullDb": stems_full,
            "rhythmInFirst10s": bool(stems_10["drums"] > -28.0),
            "sha256": sha256_file(out_wav),
            "description": desc,
            "auditionClip": str(aud_mp3),
            "status": "AWAITING_USER_SELECTION",
        }
        summary.append(rec)
        print(
            f"[Candidate {slot}] {out_name}: dur={rec['durationSec']}s | BPM={bpm} | EBU={ebu} | "
            f"1st10sDrums={stems_10['drums']} dB | fullDrums={stems_full['drums']} dB | "
            f"fullBass={stems_full['bass']} dB | voc={stems_full['vocals']} dB",
            flush=True,
        )

    out_json = DATA_DIR / "rev2_stage1_final3_manifest.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
