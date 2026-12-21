#!/usr/bin/env python3
"""DUST SIGNAL OST 04A (Track A — 'Iron Canyon Outlaw', Dark Southern Blues-Rock — Zero Brass) — Stage 4B / Hop 3B.

Diagnosis from Hop 3A:
  - Hop 3A (`ost04A_h3_2`) delivered an EXPLOSIVE, 100% zero-brass, 100% zero-vocal heavy outlaw blues-rock
    climax (`15.7..33.0s`), then returned early to the quiet clean breakdown at `34s` because 60% of the H2
    context window was the quiet breakdown.
  - Fix (root-cause context purity): Anchor Hop 3B directly on `ost04A_h3_2` at `15.72..32.88s` (`17.16s`, `429`
    frames = exact 6 bars of 100% NON-STOP ROARING HEAVY OUTLAW CLIMAX, ending right on the massive beat-40 drum
    crash at `32.864s` BEFORE the 33.6s drum dropout!).

STRICT IDENTITY RULES FOR OST 04A:
  - 100% ZERO BRASS / ZERO HORNS / ZERO TRUMPETS / ZERO BRIGHT FANFARES (100% positive-only guitar-band prompts).
  - 100% ZERO HUMAN VOCALS.

Musical Role of Track 04A Hop 3B (`dur=76.0s` -> `+58.84s` new music, cumulative `~4:30` at climax peak):
  - Act IV (Full Sustained Climax) — Iron Canyon Final Stand Blues-Rock Showdown:
    1. Sustains and escalates the roaring heavy Southern blues-rock band at peak power for ~45-55 seconds:
       pounding twin Marshall/fuzz rhythm guitars, prowling distorted electric bass, crushing live acoustic rock
       drums with thunderous floor-tom fills and crashing dark cymbals.
    2. Launches a soaring, deeply expressive, soul-tearing bent electric guitar & weeping bottleneck steel slide
       climax solo trading licks with the crushing outlaw power riff, driving to a monumental heavy final band
       chord impact ready for Act V's smoky midnight guitar epilogue!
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
H3_DIR = OUT_ROOT / "04_hop3_outlaw_blues_climax"
H3B_DIR = OUT_ROOT / "04b_hop3b_sustained_outlaw_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04A_h3b"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (H3B_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H3A_TOKENS = H3_DIR / "ost04A_h3_2_badlands_blues_finale_cfg152_s10002_tokens.csv"
CTX_START = 15.72  # beat[16] = 15.723s (frame 393)
CTX_END = 32.88    # beat[40] = 32.864s (frame 822 -> 429 frames = 17.16s = exact 6 bars 100% pure heavy climax!)

STYLE_H3B_1 = (
    "Pure instrumental monumental dark gritty space-western southern blues-rock climax showdown game soundtrack, 84 bpm, D# minor, "
    "sustaining full-throttle roaring red-desert outlaw rock band intensity throughout the climax "
    "driven by towering dual fuzz-and-Marshall tube-overdriven rhythm electric guitars hammering heavy D# minor outlaw power riffs, "
    "crushing live acoustic rock drums with thunderous snare cracks, washing dark crash cymbals, and explosive rolling floor-tom fills, "
    "deep growling distorted electric bass, and ominous brooding low cello shadow, "
    "crowned by a blazing raw soul-tearing bent electric guitar and weeping bottleneck steel slide climax solo building to a colossal heavy final band chord impact, "
    "strictly instrumental rock band"
)

STYLE_H3B_2 = (
    "Pure instrumental ferocious heavy brooding badlands southern blues-rock climax finale game OST, 84 bpm, D# minor, "
    "driving forward relentlessly at peak heavy rock band power with snarling twin overdriven southern blues-rock guitars, "
    "massive stomping live acoustic rock drums with dramatic drum turnarounds, and thick growling electric bass, "
    "unleashing an unforgettable soaring weeping steel slide and gritty high-gain blues-rock lead electric guitar climax duel "
    "anchored by dark vintage analog tube saturation and cavernous desert low-end weight, landing on a monumental crushing final guitar and drum crash, "
    "pure instrumental rock band"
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
        (pref_dur, min(dur, pref_dur + 20)),
        (min(dur, pref_dur + 20), min(dur, pref_dur + 40)),
        (min(dur, pref_dur + 40), dur - 0.3),
    ]):
        if b - a > 1.0:
            seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
            arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    sep_dir = H3B_DIR / "demucs_audit" / rid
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

    tmp = H3B_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_12_48s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_42_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "36.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    if dur > 44.0:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "42.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
        "auditionClips": [str(c1)] + ([str(c2)] if dur > 44.0 else []),
    }


def main() -> None:
    for nm, s in [("H3B_1", STYLE_H3B_1), ("H3B_2", STYLE_H3B_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h3a_tok = H3A_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h3a_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track 04A Hop 3A pure climax context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost04A_h3b_1_iron_canyon_sustained_climax_cfg148_s10101", STYLE_H3B_1, 1.48, 10101),
        ("ost04A_h3b_2_badlands_heavy_showdown_cfg152_s10102", STYLE_H3B_2, 1.52, 10102),
    ]:
        print(f"\n=== Generating Track 04A Hop 3B [{rid}] (dur=76s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H3B_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=76.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost04A_h3_2_badlands_blues_finale_cfg152_s10002",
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

    out_json = DATA_DIR / "track04A_hop3b_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
