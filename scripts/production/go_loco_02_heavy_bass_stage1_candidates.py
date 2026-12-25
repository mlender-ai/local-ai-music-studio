#!/usr/bin/env python3
"""Go_Loco_TechHouse_02 — Heavy-Bass Hypnotic Minimal Tech House Stage 1 Candidates (4 Takes <= Policy 07 Max 6).

Built strictly from Deep Forensic Re-Analysis v2 of `lfrUYORJ9tE` (Rafael & N.O.Y — Go Loco) after user
rejected Track C ('Bazaar Reed 129') for being too light and having too many meandering variations:
  > "다시분석해봐 주제를 너무 벗어났어 너무 가벼워 무거운 베이스에 중독성있게 구성되어야하는데 베리에이션이 너무만잖아"

Forensic Targets Directly Matched to Go Loco:
  1. HEAVY SUB-BASS DOMINANCE: Go Loco `sub(30-80Hz) - mid(500-2kHz) = +7.97 dB`, `Demucs bass - other = +12.94 dB`
     (vs rejected Bazaar Reed's weak `+4.97 dB` & `+0.27 dB`).
  2. INSTANT HEAVY GROOVE LOCK: Full pounding 129 BPM kick + thick rolling sub-bass within seconds 0-4
     (ZERO 24-second light solo reed/flute intros!).
  3. HYPNOTIC LOW-VARIATION ADDICTION: Go Loco `4-bar motif repetition = 0.946`! ONE locked, dark, heavy,
     bouncing 2-bar sub-bassline groove that repeats hypnotically with stripped empty midrange — ZERO wandering
     jazz sax solos, ZERO bright brass parties, ZERO constant melody switching!
  4. ULTRA-SPARSE ISOLATED DJ CUES: Only 1-2 brief single-word dry triggers ("Loco", "Bounce", "Uno, dos, tres",
     "Culo") in 60s — ZERO sentence lyrics, ZERO chained word loops!
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev4_HeavyBass"
RAW_DIR = OUT_ROOT / "raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_02_heavy_bass"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Strictly positive-only, heavy-sub-bass-first, stripped-midrange, locked-motif minimal tech house prompts!
# ZERO mentions of "sax solo", "virtuosic", "brass section", "flute", "jazz", "melodic"!

STYLE_HB1 = (
    "Dark heavy underground minimal tech house DJ weapon, 129 bpm, G# minor phrygian, "
    "instant massive chest-pounding dry four-on-the-floor club kick drum and colossal heavy dark rolling rubbery sub-bassline "
    "dominating the entire mix right from bar one, hypnotic locked repetitive two-bar low-end bass groove with addictive "
    "syncopated bounce, stripped empty dark midrange, crisp dry offbeat open hi-hat, tight club claps and subtle shuffled shakers, "
    "minimal restrained dark percussive groove with only one ultra-brief isolated dry Spanish vocal cue before a heavy bass drop, "
    "massive sub-bass pressure, dark warehouse Ibiza club mix"
)

LYRICS_HB1 = """[instrumental]

[instrumental]

[bridge]
Loco

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_HB2 = (
    "Heavy dark Solid Grooves and Ibiza underground minimal tech house bassline track, 129 bpm, F# minor, "
    "opening immediately with a slamming tight dry 909 kick and monstrous thick distorted analog rolling sub-bassline "
    "repeating one deeply addictive hypnotic dark two-bar riff across the whole track, sparse clean stripped midrange, "
    "razor-tight offbeat hi-hats, dry snare claps, minimal dark conga ticks and low sub-bass groove drops, "
    "pure bass-driven dancefloor hypnosis punctuated by just one brief isolated dry DJ voice drop trigger, "
    "heavy booming low-end club mastering"
)

LYRICS_HB2 = """[instrumental]

[instrumental]

[bridge]
Bounce

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_HB3 = (
    "Menacing heavy-bottom Latin minimal tech house club tool, 129 bpm, G# minor phrygian, "
    "locking straight into a huge heavy punching club kick and fat gritty bouncy sub-bassline pocket that never lets go, "
    "one relentlessly addictive dark hypnotic bassline motif driving every bar, stripped minimal dark arrangement, "
    "crisp dry offbeat hi-hats, tight percussive rimshots and subtle dark tribal shakers, "
    "accented only by brief razor-sharp staccato dark synth-bass stabs and one rare dry Spanish drop count cue, "
    "deep heavy club sound system sub-bass, tight modern DJ mix"
)

LYRICS_HB3 = """[instrumental]

[bridge]
Uno, dos, tres

[instrumental]

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_HB4 = (
    "Dark hypnotic afterhours Ibiza warehouse minimal tech house, 130 bpm, D# minor phrygian, "
    "massive heavy booming sub-bass and tight dry four-on-the-floor kick locking immediately into an irresistible "
    "repetitive rolling dark bassline groove with gritty low-end weight and steady hypnotic bounce, "
    "minimal stripped dark club texture, crisp offbeat open hi-hats, dry tight claps and subtle filtered percussion, "
    "overwhelmingly bass-and-drum driven club weapon with only one sparse isolated dry vocal trigger cue, "
    "heavy dark club low-end, crisp clean minimal mix"
)

LYRICS_HB4 = """[instrumental]

[instrumental]

[bridge]
Culo

[instrumental]

[instrumental]

[instrumental]
"""


def band_rms_db(y: np.ndarray, sr: int, lo: float, hi: float) -> float:
    sos = signal.butter(4, [lo, hi], btype="bandpass", fs=sr, output="sos")
    f = signal.sosfiltfilt(sos, y, axis=0)
    return round(20.0 * np.log10(float(np.sqrt(np.mean(f ** 2) + 1e-12))), 2)


def audit_heavy_take(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    # RMS-normalized band balance (apples-to-apples with Go Loco's +7.97 dB sub-vs-mid!)
    rms = float(np.sqrt(np.mean(arr_n ** 2) + 1e-12))
    yn = arr_n * (10.0 ** (-12.0 / 20.0) / rms)
    sub_db = band_rms_db(yn, sr, 30, 80)
    punch_db = band_rms_db(yn, sr, 80, 160)
    mid_db = band_rms_db(yn, sr, 500, 2000)
    sub_vs_mid = round(sub_db - mid_db, 2)
    open_sub_db = band_rms_db(yn[: int(15 * sr)], sr, 35, 110)

    y22 = librosa.resample(yn[int(2 * sr) : int((dur - 1) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050, start_bpm=129.0)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)
    cent = round(float(np.mean(librosa.feature.spectral_centroid(y=y22, sr=22050))), 1)

    # 4-bar (~7.43s) hypnotic motif repetition score (Go Loco = 0.946!)
    chroma = librosa.feature.chroma_cqt(y=y22, sr=22050, hop_length=2048)
    cn = chroma / (np.linalg.norm(chroma, axis=0, keepdims=True) + 1e-9)
    lag4 = int(round(7.43 * (22050 / 2048.0)))
    sim4 = round(float(np.mean(np.sum(cn[:, :-lag4] * cn[:, lag4:], axis=0))), 3)

    # CPU Demucs 6-stem balance (auto-deleted immediately!)
    sep_dir = RAW_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
        check=True,
    )
    stems = {}
    vocal_active_secs = []
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(1.0 * ssr) : int((dur - 1.0) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(0, int(dur)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[sec * ssr : (sec + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -26.0:
                    vocal_active_secs.append(sec)
    shutil.rmtree(sep_dir, ignore_errors=True)
    voc_pct = round(100.0 * len(vocal_active_secs) / max(int(dur), 1), 1)
    bass_minus_other = round(stems["bass"] - stems["other"], 2)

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
        "spectralCentroidHz": cent,
        "audioIntegrity": ai["verdict"],
        "bandsRmsNormDb": {"sub_30_80Hz": sub_db, "punch_80_160Hz": punch_db, "mid_500_2kHz": mid_db},
        "subVsMidDb": sub_vs_mid,
        "opening0_15sSubDb": open_sub_db,
        "motif4BarRepetitionSim": sim4,
        "demucsStemsDb": stems,
        "bassMinusOtherDb": bass_minus_other,
        "vocalActivePct": voc_pct,
        "vocalActiveSecs": vocal_active_secs,
        "auditionClip": str(aud),
    }


def main() -> None:
    specs = [
        ("th02_hb1_sub_pit_loco_Gsm_s16001", STYLE_HB1, LYRICS_HB1, 1.75, 16001),
        ("th02_hb2_dark_pocket_bounce_Fsm_s16002", STYLE_HB2, LYRICS_HB2, 1.75, 16002),
        ("th02_hb3_lowend_weapon_123_Gsm_s16003", STYLE_HB3, LYRICS_HB3, 1.75, 16003),
        ("th02_hb4_warehouse_culo_Dsm_s16004", STYLE_HB4, LYRICS_HB4, 1.75, 16004),
    ]

    for rid, style, _, _, _ in specs:
        ph = validate_yue2_style_prompt(style)
        print(f"Prompt hygiene [{rid}]: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, lyrics, cfg, seed in specs:
        print(f"\n=== Generating HeavyBass Stage 1 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=lyrics,
            abc="",
            cot="full",
            duration_sec=60.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=900,
        )
        rep = audit_heavy_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: BPM={rep['bpm']} | subVsMid={rep['subVsMidDb']:+.2f}dB | "
            f"openSub={rep['opening0_15sSubDb']}dB | bass-other={rep['bassMinusOtherDb']:+.2f}dB | "
            f"sim4={rep['motif4BarRepetitionSim']} | vocAct={rep['vocalActivePct']}% | "
            f"AI={rep['audioIntegrity']} | stems={rep['demucsStemsDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_rev4_heavybass_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
