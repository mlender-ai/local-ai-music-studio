"""Phase 06.2 — AFTER HOURS · STEP 01 Round 5 Final DAW Stem Arrangement.

Combines each verified zero-vocal Round 5v2 native YuE2 take (P1 4-5-6-5 Ab, P2 4-5-6-3 Eb, P3 1-5-6-4 Bb)
with a sample-accurate, studio-console-glued DAW stem arrangement that fulfills the exact user direction:
  1. 0.00s - 1.25s (2 beats): Crisp vintage 80s LinnDrum/DMX Drum Fill-in Pickup
  2. 1.25s - 11.25s (4 bars @ 96 BPM): Solo Drums + Bass Intro playing ONE complete Up-Up-Up-Down
     (`위-위-위-아래`) Money Chord bassline cycle (ending with a 2-beat turnaround drum fill)
  3. 11.25s - 41.25s (12 bars @ 96 BPM): Seamless downbeat drop into the 100% untouched full native
     M1/M2 dreamy session (Fender Rhodes Mk1, Oberheim OB-Xa pads, clean funk guitar, analog lead)
  4. Continuous true-stereo EMT-140 drum plate (>240 Hz) + Lexicon hall melodic reverb (>260 Hz)
     applied across the entire continuous timeline so reverb tails glue every transition organically.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.daw_workspace import store as daw_store
from engine.daw_workspace.schema import Clip, Track, make_id
from engine.yue2_studio import sha256_file
from scripts.production.phase062_after_hours_step1_b_hybrid import synthesize_vintage_plate_ir

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
WORK_DIR = OUT_DIR / "work" / "step01_moneychord_v2"
TARGET_BPM = 96
TARGET_SR = 48000


def _load_stereo_48k(path: Path) -> np.ndarray:
    arr, sr = sf.read(str(path), dtype="float64", always_2d=True)
    if arr.shape[1] == 1:
        arr = np.repeat(arr, 2, axis=1)
    if sr != TARGET_SR:
        # Exact rational polyphase resampling (44100 -> 48000 is 160 / 147)
        g = int(np.gcd(sr, TARGET_SR))
        up, down = TARGET_SR // g, sr // g
        arr = signal.resample_poly(arr, up, down, axis=0)
    return arr


def _find_exact_bar5_downbeat(drums_48k: np.ndarray, nominal_sec: float = 10.0) -> int:
    """Locate the exact bar-5 downbeat kick/transient onset near 10.0s."""
    sr = TARGET_SR
    w0 = int((nominal_sec - 0.08) * sr)
    w1 = int((nominal_sec + 0.09) * sr)
    seg = np.abs(drums_48k[w0:w1]).mean(axis=1)
    peak_idx = int(np.argmax(seg))
    # Back up slightly (~8ms) to catch the clean attack transient before peak
    return max(0, w0 + peak_idx - int(0.008 * sr))


def _apply_raised_cosine_fade(arr: np.ndarray, fade_in_ms: float = 6.0, fade_out_ms: float = 6.0) -> np.ndarray:
    out = arr.copy()
    n = len(out)
    fi = min(n // 2, int(round(fade_in_ms * TARGET_SR / 1000.0)))
    fo = min(n // 2, int(round(fade_out_ms * TARGET_SR / 1000.0)))
    if fi > 1:
        ramp = 0.5 * (1.0 - np.cos(np.pi * np.arange(fi) / fi))[:, None]
        out[:fi] *= ramp
    if fo > 1:
        ramp = 0.5 * (1.0 + np.cos(np.pi * np.arange(fo) / fo))[:, None]
        out[-fo:] *= ramp
    return out


def _rms(arr: np.ndarray) -> float:
    return float(np.sqrt(np.mean(arr ** 2)) + 1e-12)


def build_arranged_track(
    *,
    key: str,
    raw_native_path: Path,
    stems_dir: Path,
    fill_drums_path: Path,
    fill_nominal_end_sec: float,
    out_wav: Path,
    drum_wet_db: float = -12.8,
    melodic_wet_db: float = -14.2,
) -> dict[str, Any]:
    sr = TARGET_SR
    beat_n = int(round((60.0 / TARGET_BPM) * sr))  # 30000 samples = 0.625s
    fill_n = 2 * beat_n  # 1.250s (2-beat pickup drum fill)
    bar_n = 4 * beat_n   # 2.500s
    intro_n = 4 * bar_n  # 10.000s (4 bars of Drums + Bass)

    full_mix = _load_stereo_48k(raw_native_path)
    drums = _load_stereo_48k(stems_dir / "drums.wav")
    bass = _load_stereo_48k(stems_dir / "bass.wav")
    other = _load_stereo_48k(stems_dir / "other.wav")
    piano = _load_stereo_48k(stems_dir / "piano.wav")
    guitar = _load_stereo_48k(stems_dir / "guitar.wav")

    # Align lengths to full_mix
    n_orig = len(full_mix)
    def _fit(x: np.ndarray) -> np.ndarray:
        return x[:n_orig] if len(x) >= n_orig else np.pad(x, ((0, n_orig - len(x)), (0, 0)))

    drums, bass, other, piano, guitar = map(_fit, (drums, bass, other, piano, guitar))

    # Locate exact Bar-5 downbeat (near 10.0s)
    b5 = _find_exact_bar5_downbeat(drums, nominal_sec=10.0)
    b9 = min(n_orig, b5 + intro_n)
    session_len = n_orig - b5
    total_n = fill_n + intro_n + session_len

    # Extract crisp 2-beat native drum fill (level-matched to this track's drum RMS)
    fill_src = _load_stereo_48k(fill_drums_path)
    fill_end = _find_exact_bar5_downbeat(fill_src, nominal_sec=fill_nominal_end_sec)
    fill_start = max(0, fill_end - fill_n)
    fill_seg = fill_src[fill_start:fill_end].copy()
    if len(fill_seg) < fill_n:
        fill_seg = np.pad(fill_seg, ((fill_n - len(fill_seg), 0), (0, 0)))
    # Level-match fill to target track's drum RMS in bars 5-8 (slightly punchy +0.8 dB)
    target_d_rms = _rms(drums[b5:b9])
    fill_gain = min(2.2, (target_d_rms / _rms(fill_seg)) * (10.0 ** (0.8 / 20.0)))
    fill_seg = _apply_raised_cosine_fade(fill_seg * fill_gain, fade_in_ms=4.0, fade_out_ms=6.0)

    # Extract 4-bar solo Drums + Bass intro from this track's own Bars 5-8
    intro_drums = drums[b5:b9].copy()
    intro_bass = bass[b5:b9].copy()
    if len(intro_drums) < intro_n:
        intro_drums = np.pad(intro_drums, ((0, intro_n - len(intro_drums)), (0, 0)))
        intro_bass = np.pad(intro_bass, ((0, intro_n - len(intro_bass)), (0, 0)))

    # Add a crisp 2-beat turnaround drum fill at the end of Bar 4 (crossfading out basic intro drums into fill!)
    xf_n = int(0.015 * sr)
    fill_turn = fill_seg.copy() * (10.0 ** (0.4 / 20.0))  # subtle energy lift into full session drop!
    turn_start = intro_n - fill_n
    fade_out_d = np.linspace(1.0, 0.15, xf_n)[:, None]
    intro_drums[turn_start : turn_start + xf_n] *= fade_out_d
    intro_drums[turn_start + xf_n :] *= 0.15  # keep subtle kick/hat pulse underneath turnaround fill
    intro_drums[turn_start:] += fill_turn

    # Give solo intro bass a slight warm presence lift (+1.2 dB) tapering back to 0 dB across Bar 4 beat 4
    bass_env = np.ones((intro_n, 1), dtype=np.float64) * (10.0 ** (1.2 / 20.0))
    taper_n = beat_n
    bass_env[-taper_n:, 0] = np.linspace(10.0 ** (1.2 / 20.0), 1.0, taper_n)
    intro_bass_shaped = _apply_raised_cosine_fade(intro_bass * bass_env, fade_in_ms=5.0, fade_out_ms=8.0)
    intro_drums_shaped = _apply_raised_cosine_fade(intro_drums, fade_in_ms=4.0, fade_out_ms=6.0)

    # Assemble continuous dry mix + drum-send bus + melodic-send bus
    dry_mix = np.zeros((total_n, 2), dtype=np.float64)
    drum_bus = np.zeros((total_n, 2), dtype=np.float64)
    melodic_bus = np.zeros((total_n, 2), dtype=np.float64)

    # 1) 0.00s .. 1.25s: Drum Fill-in Pickup
    dry_mix[:fill_n] = fill_seg
    drum_bus[:fill_n] = fill_seg

    # 2) 1.25s .. 11.25s: 4-Bar Drums + Bass Intro
    s1, s2 = fill_n, fill_n + intro_n
    dry_mix[s1:s2] = intro_drums_shaped + intro_bass_shaped
    drum_bus[s1:s2] = intro_drums_shaped

    # 3) 11.25s .. end: Full untouched native M1/M2 Session (Bars 5-16)
    sess_mix = full_mix[b5:].copy()
    sess_drums = drums[b5:].copy()
    sess_mel = (other[b5:] + piano[b5:] + guitar[b5:]).copy()
    # Gentle 6ms entrance fade on session mix so splice at s2 is click-free
    fi_s = int(0.006 * sr)
    ramp_in = 0.5 * (1.0 - np.cos(np.pi * np.arange(fi_s) / fi_s))[:, None]
    sess_mix[:fi_s] *= ramp_in
    sess_mel[:fi_s] *= ramp_in
    # Smooth 40ms tail fade at very end of track
    fo_e = int(0.040 * sr)
    ramp_out = 0.5 * (1.0 + np.cos(np.pi * np.arange(fo_e) / fo_e))[:, None]
    sess_mix[-fo_e:] *= ramp_out

    dry_mix[s2:] = sess_mix
    drum_bus[s2:] = sess_drums
    melodic_bus[s2:] = sess_mel

    # 4) Apply continuous EMT-140 drum plate (>240 Hz) + Lexicon hall melodic reverb (>260 Hz)
    #    Running convolution across the ENTIRE continuous timeline glues Pickup -> Intro -> Session!
    sos_d_hp = signal.butter(3, 240.0, btype="highpass", fs=sr, output="sos")
    drum_hp = signal.sosfilt(sos_d_hp, drum_bus, axis=0)
    ir_plate = synthesize_vintage_plate_ir(sr, rt60_sec=1.35, predelay_ms=16.0, seed=140)
    drum_wet = np.column_stack(
        [
            signal.fftconvolve(drum_hp[:, 0], ir_plate[:, 0], mode="full")[:total_n],
            signal.fftconvolve(drum_hp[:, 1], ir_plate[:, 1], mode="full")[:total_n],
        ]
    )
    drum_wet *= 10.0 ** (drum_wet_db / 20.0)

    sos_m_hp = signal.butter(3, 260.0, btype="highpass", fs=sr, output="sos")
    mel_hp = signal.sosfilt(sos_m_hp, melodic_bus, axis=0)
    ir_hall = synthesize_vintage_plate_ir(sr, rt60_sec=2.05, predelay_ms=26.0, seed=224)
    mel_wet = np.column_stack(
        [
            signal.fftconvolve(mel_hp[:, 0], ir_hall[:, 0], mode="full")[:total_n],
            signal.fftconvolve(mel_hp[:, 1], ir_hall[:, 1], mode="full")[:total_n],
        ]
    )
    mel_wet *= 10.0 ** (melodic_wet_db / 20.0)

    out = dry_mix + drum_wet + mel_wet
    # Clean headroom normalization to -1.0 dBFS peak (never clips!)
    pk = float(np.max(np.abs(out)))
    if pk > 0.89125:
        out = out * (0.89125 / pk)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), out.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    # Measure Intro (1.25-11.25s) vs Session (11.25-21.25s) RMS and stereo width
    rms_intro = 20.0 * np.log10(_rms(out[s1:s2]))
    rms_sess = 20.0 * np.log10(_rms(out[s2 : min(total_n, s2 + intro_n)]))
    mid = 0.5 * (out[s2:, 0] + out[s2:, 1])
    side = 0.5 * (out[s2:, 0] - out[s2:, 1])
    sm_ratio = _rms(side) / _rms(mid)

    return {
        "key": key,
        "outWav": str(out_wav),
        "durationSec": round(total_n / sr, 3),
        "bar5AnchorSec": round(b5 / sr, 4),
        "fillSource": str(fill_drums_path.name),
        "introDrumsBassRmsDbfs": round(rms_intro, 2),
        "sessionRmsDbfs": round(rms_sess, 2),
        "sessionLiftDb": round(rms_sess - rms_intro, 2),
        "sessionSideMidRatio": round(sm_ratio, 4),
        "peakDbfs": round(20.0 * np.log10(float(np.max(np.abs(out))) + 1e-12), 2),
        "sha256": sha256_file(out_wav),
    }


def main() -> None:
    rep_path = OUT_DIR / "step01_moneychord_v2_report.json"
    rep = json.loads(rep_path.read_text(encoding="utf-8"))

    # Native 96 BPM drum fills from our own Round 5 stems:
    # - P1 uses its OWN crisp 1.25s snare/tom fill (cand_P1_try2/stems/drums.wav @ 10.0s)
    # - P2 uses its OWN sibling 96 BPM vintage LinnDrum tom fill (cand_P2/stems/drums.wav @ 10.0s)
    # - P3 uses P1's crisp 96 BPM snare/tom fill (cand_P1_try2/stems/drums.wav @ 10.0s)
    p1_fill = WORK_DIR / "cand_P1_try2" / "stems" / "drums.wav"
    p2_fill = WORK_DIR / "cand_P2" / "stems" / "drums.wav"

    fill_map = {
        "P1": (p1_fill, 10.0),
        "P2": (p2_fill if p2_fill.exists() else p1_fill, 10.0),
        "P3": (p1_fill, 10.0),
    }

    arranged_meta: list[dict[str, Any]] = []
    for c in rep["candidates"]:
        key = c["key"]
        raw_p = Path(c["rawNativeCleanPath"])
        stems_dir = raw_p.parent / "stems"
        out_wav = Path(c["exportWavPath"])
        fill_p, fill_t = fill_map[key]

        meta = build_arranged_track(
            key=key,
            raw_native_path=raw_p,
            stems_dir=stems_dir,
            fill_drums_path=fill_p,
            fill_nominal_end_sec=fill_t,
            out_wav=out_wav,
        )
        c["arrangedIntroMeta"] = meta
        c["exportWavSha256"] = meta["sha256"]
        arranged_meta.append(meta)
        print(
            f"[ARRANGED {key}] {out_wav.name} | dur={meta['durationSec']}s | "
            f"Intro(D+B)={meta['introDrumsBassRmsDbfs']} dBFS -> Session={meta['sessionRmsDbfs']} dBFS "
            f"(+{meta['sessionLiftDb']} dB) | S/M={meta['sessionSideMidRatio']} | peak={meta['peakDbfs']} dBFS",
            flush=True,
        )

    # Re-import final arranged mixes into DAW project
    project_id = "proj_phase062_after_hours"
    colors = {"P1": "#e07a5f", "P2": "#3d9970", "P3": "#6c7ae0"}
    new_tracks: list[Track] = []
    for c in rep["candidates"]:
        wav_p = Path(c["exportWavPath"])
        asset, _ = daw_store.import_asset_bytes(
            project_id,
            wav_p.name,
            wav_p.read_bytes(),
            kind_hint="audio",
            source="yue2_native_step01_round5_arranged_drumbass_intro",
            provenance=f"Phase062 Round5 Arranged DrumFill+BassIntro {c['key']} {c['progressionLabel']}",
        )
        dur_sec = float(c["arrangedIntroMeta"]["durationSec"])
        dur_beats = round(dur_sec * TARGET_BPM / 60.0, 3)
        new_tracks.append(
            Track(
                id=make_id("trk"),
                name=f"Round5 {c['key']} (DrumFill+Bass Intro -> Session)",
                type="audio",
                color=colors.get(c["key"], "#e07a5f"),
                mute=True,
                clips=[
                    Clip(
                        id=make_id("clp"),
                        name=c["title"],
                        type="audio",
                        assetId=asset.id,
                        timelineStartBeats=0.0,
                        durationBeats=dur_beats,
                        sourceDurationSec=dur_sec,
                    )
                ],
            )
        )
    proj = daw_store.load_project(project_id)
    proj.tracks.extend(new_tracks)
    proj = daw_store.save_project(proj, expected_revision=proj.revision)
    print(f"[DAW] Updated {project_id} -> tracks={len(proj.tracks)} assets={len(proj.assets)}", flush=True)

    rep["arrangedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    rep["introStructure"] = "0.00-1.25s Drum Fill-in Pickup -> 1.25-11.25s Solo Drums+Bass (4-bar Up-Up-Up-Down Money Chord) + Turnaround Fill -> 11.25-41.25s Full Dreamy M1/M2 Session"
    rep_path.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[DONE] Updated report -> {rep_path}", flush=True)


if __name__ == "__main__":
    main()
