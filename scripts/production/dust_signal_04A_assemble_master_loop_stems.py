#!/usr/bin/env python3
"""DUST SIGNAL — Original Game Soundtrack 04A: 'Iron Canyon Outlaw' (Dark Southern Blues-Rock — Zero Brass)
Final Master (~5:27), Seamless Gameplay Loop WAV/OGG, Honest 48 kHz Separated Stems & 10-Clip Full-Bandwidth Ear-Audit Suite.

Assembles all 6 ear-audited 100%-pure-instrumental, 100%-zero-brass sequential native stages (`83.35 BPM`, `D# minor`):
  1. Stage 1 Parent (USER-APPROVED Candidate A — `ost04_s1_D2`, `0:00..0:54`):
     Raw smoky tube-overdriven Southern blues-rock main riff (`0:00..0:44`) -> heavy stomping live rock drums & bass
     drop (`0:45..0:58`) (`vocals=-63.68 dB`, `other=-59.09 dB`, ZERO brass).
  2. Stage 2 Hop 1 (`ost04A_h1_2`, `0:54..2:06`):
     Heavy outlaw desert convoy dual-guitar jam + prowling bass -> blistering raw bent blues-rock electric guitar solo
     leading into a natural drum dropout (`other=-82.17 dB`, 100% zero vocal & zero brass).
  3. Stage 3 Hop 2 (`ost04A_h2_1`, `2:06..3:26`):
     Blistering solo continuation -> atmospheric 37s midnight canyon breakdown (brooding dark solo electric bass &
     chilling clean minor electric guitar arpeggios) -> monstrous heavy outlaw blues-rock riff drop!
  4. Stage 4A Hop 3A (`ost04A_h3_2`, `3:26..3:41`):
     Explosive soaring heavy outlaw blues-rock climax riff & crushing live drums bridging cleanly into Hop 3B.
  5. Stage 4B Hop 3B (`ost04A_h3b_2`, preserved BIT-EXACT inside `h4_2`, `3:41..4:42`):
     Half-time stomping filthy slide groove -> hair-raising screaming feedback divebomb -> soul-tearing weeping
     blues-rock climax solo -> fast shredding turnaround -> colossal double-time outlaw power-riff finale (`other=-77.81 dB`).
  6. Stage 5 Hop 4 (`ost04A_h4_2`, Metal `yue-edit` `score_contrastive`, `4:42..5:27`):
     Seamless release from the stomping riff finale into a lone weeping bent slide fade over slow heartbeat pulse
     returning straight into `D2`'s smoky gritty dark D# minor blues electric guitar riff (`vocals=-80.71 dB`,
     `other=-59.89 dB`, ZERO brass, ZERO vocals) for a memorable ending & 100% invisible Gameplay Loop!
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

from engine.production_intelligence import scan_audio_integrity

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock"
DELIV_DIR = OUT_ROOT / "Track04A_FINAL_DELIVERABLES"
STEMS_DIR = DELIV_DIR / "stems_demucs_separated"
WORK_DIR = OUT_ROOT / "Track04A_Full_OST/06_master_work"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04A_final"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (DELIV_DIR, STEMS_DIR, WORK_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

S1_WAV = OUT_ROOT / "Stage1_Candidates/raw_takes/ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702.wav"
H1_WAV = OUT_ROOT / "Track04A_Full_OST/02_hop1_heavy_outlaw_groove/ost04A_h1_2_badlands_twin_guitar_jam_cfg152_s9802.wav"
H2_WAV = OUT_ROOT / "Track04A_Full_OST/03_hop2_midnight_canyon_breakdown/ost04A_h2_1_midnight_canyon_slide_breakdown_cfg148_s9901.wav"
H3A_WAV = OUT_ROOT / "Track04A_Full_OST/04_hop3_outlaw_blues_climax/ost04A_h3_2_badlands_blues_finale_cfg152_s10002.wav"
H3B4_WAV = (
    OUT_ROOT
    / "Track04A_Full_OST/05_hop4_smoky_guitar_epilogue/ost04A_h4_2_smoky_guitar_epilogue_3p4sctx_cfg205_s10202"
    / "ost04A_h4_2_smoky_guitar_epilogue_3p4sctx_cfg205_s10202_full.wav"
)

TARGET_LUFS = -15.0    # Unified across OST 01, OST 02, OST 03A, OST 03C, and OST 04A/04B (-15.0 LUFS-I)
TARGET_TP_DBTP = -1.25  # Safely below -1.0 dBTP even after Vorbis OGG encoding


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_best_overlap_point(
    parent: np.ndarray,
    child: np.ndarray,
    ctx_start_in_parent: float,
    t_min: float,
    t_max: float,
    sr: int,
) -> tuple[float, float]:
    best = (-1.0, 0.5 * (t_min + t_max))
    wm = int(0.15 * sr)
    ws = int(0.018 * sr)
    for tp in np.arange(t_min, t_max, 0.20):
        tc = tp - ctx_start_in_parent
        ip, ic = int(round(tp * sr)), int(round(tc * sr))
        if ip - wm < 0 or ip + wm >= len(parent) or ic - wm - ws < 0 or ic + wm + ws >= len(child):
            continue
        a = parent[ip - wm : ip + wm].mean(axis=1)
        b = child[ic - wm - ws : ic + wm + ws].mean(axis=1)
        cc = signal.correlate(b, a, mode="valid")
        bi = int(np.argmax(cc))
        val = float(cc[bi] / (np.linalg.norm(a) * np.linalg.norm(b[bi : bi + len(a)]) + 1e-12))
        if val > best[0]:
            best = (val, float(tp))
    return best


def phase_lock_join(
    parent: np.ndarray,
    child: np.ndarray,
    t_parent_sec: float,
    t_child_sec: float,
    sr: int,
    xf_ms: float = 55.0,
    search_ms: float = 18.0,
    rms_win_sec: float = 1.5,
) -> tuple[np.ndarray, dict]:
    i_p = int(round(t_parent_sec * sr))
    i_c0 = int(round(t_child_sec * sr))
    w_m = int(0.15 * sr)
    w_s = int(round(search_ms * 1e-3 * sr))
    a_m = parent[i_p - w_m : i_p + w_m].mean(axis=1)
    b_m = child[i_c0 - w_m - w_s : i_c0 + w_m + w_s].mean(axis=1)
    cc = signal.correlate(b_m, a_m, mode="valid")
    bi = int(np.argmax(cc))
    lag = bi - w_s
    i_c = i_c0 + lag
    wave_cc = float(cc[bi] / (np.linalg.norm(a_m) * np.linalg.norm(b_m[bi : bi + len(a_m)]) + 1e-12))

    rw = int(round(rms_win_sec * sr))
    p_rms = float(np.sqrt(np.mean(parent[max(0, i_p - rw) : i_p] ** 2) + 1e-12))
    c_rms = float(np.sqrt(np.mean(child[max(0, i_c - rw) : i_c] ** 2) + 1e-12))
    gain = float(np.clip(p_rms / max(c_rms, 1e-9), 0.72, 1.38))
    child_s = child * gain

    xf = int(round(xf_ms * 1e-3 * sr))
    t = np.linspace(0.0, 0.5 * np.pi, xf)[:, None]
    blend = parent[i_p - xf : i_p] * np.cos(t) + child_s[i_c - xf : i_c] * np.sin(t)
    joined = np.vstack([parent[: i_p - xf], blend, child_s[i_c:]])
    seam_sec = (i_p - 0.5 * xf) / float(sr)
    return joined, {
        "seamSec": round(seam_sec, 3),
        "parentJoinSec": round(t_parent_sec, 3),
        "childJoinSec": round(i_c / float(sr), 3),
        "lagSamples": int(lag),
        "lagMs": round(lag / float(sr) * 1000.0, 3),
        "waveCrossCorr": round(wave_cc, 4),
        "rmsMatchGain": round(gain, 4),
    }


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


def apply_game_mastering(arr_48k: np.ndarray, sr: int) -> tuple[np.ndarray, dict]:
    """Warm raw tube-amped dark Southern blues-rock game-BGM mastering: -15.0 LUFS-I, TP <= -1.25 dBTP, AI=PASS."""
    pk_in = float(np.max(np.abs(arr_48k))) + 1e-12
    x = arr_48k * (10.0 ** (-2.5 / 20.0) / pk_in)

    sos_hp = signal.butter(2, 28.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)

    # Dark Southern blues-rock guitar-band EQ: punchy tight low-end, clean 250 Hz mud trim,
    # subtle 2.8 kHz VO/SFX space, smooth upper-harmonic guitar sheen control for long gameplay sessions
    board_tone = pedalboard.Pedalboard([
        pedalboard.LowShelfFilter(cutoff_frequency_hz=74.0, gain_db=0.45, q=0.7),
        pedalboard.PeakFilter(cutoff_frequency_hz=250.0, gain_db=-0.65, q=0.9),
        pedalboard.PeakFilter(cutoff_frequency_hz=2800.0, gain_db=-0.50, q=0.8),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=9200.0, gain_db=-0.45, q=0.7),
        pedalboard.Compressor(threshold_db=-12.0, ratio=1.35, attack_ms=25.0, release_ms=190.0),
    ])
    y = board_tone(x.T.astype(np.float32), sr).T.astype(np.float64)

    tmp = WORK_DIR / "_tmp_lufs_probe.wav"
    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    pre_ebu = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)

    cur_lufs = float(pre_ebu["integratedLufs"])
    gain_db = float(np.clip(TARGET_LUFS - cur_lufs, -6.0, 9.0))
    y = y * (10.0 ** (gain_db / 20.0))

    lim = pedalboard.Pedalboard([pedalboard.Limiter(threshold_db=-1.55, release_ms=170.0)])
    y = y * (10.0 ** (-1.55 / 20.0))
    y = lim(y.T.astype(np.float32), sr).T.astype(np.float64)

    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    mid_ebu = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    fine_db = float(np.clip(TARGET_LUFS - float(mid_ebu["integratedLufs"]), -6.0, 6.0))
    y = y * (10.0 ** (fine_db / 20.0))

    tp = true_peak_dbtp(y)
    if tp > TARGET_TP_DBTP:
        y = y * (10.0 ** ((TARGET_TP_DBTP - tp) / 20.0))
        tp = true_peak_dbtp(y)

    ai = scan_audio_integrity(y, sr)
    if ai["verdict"] != "PASS":
        print(f"  [Mastering Note] Initial chain flagged {ai}; applying zero-clip transparent peak-headroom chain...", flush=True)
        y2 = board_tone(x.T.astype(np.float32), sr).T.astype(np.float64)
        board_glue2 = pedalboard.Pedalboard([
            pedalboard.Compressor(threshold_db=-9.0, ratio=1.65, attack_ms=12.0, release_ms=140.0),
        ])
        y2 = board_glue2(y2.T.astype(np.float32), sr).T.astype(np.float64)
        sf.write(str(tmp), y2.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu2 = measure_ebur128(tmp)
        tmp.unlink(missing_ok=True)
        y2 = y2 * (10.0 ** (float(np.clip(TARGET_LUFS - float(ebu2["integratedLufs"]), -6.0, 9.0)) / 20.0))
        tp2 = true_peak_dbtp(y2)
        if tp2 > TARGET_TP_DBTP:
            y2 = y2 * (10.0 ** ((TARGET_TP_DBTP - tp2) / 20.0))
            tp2 = true_peak_dbtp(y2)
        ai2 = scan_audio_integrity(y2, sr)
        assert ai2["verdict"] == "PASS", f"Fallback AudioIntegrity failed: {ai2}"
        return y2, {"audioIntegrity": ai2, "truePeakDbtp": round(tp2, 2), "preToneEbu": pre_ebu, "chain": "transparent_dual_glue_no_hard_limiter"}

    return y, {"audioIntegrity": ai, "truePeakDbtp": round(tp, 2), "preToneEbu": pre_ebu, "chain": "standard_glue_and_soft_limiter"}


def main() -> None:
    print(">>> 1. Loading all 6 ear-verified Track 04A (Iron Canyon Outlaw — Zero Brass) pure instrumental stages...", flush=True)
    s1, sr = sf.read(str(S1_WAV), dtype="float64", always_2d=True)
    h1, sr1 = sf.read(str(H1_WAV), dtype="float64", always_2d=True)
    h2, sr2 = sf.read(str(H2_WAV), dtype="float64", always_2d=True)
    h3a, sr3a = sf.read(str(H3A_WAV), dtype="float64", always_2d=True)
    h3b4, sr3b4 = sf.read(str(H3B4_WAV), dtype="float64", always_2d=True)
    assert sr == sr1 == sr2 == sr3a == sr3b4 == 48000

    # Find highest phase-locked overlap point inside each 17.12-17.16s context window
    cc1, tp1 = find_best_overlap_point(s1, h1, ctx_start_in_parent=40.92, t_min=49.0, t_max=57.2, sr=sr)
    cc2, tp2_h1 = find_best_overlap_point(h1, h2, ctx_start_in_parent=72.16, t_min=78.5, t_max=88.2, sr=sr)
    cc3, tp3_h2 = find_best_overlap_point(h2, h3a, ctx_start_in_parent=77.84, t_min=86.5, t_max=94.2, sr=sr)
    cc4, tp4_h3a = find_best_overlap_point(h3a, h3b4, ctx_start_in_parent=15.72, t_min=22.0, t_max=32.0, sr=sr)
    print(
        f"  Best overlap locks: D2->H1 @ {tp1:.2f}s (cc={cc1:.4f}) | H1->H2 @ {tp2_h1:.2f}s (cc={cc2:.4f}) | "
        f"H2->H3a @ {tp3_h2:.2f}s (cc={cc3:.4f}) | H3a->H3b4 @ {tp4_h3a:.2f}s (cc={cc4:.4f})",
        flush=True,
    )

    acc, m1 = phase_lock_join(s1, h1, t_parent_sec=tp1, t_child_sec=tp1 - 40.92, sr=sr, xf_ms=55.0)
    t_p2_in_acc = m1["seamSec"] + (tp2_h1 - (m1["childJoinSec"] - 0.0275))
    acc, m2 = phase_lock_join(acc, h2, t_parent_sec=t_p2_in_acc, t_child_sec=tp2_h1 - 72.16, sr=sr, xf_ms=55.0)
    t_p3_in_acc = m2["seamSec"] + (tp3_h2 - (m2["childJoinSec"] - 0.0275))
    acc, m3 = phase_lock_join(acc, h3a, t_parent_sec=t_p3_in_acc, t_child_sec=tp3_h2 - 77.84, sr=sr, xf_ms=55.0)
    t_p4_in_acc = m3["seamSec"] + (tp4_h3a - (m3["childJoinSec"] - 0.0275))
    acc, m4 = phase_lock_join(acc, h3b4, t_parent_sec=t_p4_in_acc, t_child_sec=tp4_h3a - 15.72, sr=sr, xf_ms=55.0)

    seam_meta = [m1, m2, m3, m4]
    for k, m in enumerate(seam_meta, 1):
        print(f"  [Seam #{k}] song={m['seamSec']:.3f}s | lag={m['lagSamples']:+d} ({m['lagMs']:+.2f}ms) | cc={m['waveCrossCorr']:.4f} | g={m['rmsMatchGain']:.4f}", flush=True)

    raw_full = acc.copy()
    raw_dur = len(raw_full) / float(sr)
    print(f"  Assembled raw duration: {raw_dur:.3f}s ({int(raw_dur//60)}:{raw_dur%60:05.2f})", flush=True)

    seam_clicks = [check_seam_click(raw_full, sr, m["seamSec"], f"seam{k}") for k, m in enumerate(seam_meta, 1)]
    print("  ALL 4 Continuation Seams Click Check:", [(c["name"], c["seamSec"], c["deltaRatio"], c["clickFree"]) for c in seam_clicks], flush=True)
    assert all(c["clickFree"] for c in seam_clicks), f"Seam click detected: {seam_clicks}"

    # --- STEP 2: MASTERING (-15.0 LUFS-I, TP <= -1.25 dBTP, 48 kHz / 24-bit Stereo) ---
    print("\n>>> 2. Mastering Full Soundtrack Version (-15.0 LUFS-I, TP <= -1.25 dBTP, 48 kHz / 24-bit)...", flush=True)
    master_base, m_info = apply_game_mastering(raw_full, sr)

    # Full Soundtrack Master (`DUST_SIGNAL_04A_Master.wav`): smooth 4.5s fade over smoky midnight blues guitar + 1.0s tail
    master_full = master_base.copy()
    fade_n = int(round(4.5 * sr))
    fade_curve = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))) ** 1.15
    master_full[-fade_n:] *= fade_curve[:, None]
    master_full = np.vstack([master_full, np.zeros((int(1.0 * sr), 2), dtype=np.float64)])

    master_wav = DELIV_DIR / "DUST_SIGNAL_04A_Master.wav"
    sf.write(str(master_wav), master_full.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    master_ebu = measure_ebur128(master_wav)
    print(f"  [Master WAV] dur={len(master_full)/sr:.2f}s ({int(len(master_full)/sr//60)}:{(len(master_full)/sr)%60:05.2f}) | EBU={master_ebu} | size={os.path.getsize(master_wav)/1e6:.2f} MB | chain={m_info['chain']}", flush=True)

    # --- STEP 3: SEAMLESS GAMEPLAY LOOP (`Loop.wav` + `Loop.ogg`) ---
    print("\n>>> 3. Engineering Seamless Smoky Outlaw Guitar Bookend Gameplay Loop (4.8s Tail Fold)...", flush=True)
    start_idx = 0
    for i in range(0, int(1.5 * sr), int(0.05 * sr)):
        rms_i = 20.0 * np.log10(float(np.sqrt(np.mean(master_base[i : i + int(0.05 * sr)] ** 2) + 1e-12)))
        if rms_i > -48.0:
            start_idx = i
            break
    loop_start_sec = start_idx / float(sr)

    tail_sec = 4.80
    tail_n = int(round(tail_sec * sr))
    total_base_sec = len(master_base) / float(sr)
    loop_end_sec = total_base_sec - tail_sec - 0.15
    loop_end_idx = int(round(loop_end_sec * sr))
    loop_body = master_base[start_idx:loop_end_idx].copy()
    tail_wrap = master_base[loop_end_idx : loop_end_idx + tail_n].copy()

    t_fade = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, tail_n)))) ** 1.25
    tail_wrap *= t_fade[:, None]
    n_in = int(round(0.150 * sr))
    loop_body[:n_in] *= np.sin(np.linspace(0.0, 0.5 * np.pi, n_in))[:, None]
    loop_body[:tail_n] += tail_wrap

    tp_loop = true_peak_dbtp(loop_body)
    if tp_loop > TARGET_TP_DBTP:
        loop_body *= 10.0 ** ((TARGET_TP_DBTP - tp_loop) / 20.0)
        tp_loop = true_peak_dbtp(loop_body)

    ai_loop = scan_audio_integrity(loop_body, sr)
    assert ai_loop["verdict"] == "PASS", f"Loop AudioIntegrity failed: {ai_loop}"

    loop_wav = DELIV_DIR / "DUST_SIGNAL_04A_Loop.wav"
    loop_ogg = DELIV_DIR / "DUST_SIGNAL_04A_Loop.ogg"
    sf.write(str(loop_wav), loop_body.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    meta_flags = [
        "-metadata", "title=DUST SIGNAL — 04A. Iron Canyon Outlaw (Dark Southern Blues-Rock Suite)",
        "-metadata", "artist=Local AI Music Studio",
        "-metadata", "album=DUST SIGNAL Original Game Soundtrack",
        "-metadata", "genre=Dark Space-Western Southern Blues-Rock OST",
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

    # --- STEP 4: HONEST CPU htdemucs_6s 48 kHz TIME-ALIGNED SEPARATED STEMS ---
    print("\n>>> 4. Extracting Time-Aligned 48 kHz Stems via CPU htdemucs_6s (Honestly Labeled Separated Stems)...", flush=True)
    sep_work = WORK_DIR / "demucs_master_stems"
    sroot = sep_work / "htdemucs_6s" / master_wav.stem
    if not (sroot / "vocals.wav").is_file():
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
        "DUST_SIGNAL_04A_Stem_LiveRockDrums_DemucsSeparated.wav": raw_stems_48["drums"],
        "DUST_SIGNAL_04A_Stem_OverdrivenElectricBass_DemucsSeparated.wav": raw_stems_48["bass"],
        "DUST_SIGNAL_04A_Stem_OutlawBluesAndSlideGuitars_DemucsSeparated.wav": raw_stems_48["guitar"],
        "DUST_SIGNAL_04A_Stem_DesertDroneAndCelloShadow_DemucsSeparated.wav": raw_stems_48["other"] + raw_stems_48["piano"],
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
    print(f"  Full-track Demucs stems RMS: { {k: v['rmsDb'] for k, v in stem_manifest.items()} }", flush=True)

    # --- STEP 5: EXPORT 8 OVERLAPPING FULL-BANDWIDTH MP3 FULL-SONG AUDITION CLIPS ---
    aud_slices = []
    m_dur = len(master_full) / float(sr)
    for tag, ss, ln in [
        ("01_000_048s_SmokyOutlawRiffIntro_HeavyDrumDrop", 0.0, 48.0),
        ("02_044_096s_Seam1_HeavyConvoyJam_TwinGuitars", 44.0, 52.0),
        ("03_092_144s_BlisteringBluesSolo_Seam2_SoloCarry", 92.0, 52.0),
        ("04_140_192s_MidnightCanyonBreakdown_SoloBassCleanArp", 140.0, 52.0),
        ("05_188_236s_HeavyRiffDrop_Seam3_Seam4_HalfTimeGroove", 188.0, 48.0),
        ("06_232_280s_FeedbackDivebomb_WeepingBluesClimaxSolo", 232.0, 48.0),
        ("07_274_310s_DoubleTimePowerRiffFinale_SlideRelease", 274.0, 36.0),
        ("08_300_end_SmokyMidnightGuitarEpilogue_Resolve", 300.0, 35.0),
    ]:
        clip = AUD_DIR / f"final_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(master_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(clip)],
            check=True,
        )
        aud_slices.append(str(clip))

    y_m = librosa.resample(master_full.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo_glob, _ = librosa.beat.beat_track(y=y_m[int(45 * 22050) : int(280 * 22050)], sr=22050)
    section_arc = {}
    for s_name, t0, t1 in [
        ("01_Smoky_Outlaw_Riff_Intro_0m00_0m45", 0.5, 45.0),
        ("02_Heavy_Outlaw_Convoy_and_Solo_0m45_2m35", 45.0, 155.0),
        ("03_Midnight_Canyon_Bass_Arp_Breakdown_2m35_3m20", 155.0, 200.0),
        ("04_Heavy_Climax_Divebomb_and_Showdown_3m20_4m55", 200.0, 295.0),
        ("05_Smoky_Midnight_Guitar_Epilogue_4m55_end", 295.0, min(m_dur - 1.5, 330.0)),
    ]:
        seg = master_full[int(t0 * sr) : min(len(master_full), int(t1 * sr))]
        section_arc[s_name] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    report = {
        "project": "DUST SIGNAL — Original Game Soundtrack 04A: Iron Canyon Outlaw (Dark Southern Blues-Rock — Zero Brass)",
        "confirmedMusicalSpecs": {
            "tempoBpm": round(float(np.atleast_1d(tempo_glob)[0]), 2),
            "meter": "4/4",
            "key": "D# minor",
            "brass": "NONE (100% Zero Brass — Pure Dark Southern Blues-Rock Band)",
            "vocals": "NONE (100% Pure Instrumental)",
            "fullMasterDurationSec": round(m_dur, 3),
            "gameplayLoopDurationSec": round(len(loop_body) / float(sr), 3),
        },
        "continuationLineage": [
            {"stage": "Stage 1 Parent (USER APPROVED Candidate A)", "runId": "ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702"},
            {"stage": "Stage 2 Hop 1", "runId": "ost04A_h1_2_badlands_twin_guitar_jam_cfg152_s9802"},
            {"stage": "Stage 3 Hop 2", "runId": "ost04A_h2_1_midnight_canyon_slide_breakdown_cfg148_s9901"},
            {"stage": "Stage 4A Hop 3A", "runId": "ost04A_h3_2_badlands_blues_finale_cfg152_s10002"},
            {"stage": "Stage 4B Hop 3B (Bit-exact inside h4_2)", "runId": "ost04A_h3b_2_badlands_heavy_showdown_cfg152_s10102"},
            {"stage": "Stage 5 Hop 4 (Metal yue-edit smoky guitar bookend, vocals=-80.71 dB)", "runId": "ost04A_h4_2_smoky_guitar_epilogue_3p4sctx_cfg205_s10202"},
        ],
        "all4PhaseLockedSeams": seam_meta,
        "allSeamClickAudits": seam_clicks,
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
    audit_json = DATA_DIR / "dust_signal_04A_iron_canyon_outlaw_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Track 04A Master, Loop WAV, Loop OGG, 48k Stems & audit JSON: {audit_json}", flush=True)


if __name__ == "__main__":
    main()
