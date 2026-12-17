#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' (Rev3 Candidate B Expansion) — Stage 4 / Hop 3.

Anchored STRICTLY PRE-VOCAL on ear-approved Hop 2 winner:
  `ov02_rev3B_h2_B_dark_interlude_march_cfg165_s7402` (`120.0 BPM`, `D# minor`):
    - Verified via per-second CPU Demucs vocal RMS: `20..63s` is `-78..-80 dB` (vocals enter at `63.0s`).
    - Exact 10-bar downbeat context slice: `41.48..61.48s` (`20.00s`, `500` frames, ending 1.52s BEFORE `63.0s` vocal!).
    - Includes driving industrial breakbeat (`41.5..47.5s`), stop-time 90s digital FM keyboard solo (`47.5..51.5s`),
      and full heavy breakbeat + keyboard drop (`51.5..61.5s`) — 100% zero vocal!

Musical Role of Hop 3 (`dur=92.0s` -> `+72.0s` new music, cumulative track reaches `~3:54`):
  - Section 11 Steps 4-6 & Section 05.F (~70% mark Late-Entry Rock Band + Brass/Keyboard Climax):
    1. First ~20s (`2:42..3:02`, 64..71%): Dark mysterious outer-space tension pocket featuring cold metallic digital
       harp-like FM synth plucks, vast dark cosmic sub-bass space, and deep dark French horn & low brass military calls
       pulsing over syncopated dark electronic percussion.
    2. Final ~52s (`3:02..3:54`, 71..92%): Monumental 'Orbital Vanguard' climax where late-entry live acoustic rock drums
       (punchy snare, dynamic tom fills, crashes), articulate electric bass, and restrained dark overdriven electric guitar
       lock onto the 120 BPM D# minor industrial groove, uniting underneath thunderous dark French horns, trombones,
       trumpets, urgent low cello staccato ostinato, and prominent sharp 1990s digital synthesizer keyboard riffs!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3B_Full_OST"
H2_DIR = OUT_ROOT / "03_hop2_mystery_and_advance"
H3_DIR = OUT_ROOT / "04_hop3_advance_and_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev3B_h3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_DIR / "ov02_rev3B_h2_B_dark_interlude_march_cfg165_s7402_tokens.csv"
CTX_START = 41.48  # Exact bar-1 downbeat beat[82]=41.472s (frame 1037)
CTX_END = 61.48    # Exact bar-1 downbeat beat[122]=61.472s (frame 1537 -> 500 frames = 20.00s = 10 bars, 1.52s before vocal!)

STYLE_H3_A = (
    "Pure instrumental dark hollow deep-space 1990s sci-fi real-time strategy game soundtrack, 120 bpm, D# minor, "
    "developing directly out of the gritty syncopated industrial electronic breakbeat, dark analog synth bass, and sharp 90s digital keyboard lead, "
    "opening into a mysterious dark outer-space military advance with crystalline metallic digital harp-like FM synth plucks, "
    "cold resonant electronic sequences, vast dark sub-bass atmosphere, and commanding deep French horn and low trombone calls, "
    "then surging powerfully into a monumental orbital fleet climax where live acoustic rock drums with punchy snare, tom fills, and crash cymbals, "
    "articulate electric bass, and restrained dark overdriven electric guitar join underneath thunderous dark French horns, trumpets, trombones, "
    "driving low cello staccato ostinato, and prominent sharp Roland and Yamaha digital synthesizer keyboard riffs interlocking across vast dark space, "
    "crisp high-impact game soundtrack studio mix"
)

STYLE_H3_B = (
    "Pure instrumental dark cinematic 1990s sci-fi military strategy game soundtrack, 120 bpm, D# minor, "
    "carrying forward the syncopated 90s industrial electronic drums, dark moving synth bass, and sharp metallic FM keyboard motif, "
    "building massive orbital war tension through icy digital harp-style synth arpeggios, ominous low brass swells, and urgent low cello ostinato, "
    "before exploding into a grand dark space-opera climax uniting live human rock drums with powerful fills, electric bass, and tight dark overdriven rhythm guitar "
    "alongside heroic dark French horns, bold orchestral brass fanfares, intricate 1990s electronic keyboard countermelodies, and punchy electronic percussion, "
    "tight dark studio production with wide cosmic depth"
)

STYLE_H3_C = (
    "Pure instrumental dark futuristic 1990s sci-fi RTS game battle soundtrack, 120 bpm, D# minor, "
    "evolving seamlessly from the tight industrial electronic breakbeat and sharp digital keyboard riff into a tense dark cosmic buildup "
    "with crisp metallic FM digital plucks, dark analog synth pulses, deep pulsing bass, and brooding low French horns, "
    "culminating in an authoritative military climax blending live acoustic rock drum kit fills, punchy electric bass, and disciplined overdriven electric guitar "
    "with massive dark brass sections, driving low strings ostinato, and gleaming sharp 90s digital synthesizer leads, "
    "clean professional instrumental game OST master"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n\n[instrumental]\n"


def audit_hop3(wav_path: Path, rid: str, pref_dur: float) -> dict:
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
        (pref_dur, pref_dur + 22),
        (pref_dur + 22, pref_dur + 48),
        (pref_dur + 48, dur - 0.5),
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
    stem_arcs = {}
    vocal_first_sec = None
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int((pref_dur + 1) * ssr) : int((dur - 1) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st in ("guitar", "drums", "other", "vocals"):
            s_early = sa[int(pref_dur * ssr) : int((pref_dur + 24) * ssr)]
            s_late = sa[int((pref_dur + 24) * ssr) : int((dur - 1) * ssr)]
            stem_arcs[st] = {
                "early_20_44s": round(20.0 * np.log10(float(np.sqrt(np.mean(s_early ** 2) + 1e-12))), 2),
                "late_44_end": round(20.0 * np.log10(float(np.sqrt(np.mean(s_late ** 2) + 1e-12))), 2),
            }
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
        "stemEarlyVsLateDb": stem_arcs,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems["vocals"] < -45.0 and vocal_first_sec is None),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("A", STYLE_H3_A), ("B", STYLE_H3_B), ("C", STYLE_H3_C)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h2_tok = H2_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h2_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Hop 2 B pre-vocal context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ov02_rev3B_h3_A_advance_band_brass_cfg155_s7501", STYLE_H3_A, 1.55, 7501),
        ("ov02_rev3B_h3_B_space_war_climax_cfg160_s7502", STYLE_H3_B, 1.60, 7502),
        ("ov02_rev3B_h3_C_orbital_assault_cfg150_s7503", STYLE_H3_C, 1.50, 7503),
    ]:
        print(f"\n=== Generating Rev3B Hop 3 [{rid}] (dur=92s, cfg={cfg}, seed={seed}) ===", flush=True)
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
            parent_run_id="ov02_rev3B_h2_B_dark_interlude_march_cfg165_s7402",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        rep = audit_hop3(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | "
            f"earlyVsLate={rep['stemEarlyVsLateDb']} | voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "rev3B_hop3_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
