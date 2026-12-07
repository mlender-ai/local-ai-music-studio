"""Phase 02.4 — Instrument, VST3 (Surge XT / Dexed) & Sample Tuning Verification Gate.

Probes any VST3 preset or sample instrument BEFORE production use:
- MIDI pitch vs actual rendered F0 (cents error)
- Octave offset (catches Surge XT patches that sound -12st / +12st off)
- Fine tuning offset (catches patches like `Taped Plucks.fxp` at -53 cents!)
- Pitch Bend UP and DOWN range in semitones (catches `Funky Sine.fxp` -24st PB down!)
- Pitch stability / detune / LFO modulation wobble during sustain

Presets failing verification are blocked from production automatically.
"""

from __future__ import annotations

import dataclasses
import math
import re
import struct
from pathlib import Path
from typing import Any

import librosa
import numpy as np


def midi_to_hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((float(midi_note) - 69.0) / 12.0))


def hz_to_midi(hz: float) -> float:
    return 69.0 + 12.0 * math.log2(max(float(hz), 1e-6) / 440.0)


def _measure_steady_f0(mono: np.ndarray, sr: int, fmin: float = 40.0, fmax: float = 2000.0) -> tuple[float | None, float]:
    """Measure steady-state median F0 (Hz) and pitch wobble std (cents) skipping attack/release."""
    n = len(mono)
    if n < int(0.15 * sr):
        return None, 0.0
    # Skip initial 120ms attack transient and final 100ms release
    s0 = min(int(0.12 * sr), n // 4)
    s1 = max(s0 + int(0.12 * sr), n - int(0.10 * sr))
    seg = mono[s0:min(s1, n)].astype(np.float32)
    if float(np.sqrt(np.mean(seg ** 2))) < 1e-4:
        return None, 0.0

    # Ensure >= 3 periods of fmin fit inside frame_length for <1 cent YIN accuracy down to bass frequencies
    min_frame = int(math.ceil(3.0 * sr / max(fmin, 20.0)))
    frame_len = max(2048, 1 << (min_frame - 1).bit_length())
    frame_len = min(frame_len, len(seg))
    f0 = librosa.yin(seg, fmin=fmin, fmax=fmax, sr=sr, frame_length=frame_len, hop_length=256)
    rms = librosa.feature.rms(y=seg, frame_length=min(2048, len(seg)), hop_length=256)[0]
    m = min(len(f0), len(rms))
    valid = (rms[:m] > float(np.max(rms[:m])) * 0.2) & np.isfinite(f0[:m]) & (f0[:m] > fmin * 1.03) & (f0[:m] < fmax * 0.97)
    vals = f0[:m][valid]
    if len(vals) < 3:
        return None, 0.0

    med_hz = float(np.median(vals))
    cents_dev = 1200.0 * np.log2(np.maximum(vals, 1e-6) / med_hz)
    # Trim top/bottom 10% outlier frames
    lo_p, hi_p = np.percentile(cents_dev, [10, 90])
    trimmed = cents_dev[(cents_dev >= lo_p) & (cents_dev <= hi_p)]
    wobble_cents = float(np.std(trimmed)) if len(trimmed) > 1 else 0.0
    return med_hz, round(wobble_cents, 2)


@dataclasses.dataclass
class TuningProbeResult:
    instrument_name: str
    preset_name: str
    verified: bool
    verdict: str  # "PASS" | "FAIL"
    octave_offset: int
    mean_fine_tuning_cents: float
    max_abs_fine_tuning_cents: float
    pitch_bend_up_semitones: float | None
    pitch_bend_down_semitones: float | None
    sustain_wobble_cents: float
    note_probes: list[dict[str, Any]]
    issues: list[str]
    recommended_fixes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def audit_rendered_pitch_probes(
    instrument_name: str,
    preset_name: str,
    note_buffers: dict[int, np.ndarray],
    sr: int,
    *,
    bend_up_buffer: tuple[int, np.ndarray] | None = None,
    bend_down_buffer: tuple[int, np.ndarray] | None = None,
    expected_bend_semitones: float = 2.0,
    max_fine_tuning_cents: float = 18.0,
    max_sustain_wobble_cents: float = 22.0,
    allow_octave_offset: bool = False,
) -> TuningProbeResult:
    """Audit rendered audio buffers for probe MIDI notes (+ optional pitch-bend +/-1.0 buffers)."""
    probes: list[dict[str, Any]] = []
    semitone_errs: list[float] = []
    fine_errs: list[float] = []
    wobbles: list[float] = []
    issues: list[str] = []
    fixes: list[str] = []

    for midi_n, buf in sorted(note_buffers.items()):
        arr = np.asarray(buf, dtype=np.float64)
        mono = arr.mean(axis=1) if arr.ndim == 2 else arr
        exp_hz = midi_to_hz(midi_n)
        f0_hz, wobble = _measure_steady_f0(mono, sr, fmin=max(32.0, exp_hz * 0.2), fmax=min(4000.0, exp_hz * 4.5))
        if f0_hz is None:
            probes.append({
                "midi": midi_n,
                "expectedHz": round(exp_hz, 2),
                "measuredHz": None,
                "semitoneError": None,
                "fineCents": None,
                "wobbleCents": 0.0,
            })
            issues.append(f"SILENT_OR_UNPITCHED_NOTE: Could not detect stable F0 for MIDI {midi_n}.")
            continue

        st_err = hz_to_midi(f0_hz) - float(midi_n)
        oct_off = int(round(st_err / 12.0))
        fine_c = (st_err - oct_off * 12.0) * 100.0
        semitone_errs.append(st_err)
        fine_errs.append(fine_c)
        wobbles.append(wobble)
        probes.append({
            "midi": midi_n,
            "expectedHz": round(exp_hz, 2),
            "measuredHz": round(f0_hz, 2),
            "semitoneError": round(st_err, 3),
            "octaveOffset": oct_off,
            "fineCents": round(fine_c, 2),
            "wobbleCents": wobble,
        })

    if not semitone_errs:
        return TuningProbeResult(
            instrument_name=instrument_name,
            preset_name=preset_name,
            verified=False,
            verdict="FAIL",
            octave_offset=0,
            mean_fine_tuning_cents=0.0,
            max_abs_fine_tuning_cents=0.0,
            pitch_bend_up_semitones=None,
            pitch_bend_down_semitones=None,
            sustain_wobble_cents=0.0,
            note_probes=probes,
            issues=issues or ["No valid pitched probe notes detected."],
            recommended_fixes=["Do not use unpitched or silent preset for melodic/harmonic parts."],
        )

    med_oct = int(round(float(np.median(semitone_errs)) / 12.0))
    mean_fine = float(np.mean(fine_errs))
    max_abs_fine = float(np.max(np.abs(fine_errs)))
    max_wobble = float(np.max(wobbles))

    if med_oct != 0 and not allow_octave_offset:
        issues.append(
            f"OCTAVE_OFFSET_DETECTED: Preset sounds {med_oct:+d} octave(s) ({med_oct*12:+d} st) off MIDI pitch."
        )
        fixes.append(f"Transpose MIDI input by {-med_oct * 12:+d} semitones or choose octave-accurate preset.")

    if max_abs_fine > max_fine_tuning_cents:
        issues.append(
            f"FINE_TUNING_OUT_OF_SPEC: Mean fine offset {mean_fine:+.1f} cents, max {max_abs_fine:.1f} cents "
            f"(limit ±{max_fine_tuning_cents:.1f} cents)."
        )
        fixes.append(f"Retune oscillator fine-tune by {-mean_fine:+.1f} cents or reject preset.")

    if max_wobble > max_sustain_wobble_cents:
        issues.append(
            f"EXCESSIVE_DETUNE_OR_MODULATION: Pitch wobble {max_wobble:.1f} cents std during sustain "
            f"(limit {max_sustain_wobble_cents:.1f} cents)."
        )
        fixes.append("Reduce LFO/chorus/detune pitch modulation before production use.")

    # Pitch-bend UP / DOWN range audit
    pb_up_st: float | None = None
    pb_dn_st: float | None = None
    if bend_up_buffer is not None:
        bm_n, buf = bend_up_buffer
        arr = np.asarray(buf, dtype=np.float64)
        mono = arr.mean(axis=1) if arr.ndim == 2 else arr
        base_hz = midi_to_hz(bm_n + med_oct * 12)
        f0_u, _ = _measure_steady_f0(mono, sr, fmin=max(32.0, base_hz * 0.25), fmax=min(6000.0, base_hz * 4.5))
        if f0_u is not None:
            pb_up_st = round(hz_to_midi(f0_u) - (bm_n + med_oct * 12 + mean_fine / 100.0), 2)
            if abs(pb_up_st - expected_bend_semitones) > 0.6:
                issues.append(
                    f"PITCH_BEND_UP_MISMATCH: Full +1.0 pitch bend moved {pb_up_st:+.2f} st "
                    f"(expected +{expected_bend_semitones:.1f} st)."
                )
                fixes.append(f"Set VST Pitch Bend Up Range explicitly to '{int(round(expected_bend_semitones))} semitones'.")

    if bend_down_buffer is not None:
        bm_n, buf = bend_down_buffer
        arr = np.asarray(buf, dtype=np.float64)
        mono = arr.mean(axis=1) if arr.ndim == 2 else arr
        base_hz = midi_to_hz(bm_n + med_oct * 12)
        f0_d, _ = _measure_steady_f0(mono, sr, fmin=24.0, fmax=min(4000.0, base_hz * 2.0))
        if f0_d is not None:
            pb_dn_st = round(hz_to_midi(f0_d) - (bm_n + med_oct * 12 + mean_fine / 100.0), 2)
            if abs(abs(pb_dn_st) - expected_bend_semitones) > 0.6 or pb_dn_st > 0.0:
                issues.append(
                    f"PITCH_BEND_DOWN_MISMATCH: Full -1.0 pitch bend moved {pb_dn_st:+.2f} st "
                    f"(expected -{expected_bend_semitones:.1f} st — catches -24st dive-bomb presets!)."
                )
                fixes.append(f"Set VST Pitch Bend Down Range explicitly to '{int(round(expected_bend_semitones))} semitones'.")

    verified = len(issues) == 0
    return TuningProbeResult(
        instrument_name=instrument_name,
        preset_name=preset_name,
        verified=verified,
        verdict="PASS" if verified else "FAIL",
        octave_offset=med_oct,
        mean_fine_tuning_cents=round(mean_fine, 2),
        max_abs_fine_tuning_cents=round(max_abs_fine, 2),
        pitch_bend_up_semitones=pb_up_st,
        pitch_bend_down_semitones=pb_dn_st,
        sustain_wobble_cents=round(max_wobble, 2),
        note_probes=probes,
        issues=issues,
        recommended_fixes=fixes,
    )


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


def _load_fxp_into_vst3(plugin: Any, fxp_path: Path) -> None:
    raw = fxp_path.read_bytes()
    sub3_idx = raw.find(b"sub3")
    if sub3_idx != -1:
        # Surge XT VST3 JUCE IComponent state wrapper
        payload = raw[sub3_idx:]
        rs = plugin.raw_state
        m = re.search(rb"<IComponent>([^<]+)</IComponent>", rs)
        if m is not None:
            old_dec = _juce_b64_decode(m.group(1).decode("ascii"))
            jp_idx = old_dec.rfind(b"JUCEPrivateData")
            tail = old_dec[jp_idx:] if jp_idx != -1 else b""
            new_dec = payload + b"\x00" * 16 + tail
            new_b64 = _juce_b64_encode(new_dec).encode("ascii")
            new_rs = rs[: m.start(1)] + new_b64 + rs[m.end(1) :]
            xml_start = new_rs.find(b"<?xml")
            if xml_start != -1:
                new_rs = new_rs[:4] + struct.pack("<I", len(new_rs) - xml_start) + new_rs[8:]
            plugin.raw_state = new_rs
            plugin.reset()
            return
    if raw[:4] == b"CcnK" and raw[8:12] == b"FPCh" and len(raw) > 60:
        plugin.raw_state = raw[60:]
    else:
        plugin.raw_state = raw
    plugin.reset()


def probe_vst3_preset_tuning(
    vst3_path: Path | str,
    *,
    fxp_path: Path | str | None = None,
    param_overrides: dict[str, Any] | None = None,
    probe_midi_notes: tuple[int, ...] = (52, 57, 64),
    expected_bend_semitones: float = 2.0,
    sr: int = 48000,
) -> TuningProbeResult:
    """Load an installed VST3 (e.g. Surge XT or Dexed) via `pedalboard`, optionally load an `.fxp`
    patch, render MIDI + pitch-bend test probes, and run the tuning verification gate.
    """
    import mido
    import pedalboard

    vp = Path(vst3_path)
    if not vp.exists():
        raise FileNotFoundError(f"VST3 plugin not found: {vp}")

    plugin = pedalboard.load_plugin(str(vp))
    preset_label = "Default"
    if fxp_path is not None:
        fp = Path(fxp_path)
        preset_label = fp.name
        if fp.is_file():
            _load_fxp_into_vst3(plugin, fp)

    for k, v in (param_overrides or {}).items():
        if hasattr(plugin, k):
            setattr(plugin, k, v)

    def _render_note(midi_n: int, bend_val: int = 0) -> np.ndarray:
        plugin.reset()
        msgs = []
        if bend_val != 0:
            msgs.append((mido.Message("pitchwheel", pitch=bend_val).bytes(), 0.0))
        msgs.append((mido.Message("note_on", note=midi_n, velocity=105).bytes(), 0.02))
        msgs.append((mido.Message("note_off", note=midi_n, velocity=0).bytes(), 0.90))
        if bend_val != 0:
            msgs.append((mido.Message("pitchwheel", pitch=0).bytes(), 0.92))
        out = plugin(msgs, duration=1.05, sample_rate=sr, num_channels=2)
        return out.T.astype(np.float64)  # (N, 2)

    note_bufs = {m: _render_note(m, bend_val=0) for m in probe_midi_notes}
    mid_n = probe_midi_notes[len(probe_midi_notes) // 2]
    up_buf = _render_note(mid_n, bend_val=8191)
    dn_buf = _render_note(mid_n, bend_val=-8192)

    return audit_rendered_pitch_probes(
        instrument_name=vp.stem,
        preset_name=preset_label,
        note_buffers=note_bufs,
        sr=sr,
        bend_up_buffer=(mid_n, up_buf),
        bend_down_buffer=(mid_n, dn_buf),
        expected_bend_semitones=expected_bend_semitones,
    )
