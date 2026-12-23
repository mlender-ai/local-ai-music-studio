#!/usr/bin/env python3
"""DUST SIGNAL — Original Game Soundtrack 06C: 'Void Protocol' (Dark Industrial Cyberpunk Sci-Fi RTS Suite — ~5:42)
Final Master, Seamless Deep-Space Drone Bookend Gameplay Loop WAV/OGG, Honest 48 kHz Separated Stems &
10-Clip Full-Bandwidth Ear-Audit Suite.

ZERO OVERLAP CROSSFADE SEAMS across the entire 5-act track! Every stage is a 100% sample-exact native Apple Metal
`yue-edit` (`score_contrastive`) continuation anchored on USER-SELECTED Rev2 Candidate C (`D4`, `90.0-91.2 BPM`,
dark `D# Phrygian` / `D# minor`, 0% vocals across all 5 acts: `-87.45 / -73.86 / -56.88 / -81.19 / -79.47 dB`!):
  1. Act I (`0:00..0:59.36`, `ost06_rev2_D4` bit-exact, `vocals=-87.45 dB`):
     Desolate deep-space `D#` sub-drone, eerie high sci-fi synth siren & dark echoing workstation chords (`0:00-0:21`) ->
     metallic industrial breach roll (`0:21-0:27`) -> icy menacing 16th-note analog bass sequencer & dark workstation theme (`0:27-0:59`).
  2. Act II (`0:59.36..2:21.28`, `ost06C_h1_1` bit-exact, `vocals=-73.86 dB`):
     Alien synth siren pitch-drop (`1:05-1:09`) -> crushing industrial guitar power-chords & snarling Moog bass (`1:10-1:42`) ->
     sinister solo acid Phrygian synth break (`1:42-1:48`) -> full cyberpunk industrial metal assault (`1:48-2:09`) ->
     filtered breakdown & cavernous sub-bass impact drop (`2:09-2:21`).
  3. Act III (`2:21.28..3:38.40`, `ost06C_h2_2` bit-exact, `vocals=-56.88 dB`):
     True zero-gravity deep-space sub-wind drop (`2:21-2:25`) -> slow resonant-filtered 16th-note Moog sequencer sweep (`2:25-2:45`) ->
     cold moody industrial RTS march (`2:45-3:27`) -> explosive impact (`3:27`) -> spine-tingling bare solo `D# Phrygian`
     16th-note digital workstation arpeggio build (`3:30-3:38`).
  4. Act IV (`3:38.40..4:57.48`, `ost06C_h3_1` bit-exact, `vocals=-81.19 dB`):
     Explosive dark industrial rock & guitar detonation over the blazing 16th-note workstation arpeggio (`3:38-4:00`) ->
     stark rising solo arpeggio tension (`4:00-4:15`) -> searing weeping dark Phrygian lead electric guitar solo climax
     with expressive bends & whammy-bar divebomb (`4:15-4:37`) -> echoing bare arpeggio & dark sub-bass swell (`4:37-4:57`).
  5. Act V (`4:57.48..5:42.24`, `ost06C_h4_1` natural EOS ending, `vocals=-79.47 dB`):
     Final crushing dark industrial reprise (`4:57-5:10`) -> sudden release into zero-gravity lonely minor digital chimes
     (`5:10-5:18`) -> deep desolate `D#` space sub-drone (mirroring `0:00`!) & tragic cold sci-fi lament resolving cleanly
     to natural orbital silence (`5:18-5:42`).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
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

from engine.production_intelligence import scan_audio_integrity

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_06_Theme06"
DELIV_DIR = OUT_ROOT / "Track06C_FINAL_DELIVERABLES"
STEMS_DIR = DELIV_DIR / "stems_demucs_separated"
WORK_DIR = OUT_ROOT / "Track06C_VoidProtocol_Suite/06_master_work"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06C_final"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_06_data"
for d in (DELIV_DIR, STEMS_DIR, WORK_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

FULL_NATIVE_WAV = (
    OUT_ROOT
    / "Track06C_VoidProtocol_Suite/05_hop4_void_epilogue"
    / "ost06C_h4_1_void_signal_bookend_ctx200_cfg215_s14501"
    / "ost06C_h4_1_void_signal_bookend_ctx200_cfg215_s14501_full.wav"
)

NATIVE_JOINS = {
    "act1_to_act2_yue_edit_sec": 59.360,
    "act2_to_act3_yue_edit_sec": 141.280,
    "act3_to_act4_yue_edit_sec": 218.400,
    "act4_to_act5_yue_edit_sec": 297.480,
}

TARGET_LUFS = -15.0    # Unified across ALL DUST SIGNAL OSTs
TARGET_TP_DBTP = -1.50


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_seam_click(arr: np.ndarray, sr: int, seam_sec: float, name: str) -> dict:
    idx = int(round(seam_sec * sr))
    w = int(0.025 * sr)
    local = arr[max(1, idx - w) : min(len(arr), idx + w)]
    pre = arr[max(1, idx - int(0.6 * sr)) : max(2, idx - int(0.05 * sr))]
    post = arr[min(len(arr) - 2, idx + int(0.05 * sr)) : min(len(arr), idx + int(0.6 * sr))]
    max_d = float(np.max(np.abs(np.diff(local, axis=0))))
    base_d = max(float(np.max(np.abs(np.diff(pre, axis=0)))), float(np.max(np.abs(np.diff(post, axis=0))))) + 1e-9
    ratio = max_d / base_d
    return {
        "name": name,
        "seamSec": round(seam_sec, 3),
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


def probe_ogg_padding(path: Path) -> dict:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(res.stdout)
    st = info["streams"][0]
    fmt = info["format"]
    return {
        "codec": st.get("codec_name"),
        "sampleRate": int(st.get("sample_rate", 0)),
        "channels": int(st.get("channels", 0)),
        "initialPadding": int(st.get("initial_padding", 0)),
        "bitRateKbps": round(int(fmt.get("bit_rate", 0)) / 1000.0, 1),
        "tags": st.get("tags", fmt.get("tags", {})),
    }


def true_peak_dbtp(arr: np.ndarray) -> float:
    up = signal.resample_poly(arr, 4, 1, axis=0)
    return float(20.0 * np.log10(max(float(np.max(np.abs(up))), 1e-12)))


def soft_knee_ceiling(y: np.ndarray, knee_db: float = -3.00, ceil_db: float = -1.75) -> np.ndarray:
    """C-infinity smooth soft-knee peak ceiling (avoids pedalboard.Limiter metallic percussion click discontinuities!)."""
    knee = 10.0 ** (knee_db / 20.0)
    ceil = 10.0 ** (ceil_db / 20.0)
    head = ceil - knee
    mag = np.abs(y)
    over = np.maximum(0.0, mag - knee)
    shaped = np.where(mag > knee, knee + head * np.tanh(over / max(head, 1e-9)), mag)
    return np.sign(y) * shaped


def apply_dark_industrial_mastering(arr_48k: np.ndarray, sr: int) -> tuple[np.ndarray, dict]:
    """Punchy, fatigue-free dark cyberpunk/industrial RTS game-BGM mastering (-15.0 LUFS-I, TP <= -1.5 dBTP, AI=PASS)."""
    pk_in = float(np.max(np.abs(arr_48k))) + 1e-12
    x = arr_48k * (10.0 ** (-2.5 / 20.0) / pk_in)

    sos_hp = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)
    sos_lp = signal.butter(2, 16500.0, btype="lowpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_lp, x, axis=0)

    board_tone = pedalboard.Pedalboard([
        pedalboard.LowShelfFilter(cutoff_frequency_hz=68.0, gain_db=0.45, q=0.7),
        pedalboard.PeakFilter(cutoff_frequency_hz=250.0, gain_db=-0.55, q=0.9),
        pedalboard.PeakFilter(cutoff_frequency_hz=3200.0, gain_db=-0.45, q=0.8),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=10000.0, gain_db=-0.40, q=0.7),
        pedalboard.Compressor(threshold_db=-13.0, ratio=1.38, attack_ms=22.0, release_ms=170.0),
    ])
    y = board_tone(x.T.astype(np.float32), sr).T.astype(np.float64)

    tmp = WORK_DIR / "_tmp_lufs_probe.wav"
    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    pre_ebu = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)

    gain_db = float(np.clip(TARGET_LUFS - float(pre_ebu["integratedLufs"]), -6.0, 10.0))
    y = y * (10.0 ** (gain_db / 20.0))
    y = soft_knee_ceiling(y, knee_db=-3.00, ceil_db=-1.75)

    # Fine-trim exact -15.0 LUFS-I & TP <= -1.50 dBTP
    for _ in range(2):
        sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        mid_ebu = measure_ebur128(tmp)
        tmp.unlink(missing_ok=True)
        diff = TARGET_LUFS - float(mid_ebu["integratedLufs"])
        if abs(diff) <= 0.08:
            break
        y = y * (10.0 ** (float(np.clip(diff, -4.0, 4.0)) / 20.0))
        y = soft_knee_ceiling(y, knee_db=-3.00, ceil_db=-1.75)

    tp = true_peak_dbtp(y)
    if tp > TARGET_TP_DBTP:
        y = y * (10.0 ** ((TARGET_TP_DBTP - tp) / 20.0))
        tp = true_peak_dbtp(y)

    ai = scan_audio_integrity(y, sr)
    assert ai["verdict"] == "PASS", f"AudioIntegrity failed: {ai}"
    return y, {
        "audioIntegrity": ai,
        "truePeakDbtp": round(tp, 2),
        "preToneEbu": pre_ebu,
        "chain": "dark_industrial_eq_glue_16p5k_lp_and_smooth_tanh_soft_knee_ceiling",
    }


def main() -> None:
    print(">>> 1. Loading single 100%-native 5-act Track 06C ('Void Protocol') WAV (ZERO overlap seams!)...", flush=True)
    raw, sr = sf.read(str(FULL_NATIVE_WAV), dtype="float64", always_2d=True)
    assert sr == 48000

    # Trim dead silence after natural EOS space-drone decay cleanly!
    last_active_sec = len(raw) / float(sr)
    step = int(0.10 * sr)
    for i in range(len(raw) - step, int(315 * sr), -step):
        rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(raw[i : i + step] ** 2) + 1e-12)))
        if rms_db > -56.0:
            last_active_sec = min(len(raw) / float(sr), (i + step) / float(sr) + 0.80)
            break
    raw_trimmed = raw[: int(round(last_active_sec * sr))].copy()
    print(f"  Natural EOS space-drone decay ends cleanly at {last_active_sec:.3f}s ({int(last_active_sec//60)}:{last_active_sec%60:05.2f})", flush=True)

    join_clicks = [check_seam_click(raw_trimmed, sr, ts, nm) for nm, ts in NATIVE_JOINS.items()]
    print("  ALL 4 Native Metal yue-edit Join Click Checks:", [(c["name"], c["seamSec"], c["deltaRatio"], c["clickFree"]) for c in join_clicks], flush=True)
    assert all(c["clickFree"] for c in join_clicks), f"Native join click detected: {join_clicks}"

    # --- STEP 2: MASTERING (-15.0 LUFS-I, TP <= -1.5 dBTP, 48 kHz / 24-bit) ---
    print("\n>>> 2. Mastering Full Soundtrack Version (-15.0 LUFS-I, TP <= -1.5 dBTP, 48 kHz / 24-bit)...", flush=True)
    master_base, m_info = apply_dark_industrial_mastering(raw_trimmed, sr)

    # Preserve the ENTIRE natural deep-space sub-drone & lament ending with a silky 2.0s taper + 1.2s clean tail
    master_full = master_base.copy()
    fn = int(round(2.0 * sr))
    master_full[-fn:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fn))))[:, None]
    master_full = np.vstack([master_full, np.zeros((int(1.2 * sr), 2), dtype=np.float64)])

    master_wav = DELIV_DIR / "DUST_SIGNAL_06C_Void_Protocol_Master.wav"
    sf.write(str(master_wav), master_full.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    master_ebu = measure_ebur128(master_wav)
    print(f"  [Master WAV] dur={len(master_full)/sr:.2f}s ({int(len(master_full)/sr//60)}:{(len(master_full)/sr)%60:05.2f}) | EBU={master_ebu} | size={os.path.getsize(master_wav)/1e6:.2f} MB", flush=True)

    # --- STEP 3: SEAMLESS DEEP-SPACE SUB-DRONE BOOKEND GAMEPLAY LOOP ---
    print("\n>>> 3. Engineering Seamless Deep-Space Sub-Drone Bookend Gameplay Loop...", flush=True)
    start_idx = 0
    for i in range(0, int(1.5 * sr), int(0.05 * sr)):
        rms_i = 20.0 * np.log10(float(np.sqrt(np.mean(master_base[i : i + int(0.05 * sr)] ** 2) + 1e-12)))
        if rms_i > -48.0:
            start_idx = i
            break
    loop_start_sec = start_idx / float(sr)

    # Fold final resonant D# deep-space drone decay (tail_sec=3.8s) seamlessly over Act I's opening D# space drone!
    tail_sec = 3.80
    tail_n = int(round(tail_sec * sr))
    total_base_sec = len(master_base) / float(sr)
    best_trough = (1e9, total_base_sec - tail_sec - 0.30)
    win_tr = int(0.060 * sr)
    for cand_s in np.arange(total_base_sec - tail_sec - 1.20, total_base_sec - tail_sec - 0.15, 0.02):
        ci = int(round(cand_s * sr))
        e_c = float(np.sqrt(np.mean(master_base[ci - win_tr : ci + win_tr] ** 2) + 1e-12))
        if e_c < best_trough[0]:
            best_trough = (e_c, float(cand_s))
    loop_end_sec = best_trough[1]
    loop_end_idx = int(round(loop_end_sec * sr))

    loop_body = master_base[start_idx:loop_end_idx].copy()
    tail_wrap = master_base[loop_end_idx : loop_end_idx + tail_n].copy()
    t_fade = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, tail_n)))) ** 1.25
    tail_wrap *= t_fade[:, None]
    n_in = int(round(0.180 * sr))
    loop_body[:n_in] *= np.sin(np.linspace(0.0, 0.5 * np.pi, n_in))[:, None]
    loop_body[:tail_n] += tail_wrap

    # 18ms symmetric edge cosine micro-taper so Vorbis MDCT frame[0] & frame[last] meet smoothly at 0.0
    n_edge = int(round(0.018 * sr))
    loop_body[:n_edge] *= (0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, n_edge))))[:, None]
    loop_body[-n_edge:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, n_edge))))[:, None]

    tp_loop = true_peak_dbtp(loop_body)
    if tp_loop > TARGET_TP_DBTP:
        loop_body *= 10.0 ** ((TARGET_TP_DBTP - tp_loop) / 20.0)
    ai_loop = scan_audio_integrity(loop_body, sr)
    assert ai_loop["verdict"] == "PASS", f"Loop AudioIntegrity failed: {ai_loop}"

    loop_wav = DELIV_DIR / "DUST_SIGNAL_06C_Void_Protocol_Loop.wav"
    loop_ogg = DELIV_DIR / "DUST_SIGNAL_06C_Void_Protocol_Loop.ogg"
    sf.write(str(loop_wav), loop_body.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    meta_flags = [
        "-metadata", "title=DUST SIGNAL — 06C. Void Protocol (Dark Industrial Cyberpunk Sci-Fi RTS Suite)",
        "-metadata", "artist=Local AI Music Studio",
        "-metadata", "album=DUST SIGNAL Original Game Soundtrack",
        "-metadata", "genre=Dark Cyberpunk Industrial Sci-Fi RTS OST",
        "-metadata", "date=2026",
        "-metadata", "LOOPSTART=0",
        "-metadata", f"LOOPLENGTH={len(loop_body)}",
    ]
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(loop_wav),
         "-strict", "-2", "-c:a", "vorbis", "-b:a", "256k", *meta_flags, str(loop_ogg)],
        check=True,
    )

    loop_wav_ebu = measure_ebur128(loop_wav)
    loop_ogg_ebu = measure_ebur128(loop_ogg)
    ogg_probe = probe_ogg_padding(loop_ogg)
    print(f"  [Loop WAV] dur={len(loop_body)/sr:.3f}s ({len(loop_body)} samples) | EBU={loop_wav_ebu}", flush=True)
    print(f"  [Loop OGG] size={os.path.getsize(loop_ogg)/1e6:.2f} MB | EBU={loop_ogg_ebu} | probe={ogg_probe}", flush=True)

    ogg_dec_wav = WORK_DIR / "_tmp_ogg_decoded.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(loop_ogg), "-ar", "48000", "-ac", "2", str(ogg_dec_wav)], check=True)
    ogg_arr, _ = sf.read(str(ogg_dec_wav), dtype="float64", always_2d=True)
    ogg_dec_wav.unlink(missing_ok=True)

    wrap_wav = np.vstack([loop_body[-int(8 * sr) :], loop_body[: int(8 * sr)]])
    wrap_ogg = np.vstack([ogg_arr[-int(8 * sr) :], ogg_arr[: int(8 * sr)]])
    wav_loop_check = check_seam_click(wrap_wav, sr, 8.0, "loop_seam_wav")
    ogg_loop_check = check_seam_click(wrap_ogg, sr, 8.0, "loop_seam_ogg_decoded")
    print(f"  [Loop Boundary Audit] WAV={wav_loop_check} | OGG={ogg_loop_check}", flush=True)
    assert wav_loop_check["clickFree"] and ogg_loop_check["clickFree"], "Loop seam click detected!"

    for tag, w_arr in [("09_LOOP_SEAM_PROOF_WAV", wrap_wav), ("10_LOOP_SEAM_PROOF_OGG_DECODED", wrap_ogg)]:
        tw = WORK_DIR / f"_tmp_{tag}.wav"
        mp = AUD_DIR / f"final_{tag}.mp3"
        sf.write(str(tw), w_arr.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tw), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp)], check=True)
        tw.unlink(missing_ok=True)

    # --- STEP 4: HONEST CPU htdemucs_6s 48 kHz TIME-ALIGNED SEPARATED STEMS (purge temp cache immediately!) ---
    print("\n>>> 4. Extracting Time-Aligned 48 kHz Stems via CPU htdemucs_6s (Honestly Labeled Separated Stems)...", flush=True)
    sep_work = WORK_DIR / "demucs_master_stems"
    sroot = sep_work / "htdemucs_6s" / master_wav.stem
    try:
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_work), str(master_wav)],
            check=True,
        )
        target_len = len(master_full)
        stem_manifest = {}
        raw_stems_48 = {}
        for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
            arr_s, sr_s = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
            if sr_s != sr:
                g = int(np.gcd(sr, sr_s))
                arr_s = signal.resample_poly(arr_s, sr // g, sr_s // g, axis=0)
            if len(arr_s) < target_len:
                arr_s = np.vstack([arr_s, np.zeros((target_len - len(arr_s), 2))])
            else:
                arr_s = arr_s[:target_len]
            raw_stems_48[st] = arr_s
            rms_db = round(20.0 * np.log10(float(np.sqrt(np.mean(arr_s ** 2) + 1e-12))), 2)
            stem_manifest[st] = {"rmsDb": rms_db, "samples": int(len(arr_s)), "sampleRate": sr}

        stem_exports = {
            "DUST_SIGNAL_06C_Stem_IndustrialDrumsAndPercussion_DemucsSeparated.wav": raw_stems_48["drums"],
            "DUST_SIGNAL_06C_Stem_AnalogMoogBassSequencer_DemucsSeparated.wav": raw_stems_48["bass"],
            "DUST_SIGNAL_06C_Stem_IndustrialAndLeadGuitars_DemucsSeparated.wav": raw_stems_48["guitar"],
            "DUST_SIGNAL_06C_Stem_DarkWorkstationSynthsAndSpaceAtmosphere_DemucsSeparated.wav": raw_stems_48["other"] + raw_stems_48["piano"],
        }
        exported_stems = {}
        for fname, st_arr in stem_exports.items():
            sp = STEMS_DIR / fname
            sf.write(str(sp), np.clip(st_arr, -0.99, 0.99).astype(np.float32), sr, format="WAV", subtype="PCM_24")
            exported_stems[fname] = {
                "path": str(sp),
                "sizeMb": round(os.path.getsize(sp) / (1024 * 1024), 2),
                "rmsDb": round(20.0 * np.log10(float(np.sqrt(np.mean(st_arr ** 2) + 1e-12))), 2),
                "provenance": "DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK",
            }
        print(f"  Full-track Demucs raw 6-stem RMS: { {k: v['rmsDb'] for k, v in stem_manifest.items()} }", flush=True)
    finally:
        shutil.rmtree(sep_work, ignore_errors=True)

    # --- STEP 5: EXPORT 8 OVERLAPPING FULL-BANDWIDTH MP3 FULL-SONG AUDITION CLIPS ---
    aud_slices = []
    m_dur = len(master_full) / float(sr)
    for tag, ss, ln in [
        ("01_000_054s_Act1_SpaceDrone_Siren_BreachRoll_ColdSequencer", 0.0, 54.0),
        ("02_050_106s_Act2_NativeJoin1_SirenDrop_IndustrialGuitarAssault", 50.0, 56.0),
        ("03_102_152s_Act2_AcidBreak_MetalWall_SubDrop_NativeJoin2", 102.0, 50.0),
        ("04_148_202s_Act3_ZeroGravityWind_FilteredMoogSweep_RTSMarch", 148.0, 54.0),
        ("05_198_244s_Act3_Impact_BareArpeggio_NativeJoin3_Act4Erupt", 198.0, 46.0),
        ("06_240_286s_Act4_ArpClimb_SearingPhrygianGuitarSolo_Divebomb", 240.0, 46.0),
        ("07_282_318s_Act4Rebuild_NativeJoin4_FinalReprise_Stop", 282.0, 36.0),
        ("08_312_end_Act5_ZeroGChimes_SpaceSubDroneBookend_NaturalEOS", 312.0, 35.0),
    ]:
        clip = AUD_DIR / f"final_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(master_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(clip)],
            check=True,
        )
        aud_slices.append(str(clip))

    y_m = librosa.resample(master_full.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo_glob, _ = librosa.beat.beat_track(y=y_m[int(27 * 22050) : int(310 * 22050)], sr=22050, start_bpm=90.0)
    section_arc = {}
    for s_name, t0, t1 in [
        ("01_Act1_Void_Awakening_and_Cold_Protocol_0m00_0m59", 0.5, 59.36),
        ("02_Act2_Orbital_Breach_and_Industrial_Siege_0m59_2m21", 59.36, 141.28),
        ("03_Act3_ZeroG_Abyss_Breakdown_and_Arp_2m21_3m38", 141.28, 218.40),
        ("04_Act4_Valkyrie_Siege_and_Guitar_Climax_3m38_4m57", 218.40, 297.48),
        ("05_Act5_Signal_Lost_Void_Bookend_Epilogue_4m57_end", 297.48, min(m_dur - 1.5, 345.0)),
    ]:
        seg = master_full[int(t0 * sr) : min(len(master_full), int(t1 * sr))]
        section_arc[s_name] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    report = {
        "project": "DUST SIGNAL — Original Game Soundtrack 06C: Void Protocol (Dark Industrial Cyberpunk Sci-Fi RTS Suite)",
        "confirmedMusicalSpecs": {
            "tempoBpm": round(float(np.atleast_1d(tempo_glob)[0]), 2),
            "perceivedPulseBpm": "90.0-91.2 BPM heavy stomp / 180-182 BPM 16th-note pulse",
            "meter": "4/4",
            "key": "D# Phrygian / D# minor",
            "vocals": f"NONE (100% Pure Instrumental — full-track Demucs vocals={stem_manifest['vocals']['rmsDb']} dB; all 5 stages < -56 dB!)",
            "overlapCrossfadeSeams": 0,
            "fullMasterDurationSec": round(m_dur, 3),
            "gameplayLoopDurationSec": round(len(loop_body) / float(sr), 3),
        },
        "continuationLineage": [
            {"stage": "Act I — Stage 1 Rev2 Candidate C (USER SELECTED)", "runId": "ost06_rev2_D4_void_protocol_cold_workstation_Fm_s14104"},
            {"stage": "Act II — Stage 2 Hop 1 (Metal yue-edit bit-exact @ 59.36s, vocals=-73.86 dB)", "runId": "ost06C_h1_1_industrial_breach_riffevol_ctx320_cfg210_s14201"},
            {"stage": "Act III — Stage 3 Hop 2 (Metal yue-edit bit-exact @ 141.28s, vocals=-56.88 dB)", "runId": "ost06C_h2_2_orbital_ghost_signal_rebuild_ctx200_cfg220_s14302"},
            {"stage": "Act IV — Stage 4 Hop 3 (Metal yue-edit bit-exact @ 218.40s, vocals=-81.19 dB)", "runId": "ost06C_h3_1_valkyrie_siege_guitar_climax_ctx360_cfg215_s14401"},
            {"stage": "Act V — Stage 5 Hop 4 (Metal yue-edit natural EOS @ 297.48s, vocals=-79.47 dB)", "runId": "ost06C_h4_1_void_signal_bookend_ctx200_cfg215_s14501"},
        ],
        "nativeSampleExactYueEditJoinsSec": NATIVE_JOINS,
        "allNativeJoinClickAudits": join_clicks,
        "sectionRmsDynamicArcDb": section_arc,
        "masteringInfo": {
            "chain": m_info["chain"],
            "audioIntegrity": m_info["audioIntegrity"]["verdict"],
            "truePeakDbtp": m_info["truePeakDbtp"],
        },
        "deliverables": {
            "fullSoundtrackMasterWav": {
                "path": str(master_wav),
                "format": "WAV 48kHz / 24-bit Stereo",
                "durationSec": round(m_dur, 3),
                "sizeMb": round(os.path.getsize(master_wav) / (1024 * 1024), 2),
                "ebuR128": master_ebu,
                "audioIntegrity": m_info["audioIntegrity"]["verdict"],
                "sha256": sha256_file(master_wav),
            },
            "gameplayLoopWav": {
                "path": str(loop_wav),
                "format": "WAV 48kHz / 24-bit Stereo",
                "durationSec": round(len(loop_body) / float(sr), 3),
                "loopStartSample": 0,
                "loopLengthSamples": int(len(loop_body)),
                "sourceStartTrimSec": round(loop_start_sec, 4),
                "sourceEndCutSec": round(loop_end_sec, 4),
                "wrapTailFoldSec": tail_sec,
                "sizeMb": round(os.path.getsize(loop_wav) / (1024 * 1024), 2),
                "ebuR128": loop_wav_ebu,
                "loopBoundaryAudit": wav_loop_check,
                "sha256": sha256_file(loop_wav),
            },
            "gameplayLoopOgg": {
                "path": str(loop_ogg),
                "format": "OGG Vorbis (ffmpeg -strict -2 -c:a vorbis -b:a 256k, 48kHz Stereo, initial_padding=0, LOOPSTART/LOOPLENGTH tags)",
                "durationSec": round(len(ogg_arr) / float(sr), 3),
                "sizeMb": round(os.path.getsize(loop_ogg) / (1024 * 1024), 2),
                "ebuR128": loop_ogg_ebu,
                "ffprobe": ogg_probe,
                "decodedLoopBoundaryAudit": ogg_loop_check,
                "sha256": sha256_file(loop_ogg),
            },
        },
        "stemsAudit": {
            "honestDisclosure": (
                "YuE2 renders a unified full-mix stream rather than discrete per-instrument multitracks. "
                "These 48 kHz / 24-bit time-aligned stems were extracted via CPU `htdemucs_6s` separation from the mastered mix "
                "and are honestly labeled as Demucs-separated approximations (NOT native discrete multitrack stems)."
            ),
            "demucsRaw6StemRmsDb": stem_manifest,
            "exportedStems": exported_stems,
        },
        "auditionClips": aud_slices + [
            str(AUD_DIR / "final_09_LOOP_SEAM_PROOF_WAV.mp3"),
            str(AUD_DIR / "final_10_LOOP_SEAM_PROOF_OGG_DECODED.mp3"),
        ],
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }
    audit_json = DATA_DIR / "dust_signal_06C_void_protocol_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Track 06C Master, Loop WAV, Loop OGG, 48k Stems & audit JSON: {audit_json}", flush=True)


if __name__ == "__main__":
    main()
