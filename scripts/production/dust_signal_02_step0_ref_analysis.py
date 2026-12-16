#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Step 0: Acquire & Quantitatively Profile Reference (StarCraft — Terran Theme 2).

Downloads `https://www.youtube.com/watch?v=6ZndkKew65Q` locally to `00_reference/ref_terran_theme_2.wav` (48 kHz stereo),
computes measured tempo map, key estimates, 15s multi-band spectral/onset/stereo profile, and slices overlapping
44.1 kHz / 192 kbps audition MP3 clips covering 0:00..end for mandatory direct ear auditing before composition.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard"
REF_DIR = OUT_ROOT / "00_reference"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_ref"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (REF_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

REF_URL = "https://www.youtube.com/watch?v=6ZndkKew65Q"
REF_WAV = REF_DIR / "ref_terran_theme_2.wav"

KS_MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KS_MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
PC_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def band_rms_db(y: np.ndarray, sr: int, lo: float, hi: float) -> float:
    sos = signal.butter(4, [lo, min(hi, sr * 0.48)], btype="bandpass", fs=sr, output="sos")
    f = signal.sosfiltfilt(sos, y)
    return round(float(20.0 * np.log10(np.sqrt(np.mean(f ** 2) + 1e-12))), 2)


def main() -> None:
    yt_dlp = REPO_ROOT / ".venv/bin/yt-dlp"
    if not REF_WAV.is_file():
        print(f">>> Downloading reference audio via {yt_dlp}...", flush=True)
        raw_tpl = str(REF_DIR / "ref_raw.%(ext)s")
        subprocess.run(
            [str(yt_dlp), "-f", "bestaudio", "--no-playlist", "-o", raw_tpl, REF_URL],
            check=True,
        )
        raw_files = [p for p in REF_DIR.glob("ref_raw.*") if p.is_file()]
        assert raw_files, "yt-dlp produced no audio file"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_files[0]),
             "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(REF_WAV)],
            check=True,
        )
        for rf in raw_files:
            rf.unlink(missing_ok=True)

    arr, sr = sf.read(str(REF_WAV), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    print(f"Reference WAV loaded: {dur:.2f}s @ {sr} Hz ({arr.shape[1]}ch)", flush=True)

    mono_22k = librosa.resample(arr.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo_glob, beats = librosa.beat.beat_track(y=mono_22k, sr=22050)
    global_bpm = round(float(np.atleast_1d(tempo_glob)[0]), 2)

    # Local tempo stability across 20s windows
    local_bpms = []
    for t0 in range(10, int(dur) - 20, 15):
        seg = mono_22k[t0 * 22050 : (t0 + 20) * 22050]
        tb, _ = librosa.beat.beat_track(y=seg, sr=22050)
        local_bpms.append(round(float(np.atleast_1d(tb)[0]), 2))

    # Global key estimation via chroma CQT
    chroma = librosa.feature.chroma_cqt(y=mono_22k, sr=22050)
    c_mean = chroma.mean(axis=1)
    cands = []
    for i in range(12):
        r_maj = float(np.corrcoef(c_mean, np.roll(KS_MAJ, i))[0, 1])
        r_min = float(np.corrcoef(c_mean, np.roll(KS_MIN, i))[0, 1])
        cands.append({"key": f"{PC_NAMES[i]} major", "corr": round(r_maj, 3)})
        cands.append({"key": f"{PC_NAMES[i]} minor", "corr": round(r_min, 3)})
    cands.sort(key=lambda x: x["corr"], reverse=True)

    # 15s window profiling (multi-band + stereo width + spectral centroid + onset density + pitch classes)
    sections = []
    rms_vals = []
    for t0 in np.arange(0.0, dur - 2.0, 15.0):
        t1 = min(dur, t0 + 15.0)
        seg = arr[int(t0 * sr) : int(t1 * sr)]
        m = seg.mean(axis=1)
        mid = 0.5 * (seg[:, 0] + seg[:, 1])
        side = 0.5 * (seg[:, 0] - seg[:, 1])
        width = round(float(np.sqrt(np.mean(side ** 2) + 1e-12) / (np.sqrt(np.mean(mid ** 2) + 1e-12))), 3)
        rms_db = round(float(20.0 * np.log10(np.sqrt(np.mean(m ** 2) + 1e-12))), 2)
        rms_vals.append(rms_db)

        m22 = mono_22k[int(t0 * 22050) : int(t1 * 22050)]
        cent = round(float(np.mean(librosa.feature.spectral_centroid(y=m22, sr=22050))), 1)
        onsets = librosa.onset.onset_detect(y=m22, sr=22050)
        onset_rate = round(float(len(onsets) / max(t1 - t0, 1.0)), 2)
        ch_w = librosa.feature.chroma_cqt(y=m22, sr=22050).mean(axis=1)
        top_pcs = [PC_NAMES[int(idx)] for idx in np.argsort(ch_w)[::-1][:3]]

        sections.append({
            "range": f"{int(t0//60)}:{t0%60:04.1f}-{int(t1//60)}:{t1%60:04.1f}",
            "startSec": round(float(t0), 1),
            "endSec": round(float(t1), 1),
            "rmsDb": rms_db,
            "subBassDb_30_140": band_rms_db(m, sr, 30, 140),
            "lowMidOrchDb_140_600": band_rms_db(m, sr, 140, 600),
            "hornLeadMidDb_600_2500": band_rms_db(m, sr, 600, 2500),
            "synthBellHighDb_2500_12000": band_rms_db(m, sr, 2500, 12000),
            "stereoWidthRatio": width,
            "centroidHz": cent,
            "onsetPerSec": onset_rate,
            "dominantPitchClasses": top_pcs,
        })

    # Export overlapping 56s audition MP3s covering 0:00..end for direct ear audit!
    clips = []
    step = 52.0
    t = 0.0
    k = 1
    while t < dur - 4.0:
        ln = min(58.0, dur - t)
        mp = AUD_DIR / f"terran2_part{k:02d}_{int(t):03d}_{int(t+ln):03d}s.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-t", f"{ln:.2f}",
             "-i", str(REF_WAV), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp)],
            check=True,
        )
        clips.append(str(mp))
        t += step
        k += 1

    out = {
        "referenceTrack": "StarCraft — Terran Theme 2",
        "sourceUrl": REF_URL,
        "measured": {
            "durationSec": round(dur, 2),
            "sampleRate": sr,
            "globalBpm": global_bpm,
            "medianLocalBpm": round(float(np.median(local_bpms)), 2) if local_bpms else global_bpm,
            "localBpms": local_bpms,
            "topKeyEstimates": cands[:5],
            "dynamicRangeRmsDb": round(max(rms_vals) - min(rms_vals), 2),
            "sections15s": sections,
        },
        "listeningClips": clips,
        "directEarAuditCompleted": False,
    }
    out_json = DATA_DIR / "ref_terran_theme_2_analysis.json"
    out_json.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Global BPM={global_bpm}, Local={local_bpms}, TopKeys={cands[:3]}, DynSpan={out['measured']['dynamicRangeRmsDb']} dB", flush=True)
    print(f"Exported {len(clips)} ear-audit clips: {clips}", flush=True)
    print(f"Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()
