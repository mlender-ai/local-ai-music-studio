#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 1 Foundation Proof (0:00..1:16, 3 Candidates).

Section 09 Core Sound Gate (must prove ALL 6 elements in first 45-60s+ BEFORE extending to full song):
  1. 90s Roland/Yamaha FM & PCM digital keyboard timbres (crystalline bells, crisp plucks, resonant sequences)
  2. Complex syncopated electronic beat & percussion (NOT generic EDM 4-on-the-floor)
  3. Urgent tactical forward momentum (producing units / preparing orbital operation)
  4. Flowing concert/digital harp arpeggios weaving with synth sequences
  5. Majestic French horn & symphonic strings soaring in broad counterpoint
  6. Natural coexistence of electronics + orchestra (ZERO vocals, ZERO early heavy rock guitar!)

Tests 3 distinct candidates (120 BPM, D minor, 76.0s):
  - A (`cot="full"`, self-planned, cfg=1.55, s2101): 90s Roland/Yamaha PCM workstation + concert harp + syncopated electronic drums + heroic French horn & cello ostinato
  - B (`cot="full"`, self-planned, cfg=1.70, s2102): Hans Zimmer cosmic scale + crystalline FM bells + resonant 16th-note analog sequencer + harp + majestic French horn & sweeping strings
  - C (`cot="full"`, explicit original 3-motif ABC score, cfg=1.60, s2103): explicit multi-speed ABC encoding Motif A (Signal) -> Tactical Signal -> Motif B (Vanguard) French horn main theme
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

# Strictly POSITIVE-ONLY style prompts (zero negative-prompt traps; zero early rock guitar / zero vocal trigger words!)
STYLE_A = (
    "pure instrumental cinematic orchestral electronica and sci-fi military strategy game soundtrack, "
    "120 bpm, D minor, intricate 4/4 syncopated electronic groove, "
    "opening for 14 seconds with vast cosmic digital synthesizer pads, low symphonic strings, crystalline metallic 90s Roland and Yamaha FM digital bells, "
    "and delicate flowing concert harp arpeggios presenting a mysterious sci-fi signal motif over a deep pulsing synth bass, "
    "then launching into urgent complex syncopated electronic drums, punchy electronic kick, crisp tight electronic snare, detailed hi-hats, "
    "fast 16th-note digital keyboard sequences and short resonant synth plucks conversing with flowing concert harp arpeggios and rhythmic staccato cello ostinatos, "
    "building smoothly around 48 seconds as majestic heroic French horns enter with a soaring, broad, memorable original orbital fleet melody "
    "supported by warm low orchestral brass, deep timpani, and sweeping legato symphonic strings contrasting the fast intricate electronic sequences, "
    "mysterious vast interstellar scale and urgent tactical momentum, clear wide studio game OST mix, pure instrumental"
)

STYLE_B = (
    "pure instrumental symphonic sci-fi space opera electronica soundtrack, expansive cosmic scale with intricate 1990s digital workstation keyboards, "
    "120 bpm, D minor, driving syncopated 4/4 electronic percussion and deep rhythmic pulse, "
    "beginning with shimmering wide atmospheric digital synth pads, resonant FM keyboard bell motif, delicate ascending concert harp arpeggios, and deep brooding contrabass, "
    "accelerating rapidly via crisp electronic percussion, syncopated synth bass, interlocking 16th-note resonant analog sequencer pulses, crystalline FM synth plucks, "
    "and urgent staccato cello ostinato creating intense military preparation momentum, "
    "expanding dramatically into a sweeping monumental orchestral passage led by expressive noble French horns and warm orchestral brass playing a grand heroic long-note theme "
    "intertwined with soaring legato violins, concert harp glissandos, woodwind counterlines, and intricate rhythmic electronic keyboard counterpoint, "
    "sophisticated polyphonic instrumental interplay, deep cinematic space atmosphere, professional soundtrack production, pure instrumental"
)

LYRICS_PURE_INST = """[intro]

[instrumental]

[instrumental]
"""

# Explicit original 3-motif ABC (D minor, 120 BPM, L:1/16, 38 bars = 76s)
# Bars 1-8 (0:00-0:16): Beyond the Atmosphere — Motif A (Signal) crystalline bell/harp over Dm-Bb-C-A7
# Bars 9-24 (0:16-0:48): Tactical Signal — fast 16th-note syncopated electronic keyboard + flowing harp arpeggios
# Bars 25-38 (0:48-1:16): Orbital Fleet — broad heroic Motif B (Vanguard) French Horn main theme over shifting modal harmony
ABC_ORBITAL_S1 = """X:1
T:DUST SIGNAL 02 - Orbital Vanguard (Stage 1)
M:4/4
L:1/16
Q:1/4=120
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% intro
V: Vocal
"Dm"z16|"Dm"z16|"Bb"z16|"C"z16|
V: Ins
D2z2A2z2d2A2f2d2|D2z2A2z2e2c2A4|B,2F2B2d2f2d2B2F2|C2G2c2e2g2e2c4|
V: Vocal
"Dm"z16|"Gm"z16|"Bb"z16|"A7"z16|
V: Ins
D2A2d2e2f2d2A2F2|G,2D2G2B2d2B2G2D2|B,2F2B2d2f2d2B2F2|A,2E2A2^c2e4A4|
% instrumental
V: Vocal
"Dm"z16|"Dm"z16|"F"z16|"C"z16|
V: Ins
D,2D2A2D2d2A2F2D2|D,2D2A2D2e2c2A2E2|F,2C2F2A2c2A2F2C2|C,2G,2C2E2G2E2C2G,2|
V: Vocal
"Bb"z16|"Gm"z16|"C"z16|"A7"z16|
V: Ins
B,2F2B2d2f2d2B2F2|G,2D2G2B2d2B2G2D2|C2G2c2e2g2e2c2G2|A,2E2A2^c2e2c2A2E2|
V: Vocal
"Dm"z16|"C"z16|"Bb"z16|"Gm"z16|
V: Ins
d2A2F2D2d2A2e2c2|c2G2E2C2c2G2d2B2|B2F2D2B,2B2F2c2A2|G2D2B,2G,2G2B2d2f2|
V: Vocal
"Dm"z16|"F"z16|"Eb"z16|"A7"z16|
V: Ins
d2A2f2d2a2f2d2A2|c2A2f2c2a2f2c2A2|_B2G2_e2B2g2_e2B2G2|A2E2^c2A2e2c2A4|
% instrumental
V: Vocal
"Dm"z16|"C"z16|"Bb"z16|"A7"z16|
V: Ins
d8A4f4|e8c4A4|B8d4f4|e12A4|
V: Vocal
"Gm"z16|"F"z16|"Eb"z16|"A7"z16|
V: Ins
g8d4B4|f8c4A4|_e8_B4G4|A12^c4|
V: Vocal
"Dm"z16|"Bb"z16|"C"z16|"Dm"z16|
V: Ins
d8a4f4|f8d4B4|e8g4e4|d12A4|
V: Vocal
"Gm"z16|"A7"z16|
V: Ins
B8d4g4|a8e4^c4|
"""


def audit_s1(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr[int(16 * sr) : int(min(dur - 2, 72) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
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
    for name, s in [("A", STYLE_A), ("B", STYLE_B)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {name}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    candidates = [
        ("ov02_s1_A_self_workstation_cfg155_s2101", STYLE_A, "", 1.55, 2101),
        ("ov02_s1_B_self_zimmer_space_cfg170_s2102", STYLE_B, "", 1.70, 2102),
        ("ov02_s1_C_abc_3motif_cfg160_s2103", STYLE_A, ABC_ORBITAL_S1, 1.60, 2103),
    ]
    results = []
    for rid, style, abc_str, cfg, seed in candidates:
        print(f"\n=== Generating OST 02 Stage 1 [{rid}] (cfg={cfg}, seed={seed}, abc={'YES' if abc_str else 'SELF'}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=S1_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_PURE_INST,
            abc=abc_str,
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

    out_json = DATA_DIR / "stage1_foundation_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
