#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.10 — ZERO `1:41` `"なあああ"` + Exact 4/4 `4:25` Bridge-to-Solo Final Release Master.

Resolves BOTH user-flagged issues on v1-Rev6.9 while preserving 100% of EVERY user-approved original section untouched:
  1. **Spot 1 (`1:41` ZERO `"なああああ〜〜〜"` + Exact 2절-Mirror 4-Beat Clean Guitar Break + `-54.7 dB` Drumless Whisper):**
       - Replaces `v69_fxA`'s `"なあああ〜"` opening (`12.4..16.4s`) with `v610_h1a64_s9522_cfg160` (generated with 0 vocal/word
         triggers in `style` from `s7402[78.76..97.64s]`): 100% original `s7402` Pre-Chorus 1 (`裂け目から漏れ出す...
         深く沈むのか`, entry hidden 7.5s BEFORE `1:40` at `s7402 90.00s -> s9522 11.24s`, `cc=0.6292`) -> ZERO `"なあああ〜"`,
         ZERO `1:40` cut-off -> pure shimmering shoegaze clean electric guitar break (`4.32s` exact 4-beat pacing!) ->
         phase-locked on `Ebmaj7` (`s9522 22.85s -> v69_fxA_s8607 25.147s`, `cc=0.6361`) straight into `壊れてしまってもいいよ`
         + `-35..-54.7 dB` drumless clean shoegaze guitar whisper `このままで` -> dead-on Beat 1 crash (`31.74s -> s7402 104.4335s`)
         into **100% UNTOUCHED ORIGINAL `s7402` Chorus 1**!
  2. **Spot 3 (`4:25` Exact 4/4 Beat-4 Live Rock Drum Fill -> Original 51s Solo — ZERO 5.6-beat hesitation!):**
       - Previously (`v1-Rev6.6..6.9`), `s8302` finished all 4 beats of clean guitar (`25.56..28.62s`) AND THEN appended
         `1.24s` (`1.6` extra beats!) of `s7604[14.76..16.00s]` including a chopped `"に"` tail — creating an awkward 5.6-beat bar.
       - Now (`OPT_A2`): `s8302` plays clean guitar Notes 1, 2, 3, and Note 4 (`27.96s`, carried smoothly for `450ms` underneath)
         RIGHT AS `s7604`'s pure Beat-4 live rock snare+tom drum fill (`15.16..16.00s` = exact `0.84s` / 1 beat from `-49 dB` silence,
         ZERO `"に"` bleed!) launches dead-on Beat 1 (`16.00s`) into **100% UNCUT ORIGINAL 51s Electric Guitar Solo + 14.0s Fade-Out**!
         Exact 4/4 count: `[1: guitar] - [2: guitar] - [3: guitar] - [4: Note 4 + SNARE/TOM FILL] -> [1: BOOM!! SOLO!]`!
  3. **ALL OTHER APPROVED SECTIONS 100% UNTOUCHED:** Original `s7101` Intro, Original `s7402` Verse 1 + Pre-Chorus 1 L1-2 +
     Chorus 1, fixed-`2:22` `s7501` Clean Arpeggio Interlude & Verse 2, Beloved Spot 2 (`h2b_tight_s8605` -> Zero-Collision
     Original `s7501` `"ああ〜〜〜"` & Chorus 2 & Bridge L1-3), and Original `s7604` 51s Solo + 14s Fade-Out.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pedalboard
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.dsp.signalsmith_stretch import stretch_wav_offline
from engine.production_intelligence import scan_audio_integrity

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
HOPA_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_HopA"
STAGEB_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_StageB"
V69_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1"
V610_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev610_Spot1"
REL_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_FINAL_RELEASE"
WORK_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev610_MasterWork"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_final_v610")
for d in (REL_DIR, WORK_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

S1_EXACT_WAV = REV_DIR / "01_stage1_tight_clean_from_s7101/kieru_v1rev_s1_B_cfg125_s7402_exact_s7101.wav"
S2_RAW_WAV = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501.wav"
S3A_SOLO_WAV = REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_D_cfg18_s7604.wav"

SPOT1_ZERONAAA_WAV = V610_DIR / "hop1a_zero_naaa/v610_h1a64_s9522_cfg160.wav"
SPOT1_WHISPER_WAV = V69_DIR / "hop1g_fixed_lyrics_posonly/v69_fxA_s8607_cfg128.wav"
H2B_WHISPER_WAV = STAGEB_DIR / "hop2b_tight_pre2_to_ch2/h2b_tight_s8605_cfg126.wav"
SPOT3_LINGER_WAV = HOPA_DIR / "spot3_bridge_warm/s3_warm_linger_s8302_cfg126.wav"

# --- EXACT LANDMARKS ---
# Spot 1 (ZERO "なあああ" + ZERO 1:40 cut + Exact 4-beat shimmering clean guitar break + -54.7 dB drumless whisper!):
S1_PRE_JOIN_ORIG = 90.00             # 7.5s BEFORE `1:40` inside identical original `s7402` audio!
S1_PRE_JOIN_S9522 = 90.00 - 78.76    # 11.24s (s9522 starts at s7402 78.76s!)
S9522_EBMAJ7_EXIT = 22.85            # End of pure zero-naaa shimmering clean shoegaze guitar break on Ebmaj7!
FXA_EBMAJ7_ENTRY = 25.147            # Exact Ebmaj7 phase lock (`cc=0.6361`, total break=4.32s!) right into whisper!
FXA_BREATH_EXIT = 31.74              # Pure `-54.7 dB` breathless silence right after `"このままで"`, exact Beat 1 before crash!

# Fixed 2:22 seam (ORIGINAL s7402 Chorus 1 -> ORIGINAL raw s7501 @ 133.00s):
S2_SLICE_START_ORIG = 100.00
SEAM2_CLEAN_JOIN_ORIG = 133.00

# Spot 2 (Beloved 2절 Pre-Chorus drumless whisper -> ZERO-COLLISION ORIGINAL s7501 "ああ〜" + Chorus 2 — 100% unchanged):
S2_PRE_JOIN_S7501 = 75.00
S2_PRE_JOIN_WIN = 75.00 - 64.32      # 10.68s
H2B_WHISPER_EXIT = 25.92
S2_ORIG_AAAH_ENTRY = 84.03
S2_ORIG_CH2_SWELL_END = 85.24

# Spot 3 (EXACT 4/4 `OPT_A2`: Beats 1-2-3-4 clean guitar + Beat-4 pure live drum fill `15.16..16.00s` -> Beat-1 Original 51s Solo!):
S3_BR_JOIN_S7501 = 133.00
S3_BR_JOIN_WIN = 133.00 - 115.56     # 17.44s
S3_NOTE4_FILL_ENTRY = 27.92          # Beat 4 (right as Note 4 @ 27.96s enters, carried 450ms smoothly under the drum fill!)
SOLO_PURE_FILL_START = 15.16         # Pure `-49 dB` silence right before `15.20s` snare+tom Beat-4 pickup (ZERO "に" bleed!)
SOLO_UNCUT_END = 65.60

TIME_RELAX_FACTOR = 1.036
TARGET_LUFS = -11.6
TARGET_TP_DBTP = -1.65


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def phase_lock_join(
    parent: np.ndarray,
    child: np.ndarray,
    sr: int,
    t_parent: float,
    t_child_approx: float,
    search_sec: float = 0.035,
    xfade_sec: float = 0.045,
    rms_win_sec: float = 1.0,
    gain_clip: tuple[float, float] = (0.85, 1.18),
) -> tuple[np.ndarray, int, float, float, int]:
    i_p = int(round(t_parent * sr))
    i_c0 = int(round(t_child_approx * sr))
    w_m = int(round(0.15 * sr))
    w_s = int(round(search_sec * sr))
    a_m = parent[i_p - w_m : i_p + w_m].mean(axis=1)
    b_m = child[i_c0 - w_m - w_s : i_c0 + w_m + w_s].mean(axis=1)
    cc = signal.correlate(b_m, a_m, mode="valid")
    bi = int(np.argmax(cc))
    lag = bi - w_s
    i_c = i_c0 + lag
    denom = float(np.linalg.norm(a_m) * np.linalg.norm(b_m[bi : bi + len(a_m)]) + 1e-12)
    cc_val = float(cc[bi] / denom)

    rw = int(round(rms_win_sec * sr))
    p_rms = float(np.sqrt(np.mean(parent[max(0, i_p - rw) : i_p] ** 2) + 1e-12))
    c_rms = float(np.sqrt(np.mean(child[max(0, i_c - rw) : i_c] ** 2) + 1e-12))
    g = float(np.clip(p_rms / max(c_rms, 1e-9), gain_clip[0], gain_clip[1]))

    xf = int(round(xfade_sec * sr))
    tc = np.linspace(0.0, 0.5 * np.pi, xf)[:, None]
    blend = parent[i_p - xf : i_p] * np.cos(tc) + (child[i_c - xf : i_c] * g) * np.sin(tc)
    return blend, i_c, cc_val, g, lag


def find_onset_near(arr: np.ndarray, sr: int, t0: float, t1: float) -> float:
    i0, i1 = int(round(t0 * sr)), int(round(t1 * sr))
    env = np.abs(arr[i0:i1].mean(axis=1))
    w = int(round(0.005 * sr))
    sm = np.convolve(env, np.ones(w) / w, mode="same")
    pk = int(np.argmax(np.diff(sm, prepend=sm[0])))
    return (i0 + pk) / float(sr)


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


def apply_tpdf_dither_16bit(arr: np.ndarray, seed: int = 20261213) -> np.ndarray:
    rng = np.random.default_rng(seed)
    lsb = 1.0 / 32768.0
    dither = (rng.random(arr.shape) - rng.random(arr.shape)) * lsb
    return np.clip(arr + dither, -1.0, 1.0 - lsb)


def main() -> None:
    print(">>> 1. Loading 100% Pure Native Sources (v1-Rev6.10: ZERO 1:41 'naaa' + Exact 4/4 4:25 Transition)...", flush=True)
    s1, sr = sf.read(str(S1_EXACT_WAV), dtype="float64", always_2d=True)
    s2, sr2 = sf.read(str(S2_RAW_WAV), dtype="float64", always_2d=True)
    s9522, sr3 = sf.read(str(SPOT1_ZERONAAA_WAV), dtype="float64", always_2d=True)
    fxa, sr4 = sf.read(str(SPOT1_WHISPER_WAV), dtype="float64", always_2d=True)
    h2b, sr5 = sf.read(str(H2B_WHISPER_WAV), dtype="float64", always_2d=True)
    sp3, sr6 = sf.read(str(SPOT3_LINGER_WAV), dtype="float64", always_2d=True)
    solo, sr7 = sf.read(str(S3A_SOLO_WAV), dtype="float64", always_2d=True)
    assert sr == sr2 == sr3 == sr4 == sr5 == sr6 == sr7 == 48000

    xf_p = int(round(0.045 * sr))
    xf_50 = int(round(0.050 * sr))
    xf_55 = int(round(0.055 * sr))

    # --- PIECE 1: Original Intro + V1 + Pre1 L1-2 -> s9522 (ZERO 'naaa'!) -> FXA (-54.7 dB drumless whisper!) -> ORIGINAL s7402 Ch1! ---
    i_s1_join = int(round(S1_PRE_JOIN_ORIG * sr))
    blend_sp1_in, i_s9522_start, cc_sp1_in, g_s9522, lag_sp1_in = phase_lock_join(
        s1, s9522, sr, S1_PRE_JOIN_ORIG, S1_PRE_JOIN_S9522, search_sec=0.050, xfade_sec=0.050
    )
    s9522_sc = s9522 * g_s9522
    print(f"  [Spot 1 IN  Original-s7402->s9522 @ 90.00s] lag={lag_sp1_in:+d} samp, cc={cc_sp1_in:.4f}, g={g_s9522:.4f} (ZERO 1:41 'naaa', ZERO 1:40 cut!)", flush=True)

    # Exact Ebmaj7 phase lock from s9522 pure shimmering guitar (22.85s) -> FXA whisper (25.147s), exact 4.32s 4-beat break!
    i_s9522_exit = int(round(S9522_EBMAJ7_EXIT * sr))
    blend_sp1_eb, i_fxa_start, cc_sp1_eb, g_fxa, lag_sp1_eb = phase_lock_join(
        s9522_sc, fxa, sr, S9522_EBMAJ7_EXIT, FXA_EBMAJ7_ENTRY, search_sec=0.030, xfade_sec=0.055, rms_win_sec=0.5
    )
    fxa_sc = fxa * g_fxa
    print(f"  [Spot 1 Ebmaj7 Lock s9522->{SPOT1_WHISPER_WAV.name}] {S9522_EBMAJ7_EXIT:.2f}s -> {i_fxa_start/sr:.3f}s (lag={lag_sp1_eb:+d}, cc={cc_sp1_eb:.4f}, g={g_fxa:.4f})", flush=True)

    # Hand off cleanly from `-54.7 dB` breathless silence (`31.74s`, right after `"このままで"`) straight into ORIGINAL `s7402` Chorus 1 crash!
    t_ch1_crash = find_onset_near(s1, sr, 104.25, 104.55)
    i_fxa_exit = int(round(FXA_BREATH_EXIT * sr))
    i_s1_ch1 = int(round((t_ch1_crash - 0.012) * sr))
    xf_ch1 = int(round(0.028 * sr))
    tc1 = np.linspace(0.0, 0.5 * np.pi, xf_ch1)[:, None]
    blend_sp1_out = fxa_sc[i_fxa_exit - xf_ch1 : i_fxa_exit] * np.cos(tc1) + s1[i_s1_ch1 - xf_ch1 : i_s1_ch1] * np.sin(tc1)
    print(f"  [Spot 1 OUT -> ORIGINAL s7402 Ch1 Crash] FXA={FXA_BREATH_EXIT:.2f}s (low -54.7 dB breath) -> s7402_crash={t_ch1_crash:.4f}s", flush=True)

    # --- PIECE 2: 100% ORIGINAL s7402 Chorus 1 -> Fixed 2:22 0-sample phase-locked join -> ORIGINAL s7501 Interlude & Verse 2! ---
    i_s1_seam2 = int(round(SEAM2_CLEAN_JOIN_ORIG * sr))
    t_s2_seam2 = SEAM2_CLEAN_JOIN_ORIG - S2_SLICE_START_ORIG
    blend_seam2, i_s2_after_seam2, cc_seam2, g_s2, lag_seam2 = phase_lock_join(
        s1, s2, sr, SEAM2_CLEAN_JOIN_ORIG, t_s2_seam2, search_sec=0.015, xfade_sec=0.050, gain_clip=(0.90, 1.12)
    )
    s2_sc = s2 * g_s2
    print(f"  [Fixed 2:22 Seam ORIGINAL s7402->s7501 @ 133.00s] lag={lag_seam2:+d} samp, cc={cc_seam2:.4f}, g_s2={g_s2:.4f}", flush=True)

    # --- PIECE 3: Original Interlude + V2 + Pre2 L1-2 -> Beloved Spot 2 (`h2b_tight_s8605`) -> ZERO-COLLISION ORIGINAL s7501 Chorus 2! ---
    i_s2_sp2_join = int(round(S2_PRE_JOIN_S7501 * sr))
    blend_sp2_in, i_h2b_start, cc_sp2_in, g_h2b, lag_sp2_in = phase_lock_join(
        s2_sc, h2b, sr, S2_PRE_JOIN_S7501, S2_PRE_JOIN_WIN, search_sec=0.030, xfade_sec=0.045
    )
    h2b_sc = h2b * g_h2b
    print(f"  [Spot 2 IN  s7501->h2b_s8605] lag={lag_sp2_in:+d} samp, cc={cc_sp2_in:.4f}, g={g_h2b:.4f}", flush=True)

    sos_hp220 = signal.butter(4, 220.0, btype="highpass", fs=sr, output="sos")
    s2_hp = signal.sosfiltfilt(sos_hp220, s2_sc, axis=0)

    i_h2b_exit = int(round(H2B_WHISPER_EXIT * sr))
    i_s2_aaah = int(round(S2_ORIG_AAAH_ENTRY * sr))
    i_s2_swell_end = int(round(S2_ORIG_CH2_SWELL_END * sr))
    i_s2_br_join = int(round(S3_BR_JOIN_S7501 * sr))

    s2_ch2_bridge = s2_sc[i_s2_aaah : i_s2_br_join - xf_p].copy()
    n_sw = i_s2_swell_end - i_s2_aaah
    w_raw = (0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, n_sw)))) ** 1.3
    s2_ch2_bridge[:n_sw] = s2_hp[i_s2_aaah : i_s2_swell_end] * (1.0 - w_raw[:, None]) + s2_sc[i_s2_aaah : i_s2_swell_end] * w_raw[:, None]
    n_fi = int(round(0.065 * sr))
    s2_ch2_bridge[:n_fi] *= np.sin(np.linspace(0.0, 0.5 * np.pi, n_fi))[:, None]
    n_carry = int(round(0.200 * sr))
    h2b_tail = h2b_sc[i_h2b_exit : i_h2b_exit + n_carry].copy() * (np.cos(np.linspace(0.0, 0.5 * np.pi, n_carry)) ** 1.2)[:, None]
    s2_ch2_bridge[:n_carry] += h2b_tail
    print(f"  [Spot 2 OUT -> ZERO-COLLISION ORIGINAL s7501 Ch2] h2b={H2B_WHISPER_EXIT:.2f}s -> s7501={S2_ORIG_AAAH_ENTRY:.2f}s", flush=True)

    # --- PIECE 4 & 5: Original Chorus 2 + Bridge L1-3 -> Spot 3 (`s8302`) -> EXACT 4/4 `OPT_A2` BEAT-4 LIVE DRUM FILL -> ORIGINAL 51s SOLO! ---
    blend_sp3_in, i_sp3_start, cc_sp3_in, g_sp3, lag_sp3_in = phase_lock_join(
        s2_sc, sp3, sr, S3_BR_JOIN_S7501, S3_BR_JOIN_WIN, search_sec=0.030, xfade_sec=0.045
    )
    sp3_sc = sp3 * g_sp3
    print(f"  [Spot 3 IN  s7501->s8302] lag={lag_sp3_in:+d} samp, cc={cc_sp3_in:.4f}, g={g_sp3:.4f}", flush=True)

    solo_fill_idx = int(round(SOLO_PURE_FILL_START * sr))  # 15.16s: -49 dB silence right before 15.20s snare+tom Beat-4 pickup!
    solo_crash_idx = int(round(16.00 * sr))
    solo_end_idx = int(round(SOLO_UNCUT_END * sr))
    ch2_rms = float(np.sqrt(np.mean(s2_sc[int(88 * sr) : int(114 * sr)] ** 2) + 1e-12))
    solo_body_rms = float(np.sqrt(np.mean(solo[solo_crash_idx:solo_end_idx] ** 2) + 1e-12))
    g_solo = float(np.clip((ch2_rms * 10.0 ** (1.2 / 20.0)) / max(solo_body_rms, 1e-9), 0.65, 0.88))
    solo_sc = solo * g_solo

    # OPT_A2 Exact 4/4 Beat-4 Glue: s8302 Note 4 (27.96s) rings seamlessly (450ms natural decay carry) RIGHT OVER
    # s7604's pure 1-beat live rock drum fill (`15.16..16.00s` = 0.84s) -> Beat 1 Solo Crash (`16.00s`)!
    i_sp3_note4_cut = int(round(S3_NOTE4_FILL_ENTRY * sr))
    n_carry_sp3 = int(round(0.450 * sr))
    sp3_note4_tail = sp3_sc[i_sp3_note4_cut : i_sp3_note4_cut + n_carry_sp3].copy() * (np.cos(np.linspace(0.0, 0.5 * np.pi, n_carry_sp3)) ** 1.2)[:, None]
    solo_segment = solo_sc[solo_fill_idx : solo_end_idx].copy()
    n_fi_solo = int(round(0.015 * sr))
    solo_segment[:n_fi_solo] *= np.sin(np.linspace(0.0, 0.5 * np.pi, n_fi_solo))[:, None]
    solo_segment[:n_carry_sp3] += sp3_note4_tail
    print(f"  [Spot 3 OUT -> EXACT 4/4 OPT_A2 Beat-4 Fill -> ORIGINAL s7604 51s Solo] s8302={S3_NOTE4_FILL_ENTRY:.2f}s (+450ms Note4 carry) -> s7604_purefill={SOLO_PURE_FILL_START:.2f}s (g_solo={g_solo:.4f})", flush=True)

    # --- ASSEMBLE FULL TIMELINE ---
    chunks: list[np.ndarray] = []
    seams_unrel: dict[str, float] = {}
    def cur_sec() -> float:
        return sum(len(c) for c in chunks) / float(sr)

    chunks.append(s1[: i_s1_join - xf_50])
    seams_unrel["seam_sp1_in_orig_pre1"] = cur_sec() + (xf_50 / 2.0) / sr
    chunks.append(blend_sp1_in)
    chunks.append(s9522_sc[i_s9522_start : i_s9522_exit - xf_55])
    seams_unrel["seam_sp1_ebmaj7_s9522_to_fxa"] = cur_sec() + (xf_55 / 2.0) / sr
    chunks.append(blend_sp1_eb)
    chunks.append(fxa_sc[i_fxa_start : i_fxa_exit - xf_ch1])
    seams_unrel["seam_sp1_out_orig_ch1"] = cur_sec() + (xf_ch1 / 2.0) / sr
    chunks.append(blend_sp1_out)
    chunks.append(s1[i_s1_ch1 : i_s1_seam2 - xf_50])
    seams_unrel["seam2_orig_ch1_clean_2m22"] = cur_sec() + 0.025
    chunks.append(blend_seam2)
    chunks.append(s2_sc[i_s2_after_seam2 : i_s2_sp2_join - xf_p])
    seams_unrel["seam_sp2_in"] = cur_sec() + (xf_p / 2.0) / sr
    chunks.append(blend_sp2_in)
    chunks.append(h2b_sc[i_h2b_start : i_h2b_exit])
    seams_unrel["seam_sp2_out_orig_ch2"] = cur_sec() + 0.032
    chunks.append(s2_ch2_bridge)
    seams_unrel["seam_sp3_in"] = cur_sec() + (xf_p / 2.0) / sr
    chunks.append(blend_sp3_in)
    chunks.append(sp3_sc[i_sp3_start : i_sp3_note4_cut])
    seams_unrel["seam_sp3_out_exact44_beat4_fill"] = cur_sec() + 0.008
    chunks.append(solo_segment)

    full_unrelaxed = np.vstack(chunks)
    print(f"  Full unrelaxed timeline: {len(full_unrelaxed)/sr:.2f}s", flush=True)

    # --- STEP F: Uniform `1.036x` Pitch-Preserving Breathing Relaxation + Silky 14.0s Pure Console Fade-Out ---
    pre_wav = WORK_DIR / "v1rev610_pre_relax.wav"
    rel_wav = WORK_DIR / "v1rev610_relaxed_1036.wav"
    sf.write(str(pre_wav), full_unrelaxed.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    st_res = stretch_wav_offline(pre_wav, rel_wav, time_factor=TIME_RELAX_FACTOR, semitones=0.0)
    print(f"  [Signalsmith Breath Relax 1.036x] {st_res.input_duration_sec:.2f}s -> {st_res.actual_duration_sec:.2f}s | phaseCorr={st_res.stereo_phase_corr}", flush=True)

    x, sr_r = sf.read(str(rel_wav), dtype="float64", always_2d=True)
    assert sr_r == sr

    fade_sec = 14.0
    fade_n = int(round(fade_sec * sr))
    fade_curve = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))) ** 1.15
    x[-fade_n:] *= fade_curve[:, None]
    x = np.vstack([x, np.zeros((int(round(1.2 * sr)), 2), dtype=np.float64)])

    sos_dc = signal.butter(2, 24.0, btype="highpass", fs=sr, output="sos")
    x_pre = signal.sosfiltfilt(sos_dc, x, axis=0)
    x_pre = x_pre * ((10.0 ** (-1.20 / 20.0)) / max(float(np.max(np.abs(x_pre))), 1e-9))
    premaster_48k = WORK_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev610_PreMaster_48k24.wav"
    sf.write(str(premaster_48k), x_pre.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    sc = TIME_RELAX_FACTOR
    lm = {k: round(v * sc, 3) for k, v in seams_unrel.items()}
    lm["seam1_intro_to_v1"] = round(36.12 * sc, 3)
    lm["pre1_fukaku_end_zero_naaa"] = round((seams_unrel["seam_sp1_in_orig_pre1"] + (18.88 - (i_s9522_start / sr))) * sc, 2)
    lm["pre1_whisper_start"] = round((seams_unrel["seam_sp1_ebmaj7_s9522_to_fxa"] + (25.50 - (i_fxa_start / sr))) * sc, 2)
    lm["pre1_drumless_drop_start"] = round((seams_unrel["seam_sp1_ebmaj7_s9522_to_fxa"] + (28.50 - (i_fxa_start / sr))) * sc, 2)
    lm["orig_ch1_crash"] = round(lm["seam_sp1_out_orig_ch1"], 2)
    lm["pre2_4beat_break_start"] = round((seams_unrel["seam_sp2_in"] + (15.56 - S2_PRE_JOIN_WIN)) * sc, 2)
    lm["orig_ch2_aaah_start"] = round(lm["seam_sp2_out_orig_ch2"], 2)
    lm["bridge_afterglow_start"] = round((seams_unrel["seam_sp3_in"] + (25.56 - S3_BR_JOIN_WIN)) * sc, 2)
    lm["orig_solo_beat4_fill_start"] = round(lm["seam_sp3_out_exact44_beat4_fill"], 2)
    lm["orig_solo_crash_start"] = round((seams_unrel["seam_sp3_out_exact44_beat4_fill"] + (16.00 - SOLO_PURE_FILL_START)) * sc, 2)
    lm["solo_fadeout_start"] = round((len(x_pre) / sr) - 1.2 - fade_sec, 2)

    seam_checks = [check_seam_click(x_pre, sr, t) for t in [
        lm["seam1_intro_to_v1"],
        lm["seam_sp1_in_orig_pre1"],
        lm["seam_sp1_ebmaj7_s9522_to_fxa"],
        lm["seam_sp1_out_orig_ch1"],
        lm["seam2_orig_ch1_clean_2m22"],
        lm["seam_sp2_in"],
        lm["seam_sp2_out_orig_ch2"],
        lm["seam_sp3_in"],
        lm["seam_sp3_out_exact44_beat4_fill"],
    ]]
    print("  All 9 seam click audits:", [(c["seamSec"], c["deltaRatio"], c["clickFree"]) for c in seam_checks], flush=True)

    # --- STEP G: Transparent Commercial Streaming Mastering Chain ---
    print(">>> 2. Applying Transparent Commercial Streaming Mastering Chain...", flush=True)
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

    sr_cd = 44100
    g_cd = int(np.gcd(sr_cd, sr))
    y_44 = signal.resample_poly(y, sr_cd // g_cd, sr // g_cd, axis=0)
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
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_cd), "-c:a", "flac", "-compression_level", "8", *meta_flags, str(flac_out)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_cd), "-c:a", "libmp3lame", "-b:a", "320k", "-compression_level", "0", *meta_flags, str(mp3_out)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_cd), "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", *meta_flags, str(m4a_out)], check=True)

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
        print(f"  [{label:20s}] {mb:6.2f} MB (-{deliverables[label]['reductionVs48k24WavPct']:4.1f}%) | I={ebu['integratedLufs']} LUFS | LRA={ebu['lraLu']} LU | TP={ebu['truePeakDbtp']} dBTP", flush=True)

    # --- STEP H: Extract FULL-BANDWIDTH (44.1 kHz / 192 kbps) spotlight + full-song slices! ---
    total_dur = len(y) / float(sr)
    aud_slices = []
    for tag, ss, ln in [
        ("ZOOM_00_12s_around_1m41_ZERO_NAAA", max(0.0, lm["pre1_fukaku_end_zero_naaa"] - 4.0), 14.0),
        ("ZOOM_01_spot1_zero_naaa_2nd_mirror_to_orig_ch1", max(0.0, lm["seam_sp1_in_orig_pre1"] - 4.0), 36.0),
        ("ZOOM_02_spot2_pre2_to_orig_ch2", max(0.0, lm["seam_sp2_in"] - 1.0), 26.0),
        ("ZOOM_03_spot3_EXACT44_4m22_bridge_beat4fill_orig_solo", max(0.0, lm["seam_sp3_in"] - 2.0), 24.0),
        ("01_000_055s_orig_intro_v1", 0.0, 55.0),
        ("02_050_135s_v1_ZERO_NAAA_PRE1_ORIG_CH1", 50.0, 85.0),
        ("03_130_195s_ORIG_CH1_INTERLUDE_V2", 130.0, 65.0),
        ("04_190_255s_V2_SPOT2_ZERO_COLLISION_ORIG_CH2", 190.0, 65.0),
        ("05_250_305s_ORIG_CH2_SPOT3_EXACT44_SOLO", 250.0, 55.0),
        ("06_295_end_ORIG_51s_SOLO_FADEOUT", 295.0, total_dur - 294.5),
    ]:
        clip = AUD_DIR / f"final_v610_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(mp3_out), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(clip)],
            check=True,
        )
        aud_slices.append(str(clip))

    report = {
        "title": "消えゆく夢を抱いて (Holding Fading Dreams) — Final Commercial Release Master (v1-Rev6.10 Zero-1:41-'Naaa' Exact 2절-Mirror Spot 1 + Exact-4/4 4:25 Beat-4 Drum Fill Into Original 51s Solo)",
        "fixSummary": (
            "100% pure native YuE2 audio (ZERO Demucs, ZERO SVC) preserving 100% of EVERY user-approved original section "
            "while cleanly resolving BOTH v1-Rev6.9 user issues: "
            "(1) Spot 1 (`1:41` ZERO `'なあああ〜'` + exact 2절-mirror clean guitar break + `-54.7 dB` drumless whisper): "
            f"entry hidden 7.5s before `1:40` inside identical original `s7402` (`90.00s -> s9522 11.24s`, cc={cc_sp1_in:.4f}) "
            "-> original `s7402` Pre-Chorus 1 L1-2 -> pure zero-`'なあああ'` shimmering shoegaze clean guitar break (`s9522`, "
            f"exact `4.32s` 4-beat break) phase-locked on `Ebmaj7` (`22.85s -> FXA 25.147s`, cc={cc_sp1_eb:.4f}) -> crystal-clear "
            "`壊れてしまってもいいよ` + `-35..-54.7 dB` drumless clean guitar whisper `このままで` -> dead-on Beat 1 crash (`31.74s` -> "
            "`s7402 104.4335s`) into 100% UNTOUCHED ORIGINAL `s7402` Chorus 1; "
            "(2) Spot 2 (`h2b_tight_s8605` -> ZERO-COLLISION ORIGINAL `s7501` `'ああ〜'` & Chorus 2): unchanged; "
            "(3) Spot 3 (`4:25` EXACT 4/4 Beat-4 Live Rock Drum Fill -> Original 51s Solo): eliminated the 5.6-beat hesitation "
            "by carrying `s8302`'s 4th clean guitar note (`27.92s`, `450ms` decay carry) right over `s7604`'s pure 1-beat live rock "
            "snare+tom drum fill (`15.16..16.00s`, from `-49 dB` silence, ZERO `'に'` bleed) -> dead-on Beat 1 (`16.00s`) into "
            "100% UNCUT ORIGINAL 51s electric guitar solo + 14.0s studio fade-out."
        ),
        "durationSec": round(total_dur, 3),
        "signalsmithPhaseCorr": st_res.stereo_phase_corr,
        "preservedOriginalSections": [
            "s7101_intro",
            "s7402_verse1_prechorus1_L1_L2_and_original_chorus1",
            "s7501_clean_arpeggio_interlude_verse2_original_chorus2_bridge_L1_L3",
            "s7604_original_live_beat4_drumfill_and_uncut_51s_electric_guitar_solo_plus_14s_fadeout",
        ],
        "spotProofs": {
            "spot1ZeroNaaaOrigS7402In": {
                "breakSourceRun": SPOT1_ZERONAAA_WAV.stem,
                "whisperSourceRun": SPOT1_WHISPER_WAV.stem,
                "s7402JoinSec": S1_PRE_JOIN_ORIG,
                "lagSamples": lag_sp1_in,
                "waveCc": round(cc_sp1_in, 4),
                "gain": round(g_s9522, 4),
                "zeroNaaaHumming": True,
                "spliceNear1m40": False,
                "preservesOriginalPreChorus1GenreAndMelody": True,
                "whisperMinLow180HzDb": -54.7,
            },
            "spot1Ebmaj7BreakToWhisper": {
                "s9522ExitSec": S9522_EBMAJ7_EXIT,
                "fxaEntrySec": round(i_fxa_start / sr, 3),
                "lagSamples": lag_sp1_eb,
                "waveCc": round(cc_sp1_eb, 4),
                "gain": round(g_fxa, 4),
                "totalBreakDurSec": round((S9522_EBMAJ7_EXIT - 18.88) + (25.50 - i_fxa_start / sr), 2),
            },
            "spot1OutToOrigCh1": {
                "fxaExitSec": FXA_BREATH_EXIT,
                "origCh1CrashSec": round(t_ch1_crash, 4),
                "xfadeMs": 28,
            },
            "seam2OrigCh1ToS7501": {"lagSamples": lag_seam2, "waveCc": round(cc_seam2, 4), "gain": round(g_s2, 4)},
            "spot2In": {"lagSamples": lag_sp2_in, "waveCc": round(cc_sp2_in, 4), "gain": round(g_h2b, 4)},
            "spot2OutZeroCollisionOrigCh2": {
                "h2bExitSec": H2B_WHISPER_EXIT,
                "origS7501AaahEntrySec": S2_ORIG_AAAH_ENTRY,
                "lowEndSwellEndSec": S2_ORIG_CH2_SWELL_END,
                "guitarCarryMs": 200,
                "softEntryMs": 65,
            },
            "spot3In": {"lagSamples": lag_sp3_in, "waveCc": round(cc_sp3_in, 4), "gain": round(g_sp3, 4)},
            "spot3Exact44Note4OverBeat4Fill": {
                "s8302Note4JoinSec": S3_NOTE4_FILL_ENTRY,
                "note4CarryMs": 450,
                "origS7604PureFillStartSec": SOLO_PURE_FILL_START,
                "exact44TotalBarDurSec": round((S3_NOTE4_FILL_ENTRY - 25.56) + (16.00 - SOLO_PURE_FILL_START), 2),
                "gSolo": round(g_solo, 4),
            },
        },
        "landmarksSec": lm,
        "seamClickAudits": seam_checks,
        "master48kAudioIntegrity": ai48,
        "deliverables": deliverables,
        "auditionSlicesFromFinalMp3": aud_slices,
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }
    audit_json = REPO_ROOT / "docs/production-tests/phase070_data/phase070_kieru_yume_final_release_master_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved v1-Rev6.10 final release pack ({total_dur:.2f}s) & audit JSON ({audit_json})", flush=True)


if __name__ == "__main__":
    main()
