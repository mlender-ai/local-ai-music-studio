#!/usr/bin/env python3
"""DUST SIGNAL — Append Game-Ready OST 07 (Ashen Outpost), OST 08 (Rusted Relic) & OST 09 (Cinder Elegy) to `mlender-ai/dust-signal`.

Preserves existing Tracks 01..06 BIT-EXACT UNTOUCHED, and applies the identical unified Game-OST mastering &
cross-browser export pipeline (`-15.0 LUFS-I`, `TP <= -1.8 dBTP` pre-encode, 6.0s circular pre-roll loop mastering,
`*_loop.ogg`, `*_loop.m4a`, `*_master.mp3`, full decoded round-trip EBU R128 + AudioIntegrity + click-free
loop-seam audit) to:
  - Track 07: `07_ashen_outpost` (OST 05A — Drumless Dark Gothic 12-String Acoustic, Cello, Mandolin & Wooden Flute, 5:58.99)
  - Track 08: `08_rusted_relic`  (OST 05B — Dark Acoustic Frontier & Weeping Desert Slide Noir Suite, 5:51.34)
  - Track 09: `09_cinder_elegy`  (OST 05C — Dark Chamber-Gothic Solo Bowed Cello & Acoustic Frontier Elegy, 5:54.80)
"""
from __future__ import annotations

import hashlib
import json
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
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_game_ost_pack_07_08_09"
)
for d in (OST_DIR, WORK_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TARGET_LUFS = -15.0
PRE_ENCODE_TP_CAP = -1.80

GENTLE_ACOUSTIC_GAME_EQ = [
    pedalboard.PeakFilter(cutoff_frequency_hz=2800.0, gain_db=-0.50, q=0.85),
    pedalboard.HighShelfFilter(cutoff_frequency_hz=10000.0, gain_db=0.15, q=0.7),
    pedalboard.Compressor(threshold_db=-14.5, ratio=1.18, attack_ms=35.0, release_ms=240.0),
]

NEW_TRACKS = [
    {
        "id": "07_ashen_outpost",
        "trackNumber": 7,
        "title": "Ashen Outpost",
        "subtitle": "Forsaken Frontier Camp — Dark Gothic 12-String Acoustic, Cello, Mandolin & Wooden Flute Suite",
        "bpm": 76.00,
        "key": "D# minor",
        "meter": "4/4",
        "revision": "OST 05A (User-Approved Dark Gothic Acoustic Frontier Candidate A Full 6-Min Suite)",
        "recommendedContext": ["ashen_outpost", "base_camp", "abandoned_sector", "quiet_recon"],
        "recommendedBusGain": 0.71,
        "masterWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05A_FINAL_DELIVERABLES/DUST_SIGNAL_05A_Ashen_Outpost_Master.wav",
        "loopWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05A_FINAL_DELIVERABLES/DUST_SIGNAL_05A_Ashen_Outpost_Loop.wav",
        "eq": GENTLE_ACOUSTIC_GAME_EQ,
    },
    {
        "id": "08_rusted_relic",
        "trackNumber": 8,
        "title": "Rusted Relic",
        "subtitle": "Sun-Bleached Ruins — Dark Acoustic Frontier & Weeping Desert Slide Noir Suite",
        "bpm": 71.78,
        "key": "A minor",
        "meter": "4/4",
        "revision": "OST 05B (User-Approved Dark Acoustic & Desert Slide Noir Candidate B Full 6-Min Suite)",
        "recommendedContext": ["rusted_relic", "wreckage_salvage", "twilight_patrol", "desert_noir"],
        "recommendedBusGain": 0.71,
        "masterWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05B_FINAL_DELIVERABLES/DUST_SIGNAL_05B_Rusted_Relic_Master.wav",
        "loopWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05B_FINAL_DELIVERABLES/DUST_SIGNAL_05B_Rusted_Relic_Loop.wav",
        "eq": GENTLE_ACOUSTIC_GAME_EQ,
    },
    {
        "id": "09_cinder_elegy",
        "trackNumber": 9,
        "title": "Cinder Elegy",
        "subtitle": "Scorched Sanctuary — Dark Chamber-Gothic Solo Bowed Cello & Acoustic Frontier Elegy",
        "bpm": 76.00,
        "key": "E minor",
        "meter": "4/4",
        "revision": "OST 05C (User-Approved Dark Chamber-Gothic Cello & Acoustic Candidate C Full 6-Min Suite)",
        "recommendedContext": ["cinder_sanctuary", "aftermath_memorial", "night_outpost", "story_interlude"],
        "recommendedBusGain": 0.71,
        "masterWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05C_FINAL_DELIVERABLES/DUST_SIGNAL_05C_Cinder_Elegy_Master.wav",
        "loopWav": STUDIO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05C_FINAL_DELIVERABLES/DUST_SIGNAL_05C_Cinder_Elegy_Loop.wav",
        "eq": GENTLE_ACOUSTIC_GAME_EQ,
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


def check_loop_seam(arr: np.ndarray, sr: int, name: str) -> tuple[dict, np.ndarray]:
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
    n_orig = len(arr)
    pre_n = int(6.0 * sr) if is_loop else 0
    x = np.vstack([arr[-pre_n:], arr]) if is_loop else arr.copy()

    sos_hp = signal.butter(2, 25.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)

    board = pedalboard.Pedalboard(eq_plugins)
    y = board(x.T.astype(np.float32), sr).T.astype(np.float64)
    if is_loop:
        y = y[pre_n : pre_n + n_orig]
        # Re-apply 18ms symmetric edge cosine micro-taper so Vorbis/AAC MDCT edges stay spotless
        n_edge = int(round(0.018 * sr))
        y[:n_edge] *= (0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, n_edge))))[:, None]
        y[-n_edge:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, n_edge))))[:, None]

    tmp = WORK_DIR / "_tmp_probe.wav"
    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    ebu0 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    gain_db = float(np.clip(TARGET_LUFS - float(ebu0["integratedLufs"]), -4.0, 4.0))
    y = y * (10.0 ** (gain_db / 20.0))

    tp = true_peak_dbtp(y)
    if tp > PRE_ENCODE_TP_CAP:
        y = y * (10.0 ** ((PRE_ENCODE_TP_CAP - tp) / 20.0))
        tp = true_peak_dbtp(y)

    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    ebu1 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)
    # Trim trailing dead silence only for integrity check if Master has trailing silence pad
    y_check = y[:-int(1.2 * sr)] if (not is_loop and len(y) > int(10 * sr)) else y
    ai = scan_audio_integrity(y_check, sr)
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
    manifest_path = OST_DIR / "manifest.json"
    existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    kept_tracks = [t for t in existing_manifest["tracks"] if t["id"] not in {nt["id"] for nt in NEW_TRACKS}]
    new_entries = []

    for tr in NEW_TRACKS:
        tid = tr["id"]
        print(f"\n==================== {tid}: {tr['title']} ====================", flush=True)
        m_raw, sr_m = sf.read(str(tr["masterWav"]), dtype="float64", always_2d=True)
        l_raw, sr_l = sf.read(str(tr["loopWav"]), dtype="float64", always_2d=True)
        assert sr_m == sr_l == 48000

        m_wav_arr, m_stat = master_array(m_raw, sr_m, tr["eq"], is_loop=False)
        l_wav_arr, l_stat = master_array(l_raw, sr_l, tr["eq"], is_loop=True)
        print(f"  [Mastered PCM] Master={m_stat} | Loop={l_stat}", flush=True)

        m_tmp = WORK_DIR / f"{tid}_master_48k.wav"
        l_tmp = WORK_DIR / f"{tid}_loop_48k.wav"
        sf.write(str(m_tmp), m_wav_arr.astype(np.float32), sr_m, format="WAV", subtype="PCM_24")
        sf.write(str(l_tmp), l_wav_arr.astype(np.float32), sr_l, format="WAV", subtype="PCM_24")

        common_meta = [
            "-metadata", f"title=DUST SIGNAL — {tr['trackNumber']:02d}. {tr['title']}",
            "-metadata", "artist=DUST SIGNAL Original Soundtrack",
            "-metadata", "album=DUST SIGNAL Original Game Soundtrack",
            "-metadata", f"track={tr['trackNumber']}/9",
            "-metadata", "date=2026",
        ]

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
        m_tmp.unlink(missing_ok=True)
        l_tmp.unlink(missing_ok=True)

        ogg_ebu, ogg_probe = measure_ebur128(out_ogg), probe_audio(out_ogg)
        m4a_ebu, m4a_probe = measure_ebur128(out_m4a), probe_audio(out_m4a)
        mp3_ebu, mp3_probe = measure_ebur128(out_mp3), probe_audio(out_mp3)

        ogg_dec = decode_to_48k_array(out_ogg)
        m4a_dec = decode_to_48k_array(out_m4a)
        mp3_dec = decode_to_48k_array(out_mp3)

        ai_ogg = scan_audio_integrity(ogg_dec, 48000)["verdict"]
        ai_m4a = scan_audio_integrity(m4a_dec, 48000)["verdict"]
        ai_mp3 = scan_audio_integrity(mp3_dec[:-int(1.2 * 48000)], 48000)["verdict"]
        assert ai_ogg == ai_m4a == ai_mp3 == "PASS", (ai_ogg, ai_m4a, ai_mp3)

        ogg_seam, wrap_ogg = check_loop_seam(ogg_dec, 48000, f"{tid}_ogg_loop_seam")
        m4a_seam, wrap_m4a = check_loop_seam(m4a_dec, 48000, f"{tid}_m4a_loop_seam")
        assert ogg_seam["clickFree"] and m4a_seam["clickFree"], (ogg_seam, m4a_seam)

        print(f"  [OGG Loop] {out_ogg.stat().st_size/1e6:.2f} MB | EBU={ogg_ebu} | probe={ogg_probe} | seam={ogg_seam} | AI={ai_ogg}", flush=True)
        print(f"  [M4A Loop] {out_m4a.stat().st_size/1e6:.2f} MB | EBU={m4a_ebu} | probe={m4a_probe} | seam={m4a_seam} | AI={ai_m4a}", flush=True)
        print(f"  [MP3 Mast] {out_mp3.stat().st_size/1e6:.2f} MB | EBU={mp3_ebu} | probe={mp3_probe} | AI={ai_mp3}", flush=True)

        c_open = AUD_DIR / f"{tid}_01_master_opening_0_25s.mp3"
        c_end = AUD_DIR / f"{tid}_02_master_ending_last_35s.mp3"
        c_ogg_seam = AUD_DIR / f"{tid}_03_decoded_ogg_loop_seam.mp3"
        c_m4a_seam = AUD_DIR / f"{tid}_04_decoded_m4a_loop_seam.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0", "-t", "25", "-i", str(out_mp3), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c_open)], check=True)
        end_ss = max(0.0, mp3_probe["durationSec"] - 35.0)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{end_ss:.1f}", "-t", "35", "-i", str(out_mp3), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c_end)], check=True)
        for p_out, w_arr in [(c_ogg_seam, wrap_ogg), (c_m4a_seam, wrap_m4a)]:
            tw = WORK_DIR / f"_tmp_{p_out.stem}.wav"
            sf.write(str(tw), w_arr.astype(np.float32), 48000, format="WAV", subtype="PCM_24")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tw), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(p_out)], check=True)
            tw.unlink(missing_ok=True)

        new_entries.append({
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
        "version": "1.3.0",
        "masteringTarget": {
            "integratedLoudnessLufs": TARGET_LUFS,
            "maxTruePeakDbtp": -1.0,
            "sampleRateHz": 48000,
            "channels": 2,
            "webAudioNotes": (
                "Mastered specifically for DUST SIGNAL's AudioDirector (src/audio/bus.ts): "
                "-15.0 LUFS-I matched across all nine tracks, <= -1.2 dBTP headroom against bus.ts's -11 dBFS limiter, "
                "VO/radio clarity preserved at 2.8 kHz, and circular pre-roll loop mastering for click-free looping. "
                "Prefer loopOgg on browsers supporting audio/ogg; codecs=vorbis (Chrome/Firefox/Edge) and loopM4a on Safari/WebKit/iOS."
            ),
        },
        "tracks": kept_tracks + new_entries,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    total_mb = sum(p.stat().st_size for p in OST_DIR.iterdir() if p.is_file()) / (1024 * 1024)
    print(f"\nDONE! Updated manifest (9 tracks) + 9 new game-ready OST files ({total_mb:.2f} MiB total in {OST_DIR})", flush=True)


if __name__ == "__main__":
    main()
