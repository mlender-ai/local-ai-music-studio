#!/usr/bin/env python3
"""HardTechno_01 — Stage 1 Siren Hard Techno Candidates (6 Takes == Phase 08 Max 6).

Reference Ear-Audited DNA (`026Qn5Fsn-Q` — Brodinski feat. Louisahhh!!! — Nobody Rules The Streets):
  - Tempo: 127.84 BPM -> pushed harder into 136-145 BPM Berlin / Industrial Hard Techno per user request.
  - Low-end weight: sub(30-80Hz) - mid(500-2kHz) = +8.49 dB, Demucs bass - other = +10.84 dB, drums - other = +12.74 dB.
  - Siren signature: wailing rising-and-falling urban police / rave air-raid siren right from the intro & through drops.
  - Hypnotic locked groove: stripped cold industrial midrange with ONE filthy, addictive repetitive bass/synth riff.
  - User lyric rule (STRICT): "사이렌소리가 들리는 하드 테크노 곡 후보 3개 뽑아봐 중독적으로 가사없는걸로 단어정도만 들리게"
    -> ZERO sentence lyrics, ZERO melodic singing — ONLY one isolated single-word DJ cue trigger surrounded by [instrumental].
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

OUT_ROOT = REPO_ROOT / "outputs/exports/HardTechno_01_Siren/Stage1_Candidates"
RAW_DIR = OUT_ROOT / "raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/hard_techno_01_stage1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_hard_techno_01_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# 100% positive-only style prompts (zero negative timbre words -> safe for YuE2 attention)

STYLE_HT1 = (
    "Dark relentless industrial hard techno rave weapon, 138 bpm, A minor, "
    "opening immediately with a wailing rising-and-falling urban police siren and pounding distorted 909 four-on-the-floor kick drum, "
    "chest-rattling warehouse sub-bass rumble and one filthy hypnotic locked two-bar robotic bassline riff, "
    "stripped cold dark industrial midrange, crisp mechanical 909 open hi-hats, sharp metallic snare hits and heavy club claps, "
    "prominent howling rave siren sweeps weaving through the hypnotic groove, "
    "purely instrumental warehouse techno with only one brief isolated cold spoken single-word DJ drop cue, "
    "massive dark Berlin club sound system mastering"
)

LYRICS_HT1 = """[instrumental]

[instrumental]

[bridge]
Lockdown

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_HT2 = (
    "Heavy peak-time Berlin warehouse hard techno and schranz club tool, 144 bpm, F minor, "
    "monstrous distorted pounding 909 rumble kick and colossal sub-bass pressure right from bar one, "
    "howling urgent air-raid rave siren soaring over the intro and slicing across the drop, "
    "addictive locked repetitive metallic industrial rave synth stab and dark 16th-note rolling bassline groove, "
    "razor-crisp offbeat 909 hi-hats, thunderous industrial claps and dark cavernous warehouse reverb, "
    "hypnotic underground instrumental techno track punctuated by just one brief isolated dry single-word warning cue, "
    "crushing club low-end impact"
)

LYRICS_HT2 = """[instrumental]

[bridge]
Warning

[instrumental]

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_HT3 = (
    "Ferocious dark industrial acid hard techno warehouse banger, 142 bpm, E minor phrygian, "
    "thunderous distorted 909 kick drum and deep rolling sub-bass rumble locked tightly with a snarling hypnotic dark TB-303 acid bassline riff, "
    "screaming emergency warehouse alarm siren sweeping up and down across the track as a signature rave hook, "
    "cold stripped minimal techno arrangement with crisp mechanical 909 hi-hats, sharp metallic percussion and tense rave risers, "
    "relentless hypnotic two-bar underground groove with only one ultra-brief isolated robotic single-word trigger cue, "
    "heavy punching Berlin underground techno production"
)

LYRICS_HT3 = """[instrumental]

[instrumental]

[bridge]
Alert

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_HT4 = (
    "Underground dark industrial hard techno rave anthem, 140 bpm, G minor, "
    "massive pounding distorted warehouse kick drum and deep booming sub-bass rumble, "
    "rhythmic wailing dub-techno rave siren and klaxon pitch-sweep hook repeating hypnotically over the heavy four-on-the-floor stomp, "
    "filthy gritty locked dark bassline pocket, cold stripped industrial textures, clanging metallic hi-hats and tight warehouse claps, "
    "unrelenting hypnotic peak-hour techno drive accented only by one rare dry isolated single-word DJ cue trigger, "
    "punchy massive club sub-bass"
)

LYRICS_HT4 = """[instrumental]

[bridge]
Rave

[instrumental]

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_HT5 = (
    "Fast intense underground bunker hard techno club weapon, 145 bpm, D minor, "
    "explosive wailing air-raid emergency siren sweeping across a dark cavernous warehouse before slamming straight into a colossal distorted 909 rumble kick and heavy sub-bassline, "
    "addictive hypnotic locked repetitive dark industrial techno synth hook and relentless pounding four-on-the-floor energy, "
    "crisp driving 16th-note hi-hats, sharp metallic industrial percussion and dark rave tension, "
    "instrumental peak-time hard techno with only one brief isolated cold dry single-word cue before the drop, "
    "huge chest-pounding warehouse mix"
)

LYRICS_HT5 = """[instrumental]

[instrumental]

[bridge]
System

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_HT6 = (
    "Cold dark French industrial electro hard techno club banger, 136 bpm, A minor, "
    "haunting rising-and-falling police siren wailing over a massive chest-pounding dry distorted kick drum and thick gritty sub-bass stomp, "
    "addictive filthy syncopated mechanical bassline riff and razor-sharp offbeat industrial synth stabs repeating hypnotically, "
    "stripped dark empty midrange, crisp 909 claps, tight offbeat hi-hats and hollow metallic percussion ticks, "
    "dark underground street techno energy with only one ultra-brief isolated deadpan single-word drop cue, "
    "heavy punchy warehouse club mastering"
)

LYRICS_HT6 = """[instrumental]

[bridge]
Danger

[instrumental]

[instrumental]

[instrumental]

[instrumental]
"""


def band_rms_db(y: np.ndarray, sr: int, lo: float, hi: float) -> float:
    sos = signal.butter(4, [lo, hi], btype="bandpass", fs=sr, output="sos")
    f = signal.sosfiltfilt(sos, y, axis=0)
    return round(20.0 * np.log10(float(np.sqrt(np.mean(f ** 2) + 1e-12))), 2)


def estimate_key(y22: np.ndarray, sr: int = 22050) -> str:
    chroma = librosa.feature.chroma_cqt(y=y22, sr=sr)
    cm = chroma.mean(axis=1)
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    maj_p = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    min_p = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best_k, best_c = "A minor", -9.0
    for i in range(12):
        cmaj = float(np.corrcoef(np.roll(cm, -i), maj_p)[0, 1])
        cmin = float(np.corrcoef(np.roll(cm, -i), min_p)[0, 1])
        if cmaj > best_c:
            best_c, best_k = cmaj, f"{names[i]} major"
        if cmin > best_c:
            best_c, best_k = cmin, f"{names[i]} minor"
    return best_k


def audit_techno_take(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    rms = float(np.sqrt(np.mean(arr_n ** 2) + 1e-12))
    yn = arr_n * (10.0 ** (-12.0 / 20.0) / rms)
    sub_db = band_rms_db(yn, sr, 30, 80)
    punch_db = band_rms_db(yn, sr, 80, 160)
    mid_db = band_rms_db(yn, sr, 500, 2000)
    siren_db = band_rms_db(yn, sr, 1000, 4000)
    sub_vs_mid = round(sub_db - mid_db, 2)
    open_sub_db = band_rms_db(yn[: int(15 * sr)], sr, 35, 110)

    y22 = librosa.resample(yn[int(2 * sr) : int((dur - 1) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050, start_bpm=140.0)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)
    key = estimate_key(y22, 22050)
    cent = round(float(np.mean(librosa.feature.spectral_centroid(y=y22, sr=22050))), 1)

    # 4-bar hypnotic motif repetition score aligned to track's own tempo
    bpm_eff = bpm if 110.0 <= bpm <= 170.0 else 140.0
    bar4_sec = 16.0 * 60.0 / bpm_eff
    chroma = librosa.feature.chroma_cqt(y=y22, sr=22050, hop_length=2048)
    cn = chroma / (np.linalg.norm(chroma, axis=0, keepdims=True) + 1e-9)
    lag4 = int(round(bar4_sec * (22050 / 2048.0)))
    sim4 = round(float(np.mean(np.sum(cn[:, :-lag4] * cn[:, lag4:], axis=0))), 3) if lag4 < cn.shape[1] - 5 else 0.0

    # CPU Demucs 6-stem balance (auto-deleted immediately)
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
                if vdb > -24.0:
                    vocal_active_secs.append(sec)
    shutil.rmtree(sep_dir, ignore_errors=True)
    voc_pct = round(100.0 * len(vocal_active_secs) / max(int(dur), 1), 1)
    bass_minus_other = round(stems["bass"] - stems["other"], 2)
    drums_minus_other = round(stems["drums"] - stems["other"], 2)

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
        "estimatedKey": key,
        "spectralCentroidHz": cent,
        "audioIntegrity": ai["verdict"],
        "bandsRmsNormDb": {
            "sub_30_80Hz": sub_db,
            "punch_80_160Hz": punch_db,
            "mid_500_2kHz": mid_db,
            "siren_1k_4kHz": siren_db,
        },
        "subVsMidDb": sub_vs_mid,
        "opening0_15sSubDb": open_sub_db,
        "motif4BarRepetitionSim": sim4,
        "demucsStemsDb": stems,
        "bassMinusOtherDb": bass_minus_other,
        "drumsMinusOtherDb": drums_minus_other,
        "vocalActivePctOverMinus24dB": voc_pct,
        "vocalActiveSecs": vocal_active_secs,
        "auditionClip": str(aud),
    }


def main() -> None:
    specs = [
        ("ht01_s1_street_siren_138_Am_s17001", STYLE_HT1, LYRICS_HT1, 1.80, 17001),
        ("ht01_s2_airraid_rumble_144_Fm_s17002", STYLE_HT2, LYRICS_HT2, 1.80, 17002),
        ("ht01_s3_acid_klaxon_142_Em_s17003", STYLE_HT3, LYRICS_HT3, 1.80, 17003),
        ("ht01_s4_dub_siren_stomp_140_Gm_s17004", STYLE_HT4, LYRICS_HT4, 1.80, 17004),
        ("ht01_s5_bunker_alarm_145_Dm_s17005", STYLE_HT5, LYRICS_HT5, 1.80, 17005),
        ("ht01_s6_midnight_patrol_136_Am_s17006", STYLE_HT6, LYRICS_HT6, 1.80, 17006),
    ]

    for rid, style, _, _, _ in specs:
        ph = validate_yue2_style_prompt(style)
        print(f"Prompt hygiene [{rid}]: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, lyrics, cfg, seed in specs:
        print(f"\n=== Generating HardTechno Stage 1 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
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
        rep = audit_techno_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: BPM={rep['bpm']} ({rep['estimatedKey']}) | subVsMid={rep['subVsMidDb']:+.2f}dB | "
            f"siren1-4k={rep['bandsRmsNormDb']['siren_1k_4kHz']}dB | bass-other={rep['bassMinusOtherDb']:+.2f}dB | "
            f"sim4={rep['motif4BarRepetitionSim']} | vocAct={rep['vocalActivePctOverMinus24dB']}% | "
            f"AI={rep['audioIntegrity']} | stems={rep['demucsStemsDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_hard_techno_siren_candidates.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
