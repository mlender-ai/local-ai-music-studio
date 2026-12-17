#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' (Rev3 Candidate B Expansion) — Stage 4 / Hop 3 v2.

Root-Cause Fix after Hop 3 v1 audit (Phase 08 Section 07):
  - Hop 3 v1 (20s dry breakbeat context + 'Roland/Yamaha keyboard riffs' + 'mysterious space-opera') drifted into
    90s Eurodance/house (H3_A @ 58s, H3_C @ 42s) or Middle-Eastern exotic scales (H3_B @ 37s).
  - Fix 1 (Reduced Context Inertia): Trim h2_B pre-vocal context to 12.00s (`49.48..61.48s`, 300 frames: final bar of
    the stop-time sharp 90s digital keyboard solo + full 5-bar heavy breakbeat drop & clean resolution 1.52s before vocal).
    Locks exact 120 BPM D# minor groove while allowing full expansion into dark orchestral brass & late-entry rock band!
  - Fix 2 (Zero Eurodance / Zero Exotic Vocabulary): Explicitly ground the style in dark industrial progressive rock +
    dark symphonic sci-fi military game soundtrack (proven in B2, h1_A, and Frontier Command), removing club-dance and
    exotic-scale prompt triggers.
  - Fix 3 (Lower CFG 1.45..1.55): Keeps instrumental cohesion and suppresses late vocal hallucination.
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
H3_DIR = OUT_ROOT / "04_hop3_advance_and_climax_v2"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev3B_h3_v2"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_DIR / "ov02_rev3B_h2_B_dark_interlude_march_cfg165_s7402_tokens.csv"
CTX_START = 49.48  # Frame 1237 (final bar of stop-time 90s keyboard solo + full heavy breakbeat drop)
CTX_END = 61.48    # Frame 1537 -> 300 frames = 12.00s exact, ending on bar-1 downbeat 1.52s before vocal!

STYLE_V2_A = (
    "Pure instrumental dark industrial progressive rock and symphonic sci-fi military game soundtrack, 120 bpm, D# minor, "
    "expanding directly from the gritty syncopated industrial breakbeat and cold metallic synthesizer motif into vast dark hollow outer-space orchestral power, "
    "introducing massive deep French horns, heavy low trombones, dark brooding brass chords, and urgent driving cello ostinato "
    "surging over deep dark analog synth bass and icy cold metallic synth arpeggios, "
    "building powerfully into a monumental dark sci-fi orbital battle climax where live acoustic rock drums with booming tom fills and wide crash cymbals, "
    "gritty electric bass, and dark palm-muted and sustained overdriven electric guitar lock tightly underneath thunderous low orchestral brass, "
    "brooding dark analog synths, and sharp cold electronic synthesizer lead themes, "
    "heavy dark cinematic sci-fi soundtrack production, cold vast cosmic atmosphere"
)

STYLE_V2_B = (
    "Pure instrumental dark hollow deep-space sci-fi military strategy soundtrack fusing industrial electronica, symphonic brass, and progressive rock, 120 bpm, D# minor, "
    "carrying forward the punchy dark syncopated industrial beat and cold digital synth motif while opening into vast dark outer-space depth "
    "with ominous low synthetic brass swells, deep resonant French horn motifs, dark low cello staccato ostinato, and cold glassy synth plucks, "
    "escalating steadily into an authoritative heavy dark space-war climax combining live human rock drum kit fills and crashes, solid electric bass, "
    "and disciplined dark overdriven rhythm electric guitar with commanding dark orchestral brass sections, deep sub-bass synths, "
    "and cold aggressive dark synthesizer countermelodies, heavy dark wide studio mix"
)

STYLE_V2_C = (
    "Pure instrumental dark futuristic industrial symphonic rock and sci-fi war game OST, 120 bpm, D# minor, "
    "evolving seamlessly out of the dark syncopated electronic drum break and metallic synth lead into a tense vast dark space mobilization "
    "driven by deep pulsing analog synth bass, cold metallic synth pulses, menacing low brass trombones and French horns, and intense low strings ostinato, "
    "unleashing a massive dark cinematic climax where live acoustic rock drums, articulate electric bass, and gritty restrained overdriven electric guitar "
    "unite underneath thunderous dark brass chords, vast dark space synth pads, and prominent sharp dark electronic keyboard themes, "
    "dark powerful studio game soundtrack master"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n"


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
        (pref_dur, pref_dur + 24),
        (pref_dur + 24, pref_dur + 50),
        (pref_dur + 50, dur - 0.5),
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
            s_early = sa[int(pref_dur * ssr) : int((pref_dur + 26) * ssr)]
            s_late = sa[int((pref_dur + 26) * ssr) : int((dur - 1) * ssr)]
            stem_arcs[st] = {
                "early_12_38s": round(20.0 * np.log10(float(np.sqrt(np.mean(s_early ** 2) + 1e-12))), 2),
                "late_38_end": round(20.0 * np.log10(float(np.sqrt(np.mean(s_late ** 2) + 1e-12))), 2),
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
    c1 = AUD_DIR / f"{rid}_p1_06_50s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_44_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "6.0", "-t", "44.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "44.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
    for nm, s in [("V2_A", STYLE_V2_A), ("V2_B", STYLE_V2_B), ("V2_C", STYLE_V2_C)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h2_tok = H2_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h2_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Hop 2 B 12s pre-vocal context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ov02_rev3B_h3v2_A_dark_ind_symph_rock_cfg150_s7601", STYLE_V2_A, 1.50, 7601),
        ("ov02_rev3B_h3v2_B_space_brass_rock_cfg145_s7602", STYLE_V2_B, 1.45, 7602),
        ("ov02_rev3B_h3v2_C_orbital_war_climax_cfg155_s7603", STYLE_V2_C, 1.55, 7603),
    ]:
        print(f"\n=== Generating Rev3B Hop 3 v2 [{rid}] (dur=86s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H3_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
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

    out_json = DATA_DIR / "rev3B_hop3_v2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
