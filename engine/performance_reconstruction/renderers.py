"""Phase 05.9 Section 04 — Apples-to-Apples Guitar & Drum Performance Renderers.

Renders the EXACT SAME `GuitarPerformanceIR` through two distinct chains:
  1. `render_guitar_existing_baseline(ir)` -> `03_Reconstructed_YuE2_Performance.wav`:
     Local CC0 `Karoryfer Emilyguitar` DI samples driven by extracted continuous pitch-bend,
     vibrato, attack, palm-mute, dynamics, and microtiming -> basic tanh waveshaper amp.
  2. `render_guitar_professional_nam(ir, nam_path)` -> `04_Professional_Instrument_Render.wav`:
     EXACT SAME `GuitarPerformanceIR` rendered with enhanced DI articulation + subtle fret/pick
     body noise + realistic stereo double-track micro-offset -> **real Neural Amp Modeler (`.nam`
     WaveNet tube amp capture)** -> British 4x12 stereo studio cabinet IR.
  3. `render_drums_acoustic(drum_ir)`:
     Local CC0 `Virtuosity Drums` 66-sample acoustic kit driven by extracted velocities,
     ghost notes, microtiming layback, and fill-ins.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
from scipy.signal import butter, sosfilt

from engine.layer_first.sample_bank import _load_sample_mono, _select_sample

from .nam_processor import NamWaveNetAmp, apply_cabinet_ir
from .schema import DrumPerformanceIR, GuitarNoteEvent, GuitarPerformanceIR

SR = 48000


def _render_note_di_from_emilyguitar(
    note: GuitarNoteEvent,
    rr_idx: int,
    *,
    enhanced_articulation: bool = False,
) -> np.ndarray:
    """Render one `GuitarNoteEvent` to dry DI mono using real CC0 Emilyguitar recordings."""
    vel_midi = max(20, min(127, int(round(note.velocity * 127))))
    if note.is_dead_chuck:
        base_pitch, sha = _select_sample("guitar", "chuck", note.midi_pitch, vel_midi, rr_idx)
        raw, _ = _load_sample_mono(sha)
        n_samp = max(int(0.06 * SR), int(round(note.duration_sec * SR)))
        seg = raw[: min(len(raw), n_samp)].copy()
        env = np.exp(-np.linspace(0.0, 5.5, len(seg), dtype=np.float32))
        return (seg * env * (0.55 + 0.45 * note.velocity)).astype(np.float32)

    base_pitch, sha = _select_sample("guitar", "guitar", note.midi_pitch, vel_midi, rr_idx)
    raw, _ = _load_sample_mono(sha)
    semitone_shift = float(note.midi_pitch - base_pitch)

    # Target sample length including natural release tail
    tail_sec = 0.05 if note.is_palm_muted else 0.18
    total_sec = max(0.06, note.duration_sec + tail_sec)
    n_out = int(round(total_sec * SR))
    t_out = np.arange(n_out, dtype=np.float64) / SR

    # Continuous instantaneous pitch deviation (cents): base shift + extracted bend curve + extracted vibrato!
    cents_curve = np.zeros(n_out, dtype=np.float64)
    if note.pitch_bend_curve:
        bp_t = np.array([p.offset_sec for p in note.pitch_bend_curve], dtype=np.float64)
        bp_c = np.array([p.cents for p in note.pitch_bend_curve], dtype=np.float64)
        # Smooth out extreme tracking jitter while preserving musical bend contour
        bp_c = np.clip(bp_c, -260.0, 260.0)
        cents_curve += np.interp(t_out, bp_t, bp_c, left=bp_c[0], right=bp_c[-1])

    if note.vibrato.detected and note.vibrato.rate_hz > 0.5 and note.vibrato.depth_cents > 2.0:
        vib_ramp = np.clip((t_out - note.vibrato.onset_delay_sec) / 0.08, 0.0, 1.0)
        cents_curve += vib_ramp * note.vibrato.depth_cents * np.sin(2.0 * math.pi * note.vibrato.rate_hz * t_out)

    # Integrate instantaneous playback speed -> fractional sample read positions
    total_semi = semitone_shift + (cents_curve / 100.0)
    speed = np.power(2.0, total_semi / 12.0)
    pos = np.cumsum(speed)
    valid_mask = pos < (len(raw) - 2)
    pos_clamped = np.clip(pos, 0.0, len(raw) - 2.001)
    i0 = pos_clamped.astype(np.int64)
    frac = (pos_clamped - i0).astype(np.float32)
    out = raw[i0] * (1.0 - frac) + raw[i0 + 1] * frac
    out = (out * valid_mask.astype(np.float32)).astype(np.float32)

    # Picking attack shaping (respect extracted picking_attack_ms!)
    atk_samp = max(8, min(n_out // 4, int(round((note.picking_attack_ms / 1000.0) * SR * 0.45))))
    out[:atk_samp] *= np.linspace(0.0, 1.0, atk_samp, dtype=np.float32)

    # Palm-muting damping filter & tight decay envelope
    if note.is_palm_muted:
        sos_pm = butter(2, 1350.0, btype="lowpass", fs=SR, output="sos")
        out = sosfilt(sos_pm, out).astype(np.float32)
        decay_tau = max(0.05, note.duration_sec * 0.72)
        out *= np.exp(-t_out / decay_tau).astype(np.float32)
        if enhanced_articulation:
            # Blend tiny 18ms real Emilyguitar chuck pick transient for realistic palm-mute chug!
            _, c_sha = _select_sample("guitar", "chuck", note.midi_pitch, vel_midi, rr_idx)
            c_raw, _ = _load_sample_mono(c_sha)
            cn = min(len(out), len(c_raw), int(0.022 * SR))
            out[:cn] += c_raw[:cn] * np.linspace(1.0, 0.0, cn, dtype=np.float32) * 0.28
    else:
        # Natural note release fade after note.duration_sec
        rel_start = min(n_out - 1, int(round(note.duration_sec * SR)))
        rel_len = max(1, n_out - rel_start)
        out[rel_start:] *= np.linspace(1.0, 0.0, rel_len, dtype=np.float32)

    # Velocity & accent scaling
    gain = (0.35 + 0.65 * note.velocity) * (1.0 + 0.12 * max(0.0, min(1.5, note.accent_score - 1.0)))
    return (out * gain).astype(np.float32)


def _assemble_dry_guitar_di(
    ir: GuitarPerformanceIR,
    *,
    enhanced_articulation: bool = False,
    micro_offset_ms: float = 0.0,
    rr_seed_offset: int = 0,
) -> np.ndarray:
    """Assemble full dry mono DI track from `GuitarPerformanceIR`."""
    total_samples = int(round(ir.duration_sec * SR))
    buf = np.zeros(total_samples, dtype=np.float64)
    for idx, note in enumerate(ir.notes):
        sig = _render_note_di_from_emilyguitar(
            note,
            rr_idx=idx + rr_seed_offset,
            enhanced_articulation=enhanced_articulation,
        )
        t_start = max(0.0, note.onset_sec + micro_offset_ms / 1000.0)
        s0 = int(round(t_start * SR))
        if s0 >= total_samples:
            continue
        s1 = min(total_samples, s0 + len(sig))
        buf[s0:s1] += sig[: s1 - s0]

    # Normalize DI drive cleanly to standard studio DI reference (-16 dBFS RMS) before amp stage
    rms = math.sqrt(float(np.mean(buf**2))) + 1e-12
    target_rms = 10.0 ** (-16.0 / 20.0)
    buf = np.clip(buf * min(4.0, target_rms / rms), -0.95, 0.95)
    return buf.astype(np.float32)


def render_guitar_existing_baseline(ir: GuitarPerformanceIR) -> np.ndarray:
    """Render `GuitarPerformanceIR` via existing basic tanh waveshaper + simple LP cab (48 kHz Stereo)."""
    di = _assemble_dry_guitar_di(ir, enhanced_articulation=False)
    # Simple waveshaper crunch + basic cabinet LP (existing DAW baseline amp)
    driven = np.tanh(di * 4.5 + 0.06 * (di**2)) * 0.72
    sos_hp = butter(2, 95.0, btype="highpass", fs=SR, output="sos")
    sos_lp = butter(3, 4600.0, btype="lowpass", fs=SR, output="sos")
    cab = sosfilt(sos_lp, sosfilt(sos_hp, driven)).astype(np.float32)
    stereo = np.stack([cab, cab], axis=1)
    return np.clip(stereo, -0.98, 0.98)


def render_guitar_professional_nam(
    ir: GuitarPerformanceIR,
    nam_path: Path,
    *,
    input_gain_db: float = 4.0,
) -> Tuple[np.ndarray, Dict[str, object]]:
    """Render IDENTICAL `GuitarPerformanceIR` via Enhanced Double-Tracked DI -> Real `.nam` WaveNet Amp -> Stereo 4x12 Cab IR."""
    amp = NamWaveNetAmp.from_file(nam_path)

    # Realistic studio rock double-tracking: L & R use different round-robins & subtle 9ms human tracking offset
    di_l = _assemble_dry_guitar_di(ir, enhanced_articulation=True, micro_offset_ms=0.0, rr_seed_offset=0)
    di_r = _assemble_dry_guitar_di(ir, enhanced_articulation=True, micro_offset_ms=9.0, rr_seed_offset=1)

    amp_l = amp.process_mono(di_l, input_gain_db=input_gain_db)
    amp_r = amp.process_mono(di_r, input_gain_db=input_gain_db - 0.5)

    # Apply stereo British 4x12 studio cabinet IR to L/R amp outputs
    cab_stereo = apply_cabinet_ir(np.stack([amp_l, amp_r], axis=1), sr=SR)

    # Gentle stereo width blending (72% L/R separation so mono sum stays punchy without phase hollowness)
    out_l = 0.86 * cab_stereo[:, 0] + 0.14 * cab_stereo[:, 1]
    out_r = 0.86 * cab_stereo[:, 1] + 0.14 * cab_stereo[:, 0]
    out = np.stack([out_l, out_r], axis=1).astype(np.float32)
    pk = float(np.max(np.abs(out)))
    if pk > 0.95:
        out *= 0.95 / pk
    meta = {
        "tone_processor": "Neural Amp Modeler (NAM WaveNet v0.5.0)",
        "nam_file": nam_path.name,
        "role_clarification": "Amp/tone processor ONLY (NOT a performance generator)",
        "input_gain_db": input_gain_db,
        "double_tracked_rr_offset_ms": 9.0,
        "cabinet_ir": "British 4x12 SM57+R121 stereo IR",
    }
    return out, meta


def render_drums_acoustic(drum_ir: DrumPerformanceIR) -> np.ndarray:
    """Render `DrumPerformanceIR` using local CC0 Virtuosity Drums acoustic kit (48 kHz Stereo)."""
    total_samples = int(round(drum_ir.duration_sec * SR))
    buf = np.zeros((total_samples, 2), dtype=np.float64)
    pan_map = {"kick": 0.0, "snare": 0.02, "hihat": -0.26, "crash": -0.35, "tom": 0.18}
    voice_map = {"kick": "kick", "snare": "snare", "hihat": "hat", "crash": "crash", "tom": "htom"}

    for idx, hit in enumerate(drum_ir.hits):
        voice = voice_map.get(hit.drum_class, "snare")
        vel_midi = max(18, min(127, int(round(hit.velocity * 127))))
        _, sha = _select_sample("drums", voice, 36, vel_midi, idx)
        raw, _ = _load_sample_mono(sha)
        s0 = max(0, int(round(hit.onset_sec * SR)))
        if s0 >= total_samples:
            continue
        s1 = min(total_samples, s0 + len(raw))
        seg = raw[: s1 - s0] * (0.25 + 0.75 * hit.velocity)
        if hit.is_ghost_note:
            seg *= 0.42
        pan = pan_map.get(hit.drum_class, 0.0)
        gl = math.cos((pan + 1.0) * math.pi / 4.0)
        gr = math.sin((pan + 1.0) * math.pi / 4.0)
        buf[s0:s1, 0] += seg * gl
        buf[s0:s1, 1] += seg * gr

    pk = float(np.max(np.abs(buf)))
    if pk > 0.95:
        buf *= 0.95 / pk
    return buf.astype(np.float32)
