#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 2 / Hop 1 v2 (Anti-EDM Fix: Orchestral Breakbeat, Harp, FM Bells & Horns).

Root-Cause Diagnosis from Hop 1a / Hop 2a-b:
  - In `ov02_s1_F`, a 129 BPM 4-on-the-floor pulse began at `61s`, which snowballed into full Euro-trance supersaw club music
    throughout Hop 1 B (`38..78s`) and Hop 2 (`A/B/C/D`).
  - Fix: Branch strictly BEFORE `61s` (`ov02_s1_F @ 41.80..60.32s` = 18.52s of 100% pure urgent 16th-note cello ostinato +
    roaring heroic French horns & low brass — ZERO 4-on-the-floor kick, ZERO supersaw!).
  - Replace trance-triggering terms with authentic film-score & 90s sci-fi orchestral-electronic breakbeat anchors:
    syncopated industrial breakbeat drums, orchestral timpani, glassy Yamaha DX7 FM bells, celesta, cascading concert harp
    arpeggios, clarinet & oboe woodwinds, majestic French horns, low brass trombones, and sweeping legato symphonic strings!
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
S1_DIR = OUT_ROOT / "01_stage1_foundation"
H1V2_DIR = OUT_ROOT / "02b_stage2_hop1_v2_breakbeat_orch"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_h1v2"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H1V2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

S1_TOKENS = S1_DIR / "ov02_s1_F_workstation_symphonic_prog_cfg175_s2203_tokens.csv"
CTX_START = 41.80
CTX_END = 60.32  # Strictly BEFORE 61s! 100% pure cello ostinato + roaring French horns & brass!

STYLE_H1V2_C = (
    "pure instrumental cinematic sci-fi film score and symphonic space opera game soundtrack with intricate 1990s digital workstation counterpoint, "
    "129 bpm, D minor with mysterious cinematic modal shifts, complex syncopated orchestral breakbeat percussion and thunderous timpani, "
    "continuing the roaring heroic French horn theme and urgent staccato cello ostinato as syncopated industrial breakbeat drums, "
    "crisp offbeat snare accents, rhythmic metallic percussion, and pulsing analog bass lock in beneath the full symphony orchestra, "
    "introducing sparkling glassy Yamaha DX7 FM digital bells, celesta, cascading concert harp arpeggios, and short crisp keyboard plucks "
    "conversing intricately with expressive clarinet, oboe woodwinds, sweeping legato violins, and warm orchestral brass trombones, "
    "evolving in the second half into a mysterious interstellar Unknown Sector texture where concert harp arpeggios, glassy FM bells, "
    "woodwinds, and urgent cello ostinatos weave over syncopated futuristic percussion, Hans Zimmer cinematic orchestral depth, pure instrumental"
)

STYLE_H1V2_D = (
    "pure instrumental monumental hybrid symphonic orchestra and 1990s sci-fi strategy soundtrack, "
    "129 bpm, D minor, driving syncopated military breakbeat percussion, orchestral timpani, taiko low drums, and crisp metallic hi-hat patterns, "
    "heroic noble French horns, orchestral trumpets, and low brass trombones trading majestic space-fleet themes with soaring legato symphonic strings "
    "and rapid staccato cello and contrabass ostinatos, "
    "woven richly with intricate 90s Roland PCM digital keyboard motifs, shimmering metallic tubular bells, resonant analog synth bass pulses, "
    "flowing delicate concert harp arpeggios, and mysterious solo clarinet counter-melodies across vast cosmic space, "
    "shifting smoothly into an atmospheric high-tension Unknown Sector interplay of harp, digital bells, woodwinds, and cello pulse, "
    "wide dynamic concert hall and studio hybrid production, pure instrumental"
)

LYRICS_PURE_INST = """[instrumental]

[bridge]

[instrumental]
"""


def audit_hop1v2(wav_path: Path, rid: str, pref_dur: float) -> dict:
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
        (pref_dur, pref_dur + 20),
        (pref_dur + 20, pref_dur + 42),
        (pref_dur + 42, dur - 0.5),
    ]):
        seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = H1V2_DIR / "demucs_audit" / rid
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

    tmp = H1V2_DIR / f"_tmp_{rid}.wav"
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
    for nm, s in [("C", STYLE_H1V2_C), ("D", STYLE_H1V2_D)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    s1_tok = S1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Stage 1 F pre-EDM context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ov02_h1v2_C_symph_breakbeat_harp_cfg165_s2501", STYLE_H1V2_C, 1.65, 2501),
        ("ov02_h1v2_D_scifi_workstation_orch_cfg180_s2502", STYLE_H1V2_D, 1.80, 2502),
    ]:
        print(f"\n=== Generating OST 02 Hop 1 v2 [{rid}] (cfg={cfg}, seed={seed}, dur=82s) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H1V2_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_PURE_INST,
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
            parent_run_id="ov02_s1_F_workstation_symphonic_prog_cfg175_s2203",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        rep = audit_hop1v2(Path(art.wav_path), rid, pref_dur)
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

    out_json = DATA_DIR / "stage2_hop1_v2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
