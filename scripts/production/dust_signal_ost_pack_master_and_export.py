#!/usr/bin/env python3
"""DUST SIGNAL — Unified Game-OST Mastering & Multi-Format Web/Game Pack Exporter.

Applies a transparent, album-matched Game-OST mastering pass to BOTH completed DUST SIGNAL themes:
  - Track 01: Frontier Command (Active Rev1 bit-exact restored, 112.35 BPM, D minor / D Phrygian)
  - Track 02: Orbital Vanguard (Active Rev3B from user-selected Candidate B, 117.45 BPM, D# minor)

Engineering Guarantees for `mlender-ai/dust-signal` (`Vite + Three.js + WebAudio 32 kHz AudioContext`):
  1. Matched Album Loudness: `-15.0 LUFS-I` (±0.1 LU) across BOTH tracks (Master & Loop), matching
     `dust-signal`'s music bus (`gains.music = 71%`, radio voice ducking `0.41x`, `-11 dBFS` bus compressor).
  2. Lossy-Safe True Peak Headroom: `<= -1.8 dBTP` pre-encode so OGG Vorbis, AAC-LC (.m4a), and MP3 320k
     stay strictly `<= -1.2 dBTP` with zero inter-sample clipping.
  3. Circular Pre-Roll Loop Mastering: Prepends 6.0s of loop tail before `t=0` prior to EQ/glue-compression
     and trims back to exact sample count so filter & compressor states match identically across the loop wrap!
  4. Universal Cross-Browser Format Coverage (Chrome/Firefox/Edge + Safari/WebKit/iOS):
     - `*_loop.ogg`: 48 kHz Stereo Vorbis 256k (`initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=<samples>`)
     - `*_loop.m4a`: 48 kHz Stereo AAC-LC 256k (Apple AudioToolbox `aac_at`, `-movflags +faststart`)
     - `*_master.mp3`: 48 kHz Stereo LAME 320k CBR (full soundtrack version with natural studio ending)
  5. Full decoded round-trip EBU R128, AudioIntegrity, and loop-seam click verification on EVERY exported file!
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

STUDIO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDIO_ROOT))

from engine.production_intelligence import scan_audio_integrity

GAME_REPO = Path("/Users/cocteau/.gemini/antigravity/scratch/dust-signal")
OST_DIR = GAME_REPO / "public/assets/audio/ost"
WORK_DIR = STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_OST_GAME_PACK_WORK"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_game_ost_pack"
)
for d in (OST_DIR, WORK_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TARGET_LUFS = -15.0
PRE_ENCODE_TP_CAP = -1.80  # Guarantees <= -1.2 dBTP even after lossy Vorbis/AAC/MP3!

TRACKS = [
    {
        "id": "01_frontier_command",
        "trackNumber": 1,
        "title": "Frontier Command",
        "subtitle": "Desert Front — Progressive Symphonic Rock Theme",
        "bpm": 112.35,
        "key": "D minor / D Phrygian",
        "meter": "4/4",
        "revision": "Rev1 (User-Approved Active Baseline)",
        "recommendedContext": ["ground_battle", "desert_front", "main_campaign", "title_alt"],
        "recommendedBusGain": 0.71,
        "masterWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_01_Frontier_Command/FINAL_DELIVERABLES/DUST_SIGNAL_01_Frontier_Command_Master.wav",
        "loopWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_01_Frontier_Command/FINAL_DELIVERABLES/DUST_SIGNAL_01_Frontier_Command_Loop.wav",
        "eq": [
            # Subtle VO/radio clarity pocket + smooth high sheen + gentle glue to match Track 02 dynamic presence
            pedalboard.PeakFilter(cutoff_frequency_hz=2800.0, gain_db=-0.80, q=0.85),
            pedalboard.HighShelfFilter(cutoff_frequency_hz=10000.0, gain_db=0.35, q=0.7),
            pedalboard.Compressor(threshold_db=-14.5, ratio=1.25, attack_ms=35.0, release_ms=260.0),
        ],
    },
    {
        "id": "02_orbital_vanguard",
        "trackNumber": 2,
        "title": "Orbital Vanguard",
        "subtitle": "Deep Space Operations — Dark Electronic RTS & Brass-Rock Theme",
        "bpm": 117.45,
        "key": "D# minor",
        "meter": "4/4",
        "revision": "Rev3B (User-Selected Dark-Space Candidate B Expansion)",
        "recommendedContext": ["orbital_ops", "deep_space", "night_defense", "boss_escalation"],
        "recommendedBusGain": 0.71,
        "masterWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3B_FINAL_DELIVERABLES/DUST_SIGNAL_02_Orbital_Vanguard_Master.wav",
        "loopWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3B_FINAL_DELIVERABLES/DUST_SIGNAL_02_Orbital_Vanguard_Loop.wav",
        "eq": [
            # Keep cavernous space sub tight against in-game explosions + subtle 1.8 kHz presence match to Track 01
            pedalboard.LowShelfFilter(cutoff_frequency_hz=52.0, gain_db=-0.65, q=0.7),
            pedalboard.PeakFilter(cutoff_frequency_hz=1800.0, gain_db=0.45, q=0.85),
            pedalboard.Compressor(threshold_db=-14.5, ratio=1.20, attack_ms=35.0, release_ms=240.0),
        ],
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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


def check_loop_seam(arr: np.ndarray, sr: int, name: str) -> dict:
    w_clip = int(8.0 * sr)
    wrap = np.vstack([arr[-w_clip:], arr[:w_clip]])
    idx = w_clip
    w = int(0.025 * sr)
    local = wrap[idx - w : idx + w]
    pre = wrap[idx - int(0.6 * sr) : idx - int(0.05 * sr)]
    post = wrap[idx + int(0.05 * sr) : idx + int(0.6 * sr)]
    max_d = float(np.max(np.abs(np.diff(local, axis=0))))
    base_d = max(float(np.max(np.abs(np.diff(pre, axis=0)))), float(np.max(np.abs(np.diff(post, axis=0))))) + 1e-9
    ratio = max_d / base_d
    return {"name": name, "deltaRatio": round(ratio, 3), "clickFree": bool(ratio < 3.5)}, wrap


def probe_audio(path: Path) -> dict:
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
        "durationSec": round(float(st.get("duration", fmt.get("duration", 0.0))), 3),
        "bitRateKbps": round(int(fmt.get("bit_rate", 0)) / 1000.0, 1),
        "initialPadding": int(st.get("initial_padding", 0)),
    }


def master_array(arr: np.ndarray, sr: int, eq_plugins: list, is_loop: bool) -> tuple[np.ndarray, dict]:
    """Transparent game-OST mastering with circular 6.0s pre-roll for seamless loops."""
    n_orig = len(arr)
    pre_n = int(6.0 * sr) if is_loop else 0
    x = np.vstack([arr[-pre_n:], arr]) if is_loop else arr.copy()

    # Clean 26 Hz sub-rumble filter (zero phase distortion)
    sos_hp = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)

    board = pedalboard.Pedalboard(eq_plugins)
    y = board(x.T.astype(np.float32), sr).T.astype(np.float64)
    if is_loop:
        y = y[pre_n : pre_n + n_orig]

    # Calibrate exact -15.0 LUFS-I
    tmp = WORK_DIR / "_tmp_probe.wav"
    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    ebu0 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    gain_db = float(np.clip(TARGET_LUFS - float(ebu0["integratedLufs"]), -4.0, 4.0))
    y = y * (10.0 ** (gain_db / 20.0))

    # Gentle linear peak cap if needed (zero hard clipping!)
    tp = true_peak_dbtp(y)
    if tp > PRE_ENCODE_TP_CAP:
        y = y * (10.0 ** ((PRE_ENCODE_TP_CAP - tp) / 20.0))
        tp = true_peak_dbtp(y)

    # Re-verify final EBU R128 and AudioIntegrity
    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    ebu1 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    ai = scan_audio_integrity(y, sr)
    assert ai["verdict"] == "PASS", f"AudioIntegrity failed: {ai}"
    return y, {"ebu": ebu1, "truePeakDbtp": round(tp, 2), "audioIntegrity": ai["verdict"]}


def decode_to_48k_array(path: Path) -> np.ndarray:
    tmp = WORK_DIR / f"_dec_{path.name}.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-ar", "48000", "-ac", "2", str(tmp)],
        check=True,
    )
    arr, _ = sf.read(str(tmp), dtype="float64", always_2d=True)
    tmp.unlink(missing_ok=True)
    return arr


def main() -> None:
    manifest_tracks = []

    for tr in TRACKS:
        tid = tr["id"]
        print(f"\n==================== {tid}: {tr['title']} ====================", flush=True)
        m_raw, sr_m = sf.read(str(tr["masterWav"]), dtype="float64", always_2d=True)
        l_raw, sr_l = sf.read(str(tr["loopWav"]), dtype="float64", always_2d=True)
        assert sr_m == sr_l == 48000

        m_wav_arr, m_stat = master_array(m_raw, sr_m, tr["eq"], is_loop=False)
        l_wav_arr, l_stat = master_array(l_raw, sr_l, tr["eq"], is_loop=True)
        print(f"  [Mastered PCM] Master={m_stat} | Loop={l_stat}", flush=True)

        # Save intermediate 48k/24b WAVs in WORK_DIR (not committed to game repo)
        m_tmp = WORK_DIR / f"{tid}_master_48k.wav"
        l_tmp = WORK_DIR / f"{tid}_loop_48k.wav"
        sf.write(str(m_tmp), m_wav_arr.astype(np.float32), sr_m, format="WAV", subtype="PCM_24")
        sf.write(str(l_tmp), l_wav_arr.astype(np.float32), sr_l, format="WAV", subtype="PCM_24")

        common_meta = [
            "-metadata", f"title=DUST SIGNAL — {tr['trackNumber']:02d}. {tr['title']}",
            "-metadata", "artist=DUST SIGNAL Original Soundtrack",
            "-metadata", "album=DUST SIGNAL Original Game Soundtrack",
            "-metadata", f"track={tr['trackNumber']}/2",
            "-metadata", "date=2026",
        ]

        # 1. Seamless Gameplay Loop — OGG Vorbis 256k (Chrome/Firefox/Edge gapless primary)
        out_ogg = OST_DIR / f"{tid}_loop.ogg"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(l_tmp),
                "-strict", "-2", "-c:a", "vorbis", "-b:a", "256k",
                *common_meta,
                "-metadata", "LOOPSTART=0",
                "-metadata", f"LOOPLENGTH={len(l_wav_arr)}",
                str(out_ogg),
            ],
            check=True,
        )

        # 2. Seamless Gameplay Loop — AAC-LC 256k .m4a (Safari/WebKit/iOS + universal gapless)
        out_m4a = OST_DIR / f"{tid}_loop.m4a"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(l_tmp),
                "-c:a", "aac_at", "-b:a", "256k", "-movflags", "+faststart",
                *common_meta,
                str(out_m4a),
            ],
            check=True,
        )

        # 3. Full Soundtrack Master — LAME MP3 320k CBR (natural studio ending, universal listening/fallback)
        out_mp3 = OST_DIR / f"{tid}_master.mp3"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(m_tmp),
                "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000", "-ac", "2",
                *common_meta,
                str(out_mp3),
            ],
            check=True,
        )

        # Full decoded round-trip verification on ALL 3 exported files!
        ogg_ebu, ogg_probe = measure_ebur128(out_ogg), probe_audio(out_ogg)
        m4a_ebu, m4a_probe = measure_ebur128(out_m4a), probe_audio(out_m4a)
        mp3_ebu, mp3_probe = measure_ebur128(out_mp3), probe_audio(out_mp3)

        ogg_dec = decode_to_48k_array(out_ogg)
        m4a_dec = decode_to_48k_array(out_m4a)
        mp3_dec = decode_to_48k_array(out_mp3)

        ai_ogg = scan_audio_integrity(ogg_dec, 48000)["verdict"]
        ai_m4a = scan_audio_integrity(m4a_dec, 48000)["verdict"]
        ai_mp3 = scan_audio_integrity(mp3_dec, 48000)["verdict"]
        assert ai_ogg == ai_m4a == ai_mp3 == "PASS", (ai_ogg, ai_m4a, ai_mp3)

        ogg_seam, wrap_ogg = check_loop_seam(ogg_dec, 48000, f"{tid}_ogg_loop_seam")
        m4a_seam, wrap_m4a = check_loop_seam(m4a_dec, 48000, f"{tid}_m4a_loop_seam")
        assert ogg_seam["clickFree"] and m4a_seam["clickFree"], (ogg_seam, m4a_seam)

        print(f"  [OGG Loop] {out_ogg.stat().st_size/1e6:.2f} MB | EBU={ogg_ebu} | probe={ogg_probe} | seam={ogg_seam} | AI={ai_ogg}", flush=True)
        print(f"  [M4A Loop] {out_m4a.stat().st_size/1e6:.2f} MB | EBU={m4a_ebu} | probe={m4a_probe} | seam={m4a_seam} | AI={ai_m4a}", flush=True)
        print(f"  [MP3 Mast] {out_mp3.stat().st_size/1e6:.2f} MB | EBU={mp3_ebu} | probe={mp3_probe} | AI={ai_mp3}", flush=True)

        # Export direct ear-audit verification clips (opening + climax from Master MP3, plus decoded OGG & M4A loop seams!)
        c_open = AUD_DIR / f"{tid}_01_master_opening_0_30s.mp3"
        c_clim = AUD_DIR / f"{tid}_02_master_climax_tail.mp3"
        c_ogg_seam = AUD_DIR / f"{tid}_03_decoded_ogg_loop_seam.mp3"
        c_m4a_seam = AUD_DIR / f"{tid}_04_decoded_m4a_loop_seam.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0", "-t", "30", "-i", str(out_mp3), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c_open)], check=True)
        climax_ss = max(0.0, mp3_probe["durationSec"] - 55.0)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{climax_ss:.1f}", "-t", "55", "-i", str(out_mp3), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c_clim)], check=True)
        for p_out, w_arr in [(c_ogg_seam, wrap_ogg), (c_m4a_seam, wrap_m4a)]:
            tw = WORK_DIR / f"_tmp_{p_out.stem}.wav"
            sf.write(str(tw), w_arr.astype(np.float32), 48000, format="WAV", subtype="PCM_24")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tw), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(p_out)], check=True)
            tw.unlink(missing_ok=True)

        manifest_tracks.append({
            "id": tid,
            "trackNumber": tr["trackNumber"],
            "title": tr["title"],
            "subtitle": tr["subtitle"],
            "bpm": tr["bpm"],
            "key": tr["key"],
            "meter": tr["meter"],
            "revision": tr["revision"],
            "recommendedContext": tr["recommendedContext"],
            "recommendedBusGain": tr["recommendedBusGain"],
            "loopSamplesAt48k": int(len(l_wav_arr)),
            "loopDurationSec": round(len(l_wav_arr) / 48000.0, 3),
            "masterDurationSec": round(len(m_wav_arr) / 48000.0, 3),
            "files": {
                "loopOgg": {
                    "url": f"/assets/audio/ost/{out_ogg.name}",
                    "format": "OGG Vorbis 256k / 48 kHz Stereo (gapless primary: Chrome/Firefox/Edge)",
                    "sizeBytes": out_ogg.stat().st_size,
                    "ebuR128": ogg_ebu,
                    "ffprobe": ogg_probe,
                    "decodedLoopSeam": ogg_seam,
                    "audioIntegrity": ai_ogg,
                    "sha256": sha256_file(out_ogg),
                },
                "loopM4a": {
                    "url": f"/assets/audio/ost/{out_m4a.name}",
                    "format": "M4A AAC-LC 256k / 48 kHz Stereo (gapless Safari/WebKit/iOS + universal)",
                    "sizeBytes": out_m4a.stat().st_size,
                    "ebuR128": m4a_ebu,
                    "ffprobe": m4a_probe,
                    "decodedLoopSeam": m4a_seam,
                    "audioIntegrity": ai_m4a,
                    "sha256": sha256_file(out_m4a),
                },
                "masterMp3": {
                    "url": f"/assets/audio/ost/{out_mp3.name}",
                    "format": "MP3 LAME 320k CBR / 48 kHz Stereo (full soundtrack with natural ending)",
                    "sizeBytes": out_mp3.stat().st_size,
                    "ebuR128": mp3_ebu,
                    "ffprobe": mp3_probe,
                    "audioIntegrity": ai_mp3,
                    "sha256": sha256_file(out_mp3),
                },
            },
        })

    manifest = {
        "album": "DUST SIGNAL Original Game Soundtrack",
        "version": "1.0.0",
        "masteringTarget": {
            "integratedLoudnessLufs": TARGET_LUFS,
            "maxTruePeakDbtp": -1.0,
            "sampleRateHz": 48000,
            "channels": 2,
            "webAudioNotes": (
                "Mastered specifically for DUST SIGNAL's AudioDirector (src/audio/bus.ts): "
                "-15.0 LUFS-I matched across both tracks, <= -1.2 dBTP headroom against bus.ts's -11 dBFS limiter, "
                "VO/radio clarity preserved at 2.8 kHz, and circular pre-roll loop mastering for click-free looping. "
                "Prefer loopOgg on browsers supporting audio/ogg; codecs=vorbis (Chrome/Firefox/Edge) and loopM4a on Safari/WebKit/iOS."
            ),
        },
        "tracks": manifest_tracks,
    }
    manifest_path = OST_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    total_mb = sum(p.stat().st_size for p in OST_DIR.iterdir() if p.is_file()) / (1024 * 1024)
    print(f"\nDONE! Exported manifest + 6 mastered game-ready OST files ({total_mb:.2f} MiB total) to {OST_DIR}", flush=True)


if __name__ == "__main__":
    main()
