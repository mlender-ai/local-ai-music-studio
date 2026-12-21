#!/usr/bin/env python3
"""DUST SIGNAL OST 04A (Track A — 'Iron Canyon Outlaw', Dark Southern Blues-Rock — Zero Brass) — Stage 4 / Hop 3.

Anchored on EAR-AUDITED Hop 2 WINNER:
  `ost04A_h2_1_midnight_canyon_slide_breakdown_cfg148_s9901` (`83.35 BPM` exact lock, `D# minor`,
  100% zero brass, 100% zero vocals!).
  Exact 6-bar context slice: `77.84..95.00s` (`17.16s`, `429` frames = exact 24 beats) capturing the chilling
  dark canyon bass + clean minor guitar breakdown slamming straight back into the monstrous heavy blues-rock
  guitar riff & crushing drums at `87.8..95.0s`!

STRICT IDENTITY RULES FOR OST 04A:
  - 100% ZERO BRASS / ZERO HORNS / ZERO TRUMPETS / ZERO BRIGHT FANFARES (100% positive-only guitar-band prompts).
  - 100% ZERO HUMAN VOCALS.

Musical Role of Track 04A Hop 3 (`dur=92.0s` -> `+74.84s` new music, climax hit around `~65-75s` -> cumulative `~4:20-4:28`):
  - Act IV — Iron Canyon Outlaw Blues-Rock Climax:
    1. Unleashes the full crushing dark Southern blues-rock band at maximum emotional weight: roaring dual
       fuzz/Marshall rhythm electric guitars, heavy growling electric bass, and thunderous live acoustic rock
       drums with crashing cymbals and massive floor-tom fills.
    2. Soars into a raw, soul-tearing, weeping bottleneck steel slide and expressive bent blues-rock lead
       electric guitar climax solo underscored by dark brooding low cello sustain, driving toward a crowning
       monumental heavy outlaw blues-rock final band impact ready to release into Act V's smoky guitar epilogue!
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
H2_DIR = OUT_ROOT / "03_hop2_midnight_canyon_breakdown"
H3_DIR = OUT_ROOT / "04_hop3_outlaw_blues_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04A_h3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_DIR / "ost04A_h2_1_midnight_canyon_slide_breakdown_cfg148_s9901_tokens.csv"
CTX_START = 77.84  # beat[108] = 77.856s (frame 1946)
CTX_END = 95.00    # beat[132] = 94.997s (frame 2375 -> 429 frames = 17.16s = exact 6 bars incl. heavy riff drop!)

STYLE_H3_1 = (
    "Pure instrumental monumental dark gritty space-western southern blues-rock climax game soundtrack, 84 bpm, D# minor, "
    "exploding out of the heavy blues riff drop into a towering red-desert outlaw rock climax "
    "driven by massive roaring dual fuzz-and-Marshall tube-overdriven rhythm electric guitars, crushing live acoustic rock drums "
    "with thunderous snare hits, washing dark ride cymbals, and huge rolling floor-tom fills, plus deep growling electric bass, "
    "crowned by a searing, raw, deeply expressive weeping bottleneck steel slide and soaring bent blues-rock lead electric guitar climax solo "
    "underpinned by ominous dark low cello sustain, building to a thunderous crowning final band impact, strictly instrumental guitar band"
)

STYLE_H3_2 = (
    "Pure instrumental ferocious brooding badlands outlaw southern blues-rock finale climax game OST, 84 bpm, D# minor, "
    "unleashing maximum heavy live rock band intensity with snarling distorted twin southern-rock guitars, "
    "prowling overdriven electric bass, and massive stomping acoustic rock drums with explosive tom turnarounds, "
    "spotlighting a blazing heart-wrenching weeping steel slide and gritty bent electric guitar climax duel "
    "backed by dark cavernous desert sub-drone and heavy vintage tube warmth, culminating in a monumental heavy power-chord climax hit, pure instrumental rock band"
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
        (pref_dur, pref_dur + 25),
        (pref_dur + 25, pref_dur + 50),
        (pref_dur + 50, dur - 0.5),
    ]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = H3_DIR / "demucs_audit" / rid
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

    tmp = H3_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_12_56s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_48_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "44.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "48.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
    for nm, s in [("H3_1", STYLE_H3_1), ("H3_2", STYLE_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h2_tok = H2_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h2_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track 04A Hop 2 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost04A_h3_1_iron_canyon_outlaw_climax_cfg148_s10001", STYLE_H3_1, 1.48, 10001),
        ("ost04A_h3_2_badlands_blues_finale_cfg152_s10002", STYLE_H3_2, 1.52, 10002),
    ]:
        print(f"\n=== Generating Track 04A Hop 3 [{rid}] (dur=92s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H3_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=92.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost04A_h2_1_midnight_canyon_slide_breakdown_cfg148_s9901",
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

    out_json = DATA_DIR / "track04A_hop3_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
