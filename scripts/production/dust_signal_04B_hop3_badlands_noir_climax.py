#!/usr/bin/env python3
"""DUST SIGNAL OST 04B (Track B — 'Dust Bowl Gunslinger', Dark Space-Western Noir Blues-Rock — Zero Brass) — Stage 4 / Hop 3.

Anchored on EAR-AUDITED Hop 2 WINNER:
  `ost04B_h2_1_ghost_town_standoff_cello_cfg148_s10301` (`83.35 BPM` exact lock, `D# minor`, `other=-59.99 dB`
  literal zero brass, 100% zero vocals — brooding dark solo cello breakdown -> hypnotic walking dark guitar +
  weeping slide solo -> crushing fuzz & low cello slam at 93.9..95.4s!).
  Exact 6-bar context slice: `78.04..95.36s` (`17.32s`, `433` frames = exact 24 beats) launching straight out of
  the driving dark groove & crushing heavy fuzz/cello drop into Act IV's Monumental Badlands Noir Climax!

STRICT IDENTITY RULES FOR OST 04B:
  - 100% ZERO BRASS / ZERO HORNS / ZERO TRUMPETS / ZERO BRIGHT FANFARES (100% positive-only dark noir guitar+strings prompts).
  - 100% ZERO HUMAN VOCALS.

Musical Role of Track 04B Hop 3 (`dur=92.0s` -> `+74.68s` new music, climax peak ~65-76s -> cumulative `~4:20-4:30`):
  - Act IV — Dust Bowl Gunslinger Monumental Noir Climax:
    1. Explodes out of H2's heavy fuzz slam into a towering cinematic dark space-western noir climax:
       crushing half-time heavy Southern-rock fuzz power chords, deep growling electric bass, thunderous
       stomping live acoustic drums & huge rolling floor-tom fills, and dramatic dark sweeping low orchestral
       strings & intense bowed cello swells.
    2. Crowns the suite with a raw, devastating, soul-tearing weeping pedal-steel slide and soaring overdriven
       blues-rock electric guitar climax solo building to a colossal heavy noir final chord impact ready to
       dissolve into Act V's cavernous desert drone & lone brooding guitar epilogue!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Track04B_Full_OST"
H2_DIR = OUT_ROOT / "03_hop2_ghost_town_standoff"
H3_DIR = OUT_ROOT / "04_hop3_badlands_noir_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04B_h3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_DIR / "ost04B_h2_1_ghost_town_standoff_cello_cfg148_s10301_tokens.csv"
CTX_START = 78.04  # beat[102] = 78.048s (frame 1951)
CTX_END = 95.36    # frame 2384 -> 433 frames = 17.32s = exact 6 bars ending inside the heavy fuzz+cello drop!

STYLE_H3_1 = (
    "Pure instrumental monumental dark cinematic space-western noir southern blues-rock climax game soundtrack, 84 bpm, D# minor, "
    "exploding out of the heavy fuzz drop into a towering devastating badlands gunslinger climax "
    "powered by crushing half-time heavy fuzz-overdriven southern blues-rock guitar power chords, deep growling electric bass, "
    "thunderous stomping live acoustic drums with massive snare hits, dark washing cymbals, and colossal rolling floor-tom war fills, "
    "elevated by intense dark sweeping low orchestral strings, brooding bowed cello swells, and cavernous desert sub-bass, "
    "crowned by a raw heart-wrenching weeping pedal-steel slide and soaring bent electric guitar climax solo building to a giant final band impact, "
    "strictly instrumental"
)

STYLE_H3_2 = (
    "Pure instrumental colossal brooding desert noir southern blues-rock finale climax game OST, 84 bpm, D# minor, "
    "unleashing maximum dark cinematic western-rock intensity with snarling fuzzy southern-rock twin guitars, "
    "massive stomping half-time live rock drums and deep resonant floor toms, growling electric bass, "
    "and ominous dramatic dark orchestral cello and contrabass swells, "
    "spotlighting a searing mournful weeping steel slide and gritty tube-saturated blues electric guitar climax duel "
    "culminating in a thunderous crowning D# minor power-chord and cello climax crash, pure instrumental"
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
        (pref_dur, min(dur, pref_dur + 25)),
        (min(dur, pref_dur + 25), min(dur, pref_dur + 50)),
        (min(dur, pref_dur + 50), dur - 0.5),
    ]):
        if b - a > 1.0:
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
    if dur > 50.0:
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
        "auditionClips": [str(c1)] + ([str(c2)] if dur > 50.0 else []),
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
    print(f"Track 04B Hop 2 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost04B_h3_1_badlands_noir_climax_cfg148_s10401", STYLE_H3_1, 1.48, 10401),
        ("ost04B_h3_2_gunslinger_finale_climax_cfg152_s10402", STYLE_H3_2, 1.52, 10402),
    ]:
        print(f"\n=== Generating Track 04B Hop 3 [{rid}] (dur=92s, cfg={cfg}, seed={seed}) ===", flush=True)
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
            parent_run_id="ost04B_h2_1_ghost_town_standoff_cello_cfg148_s10301",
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

    out_json = DATA_DIR / "track04B_hop3_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
