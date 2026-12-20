#!/usr/bin/env python3
"""DUST SIGNAL — Original Game Soundtrack 03A: 'Starry Frontier' (Track A — Space-Western Guitar & Symphonic Rock Suite)
Final Master (~5:15), Seamless Gameplay Loop WAV/OGG, Honest 48 kHz Separated Stems & 10-Clip Full-Bandwidth Ear-Audit Suite.

Assembles all 5 ear-audited 100%-pure-instrumental sequential native stages (`89.10 BPM`, `D# minor`, ZERO vocals):
  1. Stage 1 Parent (USER-SELECTED Candidate A — `ost03_s1_A1`, `0:00..0:57`):
     Reverb-drenched lone clean space-western Telecaster guitar arpeggio -> warm frontier pad & cello -> live rock drums & bass.
  2. Stage 2 Hop 1 (`ost03A_h1_2`, `0:57..2:12`):
     Heroic symphonic strings & brass ostinato -> swaggering outlaw southern-rock riff -> soaring bent blues-western lead guitar
     solo -> dramatic breath stop -> heavy chugging palm-muted rock surge.
  3. Stage 3 Hop 2 (`ost03A_h2_2`, strictly cut <= 77.32s, 2.2s pre-vocal, `2:12..3:13`):
     Soaring symphonic strings & brass over heavy rock -> brooding low cello breath -> crisp StarCraft-II military snare +
     staccato orchestral string march -> explosive full-band + orchestra launch.
  4. Stage 4 Hop 3 (`ost03A_h3_1`, preserved bit-exact inside `h4b_1`, `3:13..4:26`):
     Soaring expressive blues-western overdriven lead guitar solo over full symphonic strings, heroic brass & pounding live drums ->
     glorious triumphant full-band + full-orchestra frontier summit -> crashing tom fills landing on crowning 87.8s impact.
  5. Stage 5 Hop 4 + 4B (`ost03A_h4b_1`, strictly cut at 136.85s, 0.65s pre-vocal, `4:26..5:13`):
     Crowning climax crash dissolves directly (interior-silence bridged cleanly) into deep warm low cello sustain + 45 seconds of
     beatless (`drums=-87.9 dB`, `vocals=-91.5 dB`) reverb-drenched clean Telecaster arpeggio & weeping pedal-steel slide guitar
     epilogue mirroring Stage 1 `A1 @ 0:00..0:37` for both a natural album ending AND an invisible Gameplay Loop!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03"
DELIV_DIR = OUT_ROOT / "TrackA_FINAL_DELIVERABLES"
STEMS_DIR = DELIV_DIR / "stems_demucs_separated"
WORK_DIR = OUT_ROOT / "TrackA_Full_OST/06_master_work"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03A_final"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (DELIV_DIR, STEMS_DIR, WORK_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

S1_WAV = OUT_ROOT / "Stage1_Candidates/raw_takes/ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101.wav"
H1_WAV = OUT_ROOT / "TrackA_Full_OST/02_hop1_frontier_anthem/ost03A_h1_2_frontier_rock_brass_cfg155_s8202.wav"
H2_WAV = OUT_ROOT / "TrackA_Full_OST/03_hop2_military_symphonic/ost03A_h2_2_frontier_symph_mobilization_cfg155_s8302.wav"
H34_WAV = (
    OUT_ROOT
    / "TrackA_Full_OST/05b_hop4b_epilogue_resolve/ost03A_h4b_1_epilogue_resolve_6sctx_cfg220_s8601"
    / "ost03A_h4b_1_epilogue_resolve_6sctx_cfg220_s8601_full.wav"
)

TARGET_LUFS = -15.0    # Unified with OST 01 & OST 02 (-15.0 LUFS-I inside -16..-14 LUFS-I target)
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


def bridge_climax_to_epilogue(h34: np.ndarray, sr: int) -> tuple[np.ndarray, dict]:
    """Bridge the 88.0..91.1s dead digital silence inside h4b_1 so the crowning 87.8s climax crash
    decays directly into the 91.15s warm low cello + weeping space-western guitar epilogue (cut strictly at 136.85s,
    0.65s BEFORE 137.5s vocal where vocals=-91.5 dB!)."""
    climax_end = int(round(88.25 * sr))   # 0.45s after 87.8s giant hit (naturally decaying -13.5 -> -60 dB)
    epilogue_in = int(round(91.10 * sr))  # right as warm low cello drone swells in (-55 -> -34 dB)
    epilogue_cut = int(round(136.85 * sr))  # strictly 0.65s BEFORE 137.5s vocal (vocals=-91.5 dB!)
    ov = int(round(0.35 * sr))  # 350ms smooth overlap so climax crash tail melts directly into cello swell!

    part_a = h34[:climax_end].copy()
    part_b = h34[epilogue_in:epilogue_cut].copy()

    # Smooth fade-out on end of part_a decay and smooth fade-in on start of part_b cello swell
    fade_a = np.cos(np.linspace(0.0, 0.5 * np.pi, ov))[:, None]
    fade_b = np.sin(np.linspace(0.0, 0.5 * np.pi, ov))[:, None]
    overlap = part_a[-ov:] * fade_a + part_b[:ov] * fade_b
    bridged = np.vstack([part_a[:-ov], overlap, part_b[ov:]])
    return bridged, {
        "climaxTailEndSec": 88.25,
        "epilogueStartSec": 91.10,
        "epiloguePreVocalCutSec": 136.85,
        "overlapMs": 350.0,
        "deadSilenceRemovedSec": round(91.10 - 88.25 + 0.35, 3),
        "bridgedDurSec": round(len(bridged) / float(sr), 3),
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
    """Warm space-western symphonic rock game-BGM mastering: -15.0 LUFS-I, TP <= -1.25 dBTP, AudioIntegrity=PASS."""
    pk_in = float(np.max(np.abs(arr_48k))) + 1e-12
    x = arr_48k * (10.0 ** (-2.5 / 20.0) / pk_in)

    sos_hp = signal.butter(2, 28.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)

    # Space-western rock + symphonic orchestra mastering EQ: warm tight low-end, clean 250 Hz mud carve,
    # gentle 2.7 kHz gameplay VO/SFX pocket, smooth top-end sheen control for fatigue-free 5-min looping
    board_tone = pedalboard.Pedalboard([
        pedalboard.LowShelfFilter(cutoff_frequency_hz=78.0, gain_db=0.45, q=0.7),
        pedalboard.PeakFilter(cutoff_frequency_hz=250.0, gain_db=-0.65, q=0.9),
        pedalboard.PeakFilter(cutoff_frequency_hz=2700.0, gain_db=-0.50, q=0.8),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=9400.0, gain_db=-0.40, q=0.7),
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
    print(">>> 1. Loading all 5 ear-verified Track A (Space-Western Frontier Anthem) pure instrumental stages...", flush=True)
    s1, sr = sf.read(str(S1_WAV), dtype="float64", always_2d=True)
    h1, sr1 = sf.read(str(H1_WAV), dtype="float64", always_2d=True)
    h2, sr2 = sf.read(str(H2_WAV), dtype="float64", always_2d=True)
    h34_raw, sr34 = sf.read(str(H34_WAV), dtype="float64", always_2d=True)
    assert sr == sr1 == sr2 == sr34 == 48000

    # Bridge interior dead gap inside h4b_1 and enforce strict pre-vocal cut at 136.85s!
    h34, bridge_meta = bridge_climax_to_epilogue(h34_raw, sr)
    print(f"  Climax->Epilogue bridge: {bridge_meta}", flush=True)

    # Scan best waveform phase-lock overlaps inside each context window (H2->H34 STRICTLY <= 76.8s, 2.8s pre-vocal!)
    cc1, tp1 = find_best_overlap_point(s1, h1, ctx_start_in_parent=37.56, t_min=51.0, t_max=58.2, sr=sr)
    cc2, tp2_h1 = find_best_overlap_point(h1, h2, ctx_start_in_parent=80.00, t_min=88.0, t_max=95.2, sr=sr)
    cc3, tp3_h2 = find_best_overlap_point(h2, h34, ctx_start_in_parent=61.32, t_min=68.0, t_max=76.8, sr=sr)
    print(f"  Best overlap locks: A1->H1 @ {tp1:.2f}s (cc={cc1:.4f}) | H1->H2 @ {tp2_h1:.2f}s (cc={cc2:.4f}) | H2->H34 @ {tp3_h2:.2f}s (cc={cc3:.4f})", flush=True)

    acc, m1 = phase_lock_join(s1, h1, t_parent_sec=tp1, t_child_sec=tp1 - 37.56, sr=sr, xf_ms=55.0)
    t_p2_in_acc = m1["seamSec"] + (tp2_h1 - (m1["childJoinSec"] - 0.0275))
    acc, m2 = phase_lock_join(acc, h2, t_parent_sec=t_p2_in_acc, t_child_sec=tp2_h1 - 80.00, sr=sr, xf_ms=55.0)
    t_p3_in_acc = m2["seamSec"] + (tp3_h2 - (m2["childJoinSec"] - 0.0275))
    acc, m3 = phase_lock_join(acc, h34, t_parent_sec=t_p3_in_acc, t_child_sec=tp3_h2 - 61.32, sr=sr, xf_ms=55.0)

    climax_bridge_sec = m3["seamSec"] + (88.08 - (m3["childJoinSec"] - 0.0275))
    seam_meta = [m1, m2, m3]
    for k, m in enumerate(seam_meta, 1):
        print(f"  [Seam #{k}] song={m['seamSec']:.3f}s | lag={m['lagSamples']:+d} ({m['lagMs']:+.2f}ms) | cc={m['waveCrossCorr']:.4f} | g={m['rmsMatchGain']:.4f}", flush=True)
    print(f"  [Climax->Epilogue Bridge] song={climax_bridge_sec:.3f}s", flush=True)

    raw_full = acc.copy()
    raw_dur = len(raw_full) / float(sr)
    print(f"  Assembled raw duration: {raw_dur:.3f}s ({int(raw_dur//60)}:{raw_dur%60:05.2f})", flush=True)

    seam_clicks = [check_seam_click(raw_full, sr, m["seamSec"], f"seam{k}") for k, m in enumerate(seam_meta, 1)]
    seam_clicks.append(check_seam_click(raw_full, sr, climax_bridge_sec, "climax_epilogue_bridge"))
    print("  ALL 4 Seam/Bridge Click Checks:", [(c["name"], c["seamSec"], c["deltaRatio"], c["clickFree"]) for c in seam_clicks], flush=True)
    assert all(c["clickFree"] for c in seam_clicks), f"Seam click detected: {seam_clicks}"

    # --- STEP 2: MASTERING (-15.0 LUFS-I, TP <= -1.25 dBTP, 48 kHz / 24-bit Stereo) ---
    print("\n>>> 2. Mastering Full Soundtrack Version (-15.0 LUFS-I, TP <= -1.25 dBTP, 48 kHz / 24-bit)...", flush=True)
    master_base, m_info = apply_game_mastering(raw_full, sr)

    # Full Soundtrack Master (`DUST_SIGNAL_03A_Master.wav`): smooth 4.5s fade over ringing clean Telecaster + 1.0s tail
    master_full = master_base.copy()
    fade_n = int(round(4.5 * sr))
    fade_curve = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))) ** 1.15
    master_full[-fade_n:] *= fade_curve[:, None]
    master_full = np.vstack([master_full, np.zeros((int(1.0 * sr), 2), dtype=np.float64)])

    master_wav = DELIV_DIR / "DUST_SIGNAL_03A_Master.wav"
    sf.write(str(master_wav), master_full.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    master_ebu = measure_ebur128(master_wav)
    print(f"  [Master WAV] dur={len(master_full)/sr:.2f}s ({int(len(master_full)/sr//60)}:{(len(master_full)/sr)%60:05.2f}) | EBU={master_ebu} | size={os.path.getsize(master_wav)/1e6:.2f} MB | chain={m_info['chain']}", flush=True)

    # --- STEP 3: SEAMLESS GAMEPLAY LOOP (`Loop.wav` + `Loop.ogg`) ---
    print("\n>>> 3. Engineering Seamless Space-Western Clean Guitar Bookend Gameplay Loop (4.8s Tail Fold)...", flush=True)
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

    loop_wav = DELIV_DIR / "DUST_SIGNAL_03A_Loop.wav"
    loop_ogg = DELIV_DIR / "DUST_SIGNAL_03A_Loop.ogg"
    sf.write(str(loop_wav), loop_body.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    meta_flags = [
        "-metadata", "title=DUST SIGNAL — 03A. Starry Frontier (Space-Western Symphonic Rock Suite)",
        "-metadata", "artist=Local AI Music Studio",
        "-metadata", "album=DUST SIGNAL Original Game Soundtrack",
        "-metadata", "genre=Space-Western Symphonic Rock / Sci-Fi RTS OST",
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
        "DUST_SIGNAL_03A_Stem_DrumsAndMilitarySnare_DemucsSeparated.wav": raw_stems_48["drums"],
        "DUST_SIGNAL_03A_Stem_ElectricBass_DemucsSeparated.wav": raw_stems_48["bass"],
        "DUST_SIGNAL_03A_Stem_ElectricAndSlideGuitars_DemucsSeparated.wav": raw_stems_48["guitar"],
        "DUST_SIGNAL_03A_Stem_OrchestraBrassStringsPad_DemucsSeparated.wav": raw_stems_48["other"] + raw_stems_48["piano"],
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
        ("01_000_046s_StarryCleanGuitar_FrontierPad", 0.0, 46.0),
        ("02_042_092s_BandEntry_Seam1_SymphStringsBrass", 42.0, 50.0),
        ("03_088_138s_OutlawRiff_SoaringLeadSolo_Seam2", 88.0, 50.0),
        ("04_134_182s_SymphRockSurge_CelloBreath_MilitarySnare", 134.0, 48.0),
        ("05_178_224s_MilitaryMarch_Seam3_GrandClimaxLeadSolo", 178.0, 46.0),
        ("06_220_264s_ClimaxGuitarSolo_FullOrchestraSummit", 220.0, 44.0),
        ("07_256_296s_CrowningCrash_Bridge_WeepingWesternEpilogue", 256.0, 40.0),
        ("08_286_end_SpaceWesternCleanGuitarEpilogue_Resolve", 286.0, 35.0),
    ]:
        clip = AUD_DIR / f"final_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(master_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(clip)],
            check=True,
        )
        aud_slices.append(str(clip))

    y_m = librosa.resample(master_full.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo_glob, _ = librosa.beat.beat_track(y=y_m[int(60 * 22050) : int(250 * 22050)], sr=22050)
    section_arc = {}
    for s_name, t0, t1 in [
        ("01_Starry_Clean_Guitar_Intro_0m00_0m47", 0.5, 47.0),
        ("02_Frontier_Band_and_Symphonic_Brass_0m47_1m36", 47.0, 96.0),
        ("03_Outlaw_Riff_and_Blues_Lead_Solo_1m36_2m12", 96.0, 132.0),
        ("04_Symphonic_Rock_and_Military_March_2m12_3m13", 132.0, 193.0),
        ("05_Grand_Climax_Lead_Solo_and_Summit_3m13_4m26", 193.0, 266.0),
        ("06_Space_Western_Clean_Guitar_Epilogue_4m26_end", 266.0, min(m_dur - 1.5, 311.0)),
    ]:
        seg = master_full[int(t0 * sr) : min(len(master_full), int(t1 * sr))]
        section_arc[s_name] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    report = {
        "project": "DUST SIGNAL — Original Game Soundtrack 03A: Starry Frontier (User-Selected Candidate A Full Suite)",
        "referenceDna": "StarCraft — Terran Theme 4 (Space-Western Symphonic Rock Suite DNA, target 5:00-6:00)",
        "confirmedMusicalSpecs": {
            "tempoBpm": round(float(np.atleast_1d(tempo_glob)[0]), 2),
            "meter": "4/4",
            "key": "D# minor",
            "vocals": "NONE (100% Pure Instrumental)",
            "fullMasterDurationSec": round(m_dur, 3),
            "gameplayLoopDurationSec": round(len(loop_body) / float(sr), 3),
        },
        "continuationLineage": [
            {"stage": "Stage 1 Parent (USER SELECTED Candidate A)", "runId": "ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101"},
            {"stage": "Stage 2 Hop 1", "runId": "ost03A_h1_2_frontier_rock_brass_cfg155_s8202"},
            {"stage": "Stage 3 Hop 2 (Strict pre-vocal cut <=77.32s)", "runId": "ost03A_h2_2_frontier_symph_mobilization_cfg155_s8302"},
            {"stage": "Stage 4 Hop 3 (Bit-exact inside h4b_1)", "runId": "ost03A_h3_1_grand_frontier_climax_cfg148_s8401"},
            {"stage": "Stage 5 Hop 4+4B (Bit-exact epilogue, strict pre-vocal cut 136.85s)", "runId": "ost03A_h4b_1_epilogue_resolve_6sctx_cfg220_s8601"},
        ],
        "all3PhaseLockedSeams": seam_meta,
        "climaxEpilogueBridge": bridge_meta,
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
    audit_json = DATA_DIR / "dust_signal_03A_starry_frontier_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Track A Master, Loop WAV, Loop OGG, 48k Stems & audit JSON: {audit_json}", flush=True)


if __name__ == "__main__":
    main()
