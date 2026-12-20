#!/usr/bin/env python3
"""DUST SIGNAL OST 03C (Track C — Outlaw Convoy Badlands Blues-Rock & Dark Military Brass) — Stage 3 / Hop 2.

Anchored on ear-approved Track C Hop 1 winner:
  `ost03C_h1_2_badlands_slide_rock_brass_cfg152_s9202` (`89.10 BPM` exact, `D# minor`, `vocals=-69.64 dB`).
  Exact 6-bar context slice: `79.36..95.36s` (`16.00s`, `400` frames) capturing the blistering blues-rock solo
  turnaround slamming back into the dark military brass horn stabs & stomping outlaw convoy riff!

Musical Role of Track C Hop 2 (`dur=96.0s` -> `+80.0s` new music, cumulative `~3:30` of a `5:20-5:40` suite):
  - Act III — Canyon Ambush Breakdown & Dark Frontier Mobilization:
    1. Pulls back out of the heavy convoy groove to give the 5.5-minute suite genuine breathing room and dramatic contrast:
       echoing twangy clean & weeping slide western guitar over brooding low orchestral cello ostinatos, dark ominous low
       French horns & trombones, and distant deep timpani/desert atmosphere.
    2. Gradually builds pulsing military snare & brooding low brass tension + gritty palm-muted outlaw guitar chugs into
       a menacing mobilization launch for Hop 3's Monumental Badlands War Climax!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03/TrackC_Full_OST"
H1_DIR = OUT_ROOT / "02_hop1_outlaw_convoy"
H2_DIR = OUT_ROOT / "03_hop2_canyon_ambush"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03C_h2"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (H2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_DIR / "ost03C_h1_2_badlands_slide_rock_brass_cfg152_s9202_tokens.csv"
CTX_START = 79.36  # beat[118] = 79.349s (frame 1984)
CTX_END = 95.36    # beat[142] = 95.349s (frame 2384 -> 400 frames = 16.00s = 6 bars exact!)

STYLE_H2_1 = (
    "Pure instrumental atmospheric space-western canyon ambush and dark military mobilization game soundtrack, 90 bpm, D# minor, "
    "pulling back dynamically from the outlaw rock and brass groove into a moody wide-open desert tension interlude "
    "with sparse echoing twangy clean electric guitar, weeping steel slide swells, brooding low orchestral cello ostinatos, "
    "ominous muted low French horns and dark trombones, and distant deep war timpani pulses, "
    "then steadily rebuilding tension through crisp marching military snare patterns, rising dark orchestral strings, "
    "prowling electric bass, and gritty palm-muted outlaw rhythm guitar chugs launching into heavy dark brass war mobilization, "
    "cinematic dynamic contrast, strictly instrumental"
)

STYLE_H2_2 = (
    "Pure instrumental moody badlands standoff and symphonic military rock buildup sci-fi western game OST, 90 bpm, D# minor, "
    "dropping down into a tense dusty western frontier breakdown featuring lone reverberant baritone electric guitar, "
    "haunted steel slide phrases, deep rumbling low strings, ominous dark brass horn calls, and spacious canyon percussion, "
    "gradually escalating into a relentless marching military snare drum and staccato cello ostinato "
    "joined by heavy snarling southern-rock electric guitars, growling electric bass, and commanding dark military brass swells "
    "driving toward an imminent frontier battle, live studio orchestra and rock band, pure instrumental"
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
        (pref_dur + 26, pref_dur + 54),
        (pref_dur + 54, dur - 0.5),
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
    c1 = AUD_DIR / f"{rid}_p1_10_58s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_50_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "10.0", "-t", "48.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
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
    print(f"Track C H1_2 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost03C_h2_1_canyon_ambush_mobilization_cfg148_s9301", STYLE_H2_1, 1.48, 9301),
        ("ost03C_h2_2_badlands_standoff_march_cfg152_s9302", STYLE_H2_2, 1.52, 9302),
    ]:
        print(f"\n=== Generating Track C Hop 2 [{rid}] (dur=96s, cfg={cfg}, seed={seed}) ===", flush=True)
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
            parent_run_id="ost03C_h1_2_badlands_slide_rock_brass_cfg152_s9202",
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

    out_json = DATA_DIR / "trackC_hop2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
