#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' (Rev3 Candidate B Expansion) — Stage 3 / Hop 2.

Anchored on ear-approved Hop 1 winner:
  `ov02_rev3B_h1_A_dark_breakbeat_keys_brass_cfg155_s7301` (`117.45 BPM`, `D# minor`, `60..83s vocals = -58.29 dB`):
    - Context slice: `61.88..82.36s` (`20.48s`, `512` frames = exact 10 bars / 40 beats!) of the killer dry 1990s
      syncopated industrial breakbeat + moving dark analog synth bass + crisp metallic digital keyboard stabs!

Musical Role of Hop 2 (`dur=84.0s` -> `+63.52s` new music, cumulative track reaches `~3:05` = ~70% mark!):
  - Section 11 Steps 3-5:
    1. Expands the 90s syncopated electronic breakbeat & moving dark analog bass with an intricate, memorable dark
       digital synthesizer keyboard main motif and sharp rhythmic FM plucks trading phrases with dark synthetic brass.
    2. Opens into a mysterious dark outer-space atmospheric variation featuring icy metallic FM bells, delicate fast
       digital harp-like synth plucks, wide hollow dark cosmic synth pads, and brooding low French horn swells while
       keeping the dark bass/percussion tension pulsing underneath (ZERO ethnic wind, ZERO high violin solo!).
    3. Escalates powerfully in the final 25 seconds into a heavy dark military advance with driving syncopated electronic
       drums, aggressive low cello staccato ostinato, and bold low brass trombones & French horns charging toward the
       ~70% late-entry rock band climax in Hop 3!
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
H1_DIR = OUT_ROOT / "02_hop1_synth_brass_drive"
H2_DIR = OUT_ROOT / "03_hop2_mystery_and_advance"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev3B_h2"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_DIR / "ov02_rev3B_h1_A_dark_breakbeat_keys_brass_cfg155_s7301_tokens.csv"
CTX_START = 61.88  # Exact beat 61.878s (frame 1547)
CTX_END = 82.36    # Exact beat 82.381s (frame 2059 -> 512 frames = 20.48s = 10 bars exact!)

STYLE_H2_A = (
    "Pure instrumental dark hollow deep-space 1990s sci-fi real-time strategy game soundtrack, 118 bpm, D# minor, "
    "developing directly out of the tight syncopated 1990s industrial electronic breakbeat and dark analog synth bass "
    "with prominent sharp Roland and Yamaha FM digital synthesizer keyboard melodies and intricate metallic digital plucks "
    "interlocking with bold dark synthetic brass accents, "
    "opening mid-section into a mysterious vast dark outer-space atmosphere where sparkling icy digital harp-like synth plucks, "
    "cold metallic FM bells, wide hollow dark analog pads, and deep brooding French horn themes echo across empty space over a subtle rhythmic pulse, "
    "then surging powerfully forward in the final movement into a heavy dark military orbital advance driven by tight syncopated electronic drums, "
    "deep pulsing synth bass, urgent low cello staccato ostinato, and thunderous low brass trombones and French horns, "
    "dark cinematic sci-fi studio production"
)

STYLE_H2_B = (
    "Pure instrumental dark atmospheric 1990s sci-fi military strategy game soundtrack, 118 bpm, D# minor, "
    "continuing the gritty syncopated electronic breakbeat drums and dark resonant synth bass with new intricate 90s digital keyboard variations, "
    "crystalline FM digital plucks, and menacing punchy synth-brass stabs, "
    "transitioning smoothly into a hollow mysterious deep-space interlude led by shimmering digital harp-style arpeggio plucks, "
    "cold metallic synth bells, dark sub-bass drones, and noble dark French horn chords echoing in vast cosmic emptiness, "
    "before locking back into an urgent heavy military march with crisp industrial electronic percussion fills, driving analog bass, "
    "brooding low orchestral strings, and commanding low brass building massive tension toward the climax, crisp dark studio mix"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n"


def audit_hop2(wav_path: Path, rid: str, pref_dur: float) -> dict:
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
        (pref_dur, pref_dur + 21),
        (pref_dur + 21, pref_dur + 43),
        (pref_dur + 43, dur - 0.5),
    ]):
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
    for nm, s in [("A", STYLE_H2_A), ("B", STYLE_H2_B)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h1_tok = H1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Hop 1 A context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ov02_rev3B_h2_A_mystery_plucks_advance_cfg155_s7401", STYLE_H2_A, 1.55, 7401),
        ("ov02_rev3B_h2_B_dark_interlude_march_cfg165_s7402", STYLE_H2_B, 1.65, 7402),
    ]:
        print(f"\n=== Generating Rev3B Hop 2 [{rid}] (dur=84s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H2_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=84.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ov02_rev3B_h1_A_dark_breakbeat_keys_brass_cfg155_s7301",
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

    out_json = DATA_DIR / "rev3B_hop2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
