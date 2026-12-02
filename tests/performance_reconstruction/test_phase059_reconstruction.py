"""Unit tests for Phase 05.9 High-Fidelity Performance Reconstruction & Development Engine."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from engine.performance_reconstruction.developer import develop_drum_performance, develop_guitar_performance
from engine.performance_reconstruction.extractor import extract_drum_performance, extract_guitar_performance
from engine.performance_reconstruction.nam_processor import NamWaveNetAmp, apply_cabinet_ir
from engine.performance_reconstruction.schema import (
    DrumHitEvent,
    DrumPerformanceIR,
    GroovePocketProfile,
    GuitarNoteEvent,
    GuitarPerformanceIR,
    PitchBendPoint,
    VibratoProfile,
)


def _make_mock_guitar_ir() -> GuitarPerformanceIR:
    beats = [round(i * 0.6667, 4) for i in range(33)]
    notes = []
    for bar in range(8):
        for b in range(4):
            t0 = (bar * 4 + b) * 0.6667
            notes.append(
                GuitarNoteEvent(
                    note_id=f"n_{bar}_{b}",
                    onset_sec=round(t0, 4),
                    offset_sec=round(t0 + 0.35, 4),
                    duration_sec=0.35,
                    midi_pitch=55 + (b % 3) * 2,
                    pitch_hz=196.0,
                    velocity=0.82 if b in (0, 2) else 0.48,
                    peak_dbfs=-9.0,
                    accent_score=1.25 if b in (0, 2) else 0.7,
                    microtiming_ms=6.5,
                    picking_attack_ms=11.0,
                    muting_score=0.2,
                    is_palm_muted=False,
                    pitch_bend_curve=[PitchBendPoint(0.0, 0.0), PitchBendPoint(0.2, 45.0)],
                    vibrato=VibratoProfile(rate_hz=5.4, depth_cents=28.0, onset_delay_sec=0.08, detected=True),
                    bar_index=bar,
                    beat_position=float(b),
                )
            )
    return GuitarPerformanceIR(
        source_wav="mock.wav",
        sample_rate=48000,
        duration_sec=21.333,
        bpm=90.0,
        key_estimate="G major",
        bars=8,
        beat_times_sec=beats,
        notes=notes,
        phrases=[],
        riff_motif_bars=[[0, 1], [2, 3]],
    )


def test_develop_guitar_preserves_anchor_and_applies_musical_evolution() -> None:
    ir = _make_mock_guitar_ir()
    dev, ops = develop_guitar_performance(ir)
    assert ops["bars_1_2_anchor_preserved"] == 8
    assert ops["bars_3_4_rhythmic_anticipation_and_accents"] > 0
    assert ops["bar_6_phrase_turnaround_replaced"] > 0
    assert ops["bars_7_8_chord_aware_double_stops_added"] > 0
    assert ops["bars_7_8_bends_and_vibrato_enhanced"] > 0
    assert len(dev.notes) > 0


def test_develop_drums_adds_bar4_and_bar8_fills_preserving_pocket() -> None:
    beats = [round(i * 0.6667, 4) for i in range(33)]
    hits = [
        DrumHitEvent(
            hit_id=f"h_{i}",
            drum_class="snare" if i % 2 else "kick",
            onset_sec=beats[i],
            velocity=0.85,
            peak_dbfs=-6.0,
            is_ghost_note=False,
            microtiming_ms=7.5,
            bar_index=i // 4,
            beat_position=float(i % 4),
        )
        for i in range(32)
    ]
    ir = DrumPerformanceIR(
        source_wav="mock_drums.wav",
        sample_rate=48000,
        duration_sec=21.333,
        bpm=90.0,
        bars=8,
        beat_times_sec=beats,
        hits=hits,
        groove_pocket=GroovePocketProfile(
            bpm=90.0,
            snare_mean_layback_ms=7.5,
            snare_timing_std_ms=3.0,
            kick_mean_offset_ms=1.2,
            kick_timing_std_ms=2.1,
            ghost_note_count=0,
            fill_in_bars=[],
        ),
    )
    dev, ops = develop_drum_performance(ir)
    assert ops["drum_fill_hits_added"] == 8
    assert ops["groove_pocket_preserved"] is True
    assert any(h.is_fill_in and h.drum_class == "tom" for h in dev.hits)


def test_nam_wavenet_deserialization_and_cabinet_ir() -> None:
    nam_path = Path("/Users/cocteau/.gemini/antigravity/scratch/nam_models/wavenet_a1_standard.nam")
    if not nam_path.exists():
        return
    amp = NamWaveNetAmp.from_file(nam_path)
    t = np.linspace(0.0, 0.25, 12000, endpoint=False, dtype=np.float32)
    di = 0.25 * np.sin(2.0 * np.pi * 196.0 * t).astype(np.float32)
    amp_out = amp.process_mono(di, input_gain_db=3.0)
    assert amp_out.shape == di.shape
    assert float(np.sqrt(np.mean(amp_out**2))) > 0.01
    cab = apply_cabinet_ir(amp_out, sr=48000)
    assert cab.shape == (12000, 2)
    assert float(np.max(np.abs(cab))) <= 0.99


def test_extractors_on_synthetic_audio(tmp_path: Path) -> None:
    sr = 48000
    dur = 3.0
    t = np.linspace(0.0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
    # Create clean 3-note guitar-like harmonic tone + 4 drum impulses
    g_sig = np.zeros_like(t)
    for k, freq in enumerate((196.0, 220.0, 246.94)):
        s0, s1 = int((k * 0.9 + 0.1) * sr), int((k * 0.9 + 0.7) * sr)
        tt = t[s0:s1] - t[s0]
        g_sig[s0:s1] = 0.35 * np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 2.0)
    g_path = tmp_path / "g.wav"
    sf.write(str(g_path), np.stack([g_sig, g_sig], axis=1), sr, subtype="PCM_24")

    d_sig = np.zeros_like(t)
    for k in range(6):
        s0 = int((k * 0.5 + 0.05) * sr)
        tt = np.arange(2400, dtype=np.float32) / sr
        d_sig[s0 : s0 + 2400] += 0.6 * np.sin(2 * np.pi * 75.0 * tt) * np.exp(-tt * 25.0)
    d_path = tmp_path / "d.wav"
    sf.write(str(d_path), np.stack([d_sig, d_sig], axis=1), sr, subtype="PCM_24")

    g_ir = extract_guitar_performance(g_path, bpm_hint=90.0)
    assert g_ir.duration_sec == 3.0
    assert "DIRECTLY_EXTRACTED" in g_ir.extractability_audit
    assert "UNEXTRACTABLE_FROM_SEPARATED_AUDIO" in g_ir.extractability_audit

    d_ir = extract_drum_performance(d_path, bpm_hint=120.0)
    assert d_ir.duration_sec == 3.0
    assert len(d_ir.hits) >= 1
