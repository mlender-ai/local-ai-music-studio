#!/usr/bin/env python3
"""DUST SIGNAL OST 05 — Dark Gothic Acoustic Frontier (Tristram-Inspired Principles) — Stage 1 Candidate Generation.

Reference Analyzed (directly downloaded, measured, and 100% ear-audited across 6 clips):
  - Diablo 1 - Tristram Village music HD (AnMR6SOBa9k, 4:48.9)
  - Key Measured Facts: guitar=-19.85 dB (lead soul), other=-22.34 dB (dark wind/cello/flute/chimes),
    bass=-27.66 dB, drums=-53.55 dB (virtually drumless!), piano=-55.79 dB, zero vocals/lyrics.
  - Strictly original DUST SIGNAL compositions adopting ONLY atmospheric, instrumentation, and pacing principles:
    100% positive-only YuE2 prompts, ZERO copied melody/audio, ZERO vocals, ZERO modern drum kit takeover.

Generates 3 distinct 60-second Stage 1 candidates (A, B, C), audits each via AudioIntegrity + librosa + CPU htdemucs_6s,
and creates 60s full-bandwidth MP3 audition clips for mandatory direct ear-audit before final Stage 1 export.
"""
from __future__ import annotations

import json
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05"
RAW_DIR = OUT_ROOT / "Stage1_Candidates/raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05_stage1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_05_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# 100% positive-only YuE2 style prompts (NEVER include negative words like "no drums", "no vocals", "without...")
STYLE_E1 = (
    "Pure instrumental dark gothic acoustic dark-ambient frontier game soundtrack, 76 bpm, A minor, "
    "desolate abandoned settlement atmosphere, lone shimmering twelve-string steel acoustic guitar "
    "playing slow ringing darkly dissonant open-string minor chords and brooding hypnotic fingerpicked arpeggios "
    "with wide cavernous reverb, deep eerie desert wind sub-drone, distant rusted metallic chimes, "
    "and solemn low bowed solo cello sustain, intimate haunting melancholy, spacious breathing acoustic resonance, "
    "strictly instrumental"
)

STYLE_E2 = (
    "Pure instrumental dark melancholic chamber acoustic folk gothic game soundtrack, 78 bpm, E minor, "
    "intimate raw steel-string and nylon acoustic guitar fingerpicking an eerie brooding modal ostinato "
    "with chromatic harmonic tension, mournful breathy wooden flute lament phrases, "
    "aching low solo cello countermelody, shadowed cavernous string swells, and restless dark plucked acoustic mandolin tremolo suspense, "
    "haunting tragic desolation, sparse organic studio resonance, strictly instrumental"
)

STYLE_E3 = (
    "Pure instrumental dark gothic space-western acoustic frontier noir game soundtrack, 74 bpm, D minor, "
    "shimmering dark twelve-string steel acoustic guitar fingerpicked arpeggios and stark resonant low bass notes "
    "intertwined with ghostly weeping acoustic resonator dobro bottleneck slide guitar swells, "
    "cavernous ominous low analog desert-void wind drone, brooding dark contrabass and cello chords, "
    "and faint distant hollow wooden hand clicks, forsaken post-battle frontier melancholy, strictly instrumental"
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

    y22 = librosa.resample(arr_n[int(5 * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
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
    if not (sroot / "vocals.wav").is_file():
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
        "zeroVocalClean": bool(stems["vocals"] < -42.0 and vocal_first_sec is None),
        "lowDrumTristramProfile": bool(stems["drums"] < -32.0 and stems["guitar"] > stems["drums"] + 6.0),
        "auditionClip": str(aud),
    }


def main() -> None:
    specs = [
        ("ost05_s1_E1_ashen_outpost_12string_Am_cfg150_s11001", STYLE_E1, 1.50, 11001),
        ("ost05_s1_E2_withered_relic_acoustic_flute_Em_cfg150_s11002", STYLE_E2, 1.50, 11002),
        ("ost05_s1_E3_forsaken_frontier_gothic_slide_Dm_cfg150_s11003", STYLE_E3, 1.50, 11003),
    ]
    for rid, s, _, _ in specs:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {rid}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, cfg, seed in specs:
        print(f"\n=== Generating OST 05 Stage 1 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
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
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']} | lowDrum={rep['lowDrumTristramProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_round1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
