#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v3 — Final Assembly, Pure Linear Clean Mastering & Full QA Audit.

Assembles the 4 ear-approved TRUE Hwang Soyoon 'Hwal Hwal (활활)' psychedelic dream-rock stages:
  1. Stage 1 (`C3` / `s9105`, `0:00.0..2:04.4`):
       Dreamy Em9->Cmaj7 reverb guitar arpeggio Intro -> Weeping guitar theme + live drums ->
       Smoky clean Japanese Verse 1 (4 paired lines) -> Swelling Pre-Chorus 1 ->
       HUGE Big Muff fuzz wall + soaring "あああああ〜!!" explosion!
  2. Stage 2 (`s9201`, `2:04.4..4:05.2`, `124.40s` seam in `-54 dB` vocal breath):
       Chorus 1 riding fuzz wall -> Dreamy strip-down Verse 2 -> Whispered Pre-Chorus 2 ->
       Stadium tom fill -> MASSIVE EXPLOSIVE CHORUS 2 ("ああああ〜!!" + all 5 lines peak)!
  3. Stage 3A (`s9302`, `4:05.2..4:54.5`, `245.20s` seam in `-46 dB` vocal exit):
       ~49-second continuous weeping & screaming David Gilmour / So!YoON! Big Muff psychedelic
       fuzz electric guitar solo (ZERO vocals!) resolving on a roaring `Em9` climax chord with
       a natural 3.5-second studio cathedral hall reverb wash bloom!
  4. Stage 3B (`s9403`, Signalsmith `-2.0 st` pitch-locked from Dmaj7/F#m7 -> Cmaj7/Em7, `4:54.2..5:25.2`):
       ~31-second warm, pillowy, hazy "몽글몽글" Fender Rhodes & analog pad bookend Outro (`수미상관`
       with 0:00 Em9->Cmaj7 Intro) — ZERO vocals, ZERO guitar, ZERO drums, fading peacefully to silence!

Clean Linear Mastering (ZERO tanh clipping — vocal crackle permanently eliminated):
  - 24 Hz 2nd-order Butterworth DC/sub-rumble filter ONLY
  - Pure linear scalar headroom gain to `-1.20 dBFS` (0 clipped samples)
  - 48 kHz / 24-bit PCM master + 48 kHz aligned honest separated stems (`_Instrumental_Bed.wav`
    & `_Separated_Vocal_NOT_TRUE_DRY.wav`)
  - Full start-to-finish 7-slice audition MP3s for mandatory direct ear verification!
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

V3_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v3"
FINAL_DIR = V3_DIR / "05_final_master"
REJECTED_DIR = V3_DIR / "99_rejected_research"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v3_final")
FINAL_DIR.mkdir(parents=True, exist_ok=True)
REJECTED_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

S1_WAV = V3_DIR / "01_stage1_hwalhwal_vibe/kieru_v3_s1_C3_liveband_cfg130_s9105.wav"
S2_RAW_WAV = V3_DIR / "02_stage2_ch1_to_bridge/kieru_v3_s2_A_cfg120_s9201.wav"
S3A_SOLO_WAV = V3_DIR / "03_stage3a_explosive_guitar_solo/kieru_v3_s3a_solo_B_cfg17_s9302.wav"
S3B_OUTRO_WAV = V3_DIR / "04_stage3b_hazy_bookend_outro/kieru_v3_s3b_warm_rhodes_pad_C_s9403.wav"

# Exact verified musical landmarks
SEAM1_S1_END = 124.40         # C3 `-54 dB` downbeat breath right after "ああああ〜!!"
S2_PREFIX_DUR = 40.40         # s9201 raw starts at full-song 84.00s -> 40.40s = 124.40s
S2_RAW_END = 161.20           # s9201 raw 161.20s = full-song 245.20s (`-46 dB` vocal exit)
SOLO_PREFIX_DUR = 20.00       # s9302 raw 0..20.00s = Chorus 2 tail
SOLO_RAW_END = 69.50          # s9302 roaring Em9 climax chord (49.50s of explosive guitar solo!)
OUTRO_START_TRIM = 0.80       # Skip first 0.8s quiet vinyl silence of s9403
BPM = 74.0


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


def pitch_shift_signalsmith_file(in_wav: Path, out_wav: Path, semitones: float) -> tuple[np.ndarray, int]:
    """High-fidelity formant-clean pitch shift via native Signalsmith Stretch binary (zero duration change)."""
    res = stretch_wav_offline(in_wav, out_wav, time_factor=1.0, semitones=semitones)
    print(f"  [Signalsmith Stretch] {semitones:+.1f}st -> durErr={res.duration_error_ms:.2f}ms phaseCorr={res.stereo_phase_corr}", flush=True)
    arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
    return arr, sr


def make_reverb_bloom_tail(solo_end_chunk: np.ndarray, sr: int, tail_sec: float = 4.2) -> np.ndarray:
    """Creates a lush natural Em9 shoegaze cathedral reverb ring-out tail from the final 1.6s of the solo."""
    n_in = len(solo_end_chunk)
    # Smooth cosine fade-out on the dry rock band over the last 1.2s so the Em9 chord hits and releases naturally
    fade_n = int(round(1.25 * sr))
    env = np.ones((n_in, 1), dtype=np.float64)
    env[-fade_n:, 0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))
    dry_release = solo_end_chunk * env

    # Pad with zeros for reverb tail ring-out
    pad_n = int(round(tail_sec * sr))
    padded = np.vstack([dry_release, np.zeros((pad_n, solo_end_chunk.shape[1]), dtype=np.float64)])

    # Send ONLY through lush warm cathedral reverb (wet-only tail blended onto dry release!)
    rev = pedalboard.Reverb(room_size=0.88, damping=0.58, wet_level=0.52, dry_level=0.0, width=0.92)
    wet_only = rev(padded.T.astype(np.float32), sr).T.astype(np.float64)

    # Gentle fade-in of wet bloom across the release chunk so there is zero step jump at chunk start
    wet_in_n = int(round(0.45 * sr))
    wet_env = np.ones((len(padded), 1), dtype=np.float64)
    wet_env[:wet_in_n, 0] = np.sin(np.linspace(0.0, 0.5 * np.pi, wet_in_n))
    # Smooth final fade-out of reverb tail
    wet_out_n = int(round(1.2 * sr))
    wet_env[-wet_out_n:, 0] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, wet_out_n)))

    return padded + wet_only * wet_env


def assemble_v3_clean_master(out_wav: Path) -> dict:
    s1, sr = sf.read(str(S1_WAV), dtype="float64", always_2d=True)
    s2, sr2 = sf.read(str(S2_RAW_WAV), dtype="float64", always_2d=True)
    s3a, sr3a = sf.read(str(S3A_SOLO_WAV), dtype="float64", always_2d=True)
    s3b, sr3b = sf.read(str(S3B_OUTRO_WAV), dtype="float64", always_2d=True)
    assert sr == sr2 == sr3a == sr3b == 48000, f"Sample rate mismatch: {sr}, {sr2}, {sr3a}, {sr3b}"

    # 1) Stage 1 [0..124.40s] + Stage 2 [40.40..161.20s] (15ms cosine splice inside -54 dB vocal breath)
    s1_end = int(round(SEAM1_S1_END * sr))
    s2_start = int(round(S2_PREFIX_DUR * sr))
    s2_end = int(round(S2_RAW_END * sr))
    xf1 = int(round(0.015 * sr))

    s1_rms = float(np.sqrt(np.mean(s1[s1_end - int(1.0 * sr) : s1_end] ** 2) + 1e-12))
    s2_rms = float(np.sqrt(np.mean(s2[s2_start - int(1.0 * sr) : s2_start] ** 2) + 1e-12))
    g2 = float(np.clip(s1_rms / max(s2_rms, 1e-9), 0.85, 1.18))

    t1 = np.linspace(0.0, 0.5 * np.pi, xf1)[:, None]
    blend1 = s1[s1_end - xf1 : s1_end] * np.cos(t1) + (s2[s2_start - xf1 : s2_start] * g2) * np.sin(t1)
    body12 = np.vstack([s1[: s1_end - xf1], blend1, s2[s2_start:s2_end] * g2])
    seam1_sec = SEAM1_S1_END
    seam2_sec = len(body12) / float(sr)  # 245.20s

    # 2) Attach Stage 3A Explosive Solo [20.00..69.50s] with 20ms equal-power cosine splice at `245.20s`
    solo_start = int(round(SOLO_PREFIX_DUR * sr))
    solo_end = int(round(SOLO_RAW_END * sr))
    xf2 = int(round(0.020 * sr))

    b12_rms = float(np.sqrt(np.mean(body12[-int(1.2 * sr) :] ** 2) + 1e-12))
    s3a_rms = float(np.sqrt(np.mean(s3a[solo_start - int(1.2 * sr) : solo_start] ** 2) + 1e-12))
    g_solo = float(np.clip(b12_rms / max(s3a_rms, 1e-9), 0.84, 1.16))

    t2 = np.linspace(0.0, 0.5 * np.pi, xf2)[:, None]
    blend2 = body12[-xf2:] * np.cos(t2) + (s3a[solo_start - xf2 : solo_start] * g_solo) * np.sin(t2)

    # Hold final 1.6s of solo for lush Em9 cathedral hall reverb bloom release!
    rel_chunk_n = int(round(1.60 * sr))
    solo_body = s3a[solo_start : solo_end - rel_chunk_n] * g_solo
    solo_release_chunk = s3a[solo_end - rel_chunk_n : solo_end] * g_solo
    solo_bloom = make_reverb_bloom_tail(solo_release_chunk, sr, tail_sec=4.2)

    body123_core = np.vstack([body12[:-xf2], blend2, solo_body])
    solo_peak_end_sec = (len(body123_core) + rel_chunk_n) / float(sr)

    # 3) Pitch-lock Stage 3B Warm Hazy Bookend Outro (`s9403`: Dmaj7/F#m7 -> -2.0 st -> Cmaj7/G/B/Em7!)
    s3b_shifted_wav = FINAL_DIR / "s9403_signalsmith_minus2st_Cmaj7_Em7.wav"
    s3b_em, sr3b_s = pitch_shift_signalsmith_file(S3B_OUTRO_WAV, s3b_shifted_wav, semitones=-2.0)
    assert sr3b_s == sr, f"Shifted outro SR mismatch: {sr3b_s} vs {sr}"
    outro_seg = s3b_em[int(round(OUTRO_START_TRIM * sr)) :].copy()

    # Smooth 1.2s float-in & 3.5s natural fade-out to silence
    fin_n = int(round(1.20 * sr))
    fout_n = int(round(3.50 * sr))
    outro_seg[:fin_n] *= np.sin(np.linspace(0.0, 0.5 * np.pi, fin_n))[:, None]
    outro_seg[-fout_n:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fout_n))))[:, None]

    # Set warm intimate outro level (~ -20.5 dBFS RMS — gentle dreamy contrast vs -13 dBFS solo peak!)
    outro_rms = float(np.sqrt(np.mean(outro_seg[int(2 * sr) : int(14 * sr)] ** 2) + 1e-12))
    target_outro_rms = 10.0 ** (-20.5 / 20.0)
    g_outro = float(np.clip(target_outro_rms / max(outro_rms, 1e-9), 0.45, 1.35))
    outro_seg = outro_seg * g_outro

    # Overlap warm cloudy outro starting 0.7s AFTER the Em9 rock release begins decaying (inside the cathedral bloom!)
    outro_entry_offset = int(round(1.10 * sr))  # inside the 1.6s+4.2s Em9 bloom tail!
    seam3_sec = (len(body123_core) + outro_entry_offset) / float(sr)

    tail_total_len = max(len(solo_bloom), outro_entry_offset + len(outro_seg))
    tail_mix = np.zeros((tail_total_len, 2), dtype=np.float64)
    tail_mix[: len(solo_bloom)] += solo_bloom
    tail_mix[outro_entry_offset : outro_entry_offset + len(outro_seg)] += outro_seg

    full = np.vstack([body123_core, tail_mix])

    # 4) PURE LINEAR CLEAN MASTERING (24 Hz DC filter + pure scalar headroom to -1.20 dBFS — ZERO tanh clipping!)
    sos_dc = signal.butter(2, 24.0, btype="highpass", fs=sr, output="sos")
    full = signal.sosfiltfilt(sos_dc, full, axis=0)
    pk = float(np.max(np.abs(full)))
    target_pk = 10.0 ** (-1.20 / 20.0)  # 0.87096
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
        "stage2GainMatch": round(g2, 5),
        "soloGainMatch": round(g_solo, 5),
        "outroGainMatch": round(g_outro, 5),
        "outroPitchShiftSemitones": -2.0,
        "linearHeadroomGain": round(lin_gain, 5),
        "landmarksSec": {
            "seam1_s1_to_ch1": round(seam1_sec, 3),
            "seam2_ch2_to_solo": round(seam2_sec, 3),
            "solo_peak_release": round(solo_peak_end_sec, 3),
            "seam3_bloom_to_hazy_outro": round(seam3_sec, 3),
        },
        "sha256": sha256_file(out_wav),
    }


def make_full_audition_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    windows = [
        ("01_000_050s_intro_v1", 0.0, 50.0),
        ("02_046_098s_v1_pre1", 46.0, 52.0),
        ("03_094_148s_ahhh_seam1_ch1", 94.0, 54.0),
        ("04_144_198s_ch1_v2_pre2", 144.0, 54.0),
        ("05_192_248s_huge_ch2_seam2", 192.0, 56.0),
        ("06_242_296s_explosive_solo", 242.0, 54.0),
        ("07_282_end_bloom_hazy_bookend_outro", 282.0, max(10.0, dur - 282.0)),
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
        (REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/Kieru_Yume_wo_Daite_Phase07_v2_Master.wav",
         REJECTED_DIR / "rejected_v2_92bpm_jpop_celesta_wrong_vibe.wav"),
        (V3_DIR / "01_stage1_hwalhwal_vibe/kieru_v3_s1_A_cotfull_cfg120_s9101.wav",
         REJECTED_DIR / "rejected_v3_s1_A_s9101_too_slow.wav"),
        (V3_DIR / "01_stage1_hwalhwal_vibe/kieru_v3_s1_B_cotfull_cfg130_s9102.wav",
         REJECTED_DIR / "rejected_v3_s1_B_s9102_late_ch1_209.wav"),
        (V3_DIR / "01_stage1_hwalhwal_vibe/kieru_v3_s1_C_minor4abc_cfg120_s9103.wav",
         REJECTED_DIR / "rejected_v3_s1_C1_s9103_triphop_v1_drums.wav"),
        (V3_DIR / "01_stage1_hwalhwal_vibe/kieru_v3_s1_C2_liveband_cfg120_s9104.wav",
         REJECTED_DIR / "rejected_v3_s1_C2_s9104_crowd_cheer_anime.wav"),
        (V3_DIR / "02_stage2_ch1_to_bridge/kieru_v3_s2_B_cfg125_s9202_full.wav",
         REJECTED_DIR / "rejected_v3_s2_B_s9202_rougher_voc_hf.wav"),
        (V3_DIR / "03_stage3a_explosive_guitar_solo/kieru_v3_s3a_solo_A_cfg15_s9301.wav",
         REJECTED_DIR / "rejected_v3_s3a_solo_A_s9301_less_lead_melody.wav"),
        (V3_DIR / "04_stage3b_hazy_bookend_outro/kieru_v3_s3b_hazy_outro_A_s9401.wav",
         REJECTED_DIR / "rejected_v3_s3b_outro_A_s9401_had_vocals_drums.wav"),
        (V3_DIR / "04_stage3b_hazy_bookend_outro/kieru_v3_s3b_hazy_outro_B_s9402.wav",
         REJECTED_DIR / "rejected_v3_s3b_outro_B_s9402_whistle_lofi_beat.wav"),
        (V3_DIR / "04_stage3b_hazy_bookend_outro/kieru_v3_s3b_warm_rhodes_pad_D_s9404.wav",
         REJECTED_DIR / "rejected_v3_s3b_outro_D_s9404_lofi_beat_at_end.wav"),
        (V3_DIR / "04_stage3b_hazy_bookend_outro/kieru_v3_s3b_warm_wurli_pad_E_s9405.wav",
         REJECTED_DIR / "rejected_v3_s3b_outro_E_s9405_had_vocals_drums.wav"),
    ]
    for src, dst in pairs:
        if src.is_file() and not dst.is_file():
            shutil.copy2(src, dst)
        if dst.is_file():
            archived.append(dst.name)
    return archived


def main() -> None:
    master_wav = V3_DIR / "Kieru_Yume_wo_Daite_Phase07_v3_Master.wav"
    master_copy = FINAL_DIR / "Kieru_Yume_wo_Daite_Phase07_v3_Master.wav"
    inst_wav = V3_DIR / "Kieru_Yume_wo_Daite_Phase07_v3_Master_Instrumental_Bed.wav"
    voc_wav = V3_DIR / "Kieru_Yume_wo_Daite_Phase07_v3_Master_Separated_Vocal_NOT_TRUE_DRY.wav"

    print(">>> 1. Assembling & linear-mastering 〈消えゆく夢を抱いて〉 v3 (Hwal-Hwal Psychedelic Dream-Rock)...", flush=True)
    exp = assemble_v3_clean_master(master_wav)
    shutil.copy2(master_wav, master_copy)
    lm = exp["landmarksSec"]
    dur = exp["durationSec"]
    print(f"  Master: dur={dur}s ({int(dur//60)}:{dur%60:04.1f}) peak={exp['peakDbfs']}dBFS landmarks={lm}", flush=True)

    m_arr, sr = sf.read(str(master_wav), dtype="float64", always_2d=True)
    seams = [
        check_seam_click(m_arr, sr, lm["seam1_s1_to_ch1"]),
        check_seam_click(m_arr, sr, lm["seam2_ch2_to_solo"]),
        check_seam_click(m_arr, sr, lm["seam3_bloom_to_hazy_outro"]),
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

    print(">>> 3. Running Quality Gate V2, Vocal Gate, Vocal Crackle Audit, Solo & Hazy Bookend Outro Proofs...", flush=True)
    ch_em = ["Em", "Cmaj7", "G", "D"]
    qg = evaluate_production_quality_gate_v2(
        master_wav, expected_bpm=BPM, bar_chords=ch_em * 26, start_offset_sec=0.10, is_full_mix=True, user_approved=None
    )
    vg = evaluate_vocal_compatibility_gate(
        stems["vocals"][int(39.0 * sr) : int(245.0 * sr)],
        inst_bed[int(39.0 * sr) : int(245.0 * sr)],
        sr,
        bpm=BPM,
        bar_chords=ch_em * 18,
        start_offset_sec=0.10,
    )

    # Quantitative vocal crackle verification per section
    vm = np.mean(stems["vocals"], axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=sr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)
    crackle_by_sec = {}
    for nm, (t0, t1) in [
        ("verse1", (40, 84)),
        ("pre_chorus1", (84, 104)),
        ("chorus1_ahhh_and_hook", (104, 154)),
        ("verse2_stripdown", (158, 190)),
        ("pre_chorus2_whisper", (190, 204)),
        ("chorus2_huge_peak", (204, 245)),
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

    # Section stem matrix
    sec_windows = {
        "intro_reverb_arpeggio": (0.2, 16.0),
        "intro_weeping_theme": (16.0, 40.0),
        "verse1_smoky_clean": (40.0, 84.0),
        "pre_chorus1_swell": (84.0, 104.0),
        "chorus1_fuzz_explosion": (104.0, 154.0),
        "verse2_dreamy_stripdown": (158.0, 190.0),
        "pre_chorus2_whisper": (190.0, 204.0),
        "chorus2_huge_peak": (204.0, 245.0),
        "explosive_psychedelic_solo": (245.5, lm["solo_peak_release"] - 0.5),
        "hazy_bookend_outro_no_voc_no_gtr": (lm["seam3_bloom_to_hazy_outro"] + 3.0, dur - 2.0),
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
    aud_mp3s = make_full_audition_slices(master_wav, "kieru_v3_final")
    archived = archive_rejected_takes()

    outro_st = section_stems["hazy_bookend_outro_no_voc_no_gtr"]["stemsRmsDbfs"]
    solo_st = section_stems["explosive_psychedelic_solo"]["stemsRmsDbfs"]
    max_v3_d2 = max(x["d2CrackleP999"] for x in crackle_by_sec.values())

    report = {
        "title": "消えゆく夢を抱いて (Holding Fading Dreams) v3 — Authentic Hwal-Hwal Psychedelic Dream-Rock Master",
        "references": {
            "primaryVibeAndInstrumentalReference": "Hwang Soyoon (So!YoON!) - Hwal Hwal (SIIuhCARkE4, 5:37)",
            "vocalClarityAndProsodyReferenceOnly": "Utada Hikaru - First Love (o1sUaVJUeB0, Japanese vocal clarity/emotion/prosody ONLY)",
        },
        "v1ToV3Improvements": {
            "v1DurationSec": 376.88,
            "v3DurationSec": round(dur, 3),
            "durationReducedVsV1Sec": round(376.88 - dur, 2),
            "shorterThanHwalHwalSec": round(337.4 - dur, 2),
            "v1WorstVocalCrackleD2": 0.28359,
            "v3MaxVocalCrackleD2": round(max_v3_d2, 5),
            "v3Chorus2MixDbfs": section_stems["chorus2_huge_peak"]["mixRmsDbfs"],
            "v3Pre2ToCh2JumpDb": round(
                section_stems["chorus2_huge_peak"]["mixRmsDbfs"] - section_stems["pre_chorus2_whisper"]["mixRmsDbfs"], 2
            ),
            "v3SoloLengthSec": round(lm["solo_peak_release"] - lm["seam2_ch2_to_solo"], 2),
            "v3SoloGuitarDbfs": solo_st["guitar"],
            "v3SoloVocalDbfs": solo_st["vocals"],
            "v3HazyOutroDurationSec": round(dur - lm["seam3_bloom_to_hazy_outro"], 2),
            "v3HazyOutroVocalDbfs": outro_st["vocals"],
            "v3HazyOutroGuitarDbfs": outro_st["guitar"],
            "v3HazyOutroDrumsDbfs": outro_st["drums"],
            "v3HazyOutroWarmKeysPadDbfs": outro_st["other"],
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

    audit_json = REPO_ROOT / "docs/production-tests/phase070_data/phase070_kieru_yume_v3_full_song_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 78)
    print(f"FINAL v3 MASTER: {master_wav}")
    print(f"  Duration     : {dur:.2f}s ({int(dur//60)}:{dur%60:04.1f}) [vs v1 6:16.9 = -{376.88-dur:.1f}s | vs Hwal Hwal 5:37.4 = -{337.4-dur:.1f}s]")
    print(f"  AudioInt     : {qg['pillars']['audioIntegrity']['status']} (peak={exp['peakDbfs']}dBFS, ZERO tanh)")
    print(f"  RhythmInt    : {qg['pillars']['rhythmIntegrity']['status']} | VocalGate={vg['verdict']} (fit={vg['vocalHarmonyFitPct']}%)")
    print(f"  DynRange     : {dyn['sectionRmsRangeDb']} dB ({dyn['verdict']}) | Pre2->Ch2 Jump=+{report['v1ToV3Improvements']['v3Pre2ToCh2JumpDb']} dB")
    print(f"  VocalCrackle : max_d2={max_v3_d2:.5f} (vs v1 0.28359!) | Ch2 hf/tot={crackle_by_sec['chorus2_huge_peak']['hfToTotDb']}dB")
    print(f"  Guitar Solo  : {report['v1ToV3Improvements']['v3SoloLengthSec']}s | guitar={solo_st['guitar']}dB | drums={solo_st['drums']}dB | vocals={solo_st['vocals']}dB")
    print(f"  Hazy Outro   : {report['v1ToV3Improvements']['v3HazyOutroDurationSec']}s | keys/pad={outro_st['other']}dB | vocals={outro_st['vocals']}dB | guitar={outro_st['guitar']}dB | drums={outro_st['drums']}dB")
    print(f"  All Seams    : {[s['clickFree'] for s in seams]}")
    print(f"  Audition MP3s: {len(aud_mp3s)} slices in {AUD_DIR}")
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
