"""Real Multi-Sampled Session Instrument Bank Renderer (Phase 03–04 · Strategy B+C).

Renders decoupled `PerformancePlan` objects directly from 239 real studio-recorded
CC0 / CC-BY-3.0 audio samples cached locally:
- Drums: Virtuosity Drums (CC0) — 4-vel/2-RR kick, 36-vel snare, 4-vel/2-RR closed & open hi-hat
  with TRUE Open->Closed Hi-Hat Choke Groups, 2-RR crash, 2-vel high & low toms, realistic stereo kit imaging.
- Bass: Karoryfer Fashionbass (CC0) — 66 real multi-velocity/RR recorded electric bass notes with
  real fractional-sample fret slides, hammer-on/pull-off legato, and tight muted notes.
- Guitar: Karoryfer Emilyguitar (CC0) — 84 real recorded DI electric guitar notes spanning Db2–D6
  (3 velocity layers × 2 round-robins) + 2 real recorded muted string chuck/scratch samples, supporting:
  downstroke/upstroke micro-strum offsets, palm muting (warm body + damped decay + real chuck pick noise),
  muted scratching, 3-string rake picking, continuous fractional-sample string bending & double-stop bends,
  wide human vibrato, hammer-on/pull-off legato, and fret slides — routed dry so FX/Tube Amp/Cab IR
  remains completely separate and non-destructive!
- Keys: Greg Sullivan Wurlitzer EP200 + Yamaha CP80 (CC-BY-3.0) — 21 real recorded electric piano notes.
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

from .capability_registry import find_session_samples_dir
from .schema import PerformanceEvent, PerformancePlan

MANIFEST_PATH = Path(__file__).with_name("sample_banks_manifest.json")
SR = 48000

# Realistic live studio drum overhead/close stereo panning (-1.0 L .. +1.0 R)
_DRUM_PAN: dict[str, float] = {
    "kick": 0.0,
    "snare": 0.02,
    "hat": -0.26,
    "openhat": -0.28,
    "htom": -0.22,
    "ltom": 0.28,
    "crash": -0.35,
}


@lru_cache(maxsize=1)
def _load_manifest() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=256)
def _load_sample_mono(sha: str) -> tuple[np.ndarray, int]:
    sdir = find_session_samples_dir()
    if sdir is None:
        raise FileNotFoundError("Local session-samples cache directory not found.")
    path = sdir / sha
    if not path.is_file():
        raise FileNotFoundError(f"Cached sample missing: {path}")
    data, rate = sf.read(str(path), always_2d=True, dtype="float32")
    mono = data.mean(axis=1)
    # Remove tiny DC offset & normalize per-mic headroom while preserving velocity layer timbre!
    mono = mono - float(np.mean(mono))
    pk = float(np.max(np.abs(mono)))
    if pk > 1e-4:
        mono = mono / pk
    return mono.astype(np.float32), int(rate)


def _select_sample(bank_key: str, voice: str, pitch: int, velocity: int, rr_counter: int) -> tuple[int, str]:
    manifest = _load_manifest()
    rows = [r for r in manifest[bank_key]["samples"] if r[0] == voice]
    if not rows:
        # Graceful fallback within same bank (e.g. cp80 -> keys)
        rows = manifest[bank_key]["samples"]
    layers = sorted({int(r[2]) for r in rows})
    vel_frac = max(0.0, min(0.999, velocity / 128.0))
    target_layer = layers[min(len(layers) - 1, int(vel_frac * len(layers)))]
    layer_rows = [r for r in rows if int(r[2]) == target_layer]
    rrs = sorted({int(r[3]) for r in layer_rows})
    target_rr = rrs[rr_counter % len(rrs)]
    chosen = min(
        layer_rows,
        key=lambda r: (abs(int(r[1]) - pitch), int(r[3]) != target_rr),
    )
    return int(chosen[1]), str(chosen[-1])


def _pan_gains(pan: float) -> tuple[float, float]:
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * 0.25 * math.pi
    return math.cos(angle), math.sin(angle)


def _apply_biquad_lowpass(x: np.ndarray, cutoff_hz: float, sr: int = SR) -> np.ndarray:
    wn = max(0.005, min(0.95, cutoff_hz / (0.5 * sr)))
    sos = signal.butter(2, wn, btype="lowpass", output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def _apply_peaking(x: np.ndarray, freq_hz: float, gain_db: float, q: float = 1.2, sr: int = SR) -> np.ndarray:
    a_val = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq_hz / sr
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    b = np.array([1 + alpha * a_val, -2 * cos_w0, 1 - alpha * a_val], dtype=np.float64)
    a = np.array([1 + alpha / a_val, -2 * cos_w0, 1 - alpha / a_val], dtype=np.float64)
    b /= a[0]
    a /= a[0]
    return signal.lfilter(b, a, x).astype(np.float32)


def _render_pitched_sample(
    bank_key: str,
    evt: PerformanceEvent,
    rr_idx: int,
    beat_sec: float,
    sr: int = SR,
) -> np.ndarray:
    """Render a single pitched event with authentic slide, string bend, wide vibrato, hammer-on, or palm mute."""
    voice = evt.voice
    if bank_key == "guitar" and evt.articulation == "muted_chuck":
        _, sha = _select_sample("guitar", "chuck", 0, evt.velocity, rr_idx)
        data, rate = _load_sample_mono(sha)
        dur = max(0.055, min(0.16, evt.durationBeats * beat_sec))
        n = int(round(dur * sr))
        t = np.arange(n, dtype=np.float64) / sr
        pos = t * rate
        y = np.interp(pos, np.arange(len(data)), data, right=0.0).astype(np.float32)
        env = np.exp(-t / 0.042).astype(np.float32) * np.minimum(t / 0.001, 1.0).astype(np.float32)
        return y * env * ((evt.velocity / 127.0) ** 1.25) * 0.92

    src_pitch, sha = _select_sample(bank_key, voice, evt.pitch, evt.velocity, rr_idx)
    data, rate = _load_sample_mono(sha)

    dur_sec = max(0.04, evt.durationBeats * beat_sec)
    rel_sec = {
        "bass": 0.055 if evt.articulation != "muted" else 0.020,
        "guitar": 0.025 if evt.articulation == "palm_mute" else 0.090,
        "keys": 0.24,
    }.get(bank_key, 0.08)

    total_n = int(round((dur_sec + rel_sec) * sr))
    t = np.arange(total_n, dtype=np.float64) / sr
    base_speed = (rate / sr) * (2.0 ** ((evt.pitch - src_pitch) / 12.0))

    # Instantaneous pitch modulation in semitones (slide / expressive bend / wide vibrato)
    semi_mod = np.zeros(total_n, dtype=np.float64)
    if abs(evt.slideFromSemitones) > 0.05 or evt.articulation == "slide":
        slide_amt = evt.slideFromSemitones if abs(evt.slideFromSemitones) > 0.05 else -2.0
        slide_dur = min(0.085, dur_sec * 0.45)
        semi_mod += slide_amt * np.maximum(0.0, 1.0 - t / max(0.015, slide_dur))

    if abs(evt.bendSemitones) > 0.05 or evt.articulation in ("bend", "double_stop_bend"):
        bend_amt = evt.bendSemitones if abs(evt.bendSemitones) > 0.05 else 1.5
        bend_rise = min(0.18, max(0.06, dur_sec * 0.35))
        # Realistic human bend: starts slightly below or at fretted note and bends smoothly up to target!
        semi_mod += bend_amt * (1.0 - np.exp(-t / (bend_rise * 0.45)))

    if evt.vibratoDepthCents > 1.0 or evt.articulation == "wide_vibrato":
        v_cents = evt.vibratoDepthCents if evt.vibratoDepthCents > 1.0 else 28.0
        v_hz = evt.vibratoRateHz if evt.vibratoRateHz > 0.5 else 5.4
        vib_onset = np.clip((t - 0.12) / 0.16, 0.0, 1.0)
        semi_mod += (v_cents / 100.0) * vib_onset * np.sin(2.0 * np.pi * v_hz * t)

    if np.any(np.abs(semi_mod) > 1e-4):
        inst_speed = base_speed * (2.0 ** (semi_mod / 12.0))
        pos = np.cumsum(inst_speed) - inst_speed[0]
    else:
        pos = np.arange(total_n, dtype=np.float64) * base_speed

    y = np.interp(pos, np.arange(len(data)), data, right=0.0).astype(np.float32)

    # Articulation-specific amplitude & tonal shaping on real recorded DI audio!
    attack_s = 0.0012
    if evt.articulation in ("hammer_on", "pull_off"):
        # Legato: softened pick transient (skip initial pick click) + smooth 9ms onset
        attack_s = 0.009
        y = np.interp(pos + 0.012 * rate, np.arange(len(data)), data, right=0.0).astype(np.float32)
    elif evt.articulation == "palm_mute":
        # Authentic palm-muting: chunky damped body + rolled-off upper ringing + tight palm decay + real chuck pick bite!
        y = _apply_biquad_lowpass(y, 1850.0, sr)
        y = _apply_peaking(y, 240.0, +4.2, q=1.1, sr=sr)
        damp_tau = max(0.045, min(0.13, dur_sec * 0.55))
        y *= np.exp(-np.maximum(0.0, t - 0.025) / damp_tau).astype(np.float32)
        # Blend subtle real Emilyguitar muted chuck pick transient at attack!
        _, c_sha = _select_sample("guitar", "chuck", 0, evt.velocity, rr_idx)
        c_data, c_rate = _load_sample_mono(c_sha)
        cn = min(total_n, int(0.045 * sr))
        ct = np.arange(cn, dtype=np.float64) / sr
        cy = np.interp(ct * c_rate, np.arange(len(c_data)), c_data, right=0.0).astype(np.float32)
        y[:cn] += cy * np.exp(-ct / 0.015).astype(np.float32) * 0.28
    elif evt.articulation == "muted" and bank_key == "bass":
        y = _apply_biquad_lowpass(y, 850.0, sr)
        y *= np.exp(-t / 0.055).astype(np.float32)
    elif evt.articulation == "rake" and bank_key == "guitar":
        # 3-string damped rake leading directly into the fretted note (~36ms)!
        _, c_sha = _select_sample("guitar", "chuck", 0, evt.velocity, rr_idx)
        c_data, c_rate = _load_sample_mono(c_sha)
        rake_pad = int(0.036 * sr)
        out_r = np.zeros(total_n + rake_pad, dtype=np.float32)
        for k, d_ms in enumerate((0.0, 12.0, 24.0)):
            s0 = int(round(d_ms * 1e-3 * sr))
            ln = min(int(0.022 * sr), len(out_r) - s0)
            rt = np.arange(ln, dtype=np.float64) / sr
            cy = np.interp(rt * c_rate * (0.85 + 0.14 * k), np.arange(len(c_data)), c_data, right=0.0).astype(np.float32)
            out_r[s0 : s0 + ln] += cy * np.exp(-rt / 0.008).astype(np.float32) * (0.28 + 0.08 * k)
        env = np.clip(1.0 - np.maximum(0.0, t - dur_sec) / max(0.005, rel_sec), 0.0, 1.0) ** 2.0
        env *= np.minimum(t / 0.002, 1.0)
        out_r[rake_pad:] += y * env.astype(np.float32)
        return out_r * ((evt.velocity / 127.0) ** 1.30)

    env = np.clip(1.0 - np.maximum(0.0, t - dur_sec) / max(0.005, rel_sec), 0.0, 1.0) ** 2.0
    env *= np.minimum(t / attack_s, 1.0)
    vel_gain = ((evt.velocity / 127.0) ** 1.32) * (1.0 + 0.12 * evt.accent)
    return (y * env.astype(np.float32) * vel_gain).astype(np.float32)


def render_real_sampled_plan(
    plan: PerformancePlan,
    *,
    sr: int = SR,
    tail_sec: float = 0.45,
) -> np.ndarray:
    """Render any `PerformancePlan` to clean 48 kHz Stereo Dry Audio using real multi-sampled recordings."""
    beat_sec = 60.0 / max(40.0, float(plan.bpm))
    bars = max(1, plan.endBar - plan.startBar + 1)
    beats_per_bar = float(int(plan.timeSignature.split("/")[0])) if "/" in plan.timeSignature else 4.0
    total_beats = bars * beats_per_bar
    total_frames = int(round((total_beats * beat_sec + tail_sec) * sr))
    stereo = np.zeros((total_frames, 2), dtype=np.float32)

    role = plan.instrumentRole
    base_beat = (plan.startBar - 1) * beats_per_bar
    events = sorted(plan.events, key=lambda e: (e.startBeat, e.stringIndex or 0, e.pitch))

    if role == "drums":
        # Separate hi-hat buffer so closed hi-hat genuinely CHOKES open hi-hat (physically accurate!)
        hat_buf = np.zeros((total_frames, 2), dtype=np.float32)
        kit_buf = np.zeros((total_frames, 2), dtype=np.float32)
        rr_counts: dict[str, int] = {}

        # Precompute closed-hat hit sample indices for true choke truncation
        closed_hat_samples: list[int] = []
        for evt in events:
            if evt.voice in ("hat", "closed_hat", "hihat_closed"):
                rel_b = evt.startBeat - base_beat
                t_s = max(0.0, rel_b * beat_sec + evt.humanOffsetMs * 1e-3)
                closed_hat_samples.append(int(round(t_s * sr)))
        closed_hat_samples.sort()

        for evt in events:
            v = evt.voice
            if v in ("closed_hat", "hihat_closed"):
                v = "hat"
            elif v in ("open_hat", "hihat_open"):
                v = "openhat"
            rr = rr_counts.get(v, 0)
            rr_counts[v] = rr + 1

            _, sha = _select_sample("drums", v, evt.pitch, evt.velocity, rr)
            data, rate = _load_sample_mono(sha)
            if rate != sr:
                n_out = int(round(len(data) * sr / rate))
                data = np.interp(np.linspace(0, len(data) - 1, n_out), np.arange(len(data)), data).astype(np.float32)

            rel_b = evt.startBeat - base_beat
            t_s = max(0.0, rel_b * beat_sec + evt.humanOffsetMs * 1e-3)
            i0 = int(round(t_s * sr))
            if i0 >= total_frames:
                continue

            # Velocity curve preserving genuine acoustic snare/kick dynamic contrast (ghost vs accent!)
            vel_scale = (evt.velocity / 127.0) ** (1.45 if v == "snare" else 1.30)
            if evt.articulation == "ghost":
                vel_scale *= 0.55
            elif evt.articulation == "accent":
                vel_scale *= 1.15

            hit = data * vel_scale
            # Role balance inside raw dry drum kit
            kit_gain = {"kick": 1.12, "snare": 0.96, "hat": 0.52, "openhat": 0.62, "crash": 0.72, "htom": 0.85, "ltom": 0.88}.get(v, 0.8)
            hit = hit * kit_gain

            # True Hi-Hat Choke: if openhat rings past next closed hat, smoothly choke it over 18ms!
            if v == "openhat":
                next_chokes = [c for c in closed_hat_samples if c > i0 + int(0.03 * sr)]
                if next_chokes:
                    choke_len = next_chokes[0] - i0
                    if choke_len < len(hit):
                        hit = hit[: choke_len + int(0.018 * sr)].copy()
                        fade_n = min(len(hit), int(0.018 * sr))
                        hit[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)

            # Slight stereo width on crash/toms/snare via pan law
            pan = _DRUM_PAN.get(v, 0.0)
            gl, gr = _pan_gains(pan)
            n = min(len(hit), total_frames - i0)
            target = hat_buf if v in ("hat", "openhat") else kit_buf
            target[i0 : i0 + n, 0] += hit[:n] * gl
            target[i0 : i0 + n, 1] += hit[:n] * gr

            # Flam articulation: authentic grace-note stick hit 22ms before main snare!
            if evt.articulation == "flam" and v == "snare":
                flam_i0 = max(0, i0 - int(0.022 * sr))
                _, f_sha = _select_sample("drums", "snare", 38, max(24, int(evt.velocity * 0.45)), rr + 1)
                fdata, frate = _load_sample_mono(f_sha)
                if frate != sr:
                    fn = int(round(len(fdata) * sr / frate))
                    fdata = np.interp(np.linspace(0, len(fdata) - 1, fn), np.arange(len(fdata)), fdata).astype(np.float32)
                fhit = fdata * (vel_scale * 0.42 * kit_gain)
                fn = min(len(fhit), total_frames - flam_i0)
                kit_buf[flam_i0 : flam_i0 + fn, 0] += fhit[:fn] * gl
                kit_buf[flam_i0 : flam_i0 + fn, 1] += fhit[:fn] * gr

        stereo = kit_buf + hat_buf
    else:
        bank_key = "bass" if role == "bass" else "guitar" if "guitar" in role else "keys"
        rr_counter = 0
        # Group simultaneous chord events slightly so strum direction (down vs up) offsets strings naturally!
        grouped_beats: dict[int, list[PerformanceEvent]] = {}
        for evt in events:
            slot = int(round(evt.startBeat * 96))
            grouped_beats.setdefault(slot, []).append(evt)

        for slot in sorted(grouped_beats.keys()):
            group = grouped_beats[slot]
            # Order strings for downstroke (low->high) vs upstroke (high->low)
            if len(group) > 1:
                is_up = any(e.pickingDirection == "up" for e in group)
                group.sort(key=lambda e: e.pitch, reverse=is_up)
            poly_scale = 1.0 / (len(group) ** 0.42)
            for j, evt in enumerate(group):
                strum_ms = (j * 6.5 if bank_key == "guitar" else j * 3.0 if bank_key == "keys" else 0.0)
                if evt.pickingDirection == "up" and bank_key == "guitar":
                    strum_ms = j * 5.0
                rel_b = evt.startBeat - base_beat
                t_s = max(0.0, rel_b * beat_sec + (evt.humanOffsetMs + strum_ms) * 1e-3)
                # Shift rake start slightly earlier so main fretted note lands right on the beat!
                if evt.articulation == "rake":
                    t_s = max(0.0, t_s - 0.036)
                i0 = int(round(t_s * sr))
                if i0 >= total_frames:
                    continue
                y = _render_pitched_sample(bank_key, evt, rr_counter, beat_sec, sr) * poly_scale
                rr_counter += 1
                n = min(len(y), total_frames - i0)
                # Subtle stereo spread for keys/guitar, tight mono center for bass
                if bank_key == "bass":
                    stereo[i0 : i0 + n, 0] += y[:n]
                    stereo[i0 : i0 + n, 1] += y[:n]
                elif bank_key == "keys":
                    # Realistic keyboard stereo image (lower notes slightly L, higher slightly R)
                    pan = max(-0.4, min(0.4, (evt.pitch - 64) / 36.0))
                    gl, gr = _pan_gains(pan)
                    stereo[i0 : i0 + n, 0] += y[:n] * gl
                    stereo[i0 : i0 + n, 1] += y[:n] * gr
                else:
                    # Clean DI electric guitar slightly centered-stereo ready for Tube Amp & Cab IR!
                    stereo[i0 : i0 + n, 0] += y[:n] * 0.96
                    stereo[i0 : i0 + n, 1] += y[:n] * 0.96

    # Trim strictly to exact musical bar length + clean 20ms tail fade (no abrupt end click!)
    exact_frames = int(round(total_beats * beat_sec * sr))
    out = stereo[:exact_frames].copy()
    if len(out) > 960:
        fade = np.linspace(1.0, 0.0, 960, dtype=np.float32)[:, None]
        out[-960:] *= fade
    return out
