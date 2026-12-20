#!/usr/bin/env python3
"""DUST SIGNAL OST 04 — Dark Outlaw Southern Blues-Rock (Zero Bright Brass) — Stage 1 Candidate Generation.

User Direction:
  - Loved the gritty, raw Southern Blues-Rock & weeping steel slide electric guitars from Track C (`Outlaw Convoy`).
  - Found Track C's brass section made the mood feel too bright ("브라스 때문에 좀 밝은 느낌이야. 기타는 완벽해 지금같은
    서던 브루스록 너무 좋아. 이거는 가져가고 아예 새롭게 다시 만들어줘. 완곡으로 뽑지말고 이번에도 후보로 2개만 뽑고 다시가보자").
  - Therefore: generate 3 completely fresh 60-second original Stage 1 foundations (zero reuse of C1 tokens/audio,
    ZERO brass/horns/trumpets/fanfares via 100% positive-only dark guitar-band prompts, ZERO vocals), ear-audit all 3
    directly, and export ONLY the 2 strongest, darkest, most distinct Southern Blues-Rock candidates for user selection!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock"
RAW_DIR = OUT_ROOT / "Stage1_Candidates/raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04_stage1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

STYLE_D1 = (
    "Pure instrumental dark gritty space-western southern blues-rock sci-fi game soundtrack, 86 bpm, D minor, "
    "brooding desolate red-desert midnight atmosphere, opening with a cavernous dark analog desert sub-drone and "
    "lone reverb-drenched bottleneck steel slide electric guitar weeping dark blues bends over sparse twangy baritone electric guitar picking, "
    "then erupting into a heavy slow-stomping filthy tube-overdriven southern blues-rock guitar riff, growling distorted electric bass, "
    "and massive dry live acoustic rock drums with heavy snare backbeat and deep brooding low cello shadow, "
    "gritty outlaw desert mood, raw vintage tube amplifier tone, strictly instrumental"
)

STYLE_D2 = (
    "Pure instrumental dark moody frontier southern blues-rock and progressive outlaw rock game OST, 94 bpm, E minor, "
    "opening with a menacing solitary gritty blues-rock electric guitar riff and dusty low analog desert drone, "
    "building through weeping blues bottleneck slide guitar licks and prowling distorted electric bass into a heavy swaggering desert convoy rock groove "
    "driven by dual crunchy tube-overdriven rhythm guitars, soulful raw blues-rock lead guitar bends, "
    "thunderous dry live acoustic rock drums with crisp hi-hat and deep tom fills, and shadowed dark low string undertones, "
    "dark outlaw desert grit, pure instrumental"
)

STYLE_D3 = (
    "Pure instrumental slow dark melancholic space-western southern blues-rock game soundtrack, 82 bpm, C# minor, "
    "opening with haunting sparse dark baritone electric guitar arpeggios and mournful echoing pedal-steel slide guitar "
    "over a deep ominous desert wind drone and solemn low cello sustain, swelling powerfully into a crushing gritty half-time outlaw blues-rock groove "
    "featuring snarling warm fuzz-overdriven southern-rock guitars, deep resonant electric bass, heavy stomping live acoustic rock drums, "
    "and expressive raw weeping blues guitar leads, brooding midnight badlands atmosphere, strictly instrumental"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n"


def audit_take(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int(15 * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for k, (a, b) in enumerate([(0.5, 20.0), (20.0, 40.0), (40.0, dur - 0.5)]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = RAW_DIR / "demucs_audit" / rid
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
        seg = sa[int(1.0 * ssr) : int((dur - 1.0) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(0, int(dur)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[sec * ssr : (sec + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = sec
                    break

    tmp = RAW_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{rid}_00_60s.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems["vocals"] < -45.0 and vocal_first_sec is None),
        "auditionClip": str(aud),
    }


def main() -> None:
    specs = [
        ("ost04_s1_D1_midnight_badlands_slide_Dm_cfg150_s9701", STYLE_D1, 1.50, 9701),
        ("ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702", STYLE_D2, 1.50, 9702),
        ("ost04_s1_D3_dust_bowl_gunslinger_Csm_cfg150_s9703", STYLE_D3, 1.50, 9703),
    ]
    for rid, s, _, _ in specs:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {rid}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, cfg, seed in specs:
        print(f"\n=== Generating OST 04 Stage 1 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=60.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=900,
        )
        rep = audit_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | AI={rep['audioIntegrity']} | "
            f"arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_round1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
