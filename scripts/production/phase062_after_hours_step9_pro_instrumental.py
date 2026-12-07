"""Phase 06.2 Step 9 — AFTER HOURS (Fabulous Fonk · Pro Studio Pure Instrumental Edition).

Rebuilt from the ground up inspired directly by acoustic analysis of Dabeull's
"Fabulous Kisses" (Analog Love) + "DR. Fonk", locked 100% sample-accurately to F2's
approved core groove (108.0000 BPM, E minor: Em9 -> A13 -> Cmaj9 -> B7#9, 80 bars + 2-beat pickup = 182.089s):

  1. 100% PURE INSTRUMENTAL (Vocals safely preserved untouched in 08a/08b/08c for later re-combining;
     original v6 master 07_Final_Master_AFTER_HOURS_F2_DrFonk.wav also 100% untouched!).
  2. ZERO DRUM-FILL VOLUME-DROP BUG:
     - Eliminates step8's -12 dB band ducking and fake Python sine-wave fills completely.
     - Every turnaround fill uses REAL studio Logic Pro fills (Snare Drum Fill 01/02/03, Boomy Tom,
       studio Timbales) at FULL +1.2..+1.8 dB energy on ONLY the drum bus while bass/chords stay alive,
       plus authentic "Fabulous Kisses" full-band syncopated stop-hits ("BAP! ... BAP-BAP!").
  3. REAL STICKY / GREASY FUNK & WAH GUITARS ("기타도 끈적하게"):
     - Live studio Logic Pro 09 Disco Funk guitars (Sky Lounge Wah, Boogie Right Funk 01/02,
       Down With It Funk 02/03, Disco Wah Breakdown Lead, Lyrical Wah) Signalsmith-Stretched to
       exact 108.0000 BPM, harmonically conformed to Em9 / A13 / Cmaj9 / B7, and sculpted via
       Spotify pedalboard (compression, warm stereo chorus, subtle vintage phaser, room ambience).
  4. RICH MULTI-LAYERED REAL STUDIO PERCUSSION ("퍼커션도 소스로 다양하게"):
     - Real studio Congas, Bongos, 16th Shakers, Cabasa, Vintage Tambourine, Live Layered Claps,
       Finger Snaps, Dry Cowbell, Timbales, and shimmering Stereo Wind Chimes (from Logic EXS
       Factory Percussion & 10 Vintage Breaks).
  5. REAL HARDWARE-GRADE ANALOG KEYS, BRASS, PADS & EXPRESSIVE SOLOS (Surge XT VST3!):
     - Zero raw NumPy sawtooth! Zero haunted violin!
     - Surge XT factory/3rdparty patches:
         * Rundfunk Funk.fxp (fat Minimoog boogie-funk lead)
         * Vocal Lead.fxp (creamy singing "Fabulous Kisses" analog lead)
         * Funky Sine.fxp (silky high-register harmony shimmer)
         * Moogy Staccato.fxp (punchy syncopated 16th funk solo runs)
         * Warm One.fxp (velvety harmonized climax layer)
         * Yoobee Talker.fxp + Logic Boogie Right Vox Synth (talkbox funk ad-libs)
         * Soft 80s Brass.fxp + Juno-60 Strings.fxp + Synth Clavinet.fxp + Funky Keys.fxp + Taped Plucks.fxp
     - Expressive 14-bit MIDI pitch-wheel blues bends, delayed modwheel vibrato, dynamic velocity arcs,
       chord-tone targeting (Em9 / A13 C# / Cmaj9 B / B7 D#), progressive 3-stage session stacking,
       and call-and-response trading with real Crybaby Wah Guitar & 80s Brass Stabs!
"""

from __future__ import annotations

import json
import math
import os
import re
import struct
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pedalboard
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import sha256_file
from scripts.production.phase062_after_hours_step1_b_hybrid import synthesize_vintage_plate_ir

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STRETCH_DIR = OUT_DIR / "work" / "step09_stretched_108"
EXS_PERC_DIR = OUT_DIR / "work" / "step09_studio_samples"
STEMS_F2_DIR = OUT_DIR / "stems_final_F2"
STEMS_V9_DIR = OUT_DIR / "stems_final_v9_instrumental"
STEMS_V9_DIR.mkdir(parents=True, exist_ok=True)

AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/step9_v2")
AUD_DIR.mkdir(parents=True, exist_ok=True)

SURGE_VST3 = "/Users/cocteau/Library/Audio/Plug-Ins/VST3/Surge XT.vst3"
SURGE_PATCH_ROOT = Path("/tmp/synth_dl/surge_repo/resources/data")

SR = 48000
BPM = 108.0
BEAT_SEC = 60.0 / BPM                      # 0.55555556s
BAR_SEC = 4.0 * BEAT_SEC                   # 2.22222222s
STEP16_SEC = BEAT_SEC / 4.0                # 0.13888889s
BEAT_N = int(round(BEAT_SEC * SR))         # 26,667
BAR_N = int(round(BAR_SEC * SR))           # 106,667
BLOCK4_N = int(round(4.0 * BAR_SEC * SR))  # 426,667
PICKUP_N = int(round(2.0 * BEAT_SEC * SR)) # 53,333
TOTAL_BARS = 80
TOTAL_SAMPLES = 8740267                    # EXACT match to 07_Final_Master & 08a/b/c vocals (182.089s)!
TOTAL_SEC = TOTAL_SAMPLES / SR


# ---------------------------------------------------------------------------
# Surge XT FXP Loader (via JUCE Base64 IComponent state)
# ---------------------------------------------------------------------------
_JUCE_ALPHA = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"
_JUCE_REV = {c: i for i, c in enumerate(_JUCE_ALPHA)}


def _juce_b64_decode(s: str) -> bytes:
    dot = s.index(".")
    expected_len = int(s[:dot])
    data = s[dot + 1 :]
    out = bytearray()
    for i in range(0, len(data), 4):
        v = 0
        for j, ch in enumerate(data[i : i + 4]):
            v |= _JUCE_REV[ch] << (6 * j)
        for b in range(3):
            if len(out) < expected_len:
                out.append((v >> (8 * b)) & 0xFF)
    return bytes(out)


def _juce_b64_encode(b: bytes) -> str:
    out = [f"{len(b)}."]
    for i in range(0, len(b), 3):
        chunk = b[i : i + 3]
        v = 0
        for j, byte in enumerate(chunk):
            v |= byte << (8 * j)
        for j in range(len(chunk) + 1):
            out.append(_JUCE_ALPHA[(v >> (6 * j)) & 0x3F])
    return "".join(out)


def load_surge_fxp(plugin: Any, rel_patch_path: str) -> None:
    fxp_path = SURGE_PATCH_ROOT / rel_patch_path
    if not fxp_path.is_file():
        raise FileNotFoundError(f"Surge XT patch missing: {fxp_path}")
    raw = fxp_path.read_bytes()
    sub3_idx = raw.find(b"sub3")
    if sub3_idx == -1:
        raise ValueError(f"No sub3 chunk in {fxp_path}")
    payload = raw[sub3_idx:]
    rs = plugin.raw_state
    m = re.search(rb"<IComponent>([^<]+)</IComponent>", rs)
    assert m is not None
    old_dec = _juce_b64_decode(m.group(1).decode("ascii"))
    jp_idx = old_dec.rfind(b"JUCEPrivateData")
    tail = old_dec[jp_idx:] if jp_idx != -1 else b""
    new_dec = payload + b"\x00" * 16 + tail
    new_b64 = _juce_b64_encode(new_dec).encode("ascii")
    new_rs = rs[: m.start(1)] + new_b64 + rs[m.end(1) :]
    xml_start = new_rs.find(b"<?xml")
    new_rs = new_rs[:4] + struct.pack("<I", len(new_rs) - xml_start) + new_rs[8:]
    plugin.raw_state = new_rs
    plugin.reset()


def render_surge_events(
    plugin: Any,
    rel_patch_path: str,
    midi_msgs: list[tuple[bytes, float]],
    total_sec: float = TOTAL_SEC,
    param_overrides: dict[str, Any] | None = None,
) -> np.ndarray:
    """Render MIDI messages through Surge XT VST3 cleanly in stereo 48 kHz (shape: TOTAL_SAMPLES, 2)."""
    if not midi_msgs:
        return np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    load_surge_fxp(plugin, rel_patch_path)
    if param_overrides:
        for k, v in param_overrides.items():
            if hasattr(plugin, k):
                try:
                    setattr(plugin, k, v)
                except Exception:
                    pass
    msgs = sorted(midi_msgs, key=lambda x: x[1])
    # Render only the active window (+3.5s release tail) for speed & cleanliness!
    t_min = max(0.0, msgs[0][1] - 0.05)
    t_max = min(total_sec, msgs[-1][1] + 3.5)
    dur = max(0.5, t_max - t_min)
    shifted = [(m, max(0.0, t - t_min)) for m, t in msgs]
    out_2ch = plugin(shifted, duration=dur, sample_rate=SR).T.astype(np.float64)  # (N, 2)
    full = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    s0 = int(round(t_min * SR))
    L = min(len(out_2ch), TOTAL_SAMPLES - s0)
    if L > 0:
        full[s0 : s0 + L] = out_2ch[:L]
    return full


# ---------------------------------------------------------------------------
# Audio Helpers
# ---------------------------------------------------------------------------
def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x ** 2))) + 1e-12


def _norm_rms(x: np.ndarray, target_rms: float) -> np.ndarray:
    r = _rms(x)
    return x * (target_rms / r) if r > 1e-9 else x


def _fit(arr: np.ndarray, n: int) -> np.ndarray:
    if len(arr) >= n:
        return arr[:n].copy()
    return np.pad(arr, ((0, n - len(arr)), (0, 0)))


def _pan(x: np.ndarray, pan: float) -> np.ndarray:
    """Constant-power pan (-1.0 Left .. +1.0 Right)."""
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * math.pi / 4.0
    out = x.copy()
    out[:, 0] *= math.cos(ang) * 1.41421356
    out[:, 1] *= math.sin(ang) * 1.41421356
    return out


def _add_at(dst: np.ndarray, src: np.ndarray, start_idx: int, gain: float = 1.0, fade_ms: float = 4.0) -> None:
    if start_idx >= len(dst) or len(src) == 0:
        return
    if start_idx < 0:
        src = src[-start_idx:]
        start_idx = 0
    L = min(len(src), len(dst) - start_idx)
    if L <= 0:
        return
    seg = src[:L].copy() * gain
    f = min(int(fade_ms * 0.001 * SR), L // 6)
    if f > 1:
        seg[:f] *= np.linspace(0.0, 1.0, f)[:, None]
        seg[-f:] *= np.linspace(1.0, 0.0, f)[:, None]
    dst[start_idx : start_idx + L] += seg


def _hp(x: np.ndarray, hz: float, order: int = 3) -> np.ndarray:
    return signal.sosfilt(signal.butter(order, hz, btype="highpass", fs=SR, output="sos"), x, axis=0)


def _lp(x: np.ndarray, hz: float, order: int = 3) -> np.ndarray:
    return signal.sosfilt(signal.butter(order, hz, btype="lowpass", fs=SR, output="sos"), x, axis=0)


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return signal.sosfilt(signal.butter(order, [lo, hi], btype="bandpass", fs=SR, output="sos"), x, axis=0)


def _load_stretched(name: str) -> np.ndarray:
    y, sr = sf.read(str(STRETCH_DIR / f"{name}.wav"), dtype="float64", always_2d=True)
    assert sr == SR
    return y


def _load_exs_bank(prefix: str) -> list[np.ndarray]:
    paths = sorted(EXS_PERC_DIR.glob(f"{prefix}_*.wav"))
    out = []
    for p in paths:
        y, sr = sf.read(str(p), dtype="float64", always_2d=True)
        assert sr == SR
        out.append(y)
    return out


def bar_sample(bar_idx: int, step16: float = 0.0) -> int:
    """Exact sample index aligned to F2's 108.0000 BPM grid."""
    t = (PICKUP_N / SR) + bar_idx * BAR_SEC + step16 * STEP16_SEC
    # Match F2's +5 ms off-beat '&' hi-hat swing pocket
    if abs(step16 - round(step16)) < 1e-6 and int(round(step16)) % 4 == 2:
        t += 0.005
    return int(round(t * SR))


def bar_time(bar_idx: int, step16: float = 0.0) -> float:
    return bar_sample(bar_idx, step16) / SR


def _stereo_tape_delay(x: np.ndarray, delay_sec: float = 0.416667, feedback: float = 0.28, mix: float = 0.24) -> np.ndarray:
    """Warm 1985 Roland RE-201 Space Echo ping-pong dotted-8th stereo delay."""
    dL = int(round(delay_sec * SR))
    dR = int(round(delay_sec * 1.3333 * SR))  # dotted-8th L / half-note-triplet R stereo spread
    wet = np.zeros_like(x)
    cur = _lp(_hp(x, 260.0, 2), 3400.0, 2)
    g = 1.0
    for tap in range(1, 6):
        g *= feedback
        if g < 0.015:
            break
        offL = tap * dL
        offR = tap * dR
        if offL < len(x):
            wet[offL:, 0] += cur[: len(x) - offL, (tap % 2)] * g
        if offR < len(x):
            wet[offR:, 1] += cur[: len(x) - offR, ((tap + 1) % 2)] * g
        cur = _lp(cur, 2800.0, 1)
    return x * (1.0 - mix * 0.25) + wet * mix


def _convolve_plate(x: np.ndarray, ir: np.ndarray, wet: float = 0.18) -> np.ndarray:
    """Zero-latency FFT stereo plate reverb."""
    wL = signal.fftconvolve(x[:, 0], ir[:, 0], mode="full")[: len(x)]
    wR = signal.fftconvolve(x[:, 1], ir[:, 1], mode="full")[: len(x)]
    w = np.column_stack([wL, wR])
    w = _lp(_hp(w, 220.0, 2), 7500.0, 2)
    return x + w * wet


# ---------------------------------------------------------------------------
# Expressive MIDI Solo & Chords Generators
# ---------------------------------------------------------------------------
def build_expressive_lead_midi(
    notes_spec: list[tuple[int, float, float, int, int, float, int]],
    pb_range_st: float = 2.0,
) -> list[tuple[bytes, float]]:
    """Convert expressive note list -> MIDI stream with 14-bit pitch-wheel bends & delayed vibrato.

    Each tuple: (bar_idx, start_16th, dur_16th, midi_note, velocity, start_bend_semitones, vib_depth_0_127)
    """
    msgs: list[tuple[bytes, float]] = []
    # Reset pitch wheel and mod wheel cleanly at start
    for bar_idx, st16, dur16, note, vel, bend_st, vib in notes_spec:
        t0 = bar_time(bar_idx, st16)
        dur_s = max(0.05, dur16 * STEP16_SEC)
        t1 = t0 + dur_s

        # 14-bit pitch wheel bend (8192 center; full ±8191 = ±pb_range_st)
        if abs(bend_st) > 1e-3:
            bend_dur = min(0.15, dur_s * 0.42)
            steps = 14
            for k in range(steps):
                frac = k / float(steps - 1)
                cur_st = bend_st * ((1.0 - frac) ** 1.75)
                val = int(np.clip(round(8192 + (cur_st / pb_range_st) * 8191.0), 0, 16383))
                msgs.append((bytes([0xE0, val & 0x7F, (val >> 7) & 0x7F]), max(0.0, t0 + frac * bend_dur)))
        else:
            msgs.append((bytes([0xE0, 0x00, 0x40]), max(0.0, t0 - 0.002)))

        # Note On
        msgs.append((bytes([0x90, int(note), int(np.clip(vel, 1, 127))]), t0))
        # Reset modwheel on attack, bloom vibrato smoothly on sustained notes!
        msgs.append((bytes([0xB0, 1, 0]), t0))
        if vib > 0 and dur_s >= 0.24:
            v_start = t0 + min(0.14, dur_s * 0.32)
            for k in range(7):
                tv = v_start + k * 0.035
                if tv < t1 - 0.025:
                    v_val = int(np.clip(round(vib * ((k + 1) / 7.0)), 0, 127))
                    msgs.append((bytes([0xB0, 1, v_val]), tv))
        # Note Off
        msgs.append((bytes([0x80, int(note), 0]), max(t0 + 0.03, t1 - 0.008)))
    return msgs


# Chord voicings locked to F2 (Em9 -> A13 -> Cmaj9 -> B7#9)
CHORD_PAD = [
    [52, 59, 62, 66, 67],   # Em9   (E3, B3, D4, F#4, G4)
    [57, 61, 64, 66, 67],   # A13   (A3, C#4, E4, F#4, G4)
    [48, 55, 59, 62, 64],   # Cmaj9 (C3, G3, B3, D4, E4)
    [47, 54, 57, 62, 63],   # B7#9  (B2, F#3, A3, D4, D#4)
]

CHORD_BRASS = [
    [55, 59, 62, 66],       # Em9
    [55, 61, 64, 66],       # A13
    [55, 59, 62, 64],       # Cmaj9
    [57, 63, 66, 69],       # B7(b9/natural9)
]

CHORD_CLAV = [
    [59, 62, 66],           # Em9 crisp 3-note funk stab
    [55, 61, 66],           # A13
    [59, 62, 64],           # Cmaj9
    [57, 63, 66],           # B7
]

CHORD_PLUCK_ARPS = [
    [71, 74, 78, 76, 79, 76],   # Em9   (B4, D5, F#5, E5, G5, E5)
    [73, 76, 78, 79, 76, 73],   # A13   (C#5, E5, F#5, G5, E5, C#5)
    [71, 74, 76, 79, 83, 79],   # Cmaj9 (B4, D5, E5, G5, B5, G5)
    [75, 78, 81, 78, 75, 71],   # B7    (D#5, F#5, A5, F#5, D#5, B4)
]


def build_chord_midi(
    bar_ranges: list[tuple[int, int, str, int]],
    voicings: list[list[int]],
) -> list[tuple[bytes, float]]:
    """Generate lush chord swells, syncopated brass stabs, or funky clav comping.

    Each tuple: (start_bar, end_bar_excl, style, base_vel)
    styles: 'pad', 'brass_swell', 'brass_stabs', 'clav_funk', 'band_hit_bar'
    """
    msgs: list[tuple[bytes, float]] = []
    for b0, b1, style, vel in bar_ranges:
        for b in range(b0, b1):
            notes = voicings[b % 4]
            if style == "pad":
                t0 = bar_time(b, 0)
                t1 = bar_time(b, 15.6)
                for n in notes:
                    msgs.append((bytes([0x90, n, vel]), t0))
                    msgs.append((bytes([0x80, n, 0]), t1))
            elif style == "brass_swell":
                # Warm 80s swell on beat 1 and syncopated upbeat push on beat 3.5!
                for st, du, v_mul in [(0.0, 9.5, 1.0), (10.0, 5.4, 0.88)]:
                    t0 = bar_time(b, st)
                    t1 = bar_time(b, st + du)
                    for n in notes:
                        msgs.append((bytes([0x90, n, int(vel * v_mul)]), t0))
                        msgs.append((bytes([0x80, n, 0]), t1))
            elif style == "brass_stabs":
                # Syncopated Dabeull / Fabulous Kisses brass punctuation!
                hits = [(0.0, 1.8, 1.0), (6.0, 1.5, 0.85), (10.0, 2.2, 0.95)]
                if b % 4 == 3:
                    hits = [(0.0, 2.0, 1.05), (6.0, 1.6, 1.0), (8.0, 2.2, 1.10)]
                for st, du, v_mul in hits:
                    t0 = bar_time(b, st)
                    t1 = bar_time(b, st + du)
                    for n in notes:
                        msgs.append((bytes([0x90, n, min(127, int(vel * v_mul))]), t0))
                        msgs.append((bytes([0x80, n, 0]), t1))
            elif style == "clav_funk":
                # Ultra-tight Stevie / Dabeull Clavinet syncopated pocket!
                hits = [(2.0, 0.9, 0.92), (5.0, 0.8, 0.78), (10.0, 1.1, 1.0), (14.0, 0.85, 0.85)]
                if b % 2 == 1:
                    hits = [(0.0, 0.9, 0.85), (6.0, 1.1, 1.0), (9.0, 0.8, 0.76), (13.0, 1.2, 0.95)]
                for st, du, v_mul in hits:
                    t0 = bar_time(b, st)
                    t1 = bar_time(b, st + du)
                    for n in notes:
                        msgs.append((bytes([0x90, n, min(127, int(vel * v_mul))]), t0))
                        msgs.append((bytes([0x80, n, 0]), t1))
            elif style == "band_hit_bar":
                # ICONIC "FABULOUS KISSES" SYNCOPATED BAND STOP-HIT: "BAP! ... BAP-BAP!"
                for st, du, v_mul in [(0.0, 1.8, 1.12), (6.0, 1.2, 1.08), (8.0, 2.0, 1.18)]:
                    t0 = bar_time(b, st)
                    t1 = bar_time(b, st + du)
                    for n in notes:
                        msgs.append((bytes([0x90, n, min(127, int(vel * v_mul))]), t0))
                        msgs.append((bytes([0x80, n, 0]), t1))
    return msgs


def build_pluck_sparkle_midi(bars: list[int], base_vel: int = 88) -> list[tuple[bytes, float]]:
    """Tasteful, breathing analog bell-pluck call-and-response sparkles (never non-stop spam!)."""
    msgs: list[tuple[bytes, float]] = []
    for b in bars:
        arp = CHORD_PLUCK_ARPS[b % 4]
        # Place crisp 3-note syncopated answer in beats 3-4 (or beats 1-2 alternating)
        if b % 2 == 0:
            pat = [(10.0, 1.4, arp[0], 1.0), (12.0, 1.2, arp[1], 0.86), (14.0, 1.6, arp[2], 0.94)]
        else:
            pat = [(2.0, 1.2, arp[3], 0.85), (10.0, 1.4, arp[4], 1.0), (13.0, 1.8, arp[5], 0.90)]
        for st, du, n, vm in pat:
            t0 = bar_time(b, st)
            t1 = bar_time(b, st + du)
            msgs.append((bytes([0x90, n, min(127, int(base_vel * vm))]), t0))
            msgs.append((bytes([0x80, n, 0]), t1))
    return msgs


# ---------------------------------------------------------------------------
# HERO SOLO COMPOSITIONS — Soulful, Blues-Bent, Chord-Locked, Non-Monotonous!
# Format: (bar_idx, start_16th, dur_16th, midi_note, vel, start_bend_st, vib_0_127)
# ---------------------------------------------------------------------------
def compose_solo1_rundfunk_main() -> list[tuple[int, float, float, int, int, float, int]]:
    """Bars 28-31 (Stage 1: Bold Minimoog Pocket Entry) + Bars 36-39 (Stage 3: Climax Lead!)."""
    notes: list[tuple[int, float, float, int, int, float, int]] = [
        # --- Bar 28 (Em9): Bold funky pickup scoop + soulful syncopation + BREATHE for Wah Guitar! ---
        (28,  0.0, 2.8, 64, 114, -2.0, 30),  # E4 scoop from D4!
        (28,  3.0, 1.8, 67, 108,  0.0,  0),  # G4
        (28,  5.0, 2.2, 69, 112, -1.0,  0),  # A4 scoop
        (28,  7.5, 4.5, 71, 118, -1.0, 62),  # B4 singing bend + lush vibrato!
        # (beats 3.5-4: rests -> real Crybaby Wah Guitar answers!)

        # --- Bar 29 (A13): Hits juicy C#5 (major 3rd of A13!) + F#5 (13th!) ---
        (29,  1.0, 1.8, 71, 104,  0.0,  0),  # B4
        (29,  3.0, 3.0, 73, 120, -1.0, 50),  # C#5!! (locks dead-on A13!)
        (29,  6.5, 1.5, 76, 112,  0.0,  0),  # E5
        (29,  8.0, 2.5, 78, 122, -2.0, 58),  # F#5 (13th!) bent up from E5!
        (29, 11.0, 1.5, 76, 106,  0.0,  0),  # E5
        (29, 13.0, 2.4, 73, 110,  0.0, 30),  # C#5

        # --- Bar 30 (Cmaj9): Silky floating maj7/9 melody ---
        (30,  0.0, 3.8, 71, 116, +1.0, 65),  # B4 (maj7 of Cmaj9!) slight blues bend from C5
        (30,  4.5, 1.5, 74, 108,  0.0,  0),  # D5 (9th!)
        (30,  6.0, 2.0, 76, 114,  0.0,  0),  # E5
        (30,  8.5, 4.2, 79, 122, -2.0, 72),  # G5 soaring bend from F5 + deep vibrato!
        # (rests 13-16 for Wah Guitar lick!)

        # --- Bar 31 (B7#9): Expressive blues #9 -> D# leading tone turnaround into Stage 2! ---
        (31,  1.0, 1.5, 78, 114,  0.0,  0),  # F#5
        (31,  2.5, 1.5, 76, 106,  0.0,  0),  # E5
        (31,  4.0, 2.8, 75, 118, -1.0, 52),  # D#5 (B7 3rd! magnetic pull!)
        (31,  7.0, 1.5, 74, 110,  0.0,  0),  # D5 (#9 blues grit!)
        (31,  8.5, 2.0, 71, 112,  0.0,  0),  # B4
        (31, 11.0, 1.5, 69, 104,  0.0,  0),  # A4
        (31, 13.0, 2.5, 75, 120, -2.0, 45),  # D#5 rising scoop into Bar 32 E5!

        # --- Stage 3 Climax: Bars 36-39 (Electrifying high-energy boogie-funk climax!) ---
        # Bar 36 (Em9)
        (36,  0.0, 3.5, 76, 124, -2.0, 70),  # E5 soaring scoop!
        (36,  4.0, 1.5, 79, 118,  0.0,  0),  # G5
        (36,  5.5, 1.5, 78, 112,  0.0,  0),  # F#5
        (36,  7.0, 2.0, 76, 115,  0.0,  0),  # E5
        (36,  9.5, 1.5, 74, 110,  0.0,  0),  # D5
        (36, 11.0, 4.2, 79, 125, -2.0, 78),  # G5 powerhouse bend!

        # Bar 37 (A13)
        (37,  0.0, 2.5, 78, 120,  0.0, 45),  # F#5 (13th!)
        (37,  3.0, 1.5, 76, 114,  0.0,  0),  # E5
        (37,  4.5, 3.2, 73, 122, -1.0, 62),  # C#5 (A13 3rd!)
        (37,  8.5, 1.4, 76, 112,  0.0,  0),  # E5
        (37, 10.0, 1.4, 78, 116,  0.0,  0),  # F#5
        (37, 11.5, 3.8, 81, 126, -2.0, 80),  # A5 PEAK bend from G5!!

        # Bar 38 (Cmaj9)
        (38,  0.0, 4.0, 83, 125, -2.0, 82),  # B5 (maj7 peak!) soaring!
        (38,  5.0, 1.6, 79, 116,  0.0,  0),  # G5
        (38,  7.0, 1.8, 76, 114,  0.0,  0),  # E5
        (38,  9.0, 2.5, 74, 118, -1.0, 50),  # D5 (9th)
        (38, 12.0, 3.2, 76, 120,  0.0, 60),  # E5

        # Bar 39 (B7#9): Graceful funk resolution leaving Beats 3-4 open for Punchy Drum Fill!
        (39,  0.0, 2.5, 75, 122, -1.0, 55),  # D#5 (B7 3rd)
        (39,  3.0, 1.5, 78, 115,  0.0,  0),  # F#5
        (39,  5.0, 3.2, 71, 118, +1.0, 60),  # B4 resolve + warm tail before drum fill!
    ]
    return notes


def compose_solo1_vocal_lead_stage2() -> list[tuple[int, float, float, int, int, float, int]]:
    """Bars 32-35 (Stage 2: Creamy singing Vocal Lead soaring higher like Fabulous Kisses 4:20!)."""
    return [
        # Bar 32 (Em9)
        (32,  0.0, 4.5, 76, 122, -2.0, 75),  # E5 silky singing scoop from D5 + vibrato!
        (32,  5.5, 1.5, 74, 108,  0.0,  0),  # D5
        (32,  7.0, 1.5, 76, 112,  0.0,  0),  # E5
        (32,  9.0, 4.8, 79, 124, -2.0, 80),  # G5 soulful bend from F5!

        # Bar 33 (A13)
        (33,  0.0, 2.2, 78, 118,  0.0, 40),  # F#5 (13th!)
        (33,  2.5, 1.5, 76, 110,  0.0,  0),  # E5
        (33,  4.0, 4.2, 73, 120, -1.0, 68),  # C#5 singing A13 3rd!
        (33,  9.5, 1.5, 76, 112,  0.0,  0),  # E5
        (33, 11.0, 1.5, 78, 116,  0.0,  0),  # F#5
        (33, 12.5, 3.0, 79, 122, -1.0, 65),  # G5 (b7 of A13!)

        # Bar 34 (Cmaj9)
        (34,  0.0, 4.8, 83, 122, -2.0, 82),  # B5 (maj7!) heavenly high bend from A5!
        (34,  6.0, 1.5, 81, 110,  0.0,  0),  # A5
        (34,  7.5, 2.0, 79, 116,  0.0,  0),  # G5
        (34, 10.0, 4.5, 76, 118, -2.0, 70),  # E5

        # Bar 35 (B7#9)
        (35,  0.0, 3.2, 78, 120, -2.0, 65),  # F#5
        (35,  4.0, 2.8, 75, 118, -1.0, 58),  # D#5 (B7!)
        (35,  7.5, 1.5, 74, 112,  0.0,  0),  # D5 (#9)
        (35,  9.5, 2.0, 71, 114,  0.0,  0),  # B4
        (35, 12.5, 2.8, 74, 118, -1.0, 48),  # D5 launch into Stage 3 Bar 36!
    ]


def compose_solo1_high_harmony() -> list[tuple[int, float, float, int, int, float, int]]:
    """Silky upper-register Funky Sine harmony layer stacked lightly on Stage 2 (Bars 34-35) & Stage 3 (Bars 36-39)!
    Honors user: '높은음도 솔로로 살짝 깔리고 레이어를 하나씩 얹는느낌이여야해'!
    """
    return [
        # Subtle high dreamy shimmer entering at Bar 34-35
        (34,  0.0, 4.5, 86, 86, -2.0, 60),   # D6 (9th of Cmaj9!) soft high silk
        (34, 10.0, 4.2, 83, 84, -2.0, 55),   # B5
        (35,  0.0, 3.0, 81, 84, -1.0, 50),   # A5 (b7 of B7)
        (35,  4.0, 3.0, 78, 86, -1.0, 50),   # F#5
        # Full harmonic 3rd/6th shadow during Stage 3 Climax (Bars 36-39)
        (36,  0.0, 3.4, 79, 92, -2.0, 65),   # G5 (3rd above E5)
        (36, 11.0, 4.0, 83, 94, -2.0, 70),   # B5 (3rd above G5)
        (37,  0.0, 2.4, 81, 90,  0.0, 40),   # A5
        (37,  4.5, 3.0, 78, 92, -1.0, 55),   # F#5 (4th/6th above C#5)
        (37, 11.5, 3.6, 85, 96, -2.0, 72),   # C#6!! (3rd above A5 on A13!)
        (38,  0.0, 3.8, 86, 94, -2.0, 74),   # D6 (9th above Cmaj9!)
        (38, 12.0, 3.0, 83, 90,  0.0, 55),   # B5
        (39,  0.0, 2.4, 78, 92, -1.0, 50),   # F#5
        (39,  5.0, 3.0, 75, 88,  0.0, 50),   # D#5
    ]


def compose_solo2_funky_staccato() -> list[tuple[int, float, float, int, int, float, int]]:
    """Bars 52-55: Infectious, bouncy, syncopated 16th-note funky Moog/Clav solo (like Fabulous Kisses 4:45!),
    leaving clean gaps for Sticky Lyrical Wah Guitar call-and-response!
    """
    return [
        # Bar 52 (Em9): Punchy funky staccato bounce!
        (52,  0.0, 1.2, 64, 118, -1.0,  0),  # E4
        (52,  1.5, 1.0, 67, 112,  0.0,  0),  # G4
        (52,  3.0, 1.2, 69, 116,  0.0,  0),  # A4
        (52,  4.5, 1.0, 70, 118,  0.0,  0),  # Bb4 blue note!
        (52,  6.0, 2.2, 71, 122, -1.0, 40),  # B4!
        (52,  9.0, 1.2, 74, 114,  0.0,  0),  # D5
        (52, 10.5, 2.8, 76, 124, -2.0, 55),  # E5!!
        # (beats 3.5-4: Lyrical Wah Guitar answers!)

        # Bar 53 (A13): Funky rhythmic double-tap on C#5 & F#5!
        (53,  0.5, 1.0, 76, 114,  0.0,  0),  # E5
        (53,  2.0, 1.4, 73, 120, -1.0,  0),  # C#5 (A13!)
        (53,  4.0, 1.0, 76, 112,  0.0,  0),  # E5
        (53,  5.5, 1.0, 78, 118,  0.0,  0),  # F#5
        (53,  7.0, 2.4, 79, 122, -1.0, 48),  # G5 (b7!)
        (53, 10.0, 1.2, 78, 112,  0.0,  0),  # F#5
        (53, 11.5, 1.2, 76, 110,  0.0,  0),  # E5
        (53, 13.0, 2.2, 73, 118,  0.0, 35),  # C#5

        # Bar 54 (Cmaj9): Bouncy syncopated climb!
        (54,  0.0, 1.5, 71, 116,  0.0,  0),  # B4
        (54,  2.0, 1.2, 74, 114,  0.0,  0),  # D5
        (54,  3.5, 1.2, 76, 118,  0.0,  0),  # E5
        (54,  5.0, 1.5, 79, 122, -1.0,  0),  # G5
        (54,  7.0, 3.2, 83, 124, -2.0, 62),  # B5 (maj7!)
        # (beats 3-4: Lyrical Wah Guitar answers!)

        # Bar 55 (B7#9): Greasy blues turnaround riff!
        (55,  0.0, 1.2, 81, 116,  0.0,  0),  # A5
        (55,  1.5, 1.2, 78, 114,  0.0,  0),  # F#5
        (55,  3.0, 1.5, 75, 120, -1.0,  0),  # D#5 (B7!)
        (55,  5.0, 1.2, 74, 114,  0.0,  0),  # D5 (#9)
        (55,  6.5, 1.2, 71, 116,  0.0,  0),  # B4
        (55,  8.5, 1.4, 74, 118,  0.0,  0),  # D5
        (55, 10.5, 1.4, 75, 122,  0.0,  0),  # D#5
        (55, 12.5, 2.8, 78, 124, -2.0, 55),  # F#5 launching into Bar 56 Vocal Lead Climax!
    ]


def compose_solo2_climax_vocal_lead() -> list[tuple[int, float, float, int, int, float, int]]:
    """Bars 56-59: Soaring 'Fabulous Kisses' peak solo before the iconic Band Stop-Hit into Final Chorus!"""
    return [
        # Bar 56 (Em9)
        (56,  0.0, 4.5, 79, 124, -2.0, 78),  # G5 huge soulful scoop from F5!
        (56,  5.0, 1.5, 78, 114,  0.0,  0),  # F#5
        (56,  6.5, 2.0, 76, 118,  0.0,  0),  # E5
        (56,  9.5, 5.2, 83, 126, -2.0, 84),  # B5 SOARING!

        # Bar 57 (A13)
        (57,  0.0, 3.0, 81, 122,  0.0, 55),  # A5
        (57,  3.5, 1.5, 79, 116,  0.0,  0),  # G5
        (57,  5.0, 3.5, 78, 124, -2.0, 70),  # F#5 (13th!)
        (57,  9.5, 1.8, 76, 114,  0.0,  0),  # E5
        (57, 11.5, 3.8, 73, 122, -1.0, 68),  # C#5 (A13 3rd!)

        # Bar 58 (Cmaj9)
        (58,  0.0, 3.8, 79, 124, -2.0, 75),  # G5
        (58,  4.5, 1.5, 81, 118,  0.0,  0),  # A5
        (58,  6.5, 4.0, 83, 126, -2.0, 84),  # B5 peak!
        (58, 11.5, 3.5, 86, 124, -2.0, 78),  # D6 (9th of Cmaj9! goosebumps!)

        # Bar 59 (B7#9): Hits WITH the Band Stop-Hits ("BAP! ... BAP-BAP!") then lets Drum Fill slam!
        (59,  0.0, 2.2, 83, 124,  0.0, 30),  # B5 on Beat 1 hit!
        (59,  6.0, 1.3, 81, 120,  0.0,  0),  # A5 on "BAP-"
        (59,  8.0, 2.5, 78, 126, -1.0, 65),  # F#5 on "-BAP!"
    ]


def compose_outro_playful_jam() -> list[tuple[int, float, float, int, int, float, int]]:
    """Bars 68-75: Joyful, loose Analog Love outro synth riffs trading with Wah Guitar & Talkbox!"""
    return [
        # Bar 68 (Em9)
        (68,  2.0, 2.2, 76, 112, -2.0, 48),
        (68,  5.0, 1.5, 74, 104,  0.0,  0),
        (68,  7.0, 3.0, 71, 114, -1.0, 58),
        # Bar 69 (A13)
        (69,  4.0, 2.8, 73, 116, -1.0, 55),
        (69,  7.5, 1.5, 76, 108,  0.0,  0),
        (69,  9.5, 3.2, 78, 118, -2.0, 62),
        # Bar 70 (Cmaj9) -> leave open for Wah Guitar!
        (70, 10.0, 4.2, 79, 114, -2.0, 68),
        # Bar 71 (B7#9)
        (71,  0.0, 2.5, 78, 116,  0.0, 40),
        (71,  3.5, 3.0, 75, 118, -1.0, 58),
        (71,  7.5, 2.5, 71, 110,  0.0, 45),
        # Bar 72 (Em9)
        (72,  0.0, 3.5, 76, 118, -2.0, 65),
        (72,  4.5, 1.5, 79, 114,  0.0,  0),
        (72,  6.5, 3.5, 83, 120, -2.0, 74),
        # Bar 73 (A13)
        (73,  2.0, 2.8, 78, 116, -1.0, 55),
        (73,  6.0, 3.2, 73, 118, -1.0, 60),
        # Bar 74 (Cmaj9)
        (74,  0.0, 4.2, 79, 116, -2.0, 70),
        (74,  6.0, 3.0, 76, 112,  0.0, 55),
        # Bar 75 (B7#9)
        (75,  0.0, 3.2, 75, 118, -1.0, 60),
        (75,  4.5, 3.5, 71, 114,  0.0, 52),
    ]


def compose_talkbox_adlibs() -> list[tuple[int, float, float, int, int, float, int]]:
    """Funky Yoobee Talker talkbox-style vocal-formant synth ad-libs in breathing gaps!"""
    return [
        # Stage 2 Solo 1 answers (Bars 32 & 34 ends)
        (32, 14.0, 1.6, 64, 108, -2.0, 30),
        (33, 15.0, 1.4, 67, 105, -1.0,  0),
        (35, 13.0, 2.4, 69, 112, -2.0, 45),
        # Solo 2 & Outro funky talkbox licks
        (54, 11.5, 1.5, 67, 110, -2.0,  0),
        (54, 13.5, 2.0, 71, 114, -1.0, 40),
        (70,  2.0, 1.8, 64, 108, -2.0, 30),
        (70,  4.5, 2.4, 67, 112, -1.0, 45),
        (74, 10.5, 1.6, 69, 110, -2.0,  0),
        (74, 12.5, 2.8, 71, 115, -1.0, 50),
    ]


# ---------------------------------------------------------------------------
# Main Production Pipeline
# ---------------------------------------------------------------------------
def main() -> None:
    t_start = time.time()
    print("=" * 78)
    print("PHASE 06.2 STEP 9 — AFTER HOURS (Fabulous Fonk · Pro Studio Pure Instrumental)")
    print("=" * 78, flush=True)

    # 1. Verify untouched heritage files!
    orig_v6 = OUT_DIR / "07_Final_Master_AFTER_HOURS_F2_DrFonk.wav"
    orig_v6_sha = sha256_file(orig_v6)
    print(f"[GUARD] v6 Master untouched: {orig_v6.name} (sha={orig_v6_sha[:12]}...)", flush=True)

    # 2. Load clean, full-energy F2 Core Rhythm Cycles (Bars 0-15 of F2 = ZERO old dips!)
    f2_drm_all, _ = sf.read(str(STEMS_F2_DIR / "01_F2_Drums_LinnDrum_Plate.wav"), dtype="float64", always_2d=True)
    f2_bas_all, _ = sf.read(str(STEMS_F2_DIR / "02_F2_Minimoog_SubBass.wav"), dtype="float64", always_2d=True)
    f2_rho_all, _ = sf.read(str(STEMS_F2_DIR / "05_Rhodes_DX7_Clavinet.wav"), dtype="float64", always_2d=True)
    assert len(f2_drm_all) == TOTAL_SAMPLES

    # Extract 4 ultra-clean, full-energy 4-bar F2 drum cycles (Bars 0-3, 4-7, 8-11, 12-15) to rotate naturally!
    drm_cycles = [
        f2_drm_all[PICKUP_N + k * 4 * BAR_N : PICKUP_N + (k + 1) * 4 * BAR_N].copy()
        for k in range(4)
    ]
    bas_cycles = [
        f2_bas_all[PICKUP_N + k * 4 * BAR_N : PICKUP_N + (k + 1) * 4 * BAR_N].copy()
        for k in range(4)
    ]
    drm_ref_rms = _rms(drm_cycles[0])
    bas_ref_rms = _rms(bas_cycles[0])
    print(f"[CORE] F2 Drums RMS={20*math.log10(drm_ref_rms):.2f} dBFS | SubBass RMS={20*math.log10(bas_ref_rms):.2f} dBFS", flush=True)

    # Load pre-stretched Logic Pro studio loops (108.0000 BPM!)
    gtr_sky_E   = _load_stretched("gtr_skylounge_wah_Em")
    gtr_sky_B   = _load_stretched("gtr_skylounge_wah_B")
    gtr_bg1_E   = _load_stretched("gtr_boogie_01_Em")
    gtr_bg1_B   = _load_stretched("gtr_boogie_01_B")
    gtr_bg2_E   = _load_stretched("gtr_boogie_02_Em")
    gtr_bg2_B   = _load_stretched("gtr_boogie_02_B")
    gtr_dwi2_E  = _load_stretched("gtr_downwithit_02_Em")
    gtr_dwi3_E  = _load_stretched("gtr_downwithit_03_Em")
    gtr_wah_ld  = _load_stretched("gtr_wah_lead_Em")
    gtr_lyr_wah = _load_stretched("gtr_lyrical_wah_Em")

    brass_bg1   = _load_stretched("brass_boogie_01_Em")
    brass_bg2   = _load_stretched("brass_boogie_02_fill_Em")
    vox_talkbox = _load_stretched("vox_boogie_talkbox_Em")

    perc_shaker = _hp(_load_stretched("perc_shakers_delight"), 650.0)
    perc_bongo  = _hp(_load_stretched("perc_bongo_classic"), 240.0)
    perc_conga  = _hp(_load_stretched("perc_thick_conga"), 230.0)
    perc_snap   = _hp(_load_stretched("perc_simple_snap"), 550.0)
    perc_bell   = _hp(_load_stretched("perc_funky_bell"), 420.0)
    perc_neon_t = _hp(_load_stretched("perc_neon_toms"), 110.0)

    fill_sn1    = _load_stretched("fill_snare_01")
    fill_sn2    = _load_stretched("fill_snare_02")
    fill_sn3    = _load_stretched("fill_snare_03")
    fill_sn4    = _load_stretched("fill_snare_04")
    fill_boomy  = _load_stretched("fill_boomy_tom")

    # Load real Logic EXS studio one-shot percussion banks!
    exs_tamb    = _load_exs_bank("tamb")
    exs_clap    = _load_exs_bank("clap")
    exs_snap    = _load_exs_bank("snap")
    exs_cabasa  = _load_exs_bank("cabasa")
    exs_cowbell = _load_exs_bank("cowbell")
    exs_timbale = _load_exs_bank("timbale")
    exs_chimes  = _load_exs_bank("chimes")

    # =======================================================================
    # STEM 01: DRUMS + REAL FULL-POWER STUDIO FILLS (ZERO VOLUME-DROP BUG!)
    # =======================================================================
    print("[STEM 01] Building Drums & Full-Power Studio Fills...", flush=True)
    stem_drums = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)

    # Pickup Fill (0:00.0 - 0:01.11): Real studio Snare Drum Fill 02 + Timbale slap landing DEAD-ON Beat 1!
    pu_fill = _norm_rms(_fit(fill_sn2[-PICKUP_N:], PICKUP_N), drm_ref_rms * 1.18)
    _add_at(stem_drums, pu_fill, 0, gain=1.0, fade_ms=3.0)
    # Add crisp studio timbale crack on pickup beat 1.5!
    if exs_timbale:
        _add_at(stem_drums, _norm_rms(exs_timbale[4], drm_ref_rms * 0.95), int(0.5 * BEAT_N), gain=0.65, fade_ms=1.0)

    # Tile clean full-energy F2 drum cycles across all 80 bars (Bars 0..79)
    for cyc in range(20):
        s0 = PICKUP_N + cyc * 4 * BAR_N
        seg = drm_cycles[cyc % 4]
        L = min(len(seg), TOTAL_SAMPLES - s0)
        stem_drums[s0 : s0 + L] = seg[:L]

    # Dreamy Breakdown (Bars 48..51 beats 0..2): Drop F2 drums cleanly so Wind Chimes + Rhodes + Bass float!
    bd_s0 = bar_sample(48, 0)
    bd_s1 = bar_sample(51, 8)  # Beats 3-4 of Bar 51 slam back in with a HUGE real studio fill!
    xf_bd = int(0.035 * SR)
    stem_drums[bd_s0 : bd_s0 + xf_bd] *= np.linspace(1.0, 0.0, xf_bd)[:, None]
    stem_drums[bd_s0 + xf_bd : bd_s1] = 0.0

    # Syncopated "Fabulous Kisses" Band Stop-Hit Bars (Bars 11 & 59): Crisp hits on beats 1, 2.5, 3, then punchy fill!
    def apply_stop_hit_drums(bar_idx: int) -> None:
        b0 = bar_sample(bar_idx, 0)
        b_end = bar_sample(bar_idx + 1, 0)
        # Keep beat 1 punch (0..0.38s), clear beats 1.7..2.5, hit crisp clap+snare+timbale on 2.5 & 3.0, fill on beat 3.5-4!
        hit_bar = np.zeros((b_end - b0, 2), dtype=np.float64)
        # Beat 1 original F2 kick/snare hit
        k1 = int(0.32 * SR)
        hit_bar[:k1] = stem_drums[b0 : b0 + k1] * np.linspace(1.0, 0.0, k1)[:, None] ** 0.5
        # Beat 2.5 (step 6) & Beat 3.0 (step 8) crisp punchy snare+clap+timbale stop hits!
        for st_hit, g_hit in [(6.0, 1.05), (8.0, 1.18)]:
            off = bar_sample(bar_idx, st_hit) - b0
            if exs_clap:
                _add_at(hit_bar, _norm_rms(exs_clap[2], drm_ref_rms * 1.15), off, gain=g_hit * 0.72, fade_ms=1.0)
            if exs_timbale:
                _add_at(hit_bar, _norm_rms(exs_timbale[8], drm_ref_rms * 1.20), off, gain=g_hit * 0.75, fade_ms=1.0)
            # Snare snap from fill_sn2 beat 2
            sn_snap = _norm_rms(fill_sn2[BEAT_N : BEAT_N + int(0.22 * SR)], drm_ref_rms * 1.25)
            _add_at(hit_bar, sn_snap, off, gain=g_hit * 0.85, fade_ms=1.0)
        # Last 1.5 beats (step 10..16): punchy ascending snare+timbale fill right into Beat 1!
        off_f = bar_sample(bar_idx, 10.0) - b0
        L_f = (b_end - b0) - off_f
        f_seg = _norm_rms(_fit(fill_sn3[-L_f:], L_f), drm_ref_rms * 1.22)
        _add_at(hit_bar, f_seg, off_f, gain=1.0, fade_ms=3.0)
        stem_drums[b0:b_end] = hit_bar

    apply_stop_hit_drums(11)
    apply_stop_hit_drums(59)

    # REAL FULL-POWER STUDIO DRUM FILLS on section transitions (+1.0..+2.5 dB CRESCENDO, ZERO volume drop!)
    fill_specs = [
        (3,  8, fill_sn1,   1.32, True),   # End of Intro A -> Session enters!
        (19, 8, fill_sn2,   1.34, True),   # End of Verse 1 -> Chorus 1!
        (27, 8, fill_sn3,   1.38, True),   # End of Chorus 1 -> Hero Solo 1!
        (35, 12, fill_sn4,  1.28, False),  # 1-beat lift into Solo 1 Stage 3 Climax!
        (39, 8, fill_sn2,   1.42, True),   # End of Solo 1 -> Verse 2!
        (51, 8, fill_sn3,   1.45, True),   # HUGE SLAM out of Dreamy Breakdown into Hero Solo 2!!
        (67, 8, fill_sn1,   1.34, True),   # End of Final Chorus -> Outro Jam!
    ]
    for b_idx, start_st16, src_fill, energy_mul, add_timbale in fill_specs:
        f0 = bar_sample(b_idx, start_st16)
        f1 = bar_sample(b_idx + 1, 0)
        Lf = f1 - f0
        # Cleanly clear ONLY drum stem during the fill window (bass, guitar, keys stay 100% ALIVE!)
        xf = min(144, Lf // 8)
        stem_drums[f0 : f0 + xf] *= np.linspace(1.0, 0.0, xf)[:, None]
        stem_drums[f0 + xf : f1] = 0.0
        # Drop real studio fill with punchy crescendo into Beat 1!
        fseg = _norm_rms(_fit(src_fill[-Lf:], Lf), drm_ref_rms * energy_mul)
        cresc = np.linspace(0.95, 1.22, Lf)[:, None]
        fseg *= cresc
        _add_at(stem_drums, fseg, f0, gain=1.0, fade_ms=3.0)
        # Crisp studio timbale + boomy tom punch layered cleanly into the fill!
        if add_timbale and exs_timbale:
            for k, st_off in enumerate([0.0, 2.0, 4.0, 6.0]):
                t_hit = bar_sample(b_idx, start_st16 + st_off)
                if t_hit < f1 - 400:
                    ti = exs_timbale[(k * 3 + 2) % len(exs_timbale)]
                    _add_at(stem_drums, _pan(_norm_rms(ti, drm_ref_rms * 0.96), -0.35 + k * 0.22), t_hit, gain=0.48 + 0.10 * k, fade_ms=1.0)
        # Deep Boomy Tom weight on big section slams (Bars 27, 39, 51)!
        if b_idx in (27, 39, 51):
            tom_slam = _norm_rms(_fit(fill_boomy[-Lf:], Lf), drm_ref_rms * 0.90)
            _add_at(stem_drums, tom_slam, f0, gain=0.68 if b_idx == 51 else 0.42, fade_ms=4.0)
        # Bright Vintage Tambourine + Clap crash accent right on Beat 1 landing after every fill!
        if exs_tamb and f1 < TOTAL_SAMPLES - 24000:
            _add_at(stem_drums, _norm_rms(_hp(exs_tamb[0], 1800.0), drm_ref_rms * 0.85), f1, gain=0.52, fade_ms=1.0)

    # Final Outro Ending (Bars 76..79): Crisp groove Bars 76-78, then iconic Band-Stab Ending on Bar 79 ("BAP! ... BAP-BAP!!")
    b79_0 = bar_sample(79, 0)
    stem_drums[b79_0:] = 0.0
    for st_hit, g_hit in [(0.0, 1.05), (6.0, 1.0), (8.0, 1.25)]:
        off = bar_sample(79, st_hit)
        k_hit = drm_cycles[0][: int(0.30 * SR)].copy()
        k_hit *= np.linspace(1.0, 0.0, len(k_hit))[:, None] ** 0.7
        _add_at(stem_drums, k_hit, off, gain=g_hit, fade_ms=1.0)
        if exs_clap:
            _add_at(stem_drums, _norm_rms(exs_clap[3], drm_ref_rms * 1.15), off, gain=g_hit * 0.68, fade_ms=1.0)

    # =======================================================================
    # STEM 02: MASSIVE GLIDING F2 MINIMOOG SUB-BASS (Locked 35-90 Hz Pocket)
    # =======================================================================
    print("[STEM 02] Building Minimoog Sub-Bass...", flush=True)
    stem_bass = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    for cyc in range(20):
        s0 = PICKUP_N + cyc * 4 * BAR_N
        seg = bas_cycles[cyc % 4]
        L = min(len(seg), TOTAL_SAMPLES - s0)
        stem_bass[s0 : s0 + L] = seg[:L]

    # In Dreamy Breakdown (Bars 48..51 beats 0..2), gently filter sub-bass slightly warmer (-2.5 dB, LPF 380 Hz) so Rhodes & Wind Chimes shimmer!
    stem_bass[bd_s0:bd_s1] = _lp(stem_bass[bd_s0:bd_s1], 420.0, 2) * 0.78

    # Tighten bass on Stop-Hit Bars 11 & 59 and Final Ending Bar 79 so "BAP! ... BAP-BAP!" pops with precision!
    for sb in [11, 59, 79]:
        b0 = bar_sample(sb, 0)
        b1 = bar_sample(sb + 1, 0) if sb < 79 else TOTAL_SAMPLES
        env = np.zeros(b1 - b0, dtype=np.float64)
        for st_h, dur_s in [(0.0, 0.42), (6.0, 0.28), (8.0, 0.65 if sb == 79 else 0.45)]:
            o = bar_sample(sb, st_h) - b0
            d = min(int(dur_s * SR), len(env) - o)
            if d > 100:
                w = np.ones(d)
                w[:64] = np.linspace(0, 1, 64)
                w[-int(d * 0.35) :] = np.linspace(1, 0, int(d * 0.35))
                env[o : o + d] = np.maximum(env[o : o + d], w)
        stem_bass[b0:b1] *= env[:, None]

    # =======================================================================
    # STEM 03: REAL STICKY / GREASY FUNK & WAH GUITARS (Logic Pro 09 Disco Funk!)
    # =======================================================================
    print("[STEM 03] Building Sticky/Greasy Funk & Wah Guitars (Rhythm + Crybaby Wah Licks)...", flush=True)
    stem_gtr = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)

    def make_4bar_gtr(loop_E: np.ndarray, loop_B: np.ndarray | None, rms_tgt: float, pan: float) -> np.ndarray:
        """Build 4-bar Em9 / A13 / Cmaj9 / B7 guitar loop (2-bar or 1-bar input)."""
        if len(loop_E) >= 2 * BAR_N - 100:
            b0 = _fit(loop_E[:BAR_N], BAR_N)
            b1 = _fit(loop_E[BAR_N : 2 * BAR_N], BAR_N)
            b2 = _fit(loop_E[:BAR_N], BAR_N)
            b3 = _fit((loop_B if loop_B is not None else loop_E)[BAR_N : 2 * BAR_N], BAR_N)
        else:
            b0 = _fit(loop_E, BAR_N)
            b1 = b0.copy()
            b2 = b0.copy()
            b3 = _fit(loop_B if loop_B is not None else loop_E, BAR_N)
        out = np.concatenate([b0, b1, b2, b3], axis=0)
        out = _hp(out, 185.0, 3)
        out = _norm_rms(out, rms_tgt)
        return _pan(out, pan)

    sky_4b_L   = make_4bar_gtr(gtr_sky_E, gtr_sky_B, drm_ref_rms * 0.50, pan=-0.34)
    bg2_4b_R   = make_4bar_gtr(gtr_bg2_E, gtr_bg2_B, drm_ref_rms * 0.42, pan=+0.36)
    dwi2_4b_L  = make_4bar_gtr(gtr_dwi2_E, gtr_sky_B, drm_ref_rms * 0.46, pan=-0.30)
    dwi3_4b_R  = make_4bar_gtr(gtr_dwi3_E, gtr_bg1_B, drm_ref_rms * 0.44, pan=+0.28)
    bg1_4b_L   = make_4bar_gtr(gtr_bg1_E, gtr_bg1_B, drm_ref_rms * 0.40, pan=-0.26)

    def place_4bar_gtr(arr_4b: np.ndarray, start_bar: int, gain: float = 1.0) -> None:
        _add_at(stem_gtr, arr_4b, bar_sample(start_bar, 0), gain=gain, fade_ms=8.0)

    # Intro B (Bars 4-11): Sticky Sky Lounge Wah enters cleanly on Bar 4, Boogie Funk answers Bars 8-11!
    place_4bar_gtr(sky_4b_L, 4, 0.92)
    place_4bar_gtr(sky_4b_L, 8, 0.95)
    place_4bar_gtr(bg2_4b_R, 8, 0.65)

    # Verse 1 (Bars 12-19): Tight funky Down With It chops (clean vocal-ready pocket!), Sky Lounge joins Bars 16-19!
    place_4bar_gtr(dwi2_4b_L, 12, 0.92)
    place_4bar_gtr(dwi2_4b_L, 16, 0.80)
    place_4bar_gtr(sky_4b_L,  16, 0.68)

    # Chorus 1 (Bars 20-27): Full Wide Stereo Sticky Funk Guitars!
    for cb in [20, 24]:
        place_4bar_gtr(sky_4b_L, cb, 1.00)
        place_4bar_gtr(bg2_4b_R, cb, 0.85)

    # Hero Solo 1 (Bars 28-39): Tucked cleanly on sides (-3 dB) to support the progressive solo + Crybaby Wah Call-and-Response Licks!
    place_4bar_gtr(sky_4b_L, 28, 0.76)
    place_4bar_gtr(sky_4b_L, 32, 0.82)
    place_4bar_gtr(bg2_4b_R, 32, 0.62)
    place_4bar_gtr(sky_4b_L, 36, 0.88)
    place_4bar_gtr(bg2_4b_R, 36, 0.74)

    # Verse 2 (Bars 40-47): Fresh sticky low-string single-note funk groove + Boogie 01 chops!
    place_4bar_gtr(dwi3_4b_R, 40, 0.92)
    place_4bar_gtr(bg1_4b_L,  40, 0.70)
    place_4bar_gtr(dwi3_4b_R, 44, 0.85)
    place_4bar_gtr(sky_4b_L,  44, 0.72)

    # Dreamy Breakdown (Bars 48-51): Clean silence (let Rhodes & Wind Chimes shine!)
    # Hero Solo 2 (Bars 52-59): Sticky rhythm pocket L/R!
    place_4bar_gtr(sky_4b_L, 52, 0.80)
    place_4bar_gtr(dwi2_4b_L, 52, 0.45)
    place_4bar_gtr(sky_4b_L, 56, 0.88)
    place_4bar_gtr(bg2_4b_R, 56, 0.76)

    # Final Chorus (Bars 60-67): Maximum sticky stereo funk guitar!
    for cb in [60, 64]:
        place_4bar_gtr(sky_4b_L, cb, 1.05)
        place_4bar_gtr(bg2_4b_R, cb, 0.90)

    # Outro Jam (Bars 68-78):
    for ob in [68, 72]:
        place_4bar_gtr(sky_4b_L, ob, 0.92)
        place_4bar_gtr(dwi3_4b_R, ob, 0.72)
    place_4bar_gtr(sky_4b_L, 76, 0.85)

    # --- CRYBABY WAH LEAD GUITAR CALL-AND-RESPONSE LICKS (Disco Wah Breakdown Lead + Lyrical Wah!) ---
    wah_ld_norm  = _norm_rms(_hp(gtr_wah_ld, 240.0), drm_ref_rms * 0.56)
    lyr_wah_norm = _norm_rms(_hp(gtr_lyr_wah, 240.0), drm_ref_rms * 0.54)
    # Place expressive sticky Crybaby Wah licks right in the breathing spaces of Solo 1, Solo 2, Verse 2, and Outro!
    wah_lick_placements = [
        # (bar_idx, step16, src_audio, src_start_frac, dur_beats, pan, gain)
        (28, 11.5, wah_ld_norm,  0.00, 1.3, +0.35, 0.95),  # Answers Solo 1 Bar 28!
        (30, 12.0, wah_ld_norm,  0.50, 1.1, +0.38, 0.95),  # Answers Solo 1 Bar 30!
        (43,  8.0, lyr_wah_norm, 0.00, 2.0, +0.32, 0.82),  # Sticky fill mid Verse 2!
        (46,  8.0, lyr_wah_norm, 0.50, 2.0, -0.32, 0.82),  # Sticky fill end Verse 2!
        (52, 12.0, lyr_wah_norm, 0.00, 1.2, +0.38, 1.00),  # Trades with Moogy Staccato Solo 2 Bar 52!
        (54, 10.5, wah_ld_norm,  0.25, 1.5, +0.38, 1.05),  # Trades with Solo 2 Bar 54!
        (69, 12.0, lyr_wah_norm, 0.00, 1.3, +0.35, 0.92),  # Outro jam lick!
        (70,  6.0, wah_ld_norm,  0.50, 1.8, -0.32, 0.95),  # Outro jam lick!
        (73, 10.0, lyr_wah_norm, 0.50, 1.8, +0.35, 0.95),  # Outro jam lick!
    ]
    for b_idx, st16, src, s_frac, d_beats, pan, g in wah_lick_placements:
        s0 = int(s_frac * len(src))
        L = int(round(d_beats * BEAT_N))
        lick = _pan(_fit(src[s0 : s0 + L], L), pan)
        _add_at(stem_gtr, lick, bar_sample(b_idx, st16), gain=g, fade_ms=10.0)

    # Clean stop-hits on Bars 11, 59, and Final Ending Bar 79!
    for sb in [11, 59, 79]:
        b0 = bar_sample(sb, 0)
        b1 = bar_sample(sb + 1, 0) if sb < 79 else TOTAL_SAMPLES
        stem_gtr[b0:b1] = 0.0
        stab_src = _pan(_norm_rms(_hp(gtr_bg1_E[: int(0.32 * SR)], 220.0), drm_ref_rms * 0.62), -0.15)
        for st_h, g_h in [(0.0, 1.0), (6.0, 0.95), (8.0, 1.15)]:
            _add_at(stem_gtr, stab_src, bar_sample(sb, st_h), gain=g_h, fade_ms=3.0)

    # Pedalboard Vintage Funk Guitar Amp/Chorus/Phaser/Compressor Chain!
    gtr_board = pedalboard.Pedalboard([
        pedalboard.Compressor(threshold_db=-18.0, ratio=3.2, attack_ms=8.0, release_ms=90.0),
        pedalboard.Chorus(rate_hz=0.55, depth=0.18, centre_delay_ms=7.0, feedback=0.1, mix=0.20),
        pedalboard.Phaser(rate_hz=0.28, depth=0.24, centre_frequency_hz=1100.0, feedback=0.15, mix=0.15),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=4500.0, gain_db=1.8),
        pedalboard.Reverb(room_size=0.32, damping=0.62, wet_level=0.11, dry_level=0.94, width=0.88),
    ])
    stem_gtr = gtr_board(stem_gtr.T.astype(np.float32), SR).T.astype(np.float64)

    # =======================================================================
    # STEM 04: RICH MULTI-LAYERED REAL STUDIO PERCUSSION ENSEMBLE!
    # =======================================================================
    print("[STEM 04] Building Studio Percussion Orchestra (Congas, Bongos, Shakers, Tamb, Claps, Snaps, Cowbell, Wind Chimes)...", flush=True)
    stem_perc = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)

    conga_4b  = _pan(_norm_rms(_fit(perc_conga, 4 * BAR_N), drm_ref_rms * 0.34), -0.28)
    bongo_4b  = _pan(_norm_rms(_fit(perc_bongo, 4 * BAR_N), drm_ref_rms * 0.30), +0.32)
    shaker_4b = _pan(_norm_rms(_fit(np.tile(perc_shaker, (2, 1)), 4 * BAR_N), drm_ref_rms * 0.24), +0.42)
    snap_4b   = _pan(_norm_rms(_fit(perc_snap, 4 * BAR_N), drm_ref_rms * 0.24), -0.35)
    bell_4b   = _pan(_norm_rms(_fit(perc_bell, 4 * BAR_N), drm_ref_rms * 0.20), +0.45)

    def place_4b_perc(arr_4b: np.ndarray, bars_list: list[int], gain: float = 1.0) -> None:
        for b in bars_list:
            _add_at(stem_perc, arr_4b, bar_sample(b, 0), gain=gain, fade_ms=8.0)

    # Intro A (Bars 0-3): Subtle Finger Snaps & light Shaker!
    place_4b_perc(snap_4b,   [0], 0.72)
    place_4b_perc(shaker_4b, [0], 0.55)
    # Intro B (Bars 4-11): Congas + Shakers enter!
    place_4b_perc(conga_4b,  [4, 8], 0.88)
    place_4b_perc(shaker_4b, [4, 8], 0.82)
    # Verse 1 (Bars 12-19): Tight Congas + Shakers (clean groove pocket!)
    place_4b_perc(conga_4b,  [12, 16], 0.86)
    place_4b_perc(shaker_4b, [12, 16], 0.78)
    # Chorus 1 (Bars 20-27): Congas + Shakers + Funky Disco Cowbell!
    place_4b_perc(conga_4b,  [20, 24], 0.96)
    place_4b_perc(shaker_4b, [20, 24], 0.92)
    place_4b_perc(bell_4b,   [20, 24], 0.80)
    # Hero Solo 1 (Bars 28-39): PROGRESSIVE STACKING!
    #   Stage 1 (28-31): Congas + Shakers
    #   Stage 2 (32-35): + Claps/Tambourine (added below)
    #   Stage 3 (36-39): + Bongos + Cowbell!
    place_4b_perc(conga_4b,  [28, 32, 36], 0.94)
    place_4b_perc(shaker_4b, [28, 32, 36], 0.88)
    place_4b_perc(bongo_4b,  [36], 0.92)
    place_4b_perc(bell_4b,   [36], 0.78)
    # Verse 2 (Bars 40-47): Fresh switch to Live Bongos + Finger Snaps + Shakers!
    place_4b_perc(bongo_4b,  [40, 44], 0.95)
    place_4b_perc(snap_4b,   [40, 44], 0.86)
    place_4b_perc(shaker_4b, [40, 44], 0.75)
    # Dreamy Breakdown (Bars 48-51): Soft shimmering Shaker ONLY!
    place_4b_perc(shaker_4b, [48], 0.45)
    # Hero Solo 2 (Bars 52-59): Congas + Bongos + Shakers + Cowbell!
    place_4b_perc(conga_4b,  [52, 56], 0.96)
    place_4b_perc(bongo_4b,  [52, 56], 0.88)
    place_4b_perc(shaker_4b, [52, 56], 0.90)
    place_4b_perc(bell_4b,   [56], 0.82)
    # Final Chorus (Bars 60-67): FULL PERCUSSION ORCHESTRA!
    place_4b_perc(conga_4b,  [60, 64], 1.00)
    place_4b_perc(bongo_4b,  [60, 64], 0.92)
    place_4b_perc(shaker_4b, [60, 64], 0.96)
    place_4b_perc(bell_4b,   [60, 64], 0.86)
    # Outro Jam (Bars 68-78):
    place_4b_perc(conga_4b,  [68, 72, 76], 0.92)
    place_4b_perc(bongo_4b,  [68, 72], 0.84)
    place_4b_perc(shaker_4b, [68, 72, 76], 0.86)

    # Programmed Real EXS Studio Vintage Tambourine + Live Layered Claps (2 & 4) + Syncopated Cabasa & Cowbell!
    tamb_bars = list(range(20, 28)) + list(range(32, 40)) + list(range(52, 68)) + list(range(68, 76))
    clap_bars = list(range(20, 28)) + list(range(32, 40)) + list(range(56, 68)) + list(range(68, 76))
    cabasa_bars = list(range(4, 28)) + list(range(40, 48)) + list(range(60, 76))

    for b in tamb_bars:
        if b in (11, 59, 79):
            continue
        for k, st16 in enumerate([4.0, 12.0, 14.0]):
            hit = exs_tamb[(b * 3 + k) % len(exs_tamb)]
            g = 0.28 if st16 in (4.0, 12.0) else 0.14
            _add_at(stem_perc, _pan(_norm_rms(_hp(hit, 1200.0), drm_ref_rms * 0.65), +0.36), bar_sample(b, st16), gain=g, fade_ms=1.0)

    for b in clap_bars:
        if b in (11, 59, 79):
            continue
        for k, st16 in enumerate([4.0, 12.0]):
            # Layer two slightly offset studio claps L/R for genuine 1985 analog crowd clap sheen!
            c1 = exs_clap[(b * 2 + k) % len(exs_clap)]
            c2 = exs_clap[(b * 2 + k + 3) % len(exs_clap)]
            _add_at(stem_perc, _pan(_norm_rms(_hp(c1, 450.0), drm_ref_rms * 0.72), -0.22), bar_sample(b, st16), gain=0.34, fade_ms=1.0)
            _add_at(stem_perc, _pan(_norm_rms(_hp(c2, 450.0), drm_ref_rms * 0.72), +0.24), bar_sample(b, st16) + 320, gain=0.30, fade_ms=1.0)

    for b in cabasa_bars:
        if b in (11, 59, 79):
            continue
        for st16, g in [(2.0, 0.14), (6.0, 0.12), (10.0, 0.15), (14.0, 0.13)]:
            cab = exs_cabasa[(b + int(st16)) % len(exs_cabasa)]
            _add_at(stem_perc, _pan(_norm_rms(_hp(cab, 1500.0), drm_ref_rms * 0.48), -0.42), bar_sample(b, st16), gain=g, fade_ms=1.0)

    # Clear percussion during stop-hit gaps (Bars 11, 59, 79) so stop-hits stay razor-tight!
    for sb in [11, 59, 79]:
        b0 = bar_sample(sb, 0)
        b1 = bar_sample(sb + 1, 0) if sb < 79 else TOTAL_SAMPLES
        stem_perc[b0:b1] *= 0.08

    # REAL SHIMMERING STEREO WIND CHIMES (Fabulous Kisses 2:45 signature texture!!)
    if exs_chimes:
        chime_spots = [
            (19, 10.0, 0, 0.36),  # Transition into Chorus 1!
            (47,  8.0, 0, 0.56),  # Launching Dreamy Breakdown (Bar 48)!
            (48,  6.0, 1, 0.52),  # Floating across Dreamy Breakdown!
            (50,  4.0, 2, 0.48),  # Second shimmer inside Breakdown!
            (59, 10.0, 0, 0.34),  # Lifting into Final Chorus!
            (78,  8.0, 1, 0.44),  # Classy sparkling tail into Final Band Hit!
            (79,  8.0, 0, 0.48),  # Final Em9 shimmering wind-chime ring-out!
        ]
        for b_idx, st16, ci, g in chime_spots:
            ch = _hp(exs_chimes[ci % len(exs_chimes)], 1800.0, 2)
            _add_at(stem_perc, _norm_rms(ch, drm_ref_rms * 0.42), bar_sample(b_idx, st16), gain=g, fade_ms=40.0)

    perc_board = pedalboard.Pedalboard([
        pedalboard.Compressor(threshold_db=-16.0, ratio=2.5, attack_ms=6.0, release_ms=70.0),
        pedalboard.Reverb(room_size=0.38, damping=0.58, wet_level=0.14, dry_level=0.92, width=0.95),
    ])
    stem_perc = perc_board(stem_perc.T.astype(np.float32), SR).T.astype(np.float64)

    # =======================================================================
    # STEM 05: LUSH RHODES + SURGE XT FUNKY KEYS & CLAVINET + TAPED PLUCKS!
    # =======================================================================
    print("[STEM 05] Rendering Surge XT Keys, Clavinet & Taped Plucks + Warm Rhodes Bed...", flush=True)
    sxt = pedalboard.load_plugin(SURGE_VST3)

    # Warm F2 Rhodes foundation (cleanly HPF'd > 155 Hz, zero muddy overlap, muted on Intro A Bars 0-3 & stop-hit gaps)
    rhodes_bed = _hp(f2_rho_all.copy(), 155.0, 3)
    rhodes_bed[: bar_sample(4, 0)] = 0.0
    # Boost Rhodes gently in Dreamy Breakdown (Bars 48-51)!
    rhodes_bed[bd_s0:bd_s1] *= 1.35

    # Surge XT Synth Clavinet (funky offbeat stabs in Chorus 1, Solo 1 Stage 2-3, Solo 2, Final Chorus!)
    clav_midi = build_chord_midi([
        (20, 28, "clav_funk", 96),
        (32, 40, "clav_funk", 92),
        (52, 59, "clav_funk", 95),
        (60, 68, "clav_funk", 100),
        (68, 76, "clav_funk", 88),
    ], CHORD_CLAV)
    clav_wav = render_surge_events(sxt, "patches_3rdparty/Lopyt/Keys/Synth Clavinet.fxp", clav_midi)
    clav_wav = _pan(_norm_rms(_hp(clav_wav, 240.0), drm_ref_rms * 0.30), +0.26)

    # Surge XT Treated Rhodes (velvety warm Fender Rhodes chords in Verse 2, Breakdown & Outro — zero blocky organ bite!)
    fkeys_midi = build_chord_midi([
        (40, 48, "pad", 82),
        (48, 52, "pad", 92),
        (76, 79, "pad", 80),
    ], CHORD_PAD)
    fkeys_wav = render_surge_events(sxt, "patches_3rdparty/Bluelight/Keys/Treated Rhodes.fxp", fkeys_midi)
    fkeys_wav = _pan(_norm_rms(_lp(_hp(fkeys_wav, 170.0), 4200.0), drm_ref_rms * 0.28), -0.18)

    # Surge XT Taped Plucks (dreamy vintage bell-plucks answering in Verse 1, Chorus 1, Final Chorus, Outro!)
    pluck_bars = list(range(12, 28)) + list(range(40, 48)) + list(range(60, 76))
    pluck_midi = build_pluck_sparkle_midi(pluck_bars, base_vel=86)
    pluck_wav = render_surge_events(sxt, "patches_3rdparty/A.Liv/Plucks/Taped Plucks.fxp", pluck_midi)
    pluck_wav = _stereo_tape_delay(_norm_rms(_hp(pluck_wav, 320.0), drm_ref_rms * 0.20), delay_sec=0.416667, feedback=0.25, mix=0.28)

    stem_keys = rhodes_bed * 0.56 + clav_wav * 0.82 + fkeys_wav + pluck_wav
    # Clean final Em9 chord ring-out on Bar 79 stop-hits!
    for sb in [11, 59, 79]:
        b0 = bar_sample(sb, 0)
        b1 = bar_sample(sb + 1, 0) if sb < 79 else TOTAL_SAMPLES
        if sb < 79:
            stem_keys[b0:b1] *= 0.25

    keys_board = pedalboard.Pedalboard([
        pedalboard.Chorus(rate_hz=0.42, depth=0.22, centre_delay_ms=8.5, feedback=0.1, mix=0.22),
        pedalboard.Reverb(room_size=0.52, damping=0.58, wet_level=0.18, dry_level=0.90, width=0.95),
    ])
    stem_keys = keys_board(stem_keys.T.astype(np.float32), SR).T.astype(np.float64)

    # =======================================================================
    # STEM 06: 1985 ANALOG BRASS, JUNO-60 PADS & REAL STUDIO HORN STABS!
    # =======================================================================
    print("[STEM 06] Rendering Surge XT Soft 80s Brass + Juno-60 Strings + Studio Horn Stabs...", flush=True)
    brass_midi = build_chord_midi([
        (8,  11, "brass_swell", 82),
        (11, 12, "band_hit_bar", 112),  # Iconic Fabulous Kisses Stop-Hit!
        (20, 28, "brass_swell", 96),
        (32, 40, "brass_swell", 90),    # Progressive Solo 1 Stage 2-3 Backing!
        (48, 52, "pad", 88),            # Dreamy Breakdown Velvet Swell!
        (56, 59, "brass_stabs", 100),   # Solo 2 Climax Punctuation!
        (59, 60, "band_hit_bar", 116),  # Iconic Stop-Hit into Final Chorus!
        (60, 68, "brass_swell", 102),
        (68, 76, "brass_stabs", 86),
        (79, 80, "band_hit_bar", 116),  # Final Em9 Band-Stab Ending!
    ], CHORD_BRASS)
    brass_wav = render_surge_events(sxt, "patches_3rdparty/Cybersoda/Brass/Soft 80s Brass.fxp", brass_midi)
    brass_wav = _norm_rms(_hp(brass_wav, 175.0), drm_ref_rms * 0.40)

    juno_midi = build_chord_midi([
        (20, 28, "pad", 86),
        (36, 40, "pad", 88),    # Solo 1 Stage 3 Lush Dreamy Pad Bloom!
        (48, 52, "pad", 96),    # Dreamy Breakdown Velvet Pad!
        (60, 68, "pad", 94),    # Final Chorus Grandeur!
    ], CHORD_PAD)
    juno_wav = render_surge_events(sxt, "patches_factory/Polysynths/Juno-60 Strings.fxp", juno_midi)
    juno_wav = _norm_rms(_hp(juno_wav, 190.0), drm_ref_rms * 0.30)

    # Real Logic Pro Studio 80s Horn Stabs ONLY on exact Bar 0 (Em9) 1-bar downbeat punches — zero clash on A13/Cmaj9!
    stem_brass_pads = brass_wav * 0.86 + juno_wav * 0.90
    br1_1b = _norm_rms(_hp(brass_bg1[:BAR_N], 240.0), drm_ref_rms * 0.34)
    br2_1b = _norm_rms(_hp(brass_bg2[:BAR_N], 240.0), drm_ref_rms * 0.36)
    for hb, src_br, g_br in [(20, br1_1b, 0.56), (24, br2_1b, 0.58), (60, br1_1b, 0.62), (64, br2_1b, 0.64)]:
        _add_at(stem_brass_pads, src_br, bar_sample(hb, 0), gain=g_br, fade_ms=12.0)

    pad_board = pedalboard.Pedalboard([
        pedalboard.Chorus(rate_hz=0.35, depth=0.30, centre_delay_ms=10.0, feedback=0.15, mix=0.28),
        pedalboard.Reverb(room_size=0.68, damping=0.52, wet_level=0.26, dry_level=0.86, width=1.0),
    ])
    stem_brass_pads = pad_board(stem_brass_pads.T.astype(np.float32), SR).T.astype(np.float64)

    # =======================================================================
    # STEM 07: SHOWSTOPPING EXPRESSIVE ANALOG SYNTH & TALKBOX SOLOS (Surge XT!)
    # =======================================================================
    print("[STEM 07] Rendering Showstopping Surge XT Expressive Analog Solos (ZERO sawtooth formula, ZERO violin!)...", flush=True)

    # 7A. Hero Solo 1 Stage 1 & Stage 3 + Outro Jam -> Rundfunk Funk.fxp (velvety warm Minimoog Boogie Lead!)
    m_rundfunk = build_expressive_lead_midi(compose_solo1_rundfunk_main() + compose_outro_playful_jam())
    w_rundfunk = render_surge_events(sxt, "patches_factory/Leads/Rundfunk Funk.fxp", m_rundfunk)
    w_rundfunk = _norm_rms(_lp(_hp(w_rundfunk, 170.0), 4200.0, 2), drm_ref_rms * 0.48)

    # 7B. Hero Solo 1 Stage 2 (Bars 32-35) + Hero Solo 2 Climax (Bars 56-59) -> Vocal Lead.fxp (Creamy Singing Lead!)
    m_vocal_ld = build_expressive_lead_midi(compose_solo1_vocal_lead_stage2() + compose_solo2_climax_vocal_lead())
    w_vocal_ld = render_surge_events(sxt, "patches_factory/Leads/Vocal Lead.fxp", m_vocal_ld)
    w_vocal_ld = _norm_rms(_lp(_hp(w_vocal_ld, 180.0), 3900.0, 2), drm_ref_rms * 0.48)

    # 7C. Hero Solo 2 Funky Staccato Showcase (Bars 52-55) -> Velvety Warm One + Silky Funky Sine + Gentle Rundfunk!
    m_stacc = build_expressive_lead_midi(compose_solo2_funky_staccato())
    w_stacc = render_surge_events(sxt, "patches_factory/Leads/Rundfunk Funk.fxp", m_stacc)
    w_stacc = _norm_rms(_lp(_hp(w_stacc, 190.0), 3600.0, 2), drm_ref_rms * 0.36)
    w_warm_s2 = render_surge_events(sxt, "patches_3rdparty/Jacky Ligon/Leads/Warm One.fxp", m_stacc)
    w_warm_s2 = _norm_rms(_lp(_hp(w_warm_s2, 180.0), 4200.0, 2), drm_ref_rms * 0.32)

    # 7D. High-Register Silky Harmony Layer (Bars 34-39 + 56-58) -> Funky Sine.fxp!
    hi_harm_notes = compose_solo1_high_harmony() + [
        (56,  0.0, 4.2, 83, 88, -2.0, 65),  # B5 harmony over G5
        (56,  9.5, 4.8, 86, 90, -2.0, 72),  # D6 shimmer
        (57,  5.0, 3.2, 81, 88, -1.0, 60),  # A5
        (58,  6.5, 3.8, 86, 92, -2.0, 74),  # D6
    ]
    m_hi_harm = build_expressive_lead_midi(hi_harm_notes)
    w_hi_harm = render_surge_events(sxt, "patches_3rdparty/Cybersoda/Leads/Funky Sine.fxp", m_hi_harm)
    w_hi_harm = _pan(_norm_rms(_lp(_hp(w_hi_harm, 320.0), 5000.0, 2), drm_ref_rms * 0.24), +0.22)

    # 7E. Warm One Climax Unison Body on Solo 1 Stage 3 (Bars 36-39) for lush velvet power!
    s3_only = [n for n in compose_solo1_rundfunk_main() if 36 <= n[0] <= 39]
    w_warm_s3 = render_surge_events(sxt, "patches_3rdparty/Jacky Ligon/Leads/Warm One.fxp", build_expressive_lead_midi(s3_only))
    w_warm_s3 = _pan(_norm_rms(_lp(_hp(w_warm_s3, 200.0), 4200.0, 2), drm_ref_rms * 0.28), -0.18)

    # 7F. Subtle Cool Talkbox Funk Ad-Libs (Yoobee Talker softened + Logic Boogie Right Vox Synth!)
    m_talk = build_expressive_lead_midi(compose_talkbox_adlibs())
    w_talk = render_surge_events(sxt, "patches_3rdparty/Emu/Keys/Yoobee Talker.fxp", m_talk)
    w_talk = _pan(_norm_rms(_lp(_hp(w_talk, 280.0), 3100.0, 2), drm_ref_rms * 0.22), -0.28)
    tb_snip = _pan(_norm_rms(_lp(_hp(vox_talkbox[: 2 * BEAT_N], 260.0), 3400.0, 2), drm_ref_rms * 0.26), -0.25)
    _add_at(w_talk, tb_snip, bar_sample(72, 10.0), gain=0.80, fade_ms=10.0)

    stem_solo_dry = w_rundfunk + w_vocal_ld + w_stacc + w_warm_s2 + w_hi_harm + w_warm_s3 + w_talk

    # Solo Analog Console Chain: Silky Minimoog/Thriller Warmth (tames 2.6 kHz reediness, boosts creamy 650 Hz body, lush stereo Space Echo + EMT Plate!)
    solo_board = pedalboard.Pedalboard([
        pedalboard.PeakFilter(cutoff_frequency_hz=620.0, gain_db=2.2, q=0.9),
        pedalboard.PeakFilter(cutoff_frequency_hz=2650.0, gain_db=-3.8, q=1.2),
        pedalboard.LowpassFilter(cutoff_frequency_hz=5800.0),
        pedalboard.Compressor(threshold_db=-16.0, ratio=2.8, attack_ms=8.0, release_ms=95.0),
        pedalboard.Chorus(rate_hz=0.60, depth=0.24, centre_delay_ms=8.0, feedback=0.12, mix=0.24),
    ])
    stem_solo = solo_board(stem_solo_dry.T.astype(np.float32), SR).T.astype(np.float64)
    stem_solo = _stereo_tape_delay(stem_solo, delay_sec=0.416667, feedback=0.28, mix=0.26)
    solo_plate = pedalboard.Pedalboard([
        pedalboard.Reverb(room_size=0.72, damping=0.55, wet_level=0.28, dry_level=0.90, width=0.96),
    ])
    stem_solo = solo_plate(stem_solo.T.astype(np.float32), SR).T.astype(np.float64)

    # =======================================================================
    # MIX & 1985 "ANALOG LOVE" MASTER BUS!
    # =======================================================================
    print("[MIX] Summing 7 studio stems & mastering with 1985 Analog Love console glue...", flush=True)

    solo_env = np.abs(stem_solo).mean(axis=1)
    win = int(0.08 * SR)
    solo_sm = np.convolve(solo_env, np.ones(win) / win, mode="same")
    solo_duck = 1.0 / (1.0 + 2.8 * np.clip(solo_sm / (drm_ref_rms * 0.45 + 1e-9), 0.0, 1.0))

    pre_master = (
        stem_drums * 1.15
        + stem_bass * 1.22
        + stem_gtr * 1.04
        + stem_perc * 1.00
        + stem_keys * (0.78 + 0.14 * solo_duck)[:, None]
        + stem_brass_pads * (0.66 + 0.22 * solo_duck)[:, None]
        + stem_solo * 0.90
    )

    # Master Bus: Clean 26 Hz sub-rumble cut + M/S 1985 studio width + rich Thriller low-end weight + tape soft-clip to -1.0 dBFS!
    m = _hp(pre_master, 26.0, 3)
    mid = 0.5 * (m[:, 0] + m[:, 1])
    side = _hp(0.5 * (m[:, 0] - m[:, 1]), 125.0, 3) * 1.14
    air = _hp(side, 8000.0, 2) * 0.10
    m = np.column_stack([mid + side + air, mid - side - air])

    master_board = pedalboard.Pedalboard([
        pedalboard.LowShelfFilter(cutoff_frequency_hz=85.0, gain_db=2.2),
        pedalboard.PeakFilter(cutoff_frequency_hz=2400.0, gain_db=-1.2, q=0.9),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=9000.0, gain_db=1.2),
        pedalboard.Compressor(threshold_db=-13.5, ratio=2.2, attack_ms=20.0, release_ms=145.0),
    ])
    m = master_board(m.T.astype(np.float32), SR).T.astype(np.float64)

    # Match target studio RMS (-11.6 dBFS across main groove Bars 12..74) with clean -1.00 dBFS true peak!
    ref_s0, ref_s1 = bar_sample(12, 0), bar_sample(74, 0)
    target_rms = 10.0 ** (-11.6 / 20.0)
    m *= target_rms / _rms(m[ref_s0:ref_s1])

    # Silky analog tape soft-clipper above -2.2 dBFS -> ceiling -1.00 dBFS (0.89125)
    knee = 0.77
    ceil = 0.89125
    mag = np.abs(m)
    over = mag > knee
    if np.any(over):
        m[over] = np.sign(m[over]) * (knee + (ceil - knee) * np.tanh((mag[over] - knee) / (ceil - knee)))
    pk = float(np.max(np.abs(m)))
    if pk > ceil:
        m *= ceil / pk

    # Clean 1.8s smooth ending tail fade at very end of file
    tail_fade = int(1.2 * SR)
    m[-tail_fade:] *= np.linspace(1.0, 0.0, tail_fade)[:, None]

    # =======================================================================
    # EXPORT MASTER + ALL 7 INDIVIDUAL EDITABLE STEMS!
    # =======================================================================
    master_out = OUT_DIR / "09_Instrumental_AFTER_HOURS_FabulousFonk_Master.wav"
    sf.write(str(master_out), m, SR, subtype="PCM_24")

    stems_map = {
        "01_Drums_LinnDrum_RealStudioFills.wav": stem_drums,
        "02_Minimoog_SubBass.wav": stem_bass,
        "03_Sticky_Wah_Funk_Guitars.wav": stem_gtr,
        "04_Studio_Percussion_WindChimes.wav": stem_perc,
        "05_Rhodes_Clavinet_TapedPlucks.wav": stem_keys,
        "06_Analog_80sBrass_Juno60_Pads.wav": stem_brass_pads,
        "07_Hero_Analog_Synth_Talkbox_Solos.wav": stem_solo,
    }
    for fn, arr in stems_map.items():
        sf.write(str(STEMS_V9_DIR / fn), arr, SR, subtype="PCM_24")

    # Spectral & Loudness Audit
    sub_db = 20 * math.log10(_rms(_bp(m[ref_s0:ref_s1], 25, 85)))
    bas_db = 20 * math.log10(_rms(_bp(m[ref_s0:ref_s1], 85, 220)))
    mid_db = 20 * math.log10(_rms(_bp(m[ref_s0:ref_s1], 220, 2500)))
    hi_db  = 20 * math.log10(_rms(_bp(m[ref_s0:ref_s1], 2500, 12000)))
    rms_db = 20 * math.log10(_rms(m[ref_s0:ref_s1]))
    pk_db  = 20 * math.log10(float(np.max(np.abs(m))) + 1e-12)

    # Verify Drum Fill Energy (NO volume drop!)
    fill_checks = {}
    for b_idx in [3, 19, 27, 39, 51, 67]:
        f0 = bar_sample(b_idx, 8)
        f1 = bar_sample(b_idx + 1, 0)
        pre0 = bar_sample(b_idx, 0)
        fill_db = 20 * math.log10(_rms(m[f0:f1]))
        bar_db  = 20 * math.log10(_rms(m[pre0:f0]))
        fill_checks[f"bar_{b_idx}"] = {"pre_db": round(bar_db, 2), "fill_db": round(fill_db, 2), "delta_db": round(fill_db - bar_db, 2)}

    # Export 6 Lightweight MP3 Audition Slices covering ALL 3:02!
    slices = [
        ("01_intro_groove_000_030.mp3",   0,   30),
        ("02_v1_chorus1_028_104.mp3",    28,   36),
        ("03_solo1_102_132.mp3",         62,   30),
        ("04_v2_breakdown_130_158.mp3",  90,   28),
        ("05_solo2_chorus2_155_233.mp3", 115,  38),
        ("06_outro_ending_231_302.mp3",  151,  32),
    ]
    for fn, ss, dur_s in slices:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(master_out), "-ss", str(ss), "-t", str(dur_s),
             "-ar", "22050", "-b:a", "64k", str(AUD_DIR / fn), "-loglevel", "error"],
            check=True,
        )

    # Double-check untouched heritage SHA
    assert sha256_file(orig_v6) == orig_v6_sha, "v6 master hash changed!"

    report = {
        "masterPath": str(master_out),
        "stemsDir": str(STEMS_V9_DIR),
        "durationSec": round(TOTAL_SEC, 3),
        "sampleRate": SR,
        "bpm": BPM,
        "rmsDb": round(rms_db, 2),
        "peakDb": round(pk_db, 2),
        "bandsDb": {"sub_25_85": round(sub_db, 2), "bass_85_220": round(bas_db, 2), "mid_220_2500": round(mid_db, 2), "hi_2500_12k": round(hi_db, 2)},
        "drumFillEnergyAudit": fill_checks,
        "v6UntouchedSha256": orig_v6_sha,
        "elapsedSec": round(time.time() - t_start, 1),
    }
    (OUT_DIR / "step09_pro_instrumental_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
