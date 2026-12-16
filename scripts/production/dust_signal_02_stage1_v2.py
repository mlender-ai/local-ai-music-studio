#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 1 Foundation v2 (Candidates D, E, F — completing 6-candidate budget).

Diagnosis from Stage 1a (Candidates A, B, C):
  - A (`self`, cfg=1.55): opening bells/beat were clean, but `"delicate"`/`"mysterious"` early drifted into calm chillout woodwind (`drums=-30.6 dB`), lacking heroic French horns & tactical urgency.
  - B (`self`, cfg=1.70): `"atmospheric"`/`"delicate"` collapsed into drumless solo piano + slow strings (`drums=-80.9 dB`, `80.8 BPM`).
  - C (`abc`, cfg=1.60): explicit bright scalar 16th-note ABC triggered 4-on-the-floor EDM dance synth (`other=-20.9`, zero orchestra/harp/horns).

Targeted Engineering Fix for D, E, F (`cot="full"`, `abc=""`, strictly POSITIVE-ONLY):
  - Lead immediately with **hybrid orchestral sci-fi military game soundtrack** + **syncopated breakbeat electronic percussion & timpani**
    + **90s FM/PCM digital workstation synth arpeggios & crystalline bells** + **flowing concert harp arpeggios**
    + **heroic French horns, orchestral brass, aggressive cello ostinatos & sweeping legato strings** (`120-122 BPM`, `D minor`).
  - Keep intro concise (6-8s cosmic synth pad + harp/bell signal -> immediate urgent syncopated percussion + pulsing bass + orchestra!)
    so YuE2 never falls into sleepy ambient/piano OR 4-on-the-floor EDM!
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

from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard"
S1_DIR = OUT_ROOT / "01_stage1_foundation"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_s1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (S1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

STYLE_D = (
    "pure instrumental hybrid orchestral sci-fi military strategy game soundtrack, cinematic film score fused with intricate 1990s digital workstation electronics, "
    "120 bpm, D minor, urgent driving 4/4 syncopated electronic breakbeat percussion and thunderous orchestral timpani, "
    "opening briskly for 8 seconds with vast cosmic synthesizer pad, crystalline metallic digital bell signal motif, and cascading concert harp arpeggio, "
    "then surging immediately into tight syncopated electronic drums, punchy kick, crisp snare, rapid intricate 16th-note FM synthesizer sequences, "
    "pulsing analog synth bass, flowing concert harp arpeggios, and urgent staccato cello and contrabass ostinatos, "
    "rising powerfully as heroic French horns, noble orchestral brass trombones, and sweeping legato symphonic strings soar overhead with an unforgettable grand space-fleet main theme "
    "contrasting the fast rhythmic electronic keyboard counterpoint, epic interstellar scale and military urgency, rich cinematic studio mix, pure instrumental"
)

STYLE_E = (
    "pure instrumental monumental space opera hybrid orchestral soundtrack, Hans Zimmer and classic 1990s sci-fi strategy OST production, "
    "122 bpm, D minor, tight driving syncopated electronic military drums, cinematic low percussion, and timpani, "
    "featuring soaring heroic French horn theme, majestic orchestral brass section, sweeping emotional symphonic violins and violas, "
    "relentless rhythmic cello ostinato, shimmering concert harp glissandos and arpeggios, "
    "woven tightly with fast crystalline 1990s Roland and Yamaha FM digital keyboard plucks, resonant analog synth sequencer pulses, "
    "metallic interstellar synth bells, and wide cosmic digital pads, "
    "continuous urgent forward momentum, mysterious cosmic depth expanding into triumphant orchestral grandeur, clear wide dynamic mix, pure instrumental"
)

STYLE_F = (
    "pure instrumental symphonic progressive electronica and cinematic orchestral sci-fi war soundtrack, "
    "120 bpm, D minor, complex syncopated electronic breakbeat drums, crisp futuristic percussion, deep pulsing synth bass, and orchestral timpani, "
    "bright crystalline FM digital bells, resonant 90s digital synthesizer keyboard arpeggios, and delicate fast concert harp arpeggios "
    "interlocking in lively polyphonic counterpoint beneath grand heroic French horns, warm orchestral trumpets and trombones, "
    "woodwind flourishes, driving staccato cello ostinatos, and expansive sweeping symphonic strings, "
    "vast cosmic fleet mobilization atmosphere, memorable heroic orchestral melody over urgent intricate electronic motion, professional soundtrack mastering, pure instrumental"
)

LYRICS_PURE_INST = """[intro]

[instrumental]

[instrumental]
"""


def audit_s1(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr[int(14 * sr) : int(min(dur - 2, 72) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for label, a, b in [("0_16s_intro", 0.5, 16.0), ("16_48s_signal", 16.0, 48.0), ("48_74s_fleet", 48.0, min(dur - 0.5, 74.0))]:
        seg = arr[int(a * sr) : int(b * sr)]
        arc[label] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    sep_dir = S1_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(14 * ssr) : int(min(dur - 1, 74) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    tmp = S1_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_00_46s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_38_76s.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.0", "-t", "46.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "38.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "zeroVocalClean": bool(stems["vocals"] < -45.0),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for name, s in [("D", STYLE_D), ("E", STYLE_E), ("F", STYLE_F)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {name}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    candidates = [
        ("ov02_s1_D_hybrid_orch_breakbeat_cfg155_s2201", STYLE_D, 1.55, 2201),
        ("ov02_s1_E_scifi_space_opera_horns_cfg165_s2202", STYLE_E, 1.65, 2202),
        ("ov02_s1_F_workstation_symphonic_prog_cfg175_s2203", STYLE_F, 1.75, 2203),
    ]
    results = []
    for rid, style, cfg, seed in candidates:
        print(f"\n=== Generating OST 02 Stage 1 v2 [{rid}] (cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=S1_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_PURE_INST,
            abc="",
            cot="full",
            duration_sec=76.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv="",
            timeout_sec=1200,
        )
        rep = audit_s1(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | AI={rep['audioIntegrity']} | "
            f"arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_foundation_candidates_v2.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
