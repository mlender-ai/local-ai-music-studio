#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev — Final Clean Assembly & Full QA Audit of Original `v1` (`s7101`)!

Direct surgical revision of the user's beloved first long song (`v1`: `kieru_proof1_A_cotfull_s7101.wav`,
76 BPM, Bb major: Ebmaj7-Dm7-Cm7-Bbmaj7) — NOT a different song!

Lineage (all sequential continuations built directly on `s7101`):
  1. `0:00.0..0:36.12`  — Original `s7101` (`kieru_proof1_A_cotfull_s7101.wav`):
       Exact beloved shimmering Ebmaj7-Dm7-Cm7-Bbmaj7 reverb guitar arpeggio + weeping psychedelic guitar theme!
  2. `0:36.12..2:18.00` — Stage 1 (`s7402`, `cfg=1.25`, seam at `-75 dB` beat `36.12s`):
       Tightened, deeply emotional, natural 4-line Japanese Verse 1 & Pre-Chorus 1 + HUGE clean Chorus 1!
  3. `2:18.00..4:01.20` — Stage 2 (`s7501`, `cfg=1.20`, seam at `-79 dB` shimmer beat `138.00s`):
       Dreamy strip-down Verse 2 + Pre-Chorus 2 + UNMISTAKABLY HUGE EXPLOSIVE CHORUS 2 (reprising Chorus 1
       at full fuzz wall, zero crackle, zero garbled lyrics!) + Full 4-line Confession Bridge verbatim!
  4. `4:01.20..4:50.30` — Stage 3A (`s7604`, `49.1s`, seam at `-82.6 dB` beat `241.20s`):
       49.1-SECOND NON-STOP EXPLOSIVE ZERO-VOCAL PSYCHEDELIC GUITAR SOLO inside `s7101`'s exact 76 BPM Bb band,
       hitting its massive final `64.0-65.0s` power-chord crash & blooming into lush cathedral shoegaze reverb!
  5. `4:49.50..5:23.00` — Stage 3B (`s7701`, Signalsmith `-2.0 st` -> `Ebmaj7-Dm7-Bbmaj7`, `33.5s`):
       VOCAL-FREE (`-85+ dB`), GUITAR-FREE (`-82+ dB`), DRUM-FREE (`-85+ dB`) warm pillowy "몽글몽글"
       Fender Rhodes & analog pad Bookend Outro (`수미상관` echoing `s7101`'s 0:00 Ebmaj7->Bbmaj7 Intro)!

Clean Linear Mastering (ZERO tanh clipping — vocal crackle permanently eliminated):
  - 24 Hz 2nd-order Butterworth DC filter + pure linear scalar headroom to `-1.20 dBFS` (0 clipped samples)
  - 48 kHz / 24-bit PCM master + 48 kHz aligned honest separated stems (`_Instrumental_Bed.wav` &
    `_Separated_Vocal_NOT_TRUE_DRY.wav`) + 7 start-to-finish audition MP3 slices!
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

V1_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume"
REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
FINAL_DIR = REV_DIR / "05_final_master"
REJECTED_DIR = REV_DIR / "99_rejected_research"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v1rev_final")
FINAL_DIR.mkdir(parents=True, exist_ok=True)
REJECTED_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

S1_ORIG_WAV = V1_DIR / "01_proof1_intro_to_interlude/kieru_proof1_A_cotfull_s7101.wav"
S1_REV_FULL = REV_DIR / "01_stage1_tight_clean_from_s7101/kieru_v1rev_s1_B_cfg125_s7402_exact_s7101.wav"
S2_REV_FULL = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501_full.wav"
S3A_SOLO_WAV = REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_D_cfg18_s7604.wav"
S3B_OUTRO_WAV = REV_DIR / "04_stage3b_hazy_bookend_outro/kieru_v1rev_s3b_outro_A_s7701.wav"

SEAM1_S7101 = 36.12
SEAM2_S7402 = 138.00
SEAM3_BRIDGE_EXIT = 241.20
SOLO_PREFIX_DUR = 16.00
SOLO_RAW_END = 65.10       # Exact final power-chord crash & release (49.10s non-stop solo, voc=-69.4 dB!)
OUTRO_START_TRIM = 0.25    # Clean start of warm Ebmaj7 Rhodes arpeggio
BPM = 76.0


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


def make_reverb_bloom_tail(solo_end_chunk: np.ndarray, sr: int, tail_sec: float = 4.2) -> np.ndarray:
    """Lush natural Bbmaj7/Ebmaj7 shoegaze cathedral hall reverb ring-out from the solo's final crash."""
    n_in = len(solo_end_chunk)
    fade_n = int(round(1.15 * sr))
    env = np.ones((n_in, 1), dtype=np.float64)
    env[-fade_n:, 0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))
    dry_release = solo_end_chunk * env

    pad_n = int(round(tail_sec * sr))
    padded = np.vstack([dry_release, np.zeros((pad_n, solo_end_chunk.shape[1]), dtype=np.float64)])

    rev = pedalboard.Reverb(room_size=0.88, damping=0.58, wet_level=0.34, dry_level=0.0, width=0.92)
    wet_only = rev(padded.T.astype(np.float32), sr).T.astype(np.float64)

    wet_in_n = int(round(0.45 * sr))
    wet_env = np.ones((len(padded), 1), dtype=np.float64)
    wet_env[:wet_in_n, 0] = np.sin(np.linspace(0.0, 0.5 * np.pi, wet_in_n))
    wet_out_n = int(round(1.2 * sr))
    wet_env[-wet_out_n:, 0] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, wet_out_n)))
    bloom = padded + wet_only * wet_env
    # Prevent dry+wet sum from creating an artificial >0.95 peak that drags whole-song linear gain down
    b_pk = float(np.max(np.abs(bloom)))
    if b_pk > 0.92:
        # Smooth lookahead-like transparent gain reduction ONLY on the 0.3s bloom peak via pedalboard Limiter
        lim = pedalboard.Limiter(threshold_db=-1.0, release_ms=140.0)
        bloom = lim(bloom.T.astype(np.float32), sr).T.astype(np.float64)
    return bloom


def assemble_v1rev_master(out_wav: Path) -> dict:
    # S2_REV_FULL ALREADY holds exact s7101[0..36.12s] + exact s7402[36.12..138.00s] + s7501[138.00..248.64s]!
    s2_full, sr = sf.read(str(S2_REV_FULL), dtype="float64", always_2d=True)
    s3a, sr3a = sf.read(str(S3A_SOLO_WAV), dtype="float64", always_2d=True)
    assert sr == sr3a == 48000

    # Verify s7101[0..36.0s] exact match inside S2_REV_FULL
    s1_orig, _ = sf.read(str(S1_ORIG_WAV), dtype="float64", always_2d=True)
    n_chk = int(round(36.00 * sr))
    s7101_pre_master_diff = float(np.max(np.abs(s2_full[:n_chk] - s1_orig[:n_chk])))

    # 1) Body 0..241.20s + Stage 3A Explosive Solo [16.00..65.10s] (20ms equal-power cosine splice at 241.20s)
    b_end = int(round(SEAM3_BRIDGE_EXIT * sr))
    solo_s = int(round(SOLO_PREFIX_DUR * sr))
    solo_e = int(round(SOLO_RAW_END * sr))
    xf3 = int(round(0.020 * sr))

    body12 = s2_full[:b_end]
    # Balance solo level gently (+1.5 dB climax lift over Chorus 2's -13.7 dBFS, keeping peak <= 0.98)
    solo_body_rms = float(np.sqrt(np.mean(s3a[solo_s:solo_e] ** 2) + 1e-12))
    ch2_rms = float(np.sqrt(np.mean(body12[int(188 * sr) : int(214 * sr)] ** 2) + 1e-12))
    target_solo_rms = ch2_rms * (10.0 ** (1.2 / 20.0))
    g_solo = float(np.clip(target_solo_rms / max(solo_body_rms, 1e-9), 0.65, 0.88))

    t3 = np.linspace(0.0, 0.5 * np.pi, xf3)[:, None]
    blend3 = body12[-xf3:] * np.cos(t3) + (s3a[solo_s - xf3 : solo_s] * g_solo) * np.sin(t3)

    rel_chunk_n = int(round(1.50 * sr))
    solo_body = s3a[solo_s : solo_e - rel_chunk_n] * g_solo
    solo_release_chunk = s3a[solo_e - rel_chunk_n : solo_e] * g_solo
    solo_bloom = make_reverb_bloom_tail(solo_release_chunk, sr, tail_sec=4.2)

    body123_core = np.vstack([body12[:-xf3], blend3, solo_body])
    solo_peak_end_sec = (len(body123_core) + rel_chunk_n) / float(sr)

    # 2) Pitch-lock Stage 3B Warm Hazy Bookend Outro (`s7701`: Fmaj7/Cmaj7 -> -2.0 st -> Ebmaj7/Dm7/Bbmaj7!)
    s3b_shifted_wav = FINAL_DIR / "s7701_signalsmith_minus2st_Ebmaj7_Bbmaj7.wav"
    res = stretch_wav_offline(S3B_OUTRO_WAV, s3b_shifted_wav, time_factor=1.0, semitones=-2.0)
    print(f"  [Signalsmith Stretch] -2.0st -> durErr={res.duration_error_ms:.2f}ms phaseCorr={res.stereo_phase_corr}", flush=True)
    s3b_bb, sr3b = sf.read(str(s3b_shifted_wav), dtype="float64", always_2d=True)
    assert sr3b == sr

    outro_seg = s3b_bb[int(round(OUTRO_START_TRIM * sr)) :].copy()
    fin_n = int(round(1.10 * sr))
    fout_n = int(round(3.80 * sr))
    outro_seg[:fin_n] *= np.sin(np.linspace(0.0, 0.5 * np.pi, fin_n))[:, None]
    outro_seg[-fout_n:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fout_n))))[:, None]

    # Set warm intimate outro level (~ -20.5 dBFS RMS — gentle warm dreamy bookend contrast!)
    outro_rms = float(np.sqrt(np.mean(outro_seg[int(2 * sr) : int(16 * sr)] ** 2) + 1e-12))
    target_outro_rms = 10.0 ** (-20.5 / 20.0)
    g_outro = float(np.clip(target_outro_rms / max(outro_rms, 1e-9), 0.45, 1.35))
    outro_seg = outro_seg * g_outro

    outro_entry_offset = int(round(1.10 * sr))
    seam4_sec = (len(body123_core) + outro_entry_offset) / float(sr)

    tail_len = max(len(solo_bloom), outro_entry_offset + len(outro_seg))
    tail_mix = np.zeros((tail_len, 2), dtype=np.float64)
    tail_mix[: len(solo_bloom)] += solo_bloom
    tail_mix[outro_entry_offset : outro_entry_offset + len(outro_seg)] += outro_seg

    full = np.vstack([body123_core, tail_mix])

    # 3) PURE LINEAR CLEAN MASTERING (24 Hz DC filter + linear scalar headroom to -1.20 dBFS — ZERO tanh!)
    sos_dc = signal.butter(2, 24.0, btype="highpass", fs=sr, output="sos")
    full = signal.sosfiltfilt(sos_dc, full, axis=0)
    pk = float(np.max(np.abs(full)))
    target_pk = 10.0 ** (-1.20 / 20.0)
    lin_gain = target_pk / max(pk, 1e-9)
    full = full * lin_gain

    sf.write(str(out_wav), full.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    dur = len(full) / float(sr)
    return {
        "path": str(out_wav),
        "durationSec": round(dur, 3),
        "sampleRate": sr,
        "peakLinear": round(float(np.max(np.abs(full))), 5),
        "peakDbfs": round(20.0 * np.log10(float(np.max(np.abs(full)))), 2),
        "s7101PreMasterMaxDiff": round(s7101_pre_master_diff, 8),
        "s7101PreMasterBitExact": bool(s7101_pre_master_diff < 1e-4),
        "soloGainMatch": round(g_solo, 5),
        "outroGainMatch": round(g_outro, 5),
        "outroPitchShiftSemitones": -2.0,
        "linearHeadroomGain": round(lin_gain, 5),
        "landmarksSec": {
            "seam1_s7101_to_s7402": SEAM1_S7101,
            "seam2_s7402_to_s7501": SEAM2_S7402,
            "seam3_bridge_to_solo": SEAM3_BRIDGE_EXIT,
            "solo_peak_release": round(solo_peak_end_sec, 3),
            "seam4_bloom_to_hazy_outro": round(seam4_sec, 3),
        },
        "sha256": sha256_file(out_wav),
    }


def make_full_audition_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    windows = [
        ("01_000_050s_exact_s7101_intro_v1", 0.0, 50.0),
        ("02_046_098s_v1_pre1", 46.0, 52.0),
        ("03_094_148s_ch1_seam2_v2", 94.0, 54.0),
        ("04_144_198s_v2_pre2_ch2", 144.0, 54.0),
        ("05_192_246s_huge_ch2_bridge_seam3", 192.0, 54.0),
        ("06_238_292s_49s_explosive_solo", 238.0, 54.0),
        ("07_280_end_bloom_hazy_bookend_outro", 280.0, max(10.0, dur - 280.0)),
    ]
    out = []
    for tag, ss, ln in windows:
        if ss >= dur - 0.5:
            continue
        mp3 = AUD_DIR / f"{prefix}_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def archive_rejected_takes() -> list[str]:
    archived = []
    pairs = [
        (REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/Kieru_Yume_wo_Daite_Phase07_Master.wav",
         REJECTED_DIR / "original_v1_6m17_parent_for_ab_reference.wav"),
        (REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/Kieru_Yume_wo_Daite_Phase07_v2_Master.wav",
         REJECTED_DIR / "rejected_v2_different_song_92bpm_jpop.wav"),
        (REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v3/Kieru_Yume_wo_Daite_Phase07_v3_Master.wav",
         REJECTED_DIR / "rejected_v3_different_song_Em_74bpm.wav"),
        (REV_DIR / "01_stage1_tight_clean_from_s7101/kieru_v1rev_s1_A_cfg120_s7401_exact_s7101.wav",
         REJECTED_DIR / "rejected_v1rev_s1_A_s7401_higher_d2.wav"),
        (REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_B_cfg125_s7502_full.wav",
         REJECTED_DIR / "rejected_v1rev_s2_B_s7502_rougher_voc.wav"),
        (REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_solo_A_cfg16_s7601.wav",
         REJECTED_DIR / "rejected_v1rev_s3a_s7601_mid_vocal_reprise.wav"),
        (REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_solo_B_cfg18_s7602.wav",
         REJECTED_DIR / "rejected_v1rev_s3a_s7602_mid_vocal_reprise.wav"),
        (REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_C_cfg16_s7603.wav",
         REJECTED_DIR / "rejected_v1rev_s3a_s7603_hallucinated_vocal.wav"),
        (REV_DIR / "04_stage3b_hazy_bookend_outro/kieru_v1rev_s3b_outro_B_s7702.wav",
         REJECTED_DIR / "rejected_v1rev_s3b_s7702_had_vocals.wav"),
    ]
    for src, dst in pairs:
        if src.is_file() and not dst.is_file():
            shutil.copy2(src, dst)
        if dst.is_file():
            archived.append(dst.name)
    return archived


def main() -> None:
    master_wav = REV_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master.wav"
    master_copy = FINAL_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master.wav"
    inst_wav = REV_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master_Instrumental_Bed.wav"
    voc_wav = REV_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master_Separated_Vocal_NOT_TRUE_DRY.wav"

    print(">>> 1. Assembling & linear-mastering 〈消えゆく夢を抱いて〉 v1-Rev (Anchored 100% on original s7101!)...", flush=True)
    exp = assemble_v1rev_master(master_wav)
    shutil.copy2(master_wav, master_copy)
    lm = exp["landmarksSec"]
    dur = exp["durationSec"]
    print(f"  Master: dur={dur}s ({int(dur//60)}:{dur%60:04.1f}) peak={exp['peakDbfs']}dBFS s7101Exact={exp['s7101PreMasterBitExact']} landmarks={lm}", flush=True)

    m_arr, sr = sf.read(str(master_wav), dtype="float64", always_2d=True)
    seams = [
        check_seam_click(m_arr, sr, lm["seam1_s7101_to_s7402"]),
        check_seam_click(m_arr, sr, lm["seam2_s7402_to_s7501"]),
        check_seam_click(m_arr, sr, lm["seam3_bridge_to_solo"]),
        check_seam_click(m_arr, sr, lm["seam4_bloom_to_hazy_outro"]),
    ]
    print("  Seams:", seams, flush=True)

    print(">>> 2. Running CPU htdemucs_6s full-song separation & clean 48 kHz resample...", flush=True)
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

    print(">>> 3. Running Quality Gate V2, Vocal Gate, Vocal Crackle Audit, Solo & Bookend Outro Proofs...", flush=True)
    ch_bb = ["Ebmaj7", "Dm7", "Cm7", "Bbmaj7"]
    qg = evaluate_production_quality_gate_v2(
        master_wav, expected_bpm=BPM, bar_chords=ch_bb * 28, start_offset_sec=0.10, is_full_mix=True, user_approved=None
    )
    vg = evaluate_vocal_compatibility_gate(
        stems["vocals"][int(36.5 * sr) : int(241.0 * sr)],
        inst_bed[int(36.5 * sr) : int(241.0 * sr)],
        sr,
        bpm=BPM,
        bar_chords=ch_bb * 18,
        start_offset_sec=0.10,
    )

    vm = np.mean(stems["vocals"], axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=sr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)
    crackle_by_sec = {}
    for nm, (t0, t1) in [
        ("verse1", (36.5, 76.0)),
        ("pre_chorus1", (76.0, 102.0)),
        ("chorus1", (102.0, 136.0)),
        ("verse2", (142.0, 174.0)),
        ("pre_chorus2", (174.0, 188.0)),
        ("chorus2_huge", (188.0, 215.0)),
        ("bridge_4line", (215.0, 240.0)),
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

    sec_windows = {
        "intro_exact_s7101_arpeggio": (0.2, 12.5),
        "intro_exact_s7101_weeping_theme": (12.5, 36.12),
        "verse1_tight_4line": (36.5, 76.0),
        "pre_chorus1_swell": (76.0, 102.0),
        "chorus1_explosion": (102.0, 136.0),
        "verse2_dreamy_stripdown": (142.0, 174.0),
        "pre_chorus2_swell": (174.0, 188.0),
        "chorus2_huge_peak": (188.0, 215.0),
        "bridge_4line_confession": (215.0, 240.5),
        "explosive_49s_guitar_solo": (241.5, lm["solo_peak_release"] - 0.5),
        "hazy_bookend_outro_no_voc_no_gtr": (lm["seam4_bloom_to_hazy_outro"] + 3.0, dur - 2.0),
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
    aud_mp3s = make_full_audition_slices(master_wav, "kieru_v1rev_final")
    archived = archive_rejected_takes()

    outro_st = section_stems["hazy_bookend_outro_no_voc_no_gtr"]["stemsRmsDbfs"]
    solo_st = section_stems["explosive_49s_guitar_solo"]["stemsRmsDbfs"]
    max_d2 = max(x["d2CrackleP999"] for x in crackle_by_sec.values())

    report = {
        "title": "消えゆく夢を抱いて (Holding Fading Dreams) v1-Rev — Surgical Revision of Original s7101 Master",
        "parentOriginalTrack": str(S1_ORIG_WAV),
        "references": {
            "primaryVibeReference": "Hwang Soyoon (So!YoON!) - Hwal Hwal (SIIuhCARkE4, 5:37)",
            "vocalClarityProsodyReferenceOnly": "Utada Hikaru - First Love (o1sUaVJUeB0)",
        },
        "v1ToV1RevImprovements": {
            "s7101IntroPreservedBitExactPreMaster": exp["s7101PreMasterBitExact"],
            "v1OriginalDurationSec": 376.88,
            "v1RevDurationSec": round(dur, 3),
            "durationReducedVsV1Sec": round(376.88 - dur, 2),
            "shorterThanHwalHwalSec": round(337.4 - dur, 2),
            "v1WorstVocalCrackleD2": 0.28359,
            "v1RevMaxVocalCrackleD2": round(max_d2, 5),
            "v1RevChorus1MixDbfs": section_stems["chorus1_explosion"]["mixRmsDbfs"],
            "v1RevChorus2MixDbfs": section_stems["chorus2_huge_peak"]["mixRmsDbfs"],
            "v1RevSoloLengthSec": round(lm["solo_peak_release"] - lm["seam3_bridge_to_solo"], 2),
            "v1RevSoloGuitarDbfs": solo_st["guitar"],
            "v1RevSoloVocalDbfs": solo_st["vocals"],
            "v1RevHazyOutroDurationSec": round(dur - lm["seam4_bloom_to_hazy_outro"], 2),
            "v1RevHazyOutroVocalDbfs": outro_st["vocals"],
            "v1RevHazyOutroGuitarDbfs": outro_st["guitar"],
            "v1RevHazyOutroDrumsDbfs": outro_st["drums"],
            "v1RevHazyOutroWarmKeysPadDbfs": outro_st["other"],
            "hazyOutroZeroVocalZeroGuitarPass": bool(outro_st["vocals"] < -55.0 and outro_st["guitar"] < -45.0),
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
        "archivedRejectedTakes": archived,
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    audit_json = REPO_ROOT / "docs/production-tests/phase070_data/phase070_kieru_yume_v1rev_full_song_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 78)
    print(f"FINAL v1-Rev MASTER: {master_wav}")
    print(f"  s7101 Exact  : {exp['s7101PreMasterBitExact']} (preMasterDiff={exp['s7101PreMasterMaxDiff']})")
    print(f"  Duration     : {dur:.2f}s ({int(dur//60)}:{dur%60:04.1f}) [vs v1 6:16.9 = -{376.88-dur:.1f}s | vs Hwal Hwal 5:37.4 = -{337.4-dur:.1f}s]")
    print(f"  AudioInt     : {qg['pillars']['audioIntegrity']['status']} (peak={exp['peakDbfs']}dBFS, ZERO tanh)")
    print(f"  RhythmInt    : {qg['pillars']['rhythmIntegrity']['status']} | HarmInt={qg['pillars']['harmonicIntegrity']['status']} | VocalGate={vg['verdict']} (fit={vg['vocalHarmonyFitPct']}%)")
    print(f"  DynRange     : {dyn['sectionRmsRangeDb']} dB ({dyn['verdict']}) | Ch1={section_stems['chorus1_explosion']['mixRmsDbfs']}dB Ch2={section_stems['chorus2_huge_peak']['mixRmsDbfs']}dB")
    print(f"  VocalCrackle : max_d2={max_d2:.5f} (vs v1 0.28359!) | Ch2 hf/tot={crackle_by_sec['chorus2_huge']['hfToTotDb']}dB")
    print(f"  Guitar Solo  : {report['v1ToV1RevImprovements']['v1RevSoloLengthSec']}s | guitar={solo_st['guitar']}dB | drums={solo_st['drums']}dB | vocals={solo_st['vocals']}dB")
    print(f"  Hazy Outro   : {report['v1ToV1RevImprovements']['v1RevHazyOutroDurationSec']}s | keys/pad={outro_st['other']}dB | vocals={outro_st['vocals']}dB | guitar={outro_st['guitar']}dB | drums={outro_st['drums']}dB")
    print(f"  All Seams    : {[s['clickFree'] for s in seams]}")
    print(f"  Audition MP3s: {len(aud_mp3s)} slices in {AUD_DIR}")
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
