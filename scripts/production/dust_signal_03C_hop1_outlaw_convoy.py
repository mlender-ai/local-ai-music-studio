#!/usr/bin/env python3
"""DUST SIGNAL OST 03C (Track C — Outlaw Convoy Badlands Blues-Rock & Dark Military Brass) — Stage 2 / Hop 1.

Anchored on USER-SELECTED Stage 1 Candidate C:
  `ost03_s1_C1_outlaw_convoy_rock_strings_Gm_cfg150_s8103` (actual self-ABC key: `D# minor`, `89.10 BPM`, `vocals=-89.17 dB`).
  Exact 8-bar context slice: `36.80..58.16s` (`21.36s`, `534` frames) covering the booming swell into the swaggering
  filthy southern-rock guitar riff and heavy stomping live rock drums!

Kept musically DISTINCT from Track A (`OST 03A`):
  - Track A = starry space-western clean arpeggio + heroic bright symphonic anthem.
  - Track C = gritty outlaw convoy badlands blues-rock + weeping steel slide guitar + dark prowling low military brass
    (trombones, menacing low French horns, cello tension) + filthy crunching southern-rock band pocket!

Musical Role of Track C Hop 1 (`dur=96.0s` -> `+74.64s` new music, cumulative `~2:12` of a `5:15-5:45` suite):
  - Act II — Outlaw Convoy Roll-Out:
    1. Locks directly onto C1's swaggering stomping southern-rock groove and pushes it forward with gritty tube-amp
       blues-rock rhythm riffs, fat prowling electric bass, and heavy live rock drums with crisp snare backbeats.
    2. Introduces dark commanding low military brass stabs (low trombones, ominous French horns) answering expressive
       weeping steel slide guitar and raw bent western electric guitar licks.
    3. Evolves through a gritty convoy riff turnaround and rising brass-and-guitar momentum for Hop 2's canyon ambush!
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

S1_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03/Stage1_Candidates/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03/TrackC_Full_OST"
H1_DIR = OUT_ROOT / "02_hop1_outlaw_convoy"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03C_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

C1_TOKENS = S1_DIR / "ost03_s1_C1_outlaw_convoy_rock_strings_Gm_cfg150_s8103_tokens.csv"
CTX_START = 36.80  # beat[99] = 36.800s (frame 920)
CTX_END = 58.16    # beat[163] = 58.155s (frame 1454 -> 534 frames = 21.36s = exact 8 bars!)

STYLE_H1_1 = (
    "Pure instrumental gritty space-western outlaw blues-rock and dark military brass game soundtrack, 90 bpm, D# minor, "
    "driving forward from the heavy stomping southern-rock guitar riff into a swaggering badlands armored convoy groove, "
    "featuring filthy warm tube-overdriven rhythm electric guitars, prowling gritty electric bass, and massive live acoustic rock drums with heavy snare backbeats and tom fills, "
    "trading menacing call-and-response between weeping blues-western steel slide guitar leads and dark commanding low military brass trombones and brooding French horns, "
    "supported by tense low orchestral cello accents and dusty analog desert textures, "
    "continuously evolving dirty frontier band interplay with raw human pocket, strictly instrumental"
)

STYLE_H1_2 = (
    "Pure instrumental dusty outlaw frontier progressive blues-rock and dark symphonic brass sci-fi game OST, 90 bpm, D# minor, "
    "expanding the gritty southern-rock convoy riff with heavy crunching dual overdriven electric guitars, snarling slide guitar bends, "
    "deep growling electric bass, and thunderous swinging live rock drums with punchy kick and crisp ride cymbal groove, "
    "punctuated by bold dark low brass horn stabs, brooding bass trombones, and gritty low string ostinatos, "
    "developing through dynamic riff variations and expressive blues-western guitar solos over tight live band chemistry, pure instrumental"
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
        (pref_dur, pref_dur + 24),
        (pref_dur + 24, pref_dur + 50),
        (pref_dur + 50, dur - 0.5),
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
    c1 = AUD_DIR / f"{rid}_p1_15_62s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_54_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "15.0", "-t", "47.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "54.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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

    c1_tok = C1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        c1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track C Stage1 C1 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost03C_h1_1_outlaw_convoy_blues_brass_cfg148_s9201", STYLE_H1_1, 1.48, 9201),
        ("ost03C_h1_2_badlands_slide_rock_brass_cfg152_s9202", STYLE_H1_2, 1.52, 9202),
    ]:
        print(f"\n=== Generating Track C Hop 1 [{rid}] (dur=96s, cfg={cfg}, seed={seed}) ===", flush=True)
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
            parent_run_id="ost03_s1_C1_outlaw_convoy_rock_strings_Gm_cfg150_s8103",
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

    out_json = DATA_DIR / "trackC_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
