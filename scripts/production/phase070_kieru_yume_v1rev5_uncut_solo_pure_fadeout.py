#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev5 — 100% Uncut Electric Guitar Solo + Pure 14s Studio Fade-Out (ZERO Splice, ZERO Piano, ZERO Acoustic, ZERO FX).

User feedback on `v1-Rev4`:
  "4분 31초에 솔로가다가 갑자기 씹히고 다른걸로전개되는데? 아니도대체 뭘고치고있는거야
   그냥 뒤에 통기타도 나오지말고 뒤에 일렉기타 쭉 솔로로 하다가그냥 끝내 여운있게"

Pure, Zero-Gimmick Resolution:
  - Preserves 100% of the beloved relaxed `0:00..4:13` song (`s7101` Intro, V1, Pre1, Ch1, V2 + 1-bar breath,
    Pre2, huge Ch2, 4-line Bridge, uniform `1.036x` `Signalsmith Stretch` breathing relaxation).
  - Keeps `s7604` — the 51-second continuous explosive psychedelic electric guitar solo (`[16.00..65.60s]`,
    ZERO vocals `-55 dB`) — **100% UNCUT & UNMODIFIED** (ZERO mid-solo splice, ZERO `s7802`, ZERO piano `s7701`,
    ZERO acoustic/clean guitar tacked on, ZERO artificial reverb/pad/filter FX!).
  - Over the final **14.0 seconds** of the soaring uncut electric guitar solo, applies ONLY a smooth classic-rock
    console master fader decrescendo (`cos^1.25` pure volume fade-out to silence + 1.2s trailing silence) —
    finishing cleanly at **`5:05.6`** (`31.8s` shorter than *Hwal Hwal* `5:37.4`, `71.3s` shorter than original `v1`)!
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.dsp.signalsmith_stretch import stretch_wav_offline
from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    describe_vocal_asset_honesty,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
)

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
REV5_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev5"
WORK_DIR = REV5_DIR / "work"
FINAL_DIR = REV5_DIR / "final_master"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v1rev5_final")
for d in (REV5_DIR, WORK_DIR, FINAL_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

S2_REV_FULL = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501_full.wav"
V1REV_INST_BED = REV_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master_Instrumental_Bed.wav"
S3A_SOLO_WAV = REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_D_cfg18_s7604.wav"

SEAM_V2_PRE2_BREATH = 171.65
BREATH_BAR_START = 168.55
BREATH_BAR_END = 171.65
BRIDGE_EXIT_ORIG = 241.20
SOLO_PREFIX_DUR = 16.00
SOLO_UNCUT_END = 65.60       # 100% uncut s7604 ending right before 65.7s drum hit (`voc=-69.9 dB`)
TIME_RELAX_FACTOR = 1.036
BPM_RELAXED = 76.0 / TIME_RELAX_FACTOR  # ~73.36 BPM


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_seam_click(arr: np.ndarray, sr: int, seam_sec: float) -> dict:
    idx = int(round(seam_sec * sr))
    w = int(0.025 * sr)
    local = arr[max(1, idx - w) : min(len(arr), idx + w)]
    base = arr[max(1, idx - int(0.6 * sr)) : max(2, idx - int(0.05 * sr))]
    max_d = float(np.max(np.abs(np.diff(local, axis=0))))
    base_d = float(np.max(np.abs(np.diff(base, axis=0)))) + 1e-9
    ratio = max_d / base_d
    return {
        "seamSec": round(seam_sec, 3),
        "maxSampleDeltaAtSeam": round(max_d, 5),
        "baselineMaxSampleDelta": round(base_d, 5),
        "deltaRatio": round(ratio, 3),
        "clickFree": bool(ratio < 3.5),
    }


def build_v1rev5_master(out_wav: Path) -> dict:
    s2_full, sr = sf.read(str(S2_REV_FULL), dtype="float64", always_2d=True)
    inst_bed, sr_i = sf.read(str(V1REV_INST_BED), dtype="float64", always_2d=True)
    s3a, sr3a = sf.read(str(S3A_SOLO_WAV), dtype="float64", always_2d=True)
    assert sr == sr_i == sr3a == 48000

    # --- STEP 1: Identical 1-bar vocal-free instrumental breath at 171.65s (V2 -> Pre2) ---
    i0 = int(round(BREATH_BAR_START * sr))
    i1 = int(round(BREATH_BAR_END * sr))
    cut_n = int(round(SEAM_V2_PRE2_BREATH * sr))
    b_end_orig = int(round(BRIDGE_EXIT_ORIG * sr))
    xf_b = int(round(0.030 * sr))

    bar_inst = inst_bed[i0:i1].copy()
    ref_rms = float(np.sqrt(np.mean(s2_full[cut_n - int(0.4 * sr) : cut_n] ** 2) + 1e-12))
    bar_rms = float(np.sqrt(np.mean(bar_inst[-int(0.4 * sr) :] ** 2) + 1e-12))
    g_bar = float(np.clip(ref_rms / max(bar_rms, 1e-9), 0.75, 1.35))
    bar_inst = bar_inst * g_bar

    t_b = np.linspace(0.0, 0.5 * np.pi, xf_b)[:, None]
    body_with_breath = np.vstack([
        s2_full[: cut_n - xf_b],
        s2_full[cut_n - xf_b : cut_n] * np.cos(t_b) + bar_inst[:xf_b] * np.sin(t_b),
        bar_inst[xf_b : len(bar_inst) - xf_b],
        bar_inst[-xf_b:] * np.cos(t_b) + s2_full[cut_n : cut_n + xf_b] * np.sin(t_b),
        s2_full[cut_n + xf_b : b_end_orig],
    ])
    breath_added_sec = (len(body_with_breath) - b_end_orig) / float(sr)
    bridge_exit_new = len(body_with_breath) / float(sr)

    # --- STEP 2: Attach 100% UNCUT `s7604` Electric Guitar Solo [16.00..65.60s] (ZERO mid-solo splice!) ---
    solo_s = int(round(SOLO_PREFIX_DUR * sr))
    solo_e = int(round(SOLO_UNCUT_END * sr))
    xf_s = int(round(0.020 * sr))

    solo_body_rms = float(np.sqrt(np.mean(s3a[solo_s:solo_e] ** 2) + 1e-12))
    ch2_rms = float(np.sqrt(np.mean(s2_full[int(188 * sr) : int(214 * sr)] ** 2) + 1e-12))
    g_solo = float(np.clip((ch2_rms * 10.0 ** (1.2 / 20.0)) / max(solo_body_rms, 1e-9), 0.65, 0.88))

    t_s = np.linspace(0.0, 0.5 * np.pi, xf_s)[:, None]
    blend_solo = body_with_breath[-xf_s:] * np.cos(t_s) + (s3a[solo_s - xf_s : solo_s] * g_solo) * np.sin(t_s)
    full_unrelaxed = np.vstack([body_with_breath[:-xf_s], blend_solo, s3a[solo_s:solo_e] * g_solo])

    # --- STEP 3: Uniform pitch-preserving breathing relaxation (`time_factor=1.036`) over ENTIRE song ---
    pre_wav = WORK_DIR / "v1rev5_full_pre_relax.wav"
    rel_wav = WORK_DIR / "v1rev5_full_relaxed_1036.wav"
    sf.write(str(pre_wav), full_unrelaxed.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    st_res = stretch_wav_offline(pre_wav, rel_wav, time_factor=TIME_RELAX_FACTOR, semitones=0.0)
    print(
        f"  [Signalsmith Breath Relax] factor={TIME_RELAX_FACTOR} -> "
        f"dur={st_res.input_duration_sec:.2f}s->{st_res.actual_duration_sec:.2f}s "
        f"phaseCorr={st_res.stereo_phase_corr}",
        flush=True,
    )
    full, sr_r = sf.read(str(rel_wav), dtype="float64", always_2d=True)
    assert sr_r == sr

    # --- STEP 4: Pure Classic-Rock Studio Master Fader Fade-Out ONLY (final 14.0s of uncut electric guitar solo) ---
    # ZERO reverb added, ZERO filter added, ZERO piano, ZERO acoustic guitar — pure electric guitar solo lingering to silence!
    fade_sec = 14.0
    fade_n = int(round(fade_sec * sr))
    fade_curve = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))) ** 1.25
    full[-fade_n:] *= fade_curve[:, None]
    full = np.vstack([full, np.zeros((int(round(1.2 * sr)), 2), dtype=np.float64)])

    # --- STEP 5: Pure Linear Clean Mastering (24 Hz DC filter + scalar headroom to -1.20 dBFS, ZERO tanh!) ---
    sos_dc = signal.butter(2, 24.0, btype="highpass", fs=sr, output="sos")
    full = signal.sosfiltfilt(sos_dc, full, axis=0)
    pk = float(np.max(np.abs(full)))
    target_pk = 10.0 ** (-1.20 / 20.0)
    lin_gain = target_pk / max(pk, 1e-9)
    full = full * lin_gain

    sf.write(str(out_wav), full.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    dur = len(full) / float(sr)
    sc = TIME_RELAX_FACTOR
    return {
        "path": str(out_wav),
        "durationSec": round(dur, 3),
        "sampleRate": sr,
        "peakLinear": round(float(np.max(np.abs(full))), 5),
        "peakDbfs": round(20.0 * np.log10(float(np.max(np.abs(full)))), 2),
        "timeRelaxFactor": TIME_RELAX_FACTOR,
        "relaxedEffectiveBpm": round(BPM_RELAXED, 2),
        "breathBarDurationSec": round(breath_added_sec, 3),
        "soloGainMatch": round(g_solo, 5),
        "pureStudioFadeoutSec": fade_sec,
        "linearHeadroomGain": round(lin_gain, 5),
        "signalsmithPhaseCorr": st_res.stereo_phase_corr,
        "landmarksSec": {
            "seam1_intro_to_v1": round(36.12 * sc, 3),
            "seam2_ch1_to_v2": round(138.00 * sc, 3),
            "breath_bar_start": round(SEAM_V2_PRE2_BREATH * sc, 3),
            "breath_bar_end": round((SEAM_V2_PRE2_BREATH + breath_added_sec) * sc, 3),
            "seam3_bridge_to_solo": round(bridge_exit_new * sc, 3),
            "solo_fadeout_start": round(dur - 1.2 - fade_sec, 3),
        },
        "sha256": sha256_file(out_wav),
    }


def make_audition_slices(wav_path: Path, lm: dict) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    s3 = lm["seam3_bridge_to_solo"]
    windows = [
        ("01_242_end_BRIDGE_TO_UNCUT_SOLO_PURE_FADEOUT", max(0.0, s3 - 11.0), max(10.0, dur - max(0.0, s3 - 11.0))),
    ]
    out = []
    for tag, ss, ln in windows:
        mp3 = AUD_DIR / f"kieru_v1rev5_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def main() -> None:
    master_wav = REV5_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev5_Master.wav"
    master_copy = FINAL_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev5_Master.wav"
    inst_wav = REV5_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev5_Master_Instrumental_Bed.wav"
    voc_wav = REV5_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev5_Master_Separated_Vocal_NOT_TRUE_DRY.wav"

    print(">>> 1. Building 〈消えゆく夢を抱いて〉 v1-Rev5 (100% Uncut Electric Guitar Solo + 14s Pure Studio Fade-Out)...", flush=True)
    exp = build_v1rev5_master(master_wav)
    shutil.copy2(master_wav, master_copy)
    lm = exp["landmarksSec"]
    dur = exp["durationSec"]
    print(f"  Master: dur={dur}s ({int(dur//60)}:{dur%60:04.1f}) peak={exp['peakDbfs']}dBFS linGain={exp['linearHeadroomGain']} lm={lm}", flush=True)

    m_arr, sr = sf.read(str(master_wav), dtype="float64", always_2d=True)
    seam_keys = [
        "seam1_intro_to_v1", "seam2_ch1_to_v2", "breath_bar_start",
        "breath_bar_end", "seam3_bridge_to_solo",
    ]
    seams = [check_seam_click(m_arr, sr, lm[k]) for k in seam_keys]
    print("  Seams (ONLY 5 seams — ZERO mid-solo seam!):", [(s["seamSec"], s["deltaRatio"], s["clickFree"]) for s in seams], flush=True)

    print(">>> 2. Running CPU htdemucs_6s full-song separation & 48 kHz resample...", flush=True)
    sep_dir = FINAL_DIR / "stems6_master"
    sroot = sep_dir / "htdemucs_6s" / master_wav.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(master_wav)],
            check=True,
        )
    stems = {}
    for name in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr_s, stem_sr = sf.read(str(sroot / f"{name}.wav"), dtype="float64", always_2d=True)
        if stem_sr != sr:
            g = int(np.gcd(sr, stem_sr))
            arr_s = signal.resample_poly(arr_s, sr // g, stem_sr // g, axis=0)
        if len(arr_s) > len(m_arr):
            arr_s = arr_s[: len(m_arr)]
        elif len(arr_s) < len(m_arr):
            arr_s = np.vstack([arr_s, np.zeros((len(m_arr) - len(arr_s), arr_s.shape[1]), dtype=np.float64)])
        stems[name] = arr_s

    inst_bed = stems["drums"] + stems["bass"] + stems["guitar"] + stems["piano"] + stems["other"]
    sf.write(str(inst_wav), inst_bed.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sf.write(str(voc_wav), stems["vocals"].astype(np.float32), sr, format="WAV", subtype="PCM_24")

    print(">>> 3. Running Quality Gate V2, Vocal Gate & Dynamic Arc...", flush=True)
    ch_bb = ["Ebmaj7", "Dm7", "Cm7", "Bbmaj7"]
    qg = evaluate_production_quality_gate_v2(
        master_wav, expected_bpm=BPM_RELAXED, bar_chords=ch_bb * 25, start_offset_sec=0.10, is_full_mix=True, user_approved=None
    )
    vg = evaluate_vocal_compatibility_gate(
        stems["vocals"][int(lm["seam1_intro_to_v1"] * sr) : int(lm["seam3_bridge_to_solo"] * sr)],
        inst_bed[int(lm["seam1_intro_to_v1"] * sr) : int(lm["seam3_bridge_to_solo"] * sr)],
        sr,
        bpm=BPM_RELAXED,
        bar_chords=ch_bb * 18,
        start_offset_sec=0.10,
    )

    sc = TIME_RELAX_FACTOR
    br = exp["breathBarDurationSec"] * sc
    fo = lm["solo_fadeout_start"]
    sec_windows = {
        "intro_s7101_arpeggio": (0.2, 12.5 * sc),
        "intro_s7101_weeping_theme": (12.5 * sc, 36.12 * sc),
        "verse1_relaxed": (36.5 * sc, 76.0 * sc),
        "pre_chorus1_relaxed": (76.0 * sc, 102.0 * sc),
        "chorus1_explosion": (102.0 * sc, 136.0 * sc),
        "verse2_with_breath": (142.0 * sc, 171.5 * sc + br),
        "pre_chorus2_relaxed": (171.6 * sc + br, 188.0 * sc + br),
        "chorus2_huge_peak": (188.0 * sc + br, 215.0 * sc + br),
        "bridge_4line": (215.0 * sc + br, lm["seam3_bridge_to_solo"] - 0.5),
        "uncut_explosive_electric_solo": (lm["seam3_bridge_to_solo"] + 0.5, fo),
        "electric_solo_fadeout_outro": (fo, dur - 1.5),
    }
    section_stems = {}
    for nm, (t0, t1) in sec_windows.items():
        s0, s1 = int(t0 * sr), min(len(m_arr), int(t1 * sr))
        st_db = {
            k: round(20 * np.log10(float(np.sqrt(np.mean(v[s0:s1] ** 2) + 1e-12))), 2)
            for k, v in stems.items()
        }
        section_stems[nm] = {
            "windowSec": [round(t0, 2), round(t1, 2)],
            "mixRmsDbfs": round(20 * np.log10(float(np.sqrt(np.mean(m_arr[s0:s1] ** 2) + 1e-12))), 2),
            "stemsRmsDbfs": st_db,
        }

    dyn = audit_audio_dynamic_arc(m_arr, sr, sec_windows)
    vocal_manifest = describe_vocal_asset_honesty(
        native_full_mix=master_wav,
        instrumental_bed=inst_wav,
        separated_vocal=voc_wav,
        separation_model="htdemucs_6s (CPU, resampled to 48 kHz)",
    )
    aud_mp3s = make_audition_slices(master_wav, lm)

    solo_st = section_stems["uncut_explosive_electric_solo"]["stemsRmsDbfs"]
    fade_st = section_stems["electric_solo_fadeout_outro"]["stemsRmsDbfs"]

    report = {
        "title": "消えゆく夢を抱いて (Holding Fading Dreams) v1-Rev5 — 100% Uncut Electric Guitar Solo + 14s Pure Studio Fade-Out",
        "parentTrack": str(REV_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master.wav"),
        "surgicalChangeOnly": (
            "Removed ALL extra outro tracks (`s7701` piano and `s7802` spliced guitar), ALL mid-solo splices, and ALL "
            "artificial reverb/pad FX. Keeps `s7604`'s entire 51-second explosive electric guitar solo 100% UNCUT and "
            "fades out smoothly over its final 14.0 seconds via a pure classic-rock console master fader decrescendo "
            "(preserving 100% of the relaxed `0:00..4:13` song, 1-bar V2->Pre2 breath, and uniform `1.036x` breathing)."
        ),
        "v1Rev5Highlights": {
            "durationSec": round(dur, 3),
            "shorterThanHwalHwalSec": round(337.4 - dur, 2),
            "durationReducedVsV1Sec": round(376.88 - dur, 2),
            "ch1MixDbfs": section_stems["chorus1_explosion"]["mixRmsDbfs"],
            "ch2MixDbfs": section_stems["chorus2_huge_peak"]["mixRmsDbfs"],
            "uncutSoloGuitarDbfs": solo_st["guitar"],
            "uncutSoloVocalDbfs": solo_st["vocals"],
            "fadeoutGuitarDbfs": fade_st["guitar"],
            "fadeoutPianoDbfs": fade_st["piano"],
            "fadeoutVocalDbfs": fade_st["vocals"],
            "all5SeamsClickFree": all(s["clickFree"] for s in seams),
            "zeroMidSoloSplice": True,
        },
        "masterExport": exp,
        "assets": {
            "nativeFullMix": str(master_wav),
            "instrumentalBed": str(inst_wav),
            "separatedVocal": str(voc_wav),
            "vocalHonesty": vocal_manifest,
        },
        "seamClickAudits": seams,
        "sectionStemMatrix": section_stems,
        "vocalCompatibilityGate": vg,
        "qualityGateV2": qg,
        "dynamicArc": dyn,
        "auditionMp3s": aud_mp3s,
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    audit_json = REPO_ROOT / "docs/production-tests/phase070_data/phase070_kieru_yume_v1rev5_full_song_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 78)
    print(f"FINAL v1-Rev5 MASTER: {master_wav}")
    print(f"  Duration     : {dur:.2f}s ({int(dur//60)}:{dur%60:04.1f}) [vs Hwal Hwal 5:37.4 = -{337.4-dur:.1f}s]")
    print(f"  AudioInt     : {qg['pillars']['audioIntegrity']['status']} (peak={exp['peakDbfs']}dBFS, linGain={exp['linearHeadroomGain']})")
    print(f"  RhythmInt    : {qg['pillars']['rhythmIntegrity']['status']} | VocalGate={vg['verdict']} (fit={vg['vocalHarmonyFitPct']}%)")
    print(f"  DynRange     : {dyn['sectionRmsRangeDb']} dB ({dyn['verdict']}) | Ch1={section_stems['chorus1_explosion']['mixRmsDbfs']}dB Ch2={section_stems['chorus2_huge_peak']['mixRmsDbfs']}dB")
    print(f"  Uncut Solo   : guitar={solo_st['guitar']}dB | vocals={solo_st['vocals']}dB")
    print(f"  Solo Fadeout : guitar={fade_st['guitar']}dB | piano={fade_st['piano']}dB | vocals={fade_st['vocals']}dB")
    print(f"  All 5 Seams  : {[s['clickFree'] for s in seams]} (ZERO mid-solo seam!)")
    print(f"  Audition MP3s: {aud_mp3s}")
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
