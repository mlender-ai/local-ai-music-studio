#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 3 / Hop 2 v2 (Symphonic Vast Horizon -> Mobilization, ZERO EDM).

Root-Cause Fix from Hop 2a (A/B):
  - Hop 1 B shifted into a 4-on-the-floor trance beat at `51.8s` and pure synth arp at `68s`, causing Hop 2a (anchored
    at `58.36..76.64s`) to continue into Euro-Trance EDM (violating Section 12).
  - Fix: Slice Hop 1 B cleanly at `51.34s` (BEFORE the 51.8s club beat!), anchoring Hop 2 v2 strictly on `32.58..51.34s`
    (pure symphonic orchestra + 90s FM digital workstation keyboard counterpoint, ZERO 4-on-the-floor EDM tokens!),
    and steer strictly with cinematic film-score orchestral + concert harp + French horn + timpani/syncopated hybrid
    percussion language (zero EDM/club vocabulary!).

Generates 2 candidates (`dur=86s` -> ~67.2s NEW music -> song reaches ~2:54):
  1. `1:46-2:22` (Unknown Sector Finish -> Vast Horizon): shimmering concert harp arpeggios, crystalline digital bells,
     clarinet/woodwinds, sweeping legato high symphonic strings, and broad noble French horn melody floating over
     vast interstellar space and subtle rhythmic cello ostinato.
  2. `2:22-2:54` (Mobilization — ~70% mark!): thunderous low orchestral brass (trombones, tuba), urgent staccato cello
     ostinatos, orchestral timpani, crisp syncopated sci-fi percussion, and late-entry live acoustic rock drums,
     articulate electric bass, and restrained overdriven electric guitar rising organically into the grand climax!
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
H1_DIR = OUT_ROOT / "02_stage2_hop1_unknown_sector"
H2_DIR = OUT_ROOT / "03_stage3_hop2_horizon_mobilization"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_h2"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_DIR / "ov02_h1_B_unknown_sector_cfg175_s2302_tokens.csv"
CTX_START = 32.58
CTX_END = 51.34  # Strictly BEFORE 51.8s club beat -> 0% EDM contamination!

STYLE_HOP2_V2 = (
    "pure instrumental monumental cinematic film score and symphonic sci-fi space opera game soundtrack, "
    "Hans Zimmer and classic symphonic orchestral storytelling with retro 1990s digital workstation accents, "
    "129 bpm, D minor with rich cinematic modal modulations, organic driving 4/4 orchestral momentum, "
    "resolving the intricate 90s digital keyboard counterpoint smoothly into a breathtaking Vast Horizon orchestral centerpiece: "
    "cascading concert harp arpeggios, shimmering metallic digital bells, expressive clarinet and woodwinds, "
    "wide soaring legato symphonic violins, and a grand, lyrical, deeply emotional French horn main theme floating across vast cosmic space "
    "underpinned by warm low strings, subtle rhythmic cello ostinato, and distant cinematic timpani, "
    "then escalating powerfully in the second half into a dramatic Mobilization military surge: "
    "aggressive staccato cello and contrabass ostinatos, thunderous low orchestral brass trombones and tuba, roaring heroic French horns, "
    "intricate syncopated hybrid sci-fi percussion and timpani rolls, crisp 90s FM synth pulses, "
    "gradually joined by live acoustic rock drums with powerful tom fills, articulate electric bass, and restrained overdriven rhythm electric guitar "
    "widening the symphonic scale toward an overwhelming space opera climax, rich dynamic orchestral studio production, pure instrumental"
)

LYRICS_PURE_INST = """[bridge]

[instrumental]

[instrumental]
"""


def audit_hop2(wav_path: Path, rid: str, pref_dur: float) -> dict:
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

    sep_dir = H2_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int((pref_dur + 1) * ssr) : int((dur - 1) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    tmp = H2_DIR / f"_tmp_{rid}.wav"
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
        "zeroVocalClean": bool(stems["vocals"] < -45.0),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_HOP2_V2)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], ph

    h1_tok = H1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Hop 1 B pre-EDM context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, cfg, seed in [
        ("ov02_h2_C_symph_horizon_mob_cfg165_s2403", 1.65, 2403),
        ("ov02_h2_D_symph_horizon_mob_cfg180_s2404", 1.80, 2404),
    ]:
        print(f"\n=== Generating OST 02 Hop 2 v2 [{rid}] (cfg={cfg}, seed={seed}, dur=86s) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H2_DIR,
            run_id=rid,
            style=STYLE_HOP2_V2,
            lyrics=LYRICS_PURE_INST,
            abc="",
            cot="full",
            duration_sec=86.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ov02_h1_B_unknown_sector_cfg175_s2302",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        rep = audit_hop2(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage3_hop2_candidates_v2.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
