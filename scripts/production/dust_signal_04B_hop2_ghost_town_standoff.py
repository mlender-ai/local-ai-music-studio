#!/usr/bin/env python3
"""DUST SIGNAL OST 04B (Track B — 'Dust Bowl Gunslinger', Dark Space-Western Noir Blues-Rock — Zero Brass) — Stage 3 / Hop 2.

Anchored on EAR-AUDITED Hop 1 WINNER:
  `ost04B_h1_2_gunslinger_cello_fuzz_cfg152_s9902` (`83.35 BPM` exact lock, `D# minor`, 100% zero brass,
  100% zero vocals — haunting weeping pedal-steel slide + crushing half-time outlaw blues-rock + dark brooding cello!).
  Exact 6-bar context slice: `73.04..90.36s` (`17.32s`, `433` frames = exact 24 beats), landing right on the
  beat-124 breath dip (`-22.03 dB`) for an organic transition into Act III's Ghost Town Standoff Breakdown!

STRICT IDENTITY RULES FOR OST 04B:
  - 100% ZERO BRASS / ZERO HORNS / ZERO TRUMPETS / ZERO BRIGHT FANFARES (100% positive-only dark noir guitar+cello prompts).
  - 100% ZERO HUMAN VOCALS.
  - Distinct cinematic dark space-western noir identity (cavernous desert drone, eerie weeping pedal-steel slide,
    brooding cello/low strings, half-time gunslinger stomp) — completely distinct from Track 04A's raw twin-guitar rock band!

Musical Role of Track 04B Hop 2 (`dur=96.0s` -> `+78.68s` new music, cumulative `~3:30` of a `5:15-5:35` suite):
  - Act III — Ghost Town Desert Standoff Breakdown & Creeping Noir Tension Build:
    1. Drops smoothly into an eerie, desolate ghost-town standoff breakdown carried by cavernous dark desert
       analog sub-drone, sparse echoing dark baritone electric guitar notes, ghostly weeping pedal-steel slide
       swells, and solemn brooding solo cello lament.
    2. Steadily builds ominous noir tension across the second half with creeping palm-muted fuzz blues-rock
       riffs, pulsing dark cello ostinatos, and heavy slow floor-tom & snare crescendo setting up Act IV's
       monumental Badlands Noir Climax!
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
H1_DIR = OUT_ROOT / "02_hop1_noir_badlands_march"
H2_DIR = OUT_ROOT / "03_hop2_ghost_town_standoff"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04B_h2"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (H2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_DIR / "ost04B_h1_2_gunslinger_cello_fuzz_cfg152_s9902_tokens.csv"
CTX_START = 73.04  # beat[100] = 73.024s (frame 1826)
CTX_END = 90.36    # beat[124] = 90.368s (frame 2259 -> 433 frames = 17.32s = exact 6 bars!)

STYLE_H2_1 = (
    "Pure instrumental dark cinematic space-western noir southern blues-rock breakdown and build game soundtrack, 84 bpm, D# minor, "
    "releasing out of the heavy gunslinger groove into an eerie desolate ghost-town desert standoff breakdown "
    "led by a cavernous dark analog desert sub-drone, lonely sparse reverberant baritone electric guitar arpeggios, "
    "ghostly weeping pedal-steel slide swells, and a solemn brooding solo cello lament, "
    "then steadily rebuilding ominous frontier dread with creeping palm-muted fuzz blues-rock guitar riffs, "
    "driving dark low cello ostinatos, and heavy slow rumbling floor-tom war drums escalating toward climax, strictly instrumental"
)

STYLE_H2_2 = (
    "Pure instrumental brooding midnight space-western noir outlaw rock standoff and crescendo game OST, 84 bpm, D# minor, "
    "dropping smoothly into a chilling dark badlands midnight breakdown with ominous analog desert wind drone, "
    "haunting echoing weeping slide guitar harmonics, deep bowed low orchestral cello & contrabass sustain, and distant sparse rimshot heartbeats, "
    "gradually surging back into crushing half-time dark southern blues-rock power chords, heavy growling distorted bass, "
    "massive stomping drums, and dark intense sweeping low orchestral strings crescendo, pure instrumental"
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
        (pref_dur, min(dur, pref_dur + 26)),
        (min(dur, pref_dur + 26), min(dur, pref_dur + 52)),
        (min(dur, pref_dur + 52), dur - 0.5),
    ]):
        if b - a > 1.0:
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
    if dur > 52.0:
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
        "auditionClips": [str(c1)] + ([str(c2)] if dur > 52.0 else []),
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
    print(f"Track 04B Hop 1 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost04B_h2_1_ghost_town_standoff_cello_cfg148_s10301", STYLE_H2_1, 1.48, 10301),
        ("ost04B_h2_2_badlands_noir_tension_build_cfg152_s10302", STYLE_H2_2, 1.52, 10302),
    ]:
        print(f"\n=== Generating Track 04B Hop 2 [{rid}] (dur=96s, cfg={cfg}, seed={seed}) ===", flush=True)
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
            parent_run_id="ost04B_h1_2_gunslinger_cello_fuzz_cfg152_s9902",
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

    out_json = DATA_DIR / "track04B_hop2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
