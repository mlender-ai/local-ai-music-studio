#!/usr/bin/env python3
"""DUST SIGNAL OST 04A (Track A — 'Iron Canyon Outlaw', Dark Southern Blues-Rock — Zero Brass) — Stage 3 / Hop 2.

Anchored on EAR-AUDITED Hop 1 WINNER:
  `ost04A_h1_2_badlands_twin_guitar_jam_cfg152_s9802` (`83.35 BPM` exact lock, `D# minor`,
  `other=-82.17 dB` literal zero brass, 100% pure zero-vocal raw Southern blues-rock!).
  Exact 6-bar context slice: `72.16..89.28s` (`17.12s`, `428` frames = exact 24 beats), landing RIGHT inside
  the natural `88.0..89.5s` drum dropout (`drums=-84.78 dB`) while the raw blues guitar rings out — an ideal
  organic runway into the brooding Midnight Canyon Breakdown!

STRICT IDENTITY RULES FOR OST 04A:
  - 100% ZERO BRASS / ZERO HORNS / ZERO TRUMPETS / ZERO BRIGHT FANFARES (100% positive-only guitar-band prompts).
  - 100% ZERO HUMAN VOCALS.

Musical Role of Track 04A Hop 2 (`dur=96.0s` -> `+78.88s` new music, cumulative `~3:29` of a `5:15-5:35` suite):
  - Act III — Midnight Canyon Standoff Breakdown & Menacing Blues-Rock Build:
    1. Releases smoothly out of H1's blistering blues-rock solo and natural drum dropout into a moody, atmospheric
       red-desert midnight canyon breakdown: cavernous dark desert sub-drone, reverberant gritty twangy baritone
       electric guitar, weeping bottleneck steel slide, and deep brooding low cello sustain.
    2. Builds relentless outlaw tension over the second half with menacing palm-muted low Southern blues-rock
       guitar chugs, prowling resonant electric bass, and driving live floor-tom and snare crescendo setting up
       Act IV's monumental zero-brass outlaw blues-rock climax!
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

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Track04A_Full_OST"
H1_DIR = OUT_ROOT / "02_hop1_heavy_outlaw_groove"
H2_DIR = OUT_ROOT / "03_hop2_midnight_canyon_breakdown"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04A_h2"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (H2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_DIR / "ost04A_h1_2_badlands_twin_guitar_jam_cfg152_s9802_tokens.csv"
CTX_START = 72.16  # beat[94] = 72.156s (frame 1804)
CTX_END = 89.28    # beat[118] = 89.292s (frame 2232 -> 428 frames = 17.12s = exact 6 bars right at natural drum dropout!)

STYLE_H2_1 = (
    "Pure instrumental dark brooding space-western southern blues-rock breakdown and build game soundtrack, 84 bpm, D# minor, "
    "releasing out of the blistering guitar solo into an atmospheric midnight red-desert canyon breakdown "
    "carried by a cavernous low analog desert drone, reverberant gritty clean twangy baritone electric guitar arpeggios, "
    "mournful weeping bottleneck steel slide phrases, and solemn deep low cello sustain, "
    "then steadily rebuilding ominous outlaw tension with heavy palm-muted low blues-rock guitar chugs, "
    "prowling growling electric bass, and rumbling live floor-tom and dry snare crescendo, strictly instrumental guitar band"
)

STYLE_H2_2 = (
    "Pure instrumental moody gritty outlaw desert blues-rock standoff and crescendo game OST, 84 bpm, D# minor, "
    "dropping smoothly into a tense dusty midnight canyon breakdown with sparse echoing dark blues electric guitar phrases, "
    "haunting weeping slide guitar swells, dry sparse rimshots, and dark ominous cello drone, "
    "gradually tightening into a menacing swaggering heavy southern blues-rock buildup with snarling tube-overdriven rhythm guitars, "
    "deep growling electric bass, and thunderous rolling live rock floor-tom and crash-cymbal escalation, pure instrumental rock band"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n\n[instrumental]\n"


def audit_hop(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int((pref_dur + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for k, (a, b) in enumerate([
        (pref_dur, pref_dur + 26),
        (pref_dur + 26, pref_dur + 52),
        (pref_dur + 52, dur - 0.5),
    ]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = H2_DIR / "demucs_audit" / rid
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
        seg = sa[int((pref_dur + 1) * ssr) : int((dur - 1) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(int(pref_dur), int(dur)):
                vseg = vm[sec * ssr : (sec + 1) * ssr]
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vseg ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = sec
                    break

    tmp = H2_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_12_58s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_50_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "46.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "50.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "newMusicSec": round(dur - pref_dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems["vocals"] < -45.0 and vocal_first_sec is None),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("H2_1", STYLE_H2_1), ("H2_2", STYLE_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h1_tok = H1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track 04A Hop 1 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost04A_h2_1_midnight_canyon_slide_breakdown_cfg148_s9901", STYLE_H2_1, 1.48, 9901),
        ("ost04A_h2_2_dark_badlands_blues_standoff_cfg152_s9902", STYLE_H2_2, 1.52, 9902),
    ]:
        print(f"\n=== Generating Track 04A Hop 2 [{rid}] (dur=96s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H2_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=96.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost04A_h1_2_badlands_twin_guitar_jam_cfg152_s9802",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        rep = audit_hop(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | "
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "track04A_hop2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
