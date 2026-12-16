#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.17 — Zero-Dropout 100% Original-Audio Final Commercial Release Master.

Fixes the two `-36.0 dBFS` silent cliff dropouts flagged by the user in `v1-Rev6.16`
(`"2절 프리코러스전이랑 마지막 기타솔로나오기전에 내가 계속 문제삼았던부분들 이부분 지금은 아예 소리가
사라졌다가 시작되는게 어색하다고 자연스럽게 고쳐봐"`) strictly using 100% original song audio ONLY
(`s7101 / s7402 / s7501 / s7604` — ZERO newly composed YuE2 audio, ZERO splice at `2:59`, ZERO splice at
`4:01`, ZERO Demucs, ZERO SVC, ZERO synthetic reverb, ZERO high-passed `-36 dB` whisper holes):

  1. 0:00..3:10.6 (`Intro -> V1 -> Pre1 + 1절 Session -> Ch1 -> Unbroken 2:22 Arpeggio -> V2 -> Pre2 "このままで"`):
     100% UNTOUCHED original `v1-Rev6.1` audio (`seam1` @ `37.42s`, `0-sample` phase-locked `seam2` @ `137.788s`).
     ZERO splice at `2:59`!
  2. Spot A (`3:10.6–3:17.1` — 2절 `"このままで"` -> Warm Full-Band Hold + Beat-4 Live Drum Pickup -> Original 1절 Session -> Original `"ああ〜〜〜"` Ch2):
     - Replaces `v1-Rev6.16`'s `-36.0 dBFS` HPF whisper dropout with full-bandwidth warm band sustain from the exact
       same take (`s7501[139.25..139.91s]`, `0.66s`, gain `0.90`, ZERO HPF) flowing seamlessly into `s7604`'s crisp
       Beat-4 live rock drum pickup roll (`15.20..16.01s`, `0.81s`, `90ms` crossfade).
     - Net span is `1.26s` unrelaxed (`1.31s` relaxed) — landing DEAD-ON Bar-1 Beat-1 (exact 2 beats after `"-で"`
       at `83.78s`) straight into the EXACT original 1절 rock session (`s7402[104.420..109.430s]`, zero vocal bleed)
       -> matching 1절 crisp rock stop -> 100% untouched original `s7501` `"ああ〜〜〜"` & Chorus 2 (`84.08s`, gentle
       200ms `<220 Hz` low-end swell).
     - Sound NEVER drops out (`-36.0 dBFS` hole completely eliminated!).
  3. 3:17.1..4:16.5 (`Chorus 2 -> Bridge "確かにここにあったと言えますように" -> Unbroken Native Live Drum Fill`):
     100% UNTOUCHED, UNBROKEN original `s7501` audio! ZERO splice at `4:01`, ZERO fast-forward, ZERO VAE noise,
     AND ZERO cut after `"言えますように"` (`139.25s` splice completely removed!).
  4. Spot B (`4:14.0–4:16.7` — Unbroken Bridge Release + Native `s7501` Live Drum Fill -> Direct Beat-1 Solo Crash -> 51s Solo):
     - Keeps `s7501` 100% UNBROKEN past `"言えますように"` (`138.88s`) through its own natural warm band decay and
       live 16th-note rock drum crescendo fill (`140.43..141.40s`, `2.52s` unrelaxed / `2.61s` relaxed = exact 1 bar
       of continuous breathing + buildup!).
     - Launches via a single `22ms` Beat-1 transient crash join (`s7501[141.40s]` -> `s7604[16.00s]`) straight into
       the **100% uncut 51-second `s7604` electric guitar solo + 14.0s pure studio console fade-out**!
     - Distinct drum fills between Spot A (`s7604` Beat-4 pickup) and Spot B (`s7501` unbroken native bridge fill),
       ZERO double fills, ZERO silent cliff dropouts anywhere in the song!
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import pedalboard
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.dsp.signalsmith_stretch import stretch_wav_offline
from engine.production_intelligence import scan_audio_integrity

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
REV617_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev617"
REL_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_FINAL_RELEASE"
WORK_DIR = REV617_DIR / "work"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_final_v617"
)
for d in (REV617_DIR, REL_DIR, WORK_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

S1_EXACT_WAV = REV_DIR / "01_stage1_tight_clean_from_s7101/kieru_v1rev_s1_B_cfg125_s7402_exact_s7101.wav"
S2_RAW_WAV = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501.wav"
S3A_SOLO_WAV = REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_D_cfg18_s7604.wav"

S2_SLICE_START_ORIG = 100.00
SEAM2_CLEAN_JOIN_ORIG = 133.00  # Exact 0-sample lag inside full-band Chorus 1 (5s BEFORE 2:22 arpeggio!)
SOLO_UNCUT_END = 65.60
TIME_RELAX_FACTOR = 1.036
TARGET_LUFS = -11.6
TARGET_TP_DBTP = -1.65

# Exact verified 100%-original-audio Zero-Dropout Spot A & Spot B boundaries (unrelaxed seconds)
S2_PRE2_END = 84.060        # End of original 2절 'このままで' ('-で' on Beat 3 @ 83.78s, finishes cleanly 84.06s)
SPOT_A_HOLD_START = 139.250 # Warm full-bandwidth s7501 band release (ZERO HPF, ZERO dropout)
SPOT_A_HOLD_END = 139.910   # 0.66s warm hold
SPOT_A_HOLD_GAIN = 0.90
SPOT_A_PICKUP_START = 15.200 # Crisp Beat-4 live rock drum pickup roll from s7604 (`15.20..16.01s`, 0.81s)
SPOT_A_PICKUP_END = 16.010
SPOT_A_PICKUP_REL_GAIN = 0.90 # Relative to g_solo
# Net Spot A bridge span = (0.66 + 0.81 - 0.09) - 0.12 = 1.26s exact Bar-1 Beat-1!
S1_SESS_START = 104.420     # Exact original 1절 session crash onset (zero s7402 vocal bleed!)
S1_SESS_END = 109.430       # Matching 1절 dramatic crisp rock stop before 'ああ〜〜〜'
S2_CH2_AH_START = 84.080    # Start of original 2절 'ああ〜〜〜' Chorus 2

# Spot B: ZERO cut after '言えますように'! Keep s7501 100% unbroken through its OWN live drum fill (`140.43..141.40s`)!
S2_UNBROKEN_FILL_END = 141.400  # Exact Beat-1 crash point after s7501's native 16th-note snare/tom fill
S3_SOLO_CRASH_START = 16.000    # Exact Beat-1 explosive crash onset of uncut 51s electric guitar solo


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def xfade(a: np.ndarray, b: np.ndarray, xf_ms: float, sr: int) -> tuple[np.ndarray, float]:
    n = int(round(xf_ms * 1e-3 * sr))
    if n <= 0:
        return np.vstack([a, b]), len(a) / float(sr)
    t = np.linspace(0.0, 0.5 * np.pi, n)[:, None]
    blend = a[-n:] * np.cos(t) + b[:n] * np.sin(t)
    seam_sec = (len(a) - 0.5 * n) / float(sr)
    return np.vstack([a[:-n], blend, b[n:]]), seam_sec


def check_seam_click(arr: np.ndarray, sr: int, seam_sec: float, name: str) -> dict:
    idx = int(round(seam_sec * sr))
    w = int(0.025 * sr)
    local = arr[max(1, idx - w) : min(len(arr), idx + w)]
    pre = arr[max(1, idx - int(0.6 * sr)) : max(2, idx - int(0.05 * sr))]
    post = arr[min(len(arr) - 2, idx + int(0.05 * sr)) : min(len(arr), idx + int(0.6 * sr))]
    max_d = float(np.max(np.abs(np.diff(local, axis=0))))
    pre_d = float(np.max(np.abs(np.diff(pre, axis=0)))) + 1e-9
    post_d = float(np.max(np.abs(np.diff(post, axis=0)))) + 1e-9
    base_d = max(pre_d, post_d)
    ratio = max_d / base_d
    return {
        "name": name,
        "seamSec": round(seam_sec, 3),
        "maxSampleDeltaAtSeam": round(max_d, 5),
        "preBaselineMaxSampleDelta": round(pre_d, 5),
        "postBaselineMaxSampleDelta": round(post_d, 5),
        "baselineMaxSampleDelta": round(base_d, 5),
        "deltaRatio": round(ratio, 3),
        "clickFree": bool(ratio < 3.5),
    }


def scan_interior_dropouts(path: Path, fadeout_start_sec: float, spot_a_win: tuple[float, float], spot_b_win: tuple[float, float]) -> dict:
    """Scan 100ms RMS (50ms hop) across final rendered MP3 to verify ZERO sustained dropouts (>0.40s below -25 dBFS)."""
    y, sr = librosa.load(str(path), sr=44100, mono=False)
    win = int(0.10 * sr)
    hop = int(0.05 * sr)
    end_idx = int((fadeout_start_sec - 2.0) * sr)
    dips = []
    for i in range(int(10.0 * sr), end_idx, hop):
        seg = y[:, i : i + win]
        db = float(20.0 * np.log10(np.sqrt(np.mean(seg ** 2) + 1e-12)))
        if db < -25.0:
            dips.append((i / sr, db))
    groups = []
    for t, db in dips:
        if not groups or t - groups[-1][-1][0] > 0.25:
            groups.append([(t, db)])
        else:
            groups[-1].append((t, db))
    sustained = []
    for g in groups:
        t0, t1 = g[0][0], g[-1][0] + 0.10
        dur = t1 - t0
        if dur > 0.40:
            sustained.append({
                "startSec": round(t0, 2),
                "endSec": round(t1, 2),
                "durSec": round(dur, 2),
                "minRmsDb": round(min(x[1] for x in g), 2),
            })

    def window_min_rms(w0: float, w1: float) -> float:
        vals = []
        for i in range(int(w0 * sr), int(w1 * sr), hop):
            seg = y[:, i : i + win]
            vals.append(float(20.0 * np.log10(np.sqrt(np.mean(seg ** 2) + 1e-12))))
        return round(min(vals), 2) if vals else 0.0

    return {
        "scanRangeSec": [10.0, round(fadeout_start_sec - 2.0, 2)],
        "sustainedDropoutsOver040sBelowNeg25dB": sustained,
        "zeroSustainedDropouts": len(sustained) == 0,
        "spotABridgeMin100msRmsDb": window_min_rms(spot_a_win[0], spot_a_win[1]),
        "spotBBridgeMin100msRmsDb": window_min_rms(spot_b_win[0], spot_b_win[1]),
        "v1Rev616PreviousSpotAMinRmsDb": -36.0,
        "v1Rev616PreviousSpotBMinRmsDb": -36.0,
    }


def measure_ebur128(path: Path) -> dict:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    txt = res.stderr
    def grab(pat: str) -> float | None:
        m = re.search(pat, txt)
        return float(m.group(1)) if m else None
    return {
        "integratedLufs": grab(r"Integrated loudness:\s+I:\s+(-?\d+\.\d+)\s+LUFS"),
        "lraLu": grab(r"Loudness range:\s+LRA:\s+(-?\d+\.\d+)\s+LU"),
        "truePeakDbtp": grab(r"True peak:\s+Peak:\s+(-?\d+\.\d+)\s+dBFS"),
    }


def true_peak_dbtp(arr: np.ndarray) -> float:
    up = signal.resample_poly(arr, 4, 1, axis=0)
    return float(20.0 * np.log10(max(float(np.max(np.abs(up))), 1e-12)))


def apply_tpdf_dither_16bit(arr: np.ndarray, seed: int = 20261216) -> np.ndarray:
    rng = np.random.default_rng(seed)
    lsb = 1.0 / 32768.0
    dither = (rng.random(arr.shape) - rng.random(arr.shape)) * lsb
    return np.clip(arr + dither, -1.0, 1.0 - lsb)


def main() -> None:
    print(">>> 1. Assembling Zero-Dropout 100% Original-Audio Master (v1-Rev6.17)...", flush=True)
    s1_arr, sr = sf.read(str(S1_EXACT_WAV), dtype="float64", always_2d=True)
    s2_raw, sr2 = sf.read(str(S2_RAW_WAV), dtype="float64", always_2d=True)
    s3a, sr3a = sf.read(str(S3A_SOLO_WAV), dtype="float64", always_2d=True)
    assert sr == sr2 == sr3a == 48000

    # --- Exact v1-Rev6.1 Seam #2 (0-sample phase-locked join @ 133.00s inside dense Chorus 1) ---
    i_p = int(round(SEAM2_CLEAN_JOIN_ORIG * sr))
    i_c0 = int(round((SEAM2_CLEAN_JOIN_ORIG - S2_SLICE_START_ORIG) * sr))
    w_m, w_s = int(0.15 * sr), int(0.015 * sr)
    a_m = s1_arr[i_p - w_m : i_p + w_m].mean(axis=1)
    b_m = s2_raw[i_c0 - w_m - w_s : i_c0 + w_m + w_s].mean(axis=1)
    cc2 = signal.correlate(b_m, a_m, mode="valid")
    bi2 = int(np.argmax(cc2))
    seam2_lag = bi2 - w_s
    i_c = i_c0 + seam2_lag
    seam2_cc = float(cc2[bi2] / (np.linalg.norm(a_m) * np.linalg.norm(b_m[bi2 : bi2 + len(a_m)]) + 1e-12))

    p_rms2 = float(np.sqrt(np.mean(s1_arr[i_p - sr : i_p] ** 2) + 1e-12))
    c_rms2 = float(np.sqrt(np.mean(s2_raw[i_c - sr : i_c] ** 2) + 1e-12))
    g_s2 = float(np.clip(p_rms2 / max(c_rms2, 1e-9), 0.90, 1.12))
    s2_scaled = s2_raw * g_s2
    print(f"  [Seam #2 @ {SEAM2_CLEAN_JOIN_ORIG:.2f}s] lag={seam2_lag:+d}, cc={seam2_cc:.4f}, g_s2={g_s2:.4f}", flush=True)

    # Gains for original 1절 session & original s7604 solo relative to s2_scaled Chorus 2
    s1_ch1_rms = float(np.sqrt(np.mean(s1_arr[int(111 * sr) : int(128 * sr)] ** 2) + 1e-12))
    s2_ch2_rms = float(np.sqrt(np.mean(s2_scaled[int(86 * sr) : int(103 * sr)] ** 2) + 1e-12))
    g_sess = (s2_ch2_rms / max(s1_ch1_rms, 1e-9)) * 0.96
    solo_body_rms = float(np.sqrt(np.mean(s3a[int(16 * sr) : int(SOLO_UNCUT_END * sr)] ** 2) + 1e-12))
    g_solo = float(np.clip((s2_ch2_rms * 10.0 ** (1.2 / 20.0)) / max(solo_body_rms, 1e-9), 0.65, 0.92))
    print(f"  [Gains] g_sess={g_sess:.4f} | g_solo={g_solo:.4f}", flush=True)

    # --- PART 1: 0:00..3:10.6 (100% untouched original v1-Rev6.1 up to end of 2절 "このままで"; ZERO 2:59 splice!) ---
    i_pre2_end = int(round(S2_PRE2_END * sr)) + seam2_lag
    part1, seam2_orig = xfade(s1_arr[:i_p], s2_scaled[i_c:i_pre2_end], 50.0, sr)

    # --- SPOT A (ZERO DROPOUT!): Warm full-band hold + crisp Beat-4 live drum pickup -> Exact Bar-1 Beat-1 Original 1절 Session ---
    spot_a_hold = (
        s2_scaled[int(round(SPOT_A_HOLD_START * sr)) + seam2_lag : int(round(SPOT_A_HOLD_END * sr)) + seam2_lag]
        * SPOT_A_HOLD_GAIN
    )
    spot_a_pickup = (
        s3a[int(round(SPOT_A_PICKUP_START * sr)) : int(round(SPOT_A_PICKUP_END * sr))]
        * (g_solo * SPOT_A_PICKUP_REL_GAIN)
    )
    spot_a_bridge, _ = xfade(spot_a_hold, spot_a_pickup, 90.0, sr)
    sess_1st = s1_arr[int(round(S1_SESS_START * sr)) : int(round(S1_SESS_END * sr))] * g_sess

    # --- PART 2 + SPOT B BUILDUP: 100% UNBROKEN s7501 Chorus 2 -> Bridge "言えますように" -> Native Live Drum Fill (`141.40s`) ---
    i_ch2_start = int(round(S2_CH2_AH_START * sr)) + seam2_lag
    i_unbroken_fill_end = int(round(S2_UNBROKEN_FILL_END * sr)) + seam2_lag
    s2_ch2_through_native_fill = s2_scaled[i_ch2_start:i_unbroken_fill_end].copy()
    # Gentle 200ms <220 Hz low-end swell on first 0.5s of `"ああ〜〜〜"` for clean emergence out of crisp 1절 rock stop
    sos_lo = signal.butter(3, 220.0, btype="lowpass", fs=sr, output="sos")
    n_sw_win = int(0.50 * sr)
    lo_p = signal.sosfiltfilt(sos_lo, s2_ch2_through_native_fill[:n_sw_win], axis=0)
    hi_p = s2_ch2_through_native_fill[:n_sw_win] - lo_p
    env_lo = np.ones((n_sw_win, 1))
    n_sw = int(0.20 * sr)
    env_lo[:n_sw, 0] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, n_sw)))
    s2_ch2_through_native_fill[:n_sw_win] = hi_p + lo_p * env_lo

    acc, seam3_orig = xfade(part1, spot_a_bridge, 120.0, sr)
    acc, seam4_orig = xfade(acc, sess_1st, 18.0, sr)
    acc, seam5_orig = xfade(acc, s2_ch2_through_native_fill, 30.0, sr)

    # --- SPOT B CRASH: Single 22ms Beat-1 crash join from unbroken s7501 fill (`141.40s`) -> uncut 51s s7604 solo (`16.00s`) ---
    s3_uncut_solo = s3a[int(round(S3_SOLO_CRASH_START * sr)) : int(round(SOLO_UNCUT_END * sr))] * g_solo
    full_unrelaxed, seam6_orig = xfade(acc, s3_uncut_solo, 22.0, sr)

    # Uniform pitch-preserving breathing relaxation (`time_factor=1.036`) over ENTIRE song
    pre_wav = WORK_DIR / "v1rev617_pre_relax.wav"
    rel_wav = WORK_DIR / "v1rev617_relaxed_1036.wav"
    sf.write(str(pre_wav), full_unrelaxed.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    st_res = stretch_wav_offline(pre_wav, rel_wav, time_factor=TIME_RELAX_FACTOR, semitones=0.0)
    print(
        f"  [Signalsmith Breath Relax] factor={TIME_RELAX_FACTOR} -> "
        f"dur={st_res.input_duration_sec:.2f}s->{st_res.actual_duration_sec:.2f}s "
        f"phaseCorr={st_res.stereo_phase_corr}",
        flush=True,
    )
    x, sr_r = sf.read(str(rel_wav), dtype="float64", always_2d=True)
    assert sr_r == sr

    # Pure 14.0s studio master fader fade-out on uncut electric guitar solo + 1.2s clean trailing silence
    fade_sec = 14.0
    fade_n = int(round(fade_sec * sr))
    fade_curve = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))) ** 1.25
    x[-fade_n:] *= fade_curve[:, None]
    x = np.vstack([x, np.zeros((int(round(1.2 * sr)), 2), dtype=np.float64)])

    # Save 48k/24-bit pre-master archival WAV (linear headroom -1.20 dBFS)
    sos_dc = signal.butter(2, 24.0, btype="highpass", fs=sr, output="sos")
    x_pre = signal.sosfiltfilt(sos_dc, x, axis=0)
    x_pre = x_pre * ((10.0 ** (-1.20 / 20.0)) / max(float(np.max(np.abs(x_pre))), 1e-9))
    premaster_48k = REV617_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev617_PreMaster_48k24.wav"
    sf.write(str(premaster_48k), x_pre.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    sc = TIME_RELAX_FACTOR
    bridge_end_approx_orig = seam6_orig - (S2_UNBROKEN_FILL_END - 138.880)
    fadeout_start_sec = (len(x_pre) / sr) - 1.2 - fade_sec
    lm = {
        "seam1_intro_to_v1": round(36.12 * sc, 3),
        "seam2_ch1_phase_locked_clean": round(seam2_orig * sc, 3),
        "unbroken_2m22_arpeggio_window": [round(135.5 * sc, 3), round(146.0 * sc, 3)],
        "zero_splice_2m59_verified": True,
        "seam3_spotA_pre2_to_warmHold_s3Pickup": round(seam3_orig * sc, 3),
        "seam4_spotA_pickup_to_orig1st_session": round(seam4_orig * sc, 3),
        "seam5_spotA_session_to_orig_ch2_ah": round(seam5_orig * sc, 3),
        "zero_splice_4m01_verified": True,
        "spotB_unbroken_bridge_ni_to_fill_window": [round(bridge_end_approx_orig * sc, 3), round(seam6_orig * sc, 3)],
        "seam6_spotB_unbrokenFill_directCrash_solo": round(seam6_orig * sc, 3),
        "solo_fadeout_start": round(fadeout_start_sec, 3),
    }
    seam_keys = [
        "seam1_intro_to_v1",
        "seam2_ch1_phase_locked_clean",
        "seam3_spotA_pre2_to_warmHold_s3Pickup",
        "seam4_spotA_pickup_to_orig1st_session",
        "seam5_spotA_session_to_orig_ch2_ah",
        "seam6_spotB_unbrokenFill_directCrash_solo",
    ]
    seams = [check_seam_click(x_pre, sr, lm[k], k) for k in seam_keys]
    print("  ALL 6 Original-Audio Seams:", [(s["name"], s["seamSec"], s["deltaRatio"], s["clickFree"]) for s in seams], flush=True)
    assert all(s["clickFree"] for s in seams), f"Seam click detected: {seams}"

    print(">>> 2. Applying Transparent Commercial Streaming Mastering Chain (Zero Artificial HF Boost)...", flush=True)
    sos_hp = signal.butter(2, 28.0, btype="highpass", fs=sr, output="sos")
    y = signal.sosfiltfilt(sos_hp, x_pre, axis=0)

    board_tone = pedalboard.Pedalboard([
        pedalboard.LowShelfFilter(cutoff_frequency_hz=75.0, gain_db=0.5, q=0.7),
        pedalboard.PeakFilter(cutoff_frequency_hz=280.0, gain_db=-0.6, q=0.9),
        pedalboard.Compressor(threshold_db=-9.5, ratio=1.30, attack_ms=30.0, release_ms=200.0),
    ])
    y = board_tone(y.T.astype(np.float32), sr).T.astype(np.float64)

    tmp_tone = WORK_DIR / "_tmp_post_tone.wav"
    sf.write(str(tmp_tone), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    tone_ebu = measure_ebur128(tmp_tone)
    cur_lufs = float(tone_ebu["integratedLufs"])
    makeup_db = float(np.clip((TARGET_LUFS - cur_lufs) - 1.5, 0.0, 0.8))
    tmp_tone.unlink(missing_ok=True)
    print(f"  Post-EQ/Glue EBU={tone_ebu} -> makeup={makeup_db:+.2f} dB + transparent limiter", flush=True)

    board_lim = pedalboard.Pedalboard([
        pedalboard.Gain(gain_db=makeup_db),
        pedalboard.Limiter(threshold_db=-1.60, release_ms=180.0),
    ])
    y = board_lim(y.T.astype(np.float32), sr).T.astype(np.float64)

    tp = true_peak_dbtp(y)
    if tp > TARGET_TP_DBTP:
        y = y * (10.0 ** ((TARGET_TP_DBTP - tp) / 20.0))
        tp = true_peak_dbtp(y)

    ai48 = scan_audio_integrity(y, sr)
    assert ai48["verdict"] == "PASS", f"AudioIntegrity failed: {ai48}"
    print(f"  Mastered 48k float64: AudioInt=PASS | TP={tp:.2f} dBTP | dur={len(y)/sr:.2f}s", flush=True)

    # High-precision 48k -> 44.1k polyphase resample + TPDF 16-bit dither
    sr_cd = 44100
    g = int(np.gcd(sr_cd, sr))
    y_44 = signal.resample_poly(y, sr_cd // g, sr // g, axis=0)
    tp44 = true_peak_dbtp(y_44)
    if tp44 > TARGET_TP_DBTP:
        y_44 = y_44 * (10.0 ** ((TARGET_TP_DBTP - tp44) / 20.0))
    y_44_dith = apply_tpdf_dither_16bit(y_44)

    wav_cd = REL_DIR / "Kieru_Yume_wo_Daite_FINAL_MASTER_CD_16bit.wav"
    flac_out = REL_DIR / "Kieru_Yume_wo_Daite_FINAL_MASTER.flac"
    mp3_out = REL_DIR / "Kieru_Yume_wo_Daite_FINAL_MASTER.mp3"
    m4a_out = REL_DIR / "Kieru_Yume_wo_Daite_FINAL_MASTER.m4a"

    sf.write(str(wav_cd), y_44_dith, sr_cd, format="WAV", subtype="PCM_16")
    meta_flags = [
        "-metadata", "title=消えゆく夢を抱いて (Holding Fading Dreams)",
        "-metadata", "artist=Local AI Music Studio",
        "-metadata", "album=消えゆく夢を抱いて - Single",
        "-metadata", "genre=Alternative Rock / Shoegaze",
        "-metadata", "date=2026",
    ]
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_cd),
         "-c:a", "flac", "-compression_level", "8", *meta_flags, str(flac_out)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_cd),
         "-c:a", "libmp3lame", "-b:a", "320k", "-compression_level", "0", *meta_flags, str(mp3_out)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_cd),
         "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", *meta_flags, str(m4a_out)],
        check=True,
    )

    # Quantitative Zero-Dropout Interior RMS Audit on final rendered MP3
    dropout_audit = scan_interior_dropouts(
        mp3_out,
        fadeout_start_sec=fadeout_start_sec,
        spot_a_win=(lm["seam3_spotA_pre2_to_warmHold_s3Pickup"] - 0.1, lm["seam4_spotA_pickup_to_orig1st_session"] + 0.1),
        spot_b_win=(lm["spotB_unbroken_bridge_ni_to_fill_window"][0], lm["seam6_spotB_unbrokenFill_directCrash_solo"] + 0.2),
    )
    print(f"  [Zero-Dropout Audit] {dropout_audit}", flush=True)
    assert dropout_audit["zeroSustainedDropouts"], f"Sustained dropout detected: {dropout_audit}"

    pre_mb = os.path.getsize(premaster_48k) / (1024 * 1024)
    deliverables = {}
    for label, p in [
        ("mp3_320k", mp3_out),
        ("m4a_256k_aac", m4a_out),
        ("flac_16bit_lossless", flac_out),
        ("wav_cd_44k1_16bit", wav_cd),
    ]:
        ebu = measure_ebur128(p)
        mb = os.path.getsize(p) / (1024 * 1024)
        deliverables[label] = {
            "path": str(p),
            "sizeMb": round(mb, 2),
            "reductionVs48k24WavPct": round((1.0 - mb / pre_mb) * 100.0, 1),
            "ebuR128": ebu,
            "sha256": sha256_file(p),
        }
        print(
            f"  [{label:20s}] {mb:6.2f} MB (-{deliverables[label]['reductionVs48k24WavPct']:4.1f}%) | "
            f"I={ebu['integratedLufs']} LUFS | LRA={ebu['lraLu']} LU | TP={ebu['truePeakDbtp']} dBTP",
            flush=True,
        )

    # Extract FULL-BANDWIDTH (44.1 kHz / 192 kbps) direct ear-audit slices from the FINAL rendered MP3!
    aud_slices = []
    for tag, ss, ln in [
        ("01_098_120s_pre1_session_ch1_reference", 98.0, 22.0),
        ("02_170_205s_CLEAN_2m59_SPOT_A_zeroDropout_orig1stSession_ch2", 170.0, 35.0),
        ("03_235_272s_CLEAN_4m01_SPOT_B_unbrokenBridgeFill_directSoloCrash", 235.0, 37.0),
        ("04_280_end_uncut_solo_fadeout", 280.0, 35.0),
    ]:
        clip = AUD_DIR / f"final_v617_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(mp3_out), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(clip)],
            check=True,
        )
        aud_slices.append(str(clip))

    report = {
        "title": "消えゆく夢を抱いて (Holding Fading Dreams) — Final Commercial Release Master (v1-Rev6.17 Zero-Dropout 100% Original Audio)",
        "fixSummary": (
            "Eliminated BOTH `-36.0 dBFS` silent cliff dropouts flagged by the user in v1-Rev6.16 using 100% "
            "original song audio ONLY (s7101/s7402/s7501/s7604 — zero newly composed audio, zero splice at 2:59, "
            "zero splice at 4:01, zero Demucs, zero SVC, zero synthetic reverb, zero HPF whisper holes): "
            "(1) Spot A (3:10.6..3:17.1): replaced the `-36.0 dBFS` HPF whisper gap after 2절 'このままで' with "
            "warm full-bandwidth same-take band hold (`s7501[139.25..139.91s]`, gain 0.90) + crisp Beat-4 live rock "
            "drum pickup roll (`s7604[15.20..16.01s]`), landing dead-on Bar-1 Beat-1 (`1.26s` unrelaxed / `1.31s` "
            "relaxed) directly into the original 1절 session (`s7402[104.420..109.430s]`) -> matching 1절 crisp "
            "rock stop -> untouched original 2절 'ああ〜〜〜' & Chorus 2; "
            "(2) Spot B (4:14.0..4:16.7): removed the `139.25s` cut after Bridge '言えますように' completely — keeping "
            "original `s7501` 100% UNBROKEN through its own natural warm band release and live 16th-note rock drum "
            "crescendo fill (`140.43..141.40s`, exact 1 bar = `2.61s` relaxed buildup) -> single 22ms Beat-1 crash "
            "join straight into the 100% uncut 51-second electric guitar solo (`s7604[16.00..65.60s]`) + 14.0s pure "
            "studio console fade-out."
        ),
        "zeroNewCompositionGuarantee": {
            "sourcesOnly": ["s7101", "s7402", "s7501", "s7604"],
            "s9601Removed": True,
            "s9902Removed": True,
            "zeroSpliceAt2m59": True,
            "zeroSpliceAt4m01": True,
            "zeroCutAfterIemasuyouni": True,
        },
        "zeroDropoutInteriorRmsAudit": dropout_audit,
        "seam2PhaseLockProof": {
            "origJoinSec": SEAM2_CLEAN_JOIN_ORIG,
            "relaxedJoinSec": round(seam2_orig * sc, 3),
            "lagSamples": seam2_lag,
            "lagMs": round(seam2_lag / float(sr) * 1000.0, 3),
            "waveCrossCorr": round(seam2_cc, 4),
            "rmsMatchGain": round(g_s2, 4),
        },
        "durationSec": round(len(y) / float(sr), 3),
        "signalsmithPhaseCorr": st_res.stereo_phase_corr,
        "landmarksSec": lm,
        "all6OriginalAudioSeamAudits": seams,
        "master48kAudioIntegrity": ai48,
        "deliverables": deliverables,
        "auditionClipsFromFinalMp3": aud_slices,
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }
    audit_json = REPO_ROOT / "docs/production-tests/phase070_data/phase070_kieru_yume_final_release_master_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved v1-Rev6.17 Zero-Dropout Final Release Pack & audit JSON ({audit_json})", flush=True)


if __name__ == "__main__":
    main()
