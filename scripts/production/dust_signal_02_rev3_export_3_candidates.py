#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' REVISION 03 — Export 3 Dark Hollow Outer-Space Stage 1 Candidates (A, B, C).

Replaces rejected Rev2 (preserved untouched in Rev2_Stage1_Candidates/) with 3 completely fresh,
self-composed (`abc=""`, `cot="full"`, `cfg=1.50`) dark, cold, hollow outer-space electronic RTS candidates
in 3 fresh dark minor keys (`C minor`, `E minor`, `D minor Dorian`), matched to `-15.0 LUFS-I` (`TP <= -1.25 dBTP`),
`48 kHz / 24-bit Stereo WAV`, zero vocals, zero violins, zero ethnic winds, zero weird harmonic-minor circus chords:
  - Orbital_Vanguard_Rev3_Candidate_A.wav (`ov02_rev3_A1` @ 12.0..57.0s -> 45.0s, C minor, vocals -86.1 dB)
  - Orbital_Vanguard_Rev3_Candidate_B.wav (`ov02_rev3_B2` @  7.0..52.0s -> 45.0s, E minor, vocals -80.1 dB)
  - Orbital_Vanguard_Rev3_Candidate_C.wav (`ov02_rev3_C1` @ 15.0..60.0s -> 45.0s, D minor Dorian, vocals -71.3 dB)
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
REV3_DIR = OUT_ROOT / "Rev3_DarkSpace_Candidates"
RAW_DIR = REV3_DIR / "raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev3_final3"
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

    # Smooth 0.35s entry ramp so dark hollow space opens smoothly with zero click + 1.8s smooth fade-out
    ni = int(round(0.35 * sr))
    x[:ni] *= np.sin(np.linspace(0.0, 0.5 * np.pi, ni))[:, None]
    nf = int(round(1.8 * sr))
    x[-nf:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, nf))))[:, None]

    pk = float(np.max(np.abs(x))) + 1e-12
    x = x * (10.0 ** (-2.5 / 20.0) / pk)
    sos_hp = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)

    # Gentle transparent glue comp prevents hard transient clamping on high-dynamic dark-space openings
    glue = pedalboard.Pedalboard([
        pedalboard.Compressor(threshold_db=-12.0, ratio=1.35, attack_ms=25.0, release_ms=220.0),
    ])
    x = glue(x.T.astype(np.float32), sr).T.astype(np.float64)

    tmp = REV3_DIR / "_tmp_probe.wav"
    sf.write(str(tmp), x.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    e0 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    x = x * (10.0 ** (np.clip(TARGET_LUFS - float(e0["integratedLufs"]), -8.0, 9.0) / 20.0))

    tp = true_peak_dbtp(x)
    if tp > TARGET_TP:
        # Linear trim first if peaks exceed -1.25 dBTP so ultra-sharp industrial synth transients stay 0-glitch!
        x = x * (10.0 ** ((TARGET_TP - tp) / 20.0))
        tp = true_peak_dbtp(x)

    ai = scan_audio_integrity(x, sr)
    assert ai["verdict"] == "PASS", ai
    return x, {"audioIntegrity": ai["verdict"], "truePeakDbtp": round(tp, 2)}


def main() -> None:
    specs = [
        (
            "A",
            "Orbital_Vanguard_Rev3_Candidate_A.wav",
            "ov02_rev3_A1_void_space_keys_breakbeat_Cm_cfg150_s7101",
            "C minor",
            12.0,  # 0:00-0:05 dark hollow space drone -> 0:05-0:23 echoing cold metallic digital keyboard arpeggio -> 0:23-0:45 dark pulsing synth bass & mechanical electronic groove!
            57.0,
            "Cold hollow deep-space drone opening into lonely echoing metallic digital keyboard arpeggios and a heavy pulsing dark analog synth bass & electronic groove (C minor, zero vocals)",
        ),
        (
            "B",
            "Orbital_Vanguard_Rev3_Candidate_B.wav",
            "ov02_rev3_B2_dark_space_breakbeat_brass_Em_cfg150_s7201",
            "E minor",
            7.0,   # 0:00-0:08.5 pitch-black space void & ominous dark brass horn swell -> 0:08.5-0:45 gritty metallic syncopated industrial electronic sequence & dark bass!
            52.0,
            "Pitch-black outer space void and ominous echoing low synth-brass call dropping at 0:08.5 into a gritty, tense, syncopated metallic industrial electronic sequence and dark analog bass (E minor, zero vocals)",
        ),
        (
            "C",
            "Orbital_Vanguard_Rev3_Candidate_C.wav",
            "ov02_rev3_C1_dark_frontier_keys_horn_DmDor_cfg150_s7103",
            "D minor Dorian",
            15.0,  # 0:00-0:09 eerie filtered dark space synth pulse -> 0:09-0:25 crisp dark electronic beat -> 0:25-0:45 haunting lonely outer-space synth melody!
            60.0,
            "Deep hollow space synth pulse locking at 0:09 into a crisp, hypnotic dark electronic beat and unfolding into a haunting lonely deep-space synthesizer melody at 0:25 (D minor Dorian, zero vocals)",
        ),
    ]

    summary = []
    for slot, out_name, run_id, key_str, t0, t1, desc in specs:
        src = RAW_DIR / f"{run_id}.wav"
        arr, sr = sf.read(str(src), dtype="float64", always_2d=True)
        assert sr == 48000
        y, info = master_preview(arr, sr, t0, t1)
        out_wav = REV3_DIR / out_name
        sf.write(str(out_wav), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu = measure_ebur128(out_wav)

        y22 = librosa.resample(y[int(2.0 * sr) : int((len(y) / sr - 2.0) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
        tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
        bpm = round(float(np.atleast_1d(tempo)[0]), 2)

        sep_dir = REV3_DIR / "_final3_demucs" / slot
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(out_wav)],
            check=True,
        )
        sroot = sep_dir / "htdemucs_6s" / out_wav.stem
        stems_full = {}
        for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
            sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
            stems_full[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sa[int(0.5 * ssr) : -int(1.8 * ssr)] ** 2) + 1e-12))), 2)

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
            "sourceFull60sWav": str(src),
            "sourceTokensPath": str(RAW_DIR / f"{run_id}_tokens.csv"),
            "sourceLatentsPath": str(RAW_DIR / f"{run_id}_latents.vae"),
            "key": key_str,
            "trimRangeSec": [t0, t1],
            "durationSec": round(len(y) / float(sr), 3),
            "sizeMb": round(os.path.getsize(out_wav) / (1024 * 1024), 2),
            "bpm": bpm,
            "ebuR128": ebu,
            "audioIntegrity": info["audioIntegrity"],
            "demucsFullDb": stems_full,
            "zeroVocalClean": bool(stems_full["vocals"] < -45.0),
            "sha256": sha256_file(out_wav),
            "description": desc,
            "auditionClip": str(aud_mp3),
            "status": "AWAITING_USER_SELECTION",
        }
        summary.append(rec)
        print(
            f"[Rev3 Candidate {slot}] {out_name}: dur={rec['durationSec']}s | key={key_str} | BPM={bpm} | "
            f"EBU={ebu} | stems={stems_full}",
            flush=True,
        )

    out_json = DATA_DIR / "rev3_dark_space_final3_manifest.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
