#!/usr/bin/env python3
"""DUST SIGNAL OST 06 — 1998 Retro-Futuristic Industrial Synth-Funk, Prog-Rock & Cosmic RTS (Terran Two DNA) — Stage 1.

Reference Analyzed (directly downloaded, measured, and 100% ear-audited across 5 overlapping clips):
  - Glenn Stafford — Terran Two (StarCraft Original Soundtrack, 2BiiqC3SD24, 3:56.21, ~123.05 BPM)
  - Key Measured & Ear-Audited DNA:
      * 0:00-0:46: Industrial metallic space-dock stomp + sweeping filter riser -> gritty syncopated 90s industrial
        funk-rock drums, bass, distorted guitar chugs & biting retro 90s workstation clavinet/FM keyboard riffs.
      * 0:46-1:51: Shimmering digital harp/bell arpeggios, wide cosmic analog synth pads, deep half-time industrial
        impacts & brooding low orchestral brass/synth-bass tension swells.
      * 1:51-2:40: Iconic 1998 Roland/Korg workstation progressive synth-funk & jazz-rock breakout — slapping/driving
        synth-bass, punchy tight funk-rock kit, expressive pitch-bent FM lead & synth-brass stabs, crisp guitar chops.
      * 2:40-3:56: Syncopated prog-metal guitar crunch + staccato brass hits -> soaring heroic rock/brass anthem ->
        serene floating outer-space strings & cosmic synth pad coda.
  - 100% ORIGINAL DUST SIGNAL compositions (ZERO copied melody/riff/audio, ZERO vocals, positive-only prompts).

Generates 3 distinct 60-second Stage 1 candidates (T1, T2, T3), audits via AudioIntegrity + librosa + CPU htdemucs_6s
(auto-cleaning temp Demucs WAVs after reading RMS), and exports 60s full-bandwidth MP3 audition clips.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_06_Theme06"
RAW_DIR = OUT_ROOT / "Stage1_Candidates/raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06_stage1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_06_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# 100% positive-only YuE2 style prompts (validated via validate_yue2_style_prompt)
STYLE_T1 = (
    "Pure instrumental retro 1990s sci-fi real-time strategy game industrial funk-rock soundtrack, 122 bpm, D minor, "
    "opening with cavernous metallic industrial space-dock percussion stomps and gritty analog synth-bass growl, "
    "launching directly into a punchy tight syncopated 1990s rock and electronic drum groove, swaggering driving synth-bassline, "
    "crunchy palm-muted distorted electric guitar power-chugs, biting vintage digital workstation clavinet and FM synth keyboard riffs, "
    "and sharp dark orchestral brass accents, gritty blue-collar space frontier military swagger, compact studio punch, strictly instrumental"
)

STYLE_T2 = (
    "Pure instrumental retro futuristic 1990s PC strategy game progressive synth-funk and jazz-rock soundtrack, 124 bpm, G minor, "
    "infectious tight punchy syncopated funk-rock drums and slapping driving analog synth-bass groove, "
    "prominent bright 1990s Roland and Korg digital workstation poly-synth brass stabs and virtuosic expressive pitch-bent FM lead keyboard melodies, "
    "crisp funky rhythmic clean and overdriven electric guitar chops, punchy heroic orchestral horn accents, "
    "and dynamic call-and-response keyboard improvisation, urgent high-tech starfleet tactical adrenaline, strictly instrumental"
)

STYLE_T3 = (
    "Pure instrumental retro 1990s sci-fi space strategy game cosmic orchestral electronic and progressive rock soundtrack, 120 bpm, D minor, "
    "opening with vast shimmering cosmic analog synth pads, crystalline cascading digital harp and metallic bell arpeggios, "
    "and ominous brooding low French horn and analog synth-bass swells across deep outer space, "
    "transitioning cleanly into heavy syncopated industrial rock drums, distorted palm-muted electric guitar chugs, "
    "and soaring heroic orchestral brass and bright digital workstation synthesizer lead melodies, epic interstellar drydock scale, strictly instrumental"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n"


def estimate_top_key(y22: np.ndarray, sr22: int) -> str:
    chroma = librosa.feature.chroma_cqt(y=y22, sr=sr22).mean(axis=1)
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    maj_p = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    min_p = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best_name, best_corr = "unknown", -2.0
    for i, n in enumerate(names):
        for mode, prof in (("major", maj_p), ("minor", min_p)):
            c = float(np.corrcoef(chroma, np.roll(prof, i))[0, 1])
            if c > best_corr:
                best_corr = c
                best_name = f"{n} {mode} ({c:.3f})"
    return best_name


def audit_take(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int(4 * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)
    key_est = estimate_top_key(y22, 22050)

    arc = {}
    for k, (a, b) in enumerate([(0.5, 20.0), (20.0, 40.0), (40.0, dur - 0.5)]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = RAW_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
        check=True,
    )
    stems = {}
    vocal_first_sec = None
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(1.0 * ssr) : int((dur - 1.0) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(0, int(dur)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[sec * ssr : (sec + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = sec
                    break
    # Clean temporary Demucs stems immediately to preserve disk space
    shutil.rmtree(sep_dir, ignore_errors=True)

    tmp = RAW_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{rid}_00_60s.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "keyEstimate": key_est,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems["vocals"] < -38.0 and vocal_first_sec is None),
        "auditionClip": str(aud),
    }


def main() -> None:
    specs = [
        ("ost06_s1_T1_starport_ignition_ind_funk_Dm_cfg160_s14001", STYLE_T1, 1.60, 14001),
        ("ost06_s1_T2_orbital_overdrive_synth_funk_Gm_cfg160_s14002", STYLE_T2, 1.60, 14002),
        ("ost06_s1_T3_nebula_drydock_cosmic_prog_Dm_cfg160_s14003", STYLE_T3, 1.60, 14003),
    ]
    for rid, s, _, _ in specs:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {rid}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, cfg, seed in specs:
        print(f"\n=== Generating OST 06 Stage 1 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=60.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=900,
        )
        rep = audit_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | key={rep['keyEstimate']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | "
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_round1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
