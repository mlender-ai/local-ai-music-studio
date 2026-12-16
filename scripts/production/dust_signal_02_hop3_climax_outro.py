#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 4 / Hop 3 (Orbital Vanguard Grand Climax -> Next Frontier Bookend Outro).

Anchored strictly on cleaned Hop 2 v3 winner:
  `ov02_h2v3_P1_clean_cfg185_s5601` @ `62.36..80.60s` (`18.24s`, 456 frames):
    - Pure spiraling climbing 16th-note staccato strings & digital synth Mobilization build (`vocals = -86.21 dB`, ZERO EDM!).

Musical Arc of Hop 3 (`dur=94.0s` -> `+75.76s` new music, cumulative track reaches `~4:20.2`!):
  1. Orbital Vanguard Grand Climax (`~3:04..3:56`, ~70%-90% mark of full OST):
     - Explodes out of the climbing Mobilization ostinato with thunderous timpani + live acoustic rock drum fills!
     - Unites ALL THREE MOTIFS in rich symphonic counterpoint (NOT unison wall-of-sound!):
         * Motif B (Vanguard): Heroic French horns, orchestral trumpets, and low brass trombones expanding the main theme
         * Motif C (Horizon): Sweeping high legato violins in independent counter-melody + shimmering concert harp arpeggios
         * Motif A (Signal): Crisp 1990s Roland/Yamaha FM digital keyboard motifs & metallic tubular bells sparkling beneath
     - Late-Entry Rock Band Session (Section 05.F, ~70% mark!):
         * Live acoustic rock drums (punchy acoustic snare, dynamic tom fills, crashes) merged with syncopated military breakbeat
         * Articulate electric bass locking with driving cello ostinatos
         * Restrained warm overdriven electric guitar supporting chords & soaring counter-phrases WITHOUT becoming heavy metal!
  2. Next Frontier Bookend Outro (`~3:56..4:20`):
     - Gradually reduces brass & rock band density into sparkling concert harp arpeggios, crystalline digital bells,
       and vast cosmic analog synth pad + sustained D-minor strings mirroring 0:00-0:16 for seamless in-game loop wrap!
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
H2_CLEAN_DIR = OUT_ROOT / "03d_stage3_hop2_v3_clean_patch/ov02_h2v3_P1_clean_cfg185_s5601"
H3_DIR = OUT_ROOT / "04_stage4_hop3_climax_outro"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_h3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_CLEAN_DIR / "ov02_h2v3_P1_clean_cfg185_s5601_tokens.csv"
CTX_START = 62.36  # exact beat 62.369s (frame 1559)
CTX_END = 80.60    # frame 2015 -> 456 frames = 18.24s

STYLE_H3_A = (
    "pure instrumental monumental cinematic space opera symphonic orchestra, 1990s digital workstation synths, and late-entry progressive rock ensemble, "
    "129 bpm, D minor, erupting directly out of the climbing 16th-note string ostinato with thunderous orchestral timpani and live acoustic rock drum tom fills "
    "into the grand heroic Orbital Vanguard climax, "
    "where majestic French horns, triumphant orchestral trumpets, and booming low brass trombones proclaim an expansive noble main theme, "
    "soaring high legato symphonic violins weave an independent counter-melody over urgent driving cello ostinatos, "
    "sparkling concert harp arpeggios and crisp 90s Roland PCM digital keyboard motifs with metallic tubular bells dance vibrantly underneath, "
    "and a powerful live rock band of dynamic acoustic drums, crisp snare, crashing cymbals, articulate electric bass guitar, and restrained warm overdriven electric guitar chords "
    "joins organically beneath the dominant symphony orchestra and retro digital synths to elevate the vast cosmic war scale, "
    "then gradually tapering down in the final twenty seconds as brass and drums recede into shimmering concert harp arpeggios, crystalline digital bells, "
    "and a warm sustained D minor cosmic analog pad and strings resolving peacefully back toward the frontier, pure instrumental"
)

STYLE_H3_B = (
    "pure instrumental epic Hans Zimmer cosmic space fleet finale fused with 1990s sci-fi strategy workstation keyboards and symphonic progressive rock band, "
    "129 bpm, D minor, launching from the urgent spiraling staccato strings into a breathtaking multi-layered Orbital Vanguard climax, "
    "featuring heroic French horns, orchestral trumpets, trombones, and deep tuba trading majestic phrases with sweeping legato violins and rapid cello ostinatos, "
    "intertwined with sparkling cascading concert harp arpeggios, glassy Yamaha FM digital bells, syncopated workstation keyboard counter-rhythms, "
    "powerful live acoustic rock drums with expressive tom fills, punchy electric bass, and melodic supporting overdriven electric guitar layered smoothly "
    "without overpowering the brass and synthesizers, "
    "building to one crowning symphonic peak before peacefully unwinding in the final bars into ethereal sustained strings, delicate concert harp arpeggios, "
    "and vast interstellar analog synth pad in D minor for a seamless soundtrack resolution, wide dynamic studio mix, pure instrumental"
)


def audit_hop3(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr[int((pref_dur + 2) * sr) : int((dur - 4) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for k, (a, b) in enumerate([
        (pref_dur, pref_dur + 25),
        (pref_dur + 25, pref_dur + 52),
        (pref_dur + 52, dur - 0.5),
    ]):
        seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )
    tail_rms = round(
        20.0 * np.log10(float(np.sqrt(np.mean(arr[max(0, len(arr) - int(8 * sr)) :] ** 2) + 1e-12))), 2
    )

    sep_dir = H3_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    stems_climax = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int((pref_dur + 1) * ssr) : int((dur - 1) * ssr)]
        sc = sa[int((pref_dur + 2) * ssr) : int(min(dur - 2, pref_dur + 52) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        stems_climax[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sc ** 2) + 1e-12))), 2)

    tmp = H3_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_12_54s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_48_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "42.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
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
        "tailLast8sRmsDb": tail_rms,
        "demucsStemsDb": stems,
        "demucsClimaxStemsDb": stems_climax,
        "zeroVocalClean": bool(stems["vocals"] < -45.0),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("A", STYLE_H3_A), ("B", STYLE_H3_B)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h2_tok = H2_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h2_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Hop 2 clean context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, lyr, cfg, seed in [
        ("ov02_h3_A_vanguard_climax_inst_cfg175_s4701", STYLE_H3_A, "[instrumental]\n\n[instrumental]\n", 1.75, 4701),
        ("ov02_h3_B_vanguard_climax_outro_cfg180_s4702", STYLE_H3_B, "[instrumental]\n\n[outro]\n", 1.80, 4702),
    ]:
        print(f"\n=== Generating OST 02 Hop 3 [{rid}] (cfg={cfg}, seed={seed}, dur=94s) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H3_DIR,
            run_id=rid,
            style=style,
            lyrics=lyr,
            abc="",
            cot="full",
            duration_sec=94.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ov02_h2v3_P1_clean_cfg185_s5601",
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
            f"stop={rep['stopReason']} | AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | "
            f"tail8s={rep['tailLast8sRmsDb']} | climax={rep['demucsClimaxStemsDb']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage4_hop3_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
