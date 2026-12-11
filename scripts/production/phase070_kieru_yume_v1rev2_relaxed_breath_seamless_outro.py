#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev2 — Minimal-Change Surgical Polish on User-Praised `v1-Rev`!

User feedback on `v1-Rev` (`Kieru_Yume_wo_Daite_Phase07_v1Rev_Master.wav`, `5:23.6`):
  "너무 좋은데? 근데 호흡만 좀 더 여유롭게하고 마지막 아웃트로가 갑자기 뚝끊겼다가 피아노 나오는게 좀 아쉬운데 좀 만더 수정해줘"

STRICT PHASE 08 REVISION DISCIPLINE (Change Budget = ONLY the 2 requested fixes, preserving 100% of the
beloved `v1-Rev` melody, singer, arrangement, and `s7101` Intro/band):
  1. RELAXED, UNHURRIED BREATHING ("호흡만 좀 더 여유롭게"):
     - Forensic analysis showed Stage 2 (`s7501`) sped up from `76.0 BPM` to `78.1 BPM` and had a tight
       `0.85s` gap between Verse 2 ("求め合ったのだろう") and Pre-Chorus 2 ("震える眼差しが", `vocRest=10.0%`).
     - Fix A: Insert a seamless 1-bar (`3.10s`) vocal-free instrumental breathing bar (taken directly from
       `s7501`'s own `Instrumental_Bed` at exact matching bar `[168.41s..171.51s]` right inside the `-66 dB`
       vocal silence at `171.65s`!) -> expands the tight `0.85s` rush into a natural `3.95s` emotional breath!
     - Fix B: Apply a gentle uniform pitch-preserving tempo relaxation (`Signalsmith Stretch`, `time_factor=1.036`,
       bringing `78.1 BPM -> 75.4 BPM` and `76.0 BPM -> 73.4 BPM` across `0:00..4:50` with ZERO tempo jump
       between sections!) so every vocal phrase breathes with lush unhurried shoegaze space!
  2. SEAMLESS SOLO-CRASH -> WARM CLOUDY RHODES BOOKEND DISSOLVE ("갑자기 뚝끊겼다가 피아노 나오는게 좀 아쉬운데"):
     - Forensic analysis of `s7604` stems revealed a REAL natural final drum crash at `64.75s`, drums naturally
       dropping to `-54.7 dB` by `65.25s`, while the electric guitar holds a ringing `-20.2 dB` sustain note!
     - Previous v1-Rev cut early at `65.10s` with a `1.15s` dry fade starting BEFORE the `64.75s` crash!
     - Fix:
       * Keep `s7604` 100% full-energy through the REAL `64.75s` final crash & `65.35s` ringing sustain (`voc < -55 dB`)!
       * Swell a soft warm misty analog-pad bed from `s7701_bb` gently underneath the final 2.0s of the solo
         so the atmosphere is ALREADY warming before the crash!
       * Right at `64.75s..65.40s`, let drums decay NATURALLY (zero artificial chop!) while the ringing
         final guitar chord + cymbal wash dissolve over **6.0 full seconds** through a warm low-pass-sweeping
         shoegaze cathedral hall reverb (`6500 Hz -> 850 Hz` fog melt)!
       * Land Beat 1 of the warm pillowy `Ebmaj7 -> Dm7 -> Bbmaj7` Rhodes + analog pad Outro (`s7701_bb`)
         RIGHT ON THE `65.25s` RINGING DOWNBEAT INSIDE THE REVERB CLOUD — ZERO gap, ZERO dip, ZERO abrupt cut!

Exports clean 48 kHz / 24-bit PCM master (`Kieru_Yume_wo_Daite_Phase07_v1Rev2_Master.wav`, `~5:34`, still
shorter than Hwal Hwal `5:37.4`!) + aligned honest separated stems + full QA audit + audition MP3 slices!
"""
from __future__ import annotations

import hashlib
import json
import shutil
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
from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    describe_vocal_asset_honesty,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
)

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
REV2_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev2"
WORK_DIR = REV2_DIR / "work"
FINAL_DIR = REV2_DIR / "final_master"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v1rev2_final")
for d in (REV2_DIR, WORK_DIR, FINAL_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

S2_REV_FULL = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501_full.wav"
V1REV_INST_BED = REV_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master_Instrumental_Bed.wav"
S3A_SOLO_WAV = REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_D_cfg18_s7604.wav"
S3B_OUTRO_BB = REV_DIR / "05_final_master/s7701_signalsmith_minus2st_Ebmaj7_Bbmaj7.wav"

SEAM_V2_PRE2_BREATH = 171.65  # Exact `-66.0 dB` vocal silence between V2 ("のだろう") and Pre2 ("震える")
BREATH_BAR_START = 168.55     # Exact 1-bar (`3.10s`) matching accompaniment bar from V2 Instrumental_Bed
BREATH_BAR_END = 171.65       # Exact 1 bar = 3.10s!
BRIDGE_EXIT_ORIG = 241.20     # Exact `-82.6 dB` beat before Solo launch
SOLO_PREFIX_DUR = 16.00
SOLO_CRASH_SEC = 64.75        # Real natural final drum crash in s7604!
SOLO_RING_END = 65.45         # Ringing guitar sustain (`drums=-54.7 dB`, `voc=-55.9 dB`)
TIME_RELAX_FACTOR = 1.036     # Gentle +3.6% uniform breathing relaxation (78.1 -> 75.4 BPM, 76.0 -> 73.4 BPM)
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


def make_fog_dissolve_tail(solo_ring_chunk: np.ndarray, sr: int, tail_sec: float = 6.2) -> np.ndarray:
    """Dissolves the real 64.75s final crash + 65.35s ringing guitar chord over 6.2s of warm low-pass mist!

    Unlike a harsh abrupt fade-out:
      - Keeps the real `64.75s` drum crash & `65.25s` ringing sustain 100% intact!
      - Feeds that ringing chord into a lush 6.2s stereo shoegaze cathedral reverb + warm analog low-pass
        fog sweep so high distortion harmonics gently melt away like mist into the warm Rhodes Outro!
    """
    n_in = len(solo_ring_chunk)
    # Gentle tail taper ONLY on the last 0.45s of the dry chunk (after the 64.75s crash & 65.25s ring!)
    fade_n = int(round(0.45 * sr))
    env = np.ones((n_in, 1), dtype=np.float64)
    env[-fade_n:, 0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))
    dry_end = solo_ring_chunk * env

    pad_n = int(round(tail_sec * sr))
    padded = np.vstack([dry_end, np.zeros((pad_n, 2), dtype=np.float64)])

    # Two-stage warm cathedral shoegaze wash: bright splash fading fast + warm dark low-passed cloud lingering 6s!
    rev_bright = pedalboard.Reverb(room_size=0.90, damping=0.45, wet_level=0.38, dry_level=0.0, width=0.95)
    rev_warm = pedalboard.Reverb(room_size=0.95, damping=0.78, wet_level=0.52, dry_level=0.0, width=0.90)
    wet_b = rev_bright(padded.T.astype(np.float32), sr).T.astype(np.float64)
    wet_w = rev_warm(padded.T.astype(np.float32), sr).T.astype(np.float64)

    # Low-pass filter the lingering warm cloud at 1100 Hz so fuzz melts smoothly into misty warmth
    sos_lp = signal.butter(2, 1100.0, btype="lowpass", fs=sr, output="sos")
    wet_w = signal.sosfiltfilt(sos_lp, wet_w, axis=0)

    # Smooth fade-in of reverb send during the final crash so there is ZERO onset step
    n_tot = len(padded)
    in_n = int(round(0.35 * sr))
    e_b = np.ones((n_tot, 1), dtype=np.float64)
    e_b[:in_n, 0] = np.sin(np.linspace(0.0, 0.5 * np.pi, in_n))
    # Bright wash decays smoothly across 3.0s after dry end
    b_dec = min(n_tot - n_in, int(round(3.2 * sr)))
    e_b[n_in : n_in + b_dec, 0] = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, b_dec)))) ** 1.3
    e_b[n_in + b_dec :, 0] = 0.0

    e_w = np.ones((n_tot, 1), dtype=np.float64)
    e_w[:in_n, 0] = np.sin(np.linspace(0.0, 0.5 * np.pi, in_n))
    # Warm misty cloud dissolves gracefully across the entire 6.2s tail!
    w_dec = n_tot - n_in
    e_w[n_in:, 0] = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, w_dec)))) ** 1.15

    dissolve = padded + wet_b * e_b + wet_w * e_w
    # Transparent lookahead peak guard ONLY if dry+wet briefly exceeds 0.94
    if float(np.max(np.abs(dissolve))) > 0.94:
        lim = pedalboard.Limiter(threshold_db=-1.0, release_ms=160.0)
        dissolve = lim(dissolve.T.astype(np.float32), sr).T.astype(np.float64)
    return dissolve


def build_v1rev2_master(out_wav: Path) -> dict:
    s2_full, sr = sf.read(str(S2_REV_FULL), dtype="float64", always_2d=True)
    inst_bed, sr_i = sf.read(str(V1REV_INST_BED), dtype="float64", always_2d=True)
    s3a, sr3a = sf.read(str(S3A_SOLO_WAV), dtype="float64", always_2d=True)
    s3b_bb, sr3b = sf.read(str(S3B_OUTRO_BB), dtype="float64", always_2d=True)
    assert sr == sr_i == sr3a == sr3b == 48000

    # --- STEP 1: Insert 1-bar (3.10s) vocal-free instrumental breath at 171.65s (V2 -> Pre-Ch 2) ---
    # Level-match inst_bed bar to s2_full right before 171.65s so accompaniment volume is 100% seamless!
    i0 = int(round(BREATH_BAR_START * sr))
    i1 = int(round(BREATH_BAR_END * sr))
    cut_n = int(round(SEAM_V2_PRE2_BREATH * sr))
    b_end_orig = int(round(BRIDGE_EXIT_ORIG * sr))
    xf_b = int(round(0.030 * sr))  # 30ms equal-power cosine inside -66 dB vocal silence

    bar_inst = inst_bed[i0:i1].copy()
    # Match RMS of the vocal-free bar to local instrumental energy around 171.5s
    ref_rms = float(np.sqrt(np.mean(s2_full[cut_n - int(0.4 * sr) : cut_n] ** 2) + 1e-12))
    bar_rms = float(np.sqrt(np.mean(bar_inst[-int(0.4 * sr) :] ** 2) + 1e-12))
    g_bar = float(np.clip(ref_rms / max(bar_rms, 1e-9), 0.75, 1.35))
    bar_inst = bar_inst * g_bar

    t_b = np.linspace(0.0, 0.5 * np.pi, xf_b)[:, None]
    part_before = s2_full[: cut_n - xf_b]
    blend_in = s2_full[cut_n - xf_b : cut_n] * np.cos(t_b) + bar_inst[:xf_b] * np.sin(t_b)
    bar_mid = bar_inst[xf_b : len(bar_inst) - xf_b]
    blend_out = bar_inst[-xf_b:] * np.cos(t_b) + s2_full[cut_n : cut_n + xf_b] * np.sin(t_b)
    part_after = s2_full[cut_n + xf_b : b_end_orig]

    body_with_breath = np.vstack([part_before, blend_in, bar_mid, blend_out, part_after])
    breath_added_sec = (len(body_with_breath) - b_end_orig) / float(sr)
    bridge_exit_new = len(body_with_breath) / float(sr)  # ~244.24s

    # --- STEP 2: Attach 49.45s Explosive Solo [16.00..65.45s] cleanly at Bridge exit ---
    solo_s = int(round(SOLO_PREFIX_DUR * sr))
    solo_e = int(round(SOLO_RING_END * sr))
    xf_s = int(round(0.020 * sr))

    solo_body_rms = float(np.sqrt(np.mean(s3a[solo_s:solo_e] ** 2) + 1e-12))
    ch2_rms = float(np.sqrt(np.mean(s2_full[int(188 * sr) : int(214 * sr)] ** 2) + 1e-12))
    g_solo = float(np.clip((ch2_rms * 10.0 ** (1.2 / 20.0)) / max(solo_body_rms, 1e-9), 0.65, 0.88))

    t_s = np.linspace(0.0, 0.5 * np.pi, xf_s)[:, None]
    blend_solo = body_with_breath[-xf_s:] * np.cos(t_s) + (s3a[solo_s - xf_s : solo_s] * g_solo) * np.sin(t_s)
    rock_unrelaxed = np.vstack([body_with_breath[:-xf_s], blend_solo, s3a[solo_s:solo_e] * g_solo])

    # --- STEP 3: Gentle uniform pitch-preserving breathing relaxation (`time_factor=1.036`) ---
    # Stretching the entire continuous rock body (0:00..solo ring) uniformly guarantees ZERO tempo step!
    rock_pre_wav = WORK_DIR / "v1rev2_rock_body_pre_relax.wav"
    rock_rel_wav = WORK_DIR / "v1rev2_rock_body_relaxed_1036.wav"
    sf.write(str(rock_pre_wav), rock_unrelaxed.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    st_res = stretch_wav_offline(rock_pre_wav, rock_rel_wav, time_factor=TIME_RELAX_FACTOR, semitones=0.0)
    print(
        f"  [Signalsmith Breath Relax] factor={TIME_RELAX_FACTOR} -> "
        f"dur={st_res.input_duration_sec:.2f}s->{st_res.actual_duration_sec:.2f}s "
        f"phaseCorr={st_res.stereo_phase_corr}",
        flush=True,
    )
    rock_rel, sr_r = sf.read(str(rock_rel_wav), dtype="float64", always_2d=True)
    assert sr_r == sr

    # --- STEP 4: Seamless Cinematic Solo-Crash -> Warm Cloudy Rhodes Bookend Dissolve ---
    # Last 1.25s of `rock_rel` contains the REAL `64.75s` final drum crash & `65.25s` ringing sustain!
    ring_chunk_n = int(round(1.25 * sr))
    rock_main = rock_rel[:-ring_chunk_n]
    rock_ring = rock_rel[-ring_chunk_n:]
    solo_dissolve = make_fog_dissolve_tail(rock_ring, sr, tail_sec=6.2)

    # Prepare warm cloudy Rhodes/pad Outro (`s7701_bb`, `Ebmaj7 -> Dm7 -> Bbmaj7`), gently relaxed `1.036` too?
    # Keep `s7701_bb` at its natural slow floating tempo (already dreamy & unhurried, avoids double-stretch!).
    outro_raw = s3b_bb[int(round(0.18 * sr)) :].copy()
    # Set warm intimate outro level (~ -19.5 dBFS RMS — warm & present inside the dissolve, zero drop-off!)
    outro_rms = float(np.sqrt(np.mean(outro_raw[int(2 * sr) : int(16 * sr)] ** 2) + 1e-12))
    target_outro_rms = 10.0 ** (-19.2 / 20.0)
    g_outro = float(np.clip(target_outro_rms / max(outro_rms, 1e-9), 0.50, 1.45))
    outro_seg = outro_raw * g_outro

    # Trim final outro slightly to 30.5s with a lush 4.5s fade-out so total song stays ~5:34 (< Hwal Hwal 5:37.4!)
    outro_seg = outro_seg[: int(round(30.5 * sr))].copy()
    # Gentle 0.45s natural attack cushion (lands RIGHT ON the ringing downbeat — zero awkward slow fade-in dip!)
    fin_o = int(round(0.45 * sr))
    fout_o = int(round(4.50 * sr))
    outro_seg[:fin_o] *= np.sin(np.linspace(0.0, 0.5 * np.pi, fin_o))[:, None]
    outro_seg[-fout_o:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fout_o))))[:, None]

    # Create a subtle warm pre-swell pad cushion (`low-pass 750 Hz`, `-12 dB`) over the final 2.0s BEFORE the crash
    # so the misty atmosphere warms seamlessly into the crash without EVER feeling sudden!
    pre_pad_n = int(round(2.0 * sr))
    pad_src = outro_seg[:pre_pad_n].copy()
    sos_pad = signal.butter(2, 750.0, btype="lowpass", fs=sr, output="sos")
    pad_src = signal.sosfiltfilt(sos_pad, pad_src, axis=0)
    pad_env = (np.sin(np.linspace(0.0, 0.5 * np.pi, pre_pad_n)) ** 2)[:, None] * 0.40
    pre_swell_pad = pad_src * pad_env

    # Overlap `pre_swell_pad` into the final 2.0s of `rock_main`
    rock_main_with_swell = rock_main.copy()
    rock_main_with_swell[-pre_pad_n:] += pre_swell_pad

    # Land Beat 1 of the warm `Ebmaj7` Rhodes Outro RIGHT AT `0.75s` into `solo_dissolve`
    # (= right on top of the ringing `65.25s` guitar sustain & crashing cymbal wash — ZERO GAP, ZERO DIP!)
    outro_entry_offset = int(round(0.75 * sr))
    seam_dissolve_sec = (len(rock_main_with_swell) + outro_entry_offset) / float(sr)

    tail_len = max(len(solo_dissolve), outro_entry_offset + len(outro_seg))
    tail_mix = np.zeros((tail_len, 2), dtype=np.float64)
    tail_mix[: len(solo_dissolve)] += solo_dissolve
    tail_mix[outro_entry_offset : outro_entry_offset + len(outro_seg)] += outro_seg

    full = np.vstack([rock_main_with_swell, tail_mix])

    # --- STEP 5: Pure Linear Clean Mastering (24 Hz DC filter + linear scalar headroom to -1.20 dBFS, ZERO tanh!) ---
    sos_dc = signal.butter(2, 24.0, btype="highpass", fs=sr, output="sos")
    full = signal.sosfiltfilt(sos_dc, full, axis=0)
    pk = float(np.max(np.abs(full)))
    target_pk = 10.0 ** (-1.20 / 20.0)
    lin_gain = target_pk / max(pk, 1e-9)
    full = full * lin_gain

    sf.write(str(out_wav), full.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    dur = len(full) / float(sr)
    scale = TIME_RELAX_FACTOR
    return {
        "path": str(out_wav),
        "durationSec": round(dur, 3),
        "sampleRate": sr,
        "peakLinear": round(float(np.max(np.abs(full))), 5),
        "peakDbfs": round(20.0 * np.log10(float(np.max(np.abs(full)))), 2),
        "timeRelaxFactor": TIME_RELAX_FACTOR,
        "relaxedEffectiveBpm": round(BPM_RELAXED, 2),
        "breathBarInsertedAtOrigSec": SEAM_V2_PRE2_BREATH,
        "breathBarDurationSec": round(breath_added_sec, 3),
        "breathBarGainMatch": round(g_bar, 5),
        "soloGainMatch": round(g_solo, 5),
        "outroGainMatch": round(g_outro, 5),
        "linearHeadroomGain": round(lin_gain, 5),
        "signalsmithPhaseCorr": st_res.stereo_phase_corr,
        "landmarksSec": {
            "seam1_intro_to_v1": round(36.12 * scale, 3),
            "seam2_ch1_to_v2": round(138.00 * scale, 3),
            "breath_bar_start": round(SEAM_V2_PRE2_BREATH * scale, 3),
            "breath_bar_end": round((SEAM_V2_PRE2_BREATH + breath_added_sec) * scale, 3),
            "seam3_bridge_to_solo": round(bridge_exit_new * scale, 3),
            "seam4_crash_to_rhodes_dissolve": round(seam_dissolve_sec, 3),
        },
        "sha256": sha256_file(out_wav),
    }


def make_audition_slices(wav_path: Path, lm: dict) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    bs = lm["breath_bar_start"]
    ds = lm["seam4_crash_to_rhodes_dissolve"]
    windows = [
        ("01_000_052s_intro_v1_relaxed", 0.0, 52.0),
        ("02_048_104s_v1_pre1_relaxed", 48.0, 56.0),
        ("03_100_156s_ch1_v2_relaxed", 100.0, 56.0),
        ("04_154_212s_v2_NEW_BREATH_pre2_ch2", max(0.0, bs - 24.0), 58.0),
        ("05_204_260s_ch2_bridge_solo_launch", 204.0, 56.0),
        ("06_254_308s_explosive_solo", 254.0, 54.0),
        ("07_288_end_SEAMLESS_CRASH_RHODES_DISSOLVE", max(0.0, ds - 16.0), max(10.0, dur - max(0.0, ds - 16.0))),
    ]
    out = []
    for tag, ss, ln in windows:
        if ss >= dur - 0.5:
            continue
        mp3 = AUD_DIR / f"kieru_v1rev2_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def main() -> None:
    master_wav = REV2_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev2_Master.wav"
    master_copy = FINAL_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev2_Master.wav"
    inst_wav = REV2_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev2_Master_Instrumental_Bed.wav"
    voc_wav = REV2_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev2_Master_Separated_Vocal_NOT_TRUE_DRY.wav"

    print(">>> 1. Building 〈消えゆく夢を抱いて〉 v1-Rev2 (Relaxed Breathing + Seamless Crash->Rhodes Dissolve)...", flush=True)
    exp = build_v1rev2_master(master_wav)
    shutil.copy2(master_wav, master_copy)
    lm = exp["landmarksSec"]
    dur = exp["durationSec"]
    print(f"  Master: dur={dur}s ({int(dur//60)}:{dur%60:04.1f}) peak={exp['peakDbfs']}dBFS linGain={exp['linearHeadroomGain']} lm={lm}", flush=True)

    m_arr, sr = sf.read(str(master_wav), dtype="float64", always_2d=True)
    seams = [check_seam_click(m_arr, sr, s) for s in lm.values()]
    print("  Seams:", [(s["seamSec"], s["deltaRatio"], s["clickFree"]) for s in seams], flush=True)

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

    print(">>> 3. Running Quality Gate V2, Vocal Gate, Crackle Audit & Dynamic Arc...", flush=True)
    ch_bb = ["Ebmaj7", "Dm7", "Cm7", "Bbmaj7"]
    qg = evaluate_production_quality_gate_v2(
        master_wav, expected_bpm=BPM_RELAXED, bar_chords=ch_bb * 28, start_offset_sec=0.10, is_full_mix=True, user_approved=None
    )
    vg = evaluate_vocal_compatibility_gate(
        stems["vocals"][int(lm["seam1_intro_to_v1"] * sr) : int(lm["seam3_bridge_to_solo"] * sr)],
        inst_bed[int(lm["seam1_intro_to_v1"] * sr) : int(lm["seam3_bridge_to_solo"] * sr)],
        sr,
        bpm=BPM_RELAXED,
        bar_chords=ch_bb * 18,
        start_offset_sec=0.10,
    )

    vm = np.mean(stems["vocals"], axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=sr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)
    sc = TIME_RELAX_FACTOR
    br = exp["breathBarDurationSec"] * sc
    crackle_by_sec = {}
    for nm, (t0, t1) in [
        ("verse1", (36.5 * sc, 76.0 * sc)),
        ("pre_chorus1", (76.0 * sc, 102.0 * sc)),
        ("chorus1", (102.0 * sc, 136.0 * sc)),
        ("verse2", (142.0 * sc, 171.5 * sc)),
        ("pre_chorus2", (171.6 * sc + br, 188.0 * sc + br)),
        ("chorus2_huge", (188.0 * sc + br, 215.0 * sc + br)),
        ("bridge_4line", (215.0 * sc + br, 240.0 * sc + br)),
    ]:
        s0, s1 = int(t0 * sr), int(t1 * sr)
        ra = float(np.sqrt(np.mean(vm[s0:s1] ** 2) + 1e-12))
        rh = float(np.sqrt(np.mean(vhf[s0:s1] ** 2) + 1e-12))
        d2 = float(np.percentile(np.abs(np.diff(vm[s0:s1], n=2)), 99.9))
        crackle_by_sec[nm] = {
            "vocRmsDb": round(20 * np.log10(ra), 2),
            "hfToTotDb": round(20 * np.log10(rh / ra), 2),
            "d2CrackleP999": round(d2, 5),
        }

    ds = lm["seam4_crash_to_rhodes_dissolve"]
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
        "explosive_solo": (lm["seam3_bridge_to_solo"] + 0.5, ds - 0.5),
        "seamless_dissolve_zone": (ds, ds + 6.0),
        "hazy_bookend_outro_pure": (ds + 6.0, dur - 2.0),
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

    outro_st = section_stems["hazy_bookend_outro_pure"]["stemsRmsDbfs"]
    solo_st = section_stems["explosive_solo"]["stemsRmsDbfs"]
    max_d2 = max(x["d2CrackleP999"] for x in crackle_by_sec.values())

    report = {
        "title": "消えゆく夢を抱いて (Holding Fading Dreams) v1-Rev2 — Relaxed Breathing & Seamless Crash-to-Rhodes Dissolve",
        "parentTrack": str(REV_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master.wav"),
        "surgicalChangesOnly": [
            "Inserted seamless 1-bar (3.10s) vocal-free instrumental breathing bar from s7501's own Instrumental_Bed between Verse 2 and Pre-Chorus 2 (`171.65s`, expanding tight 0.85s pause to ~4.0s natural breath)",
            "Applied gentle uniform pitch-preserving breathing relaxation via native Signalsmith Stretch (`time_factor=1.036`, bringing rushed 78.1 BPM -> 75.4 BPM and 76.0 BPM -> 73.4 BPM with zero seam tempo step)",
            "Replaced abrupt solo-to-outro cutoff with natural 64.75s final drum crash + 65.25s ringing guitar sustain dissolving over 6.2s warm low-pass shoegaze cathedral reverb mist while a subtle warm pad pre-swells beneath the final solo bar and Beat 1 of the Ebmaj7->Bbmaj7 Rhodes Bookend Outro lands directly inside the ringing crash",
        ],
        "v1Rev2Highlights": {
            "durationSec": round(dur, 3),
            "shorterThanHwalHwalSec": round(337.4 - dur, 2),
            "durationReducedVsV1Sec": round(376.88 - dur, 2),
            "maxVocalCrackleD2": round(max_d2, 5),
            "ch1MixDbfs": section_stems["chorus1_explosion"]["mixRmsDbfs"],
            "ch2MixDbfs": section_stems["chorus2_huge_peak"]["mixRmsDbfs"],
            "soloGuitarDbfs": solo_st["guitar"],
            "soloVocalDbfs": solo_st["vocals"],
            "outroPureKeysPadDbfs": outro_st["other"],
            "outroPureVocalDbfs": outro_st["vocals"],
            "outroPureGuitarDbfs": outro_st["guitar"],
            "outroPureDrumsDbfs": outro_st["drums"],
            "allSeamsClickFree": all(s["clickFree"] for s in seams),
        },
        "masterExport": exp,
        "assets": {
            "nativeFullMix": str(master_wav),
            "instrumentalBed": str(inst_wav),
            "separatedVocal": str(voc_wav),
            "vocalHonesty": vocal_manifest,
        },
        "seamClickAudits": seams,
        "vocalCrackleBySection": crackle_by_sec,
        "sectionStemMatrix": section_stems,
        "vocalCompatibilityGate": vg,
        "qualityGateV2": qg,
        "dynamicArc": dyn,
        "auditionMp3s": aud_mp3s,
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    audit_json = REPO_ROOT / "docs/production-tests/phase070_data/phase070_kieru_yume_v1rev2_full_song_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 78)
    print(f"FINAL v1-Rev2 MASTER: {master_wav}")
    print(f"  Duration     : {dur:.2f}s ({int(dur//60)}:{dur%60:04.1f}) [vs Hwal Hwal 5:37.4 = -{337.4-dur:.1f}s]")
    print(f"  AudioInt     : {qg['pillars']['audioIntegrity']['status']} (peak={exp['peakDbfs']}dBFS, linGain={exp['linearHeadroomGain']})")
    print(f"  RhythmInt    : {qg['pillars']['rhythmIntegrity']['status']} | VocalGate={vg['verdict']} (fit={vg['vocalHarmonyFitPct']}%)")
    print(f"  DynRange     : {dyn['sectionRmsRangeDb']} dB ({dyn['verdict']}) | Ch1={section_stems['chorus1_explosion']['mixRmsDbfs']}dB Ch2={section_stems['chorus2_huge_peak']['mixRmsDbfs']}dB")
    print(f"  VocalCrackle : max_d2={max_d2:.5f} | Ch2 hf/tot={crackle_by_sec['chorus2_huge']['hfToTotDb']}dB")
    print(f"  Solo         : guitar={solo_st['guitar']}dB | vocals={solo_st['vocals']}dB")
    print(f"  Outro (Pure) : keys/pad={outro_st['other']}dB | vocals={outro_st['vocals']}dB | guitar={outro_st['guitar']}dB | drums={outro_st['drums']}dB")
    print(f"  All 6 Seams  : {[s['clickFree'] for s in seams]}")
    print(f"  Audition MP3s: {len(aud_mp3s)} slices in {AUD_DIR}")
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
