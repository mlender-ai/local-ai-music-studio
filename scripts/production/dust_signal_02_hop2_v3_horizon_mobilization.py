#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 3 / Hop 2 v3 (Vast Horizon -> Mobilization with ~70% Late-Entry Band).

Anchored strictly on cleaned non-EDM Hop 1 v2 winner:
  `ov02_h1v2_P1_clean_cfg185_s4501` @ `62.08..80.60s` (`18.52s`, 463 frames = exact 10 bars at 129.20 BPM):
    - 62..73s: non-EDM syncopated military/electronic breakbeat + staccato strings + 90s workstation keys + horn stabs
    - 73..80.6s: ethereal cosmic solo woodwind/flute floating over vast interstellar strings

Musical Arc of Hop 2 v3 (`dur=82.0s` -> `+63.48s` new music, cumulative track reaches `~3:05.9`):
  1. Vast Horizon (`~2:02..2:34`):
     - Soaring wide legato high violins & lyrical noble French horn theme (`Motif B/C`)
     - Sparkling cascading concert harp arpeggios, glassy 90s Yamaha/Roland FM digital bells & crisp keyboard plucks
       keeping intricate multi-speed cosmic counterpoint alive (never slow sleepy ambient!)
     - Expressive solo clarinet/woodwinds answering the horns over resonant analog bass pulse
  2. Mobilization (`~2:34..3:06`, ~70% mark — Section 05.F late-entry band!):
     - Aggressive cello & contrabass ostinatos + thunderous low brass (trombones, bass trombone, tuba) + orchestral timpani
     - Expanding 90s digital keyboard & harp counterpoint + complex syncopated breakbeat percussion
     - Late-entry live acoustic rock drums (dynamic snare & tom fills), articulate electric bass, and RESTRAINED warm
       overdriven rhythm electric guitar entering underneath to widen epic scale WITHOUT turning into metal/OST 01!

Anti-EDM & Zero-Vocal Rules:
  - Strictly `lyrics="[instrumental]\n\n[instrumental]\n"` (no `[bridge]` vocal-trigger tag).
  - Proven non-EDM orchestral-workstation-breakbeat vocabulary (zero club/trance/EDM triggers).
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard"
H1_CLEAN_DIR = OUT_ROOT / "02c_stage2_hop1_v2_clean_patch/ov02_h1v2_P1_clean_cfg185_s4501"
H2V3_DIR = OUT_ROOT / "03c_stage3_hop2_v3_horizon_mobilization"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_h2v3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H2V3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_CLEAN_DIR / "ov02_h1v2_P1_clean_cfg185_s4501_tokens.csv"
CTX_START = 62.08  # exact beat 62.090s (frame 1552)
CTX_END = 80.60    # exact beat 80.596s (frame 2015 -> 463 frames = 18.52s)

STYLE_H2V3_A = (
    "pure instrumental cinematic space opera symphonic orchestra and 1990s digital workstation sci-fi military game soundtrack, "
    "129 bpm, D minor with rich heroic modal harmonic progression, "
    "expanding first into a vast sweeping Vast Horizon movement led by soaring legato symphonic violins, noble lyrical French horns, "
    "shimmering cascading concert harp arpeggios, crystalline metallic tubular bells, glassy 90s Roland PCM digital keyboard plucks, "
    "and ethereal solo clarinet woodwinds gliding over deep warm analog synth bass and subtle rhythmic momentum, "
    "then escalating powerfully into an urgent Mobilization crescendo where rapid staccato cello and contrabass ostinatos, "
    "thunderous low brass trombones, tuba, and orchestral timpani surge forward alongside intricate syncopated military breakbeat percussion, "
    "as live acoustic rock drums with crisp tom fills, articulate electric bass guitar, and restrained warm overdriven electric guitar chords "
    "gradually join underneath the massive symphony orchestra and sparkling digital keyboards to widen the epic scale, "
    "wide dynamic concert hall and studio hybrid mix, pure instrumental"
)

STYLE_H2V3_B = (
    "pure instrumental monumental Hans Zimmer cosmic film score fused with 1990s sci-fi strategy workstation synths and symphonic progressive ensemble, "
    "129 bpm, D minor, evolving from mysterious interstellar woodwinds and vast cosmic strings into a breathtaking emotional Vast Horizon theme "
    "played by heroic French horns and sweeping legato orchestral strings while delicate concert harp arpeggios, bright metallic FM digital bells, "
    "and intricate syncopated workstation keyboard counter-melodies sparkle across the stereo field, "
    "then building relentlessly in the second half into a dramatic military Mobilization with driving cello ostinatos, booming low brass trombones, "
    "heroic orchestral trumpets, orchestral timpani, syncopated breakbeat drums, live acoustic rock drum fills, tight electric bass, "
    "and tasteful supporting overdriven rhythm guitar layered subtly beneath the dominant symphony orchestra and retro digital synths, "
    "cohesive evolving arrangement with clear instrument separation, pure instrumental"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n"


def audit_hop2v3(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr[int((pref_dur + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for k, (a, b) in enumerate([
        (pref_dur, pref_dur + 22),
        (pref_dur + 22, pref_dur + 44),
        (pref_dur + 44, dur - 0.5),
    ]):
        seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = H2V3_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    stems_first = {}
    stems_second = {}
    mid_s = pref_dur + (dur - pref_dur) * 0.5
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int((pref_dur + 1) * ssr) : int((dur - 1) * ssr)]
        s1 = sa[int((pref_dur + 1) * ssr) : int(mid_s * ssr)]
        s2 = sa[int(mid_s * ssr) : int((dur - 1) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        stems_first[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(s1 ** 2) + 1e-12))), 2)
        stems_second[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(s2 ** 2) + 1e-12))), 2)

    tmp = H2V3_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_12_54s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_46_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "42.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "46.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
        "demucsFirstHalfHorizonDb": stems_first,
        "demucsSecondHalfMobilizationDb": stems_second,
        "zeroVocalClean": bool(stems["vocals"] < -45.0),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("A", STYLE_H2V3_A), ("B", STYLE_H2V3_B)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h1_tok = H1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Hop 1 clean context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ov02_h2v3_A_horizon_mobilization_cfg170_s3601", STYLE_H2V3_A, 1.70, 3601),
        ("ov02_h2v3_B_cosmic_mobilization_cfg180_s3602", STYLE_H2V3_B, 1.80, 3602),
    ]:
        print(f"\n=== Generating OST 02 Hop 2 v3 [{rid}] (cfg={cfg}, seed={seed}, dur=82s) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H2V3_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=82.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ov02_h1v2_P1_clean_cfg185_s4501",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        rep = audit_hop2v3(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | "
            f"1stHalf={rep['demucsFirstHalfHorizonDb']} | 2ndHalf={rep['demucsSecondHalfMobilizationDb']} | "
            f"zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage3_hop2_v3_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
