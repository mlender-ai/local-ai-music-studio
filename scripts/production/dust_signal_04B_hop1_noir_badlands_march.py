#!/usr/bin/env python3
"""DUST SIGNAL OST 04B (Track B — 'Dust Bowl Gunslinger', Dark Cinematic Noir Southern Blues-Rock — Zero Brass) — Stage 2 / Hop 1.

Anchored on USER-APPROVED Stage 1 Candidate B:
  `ost04_s1_D3_dust_bowl_gunslinger_Csm_cfg150_s9703` (`83.35 BPM`, actual tonal center `D# minor`,
  `vocals=-82.22 dB`, 100% zero brass!).
  Exact 6-bar context slice: `40.96..58.32s` (`17.36s`, `434` frames) capturing the thunderous gunslinger
  stomp/clap percussion build AND the heavy gritty Southern-rock band detonation at 0:54!

STRICT IDENTITY RULES FOR OST 04B (KEPT DISTINCT FROM OST 04A):
  - 100% ZERO BRASS / ZERO HORNS / ZERO TRUMPETS / ZERO BRIGHT FANFARES (positive-only prompts!).
  - Track 04A = raw, swaggering, gritty dual-guitar bar-band Southern blues-rock.
  - Track 04B = cinematic, brooding, crushing half-time **Space-Western Noir** Southern blues-rock: cavernous desert
    sub-bass, thunderous gunslinger stomp & war-tom percussion, melancholic weeping pedal-steel slide guitar, snarling
    fuzz-overdriven doom-western guitar riffs, and solemn dark low orchestral cello / brooding low strings shadow!

Musical Role of Track 04B Hop 1 (`dur=96.0s` -> `+78.64s` new music, cumulative `~2:15` of a `5:15-5:35` suite):
  - Act II — Crushing Half-Time Desert Noir March & Weeping Gunslinger Slide:
    1. Explodes directly from D3's 0:54 heavy drop into a relentless, brooding half-time dark outlaw Southern-rock march.
    2. Pairs heavy snarling fuzz-overdriven outlaw guitars & deep resonant electric bass with solemn brooding low
       orchestral cello ostinatos and cavernous desert atmosphere.
    3. Weaves haunting, weeping pedal-steel slide and raw dark blues-rock lead phrases over thunderous live rock drums
       and heavy gunslinger stomp grooves.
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

S1_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Stage1_Candidates/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Track04B_Full_OST"
H1_DIR = OUT_ROOT / "02_hop1_noir_badlands_march"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04B_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

D3_TOKENS = S1_DIR / "ost04_s1_D3_dust_bowl_gunslinger_Csm_cfg150_s9703_tokens.csv"
CTX_START = 40.96  # beat[102] = 40.960s (frame 1024)
CTX_END = 58.32    # beat[150] = 58.325s (frame 1458 -> 434 frames = 17.36s = exact 6 bars!)

STYLE_H1_1 = (
    "Pure instrumental cinematic dark space-western noir southern blues-rock game soundtrack, 84 bpm, D# minor, "
    "exploding out of the thunderous gunslinger stomp into a crushing brooding half-time desert outlaw rock march, "
    "featuring heavy snarling warm fuzz-overdriven electric guitar riffs, deep growling electric bass, "
    "massive stomping live acoustic rock drums with cavernous snare, deep floor toms, and heavy cinematic percussion hits, "
    "woven with mournful weeping pedal-steel slide guitar melodies and dark solemn brooding low orchestral cello ostinatos "
    "over a vast dark red-desert analog sub-drone, raw melancholic western noir intensity, strictly instrumental"
)

STYLE_H1_2 = (
    "Pure instrumental dark brooding desert frontier progressive southern blues-rock sci-fi OST, 84 bpm, D# minor, "
    "surging powerfully from the heavy gunslinger drum drop with slow crushing distorted outlaw guitar power chords, "
    "gritty dark baritone electric guitar phrases, prowling deep bass, and thunderous stomping live rock drums, "
    "layered with dark intense low cello and deep brooding strings answering a raw weeping bottleneck steel slide guitar solo, "
    "building sinister atmospheric badlands tension with warm analog tube grit and vast desert space, pure instrumental"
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

    sep_dir = H1_DIR / "demucs_audit" / rid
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

    tmp = H1_DIR / f"_tmp_{rid}.wav"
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
    for nm, s in [("H1_1", STYLE_H1_1), ("H1_2", STYLE_H1_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    d3_tok = D3_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        d3_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track 04B Stage1 D3 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost04B_h1_1_noir_badlands_march_cfg148_s9901", STYLE_H1_1, 1.48, 9901),
        ("ost04B_h1_2_gunslinger_cello_fuzz_cfg152_s9902", STYLE_H1_2, 1.52, 9902),
    ]:
        print(f"\n=== Generating Track 04B Hop 1 [{rid}] (dur=96s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H1_DIR,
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
            parent_run_id="ost04_s1_D3_dust_bowl_gunslinger_Csm_cfg150_s9703",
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

    out_json = DATA_DIR / "track04B_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
