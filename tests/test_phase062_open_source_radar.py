"""Phase 06.2 Sections 7.2 & 7.3 — Open Source Radar Integration Tests (mir_eval & Signalsmith Stretch)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import soundfile as sf

from engine.dsp.signalsmith_stretch import probe_signalsmith_stretch, stretch_wav_offline
from engine.intelligence.mir_eval_validator import (
    evaluate_beats,
    evaluate_chords,
    evaluate_melody,
    to_harte_chord,
)


def test_mir_eval_beat_and_chord_evaluation_with_negative_controls():
    """Verify mir_eval catches beat doubling/dropping, chord order scrambling, and timestamp offsets."""
    # 122 BPM disco house 4-on-the-floor beat grid over 16 beats (4 bars)
    bpm = 122.0
    beat_sec = 60.0 / bpm
    ref_beats = np.arange(0, 32) * beat_sec

    # Exact match scores 1.0
    perfect = evaluate_beats(ref_beats, ref_beats + 0.004)
    assert perfect["fMeasure"] == 1.0
    assert perfect["cmlt"] == 1.0

    # Negative control 1: half-time (drops every other beat) must drop CMLt sharply
    half_time = evaluate_beats(ref_beats, ref_beats[::2])
    assert half_time["cmlt"] < 0.1
    assert half_time["fMeasure"] < 0.75

    # Negative control 2: double-time (inserts spurious off-beats) must drop F1 and CMLt
    double_beats = np.arange(0, 64) * (beat_sec / 2.0)
    double_time = evaluate_beats(ref_beats, double_beats)
    assert double_time["cmlt"] < 0.1
    assert double_time["fMeasure"] < 0.75

    # Negative control 3: shifted off-beat by 1/2 beat must fail F1
    off_beat = evaluate_beats(ref_beats, ref_beats + beat_sec * 0.5)
    assert off_beat["fMeasure"] == 0.0

    # Disco house chord timeline: Am9 -> D9 -> Fmaj7 -> G13 (1 bar each @ 122 BPM)
    bar_sec = 4.0 * beat_sec
    ref_iv = [(i * bar_sec, (i + 1) * bar_sec) for i in range(4)]
    ref_lbls = ["Am9", "D9", "Fmaj7", "G13"]

    # Verify Harte conversion for jazz-funk tensions
    for sym in ("Am9", "D9", "Fmaj7", "G13", "Dm7b5", "Ebaug", "Dbdim"):
        harte, ok = to_harte_chord(sym)
        assert ok is True, f"Expected Harte support for {sym}, got {harte}"

    perfect_ch = evaluate_chords(ref_iv, ref_lbls, ref_iv, ref_lbls)
    assert perfect_ch["root"] == 1.0
    assert perfect_ch["sevenths"] == 1.0
    assert perfect_ch["unsupportedSymbols"] == []

    # Negative control 4: same chord SET in scrambled ORDER must collapse duration-weighted accuracy!
    scrambled_ch = evaluate_chords(ref_iv, ref_lbls, ref_iv, ["G13", "Fmaj7", "D9", "Am9"])
    assert scrambled_ch["root"] == 0.0
    assert scrambled_ch["majmin"] == 0.0

    # Negative control 5: melody pitch accuracy drops when transposed off-key
    times = np.linspace(0.0, 4.0, 41)
    freqs = np.full_like(times, 440.0)
    mel_ok = evaluate_melody(times, freqs, times, freqs * 1.005)
    mel_bad = evaluate_melody(times, freqs, times, freqs * 1.25)
    assert mel_ok["rawPitchAccuracy"] == 1.0
    assert mel_bad["rawPitchAccuracy"] == 0.0


def test_signalsmith_stretch_apple_silicon_micro_tempo_and_pitch_qa(tmp_path: Path):
    """Verify native arm64 Signalsmith Stretch binary on 1-3% micro-tempo alignment & +/-2st pitch shift."""
    probe = probe_signalsmith_stretch()
    assert probe["available"] is True
    assert probe["version"] == "1.3.2"

    # Synthesize a 4-bar 122 BPM stereo disco-groove fixture (kick pulses + bass + Rhodes chord)
    sr = 48000
    beat_sec = 60.0 / 122.0
    dur = 8.0 * beat_sec  # 2 bars
    n = int(round(dur * sr))
    t = np.arange(n, dtype=np.float64) / sr
    # 4-on-the-floor kick envelope + Am9 chord tones (A2, C4, E4, G4, B4)
    kick_env = np.zeros(n, dtype=np.float64)
    for b in range(8):
        pos = int(round(b * beat_sec * sr))
        klen = min(int(0.12 * sr), n - pos)
        kt = np.arange(klen) / sr
        kick_env[pos : pos + klen] += 0.45 * np.exp(-kt * 28.0) * np.sin(2 * math.pi * (55.0 + 70.0 * np.exp(-kt * 45.0)) * kt)
    chord_l = 0.12 * (np.sin(2 * math.pi * 110 * t) + np.sin(2 * math.pi * 261.63 * t) + np.sin(2 * math.pi * 329.63 * t))
    chord_r = 0.12 * (np.sin(2 * math.pi * 110 * t) + np.sin(2 * math.pi * 392.0 * t) + np.sin(2 * math.pi * 493.88 * t))
    stereo = np.stack([kick_env + chord_l, kick_env + chord_r], axis=1)

    in_wav = tmp_path / "disco_loop_122bpm.wav"
    sf.write(in_wav, stereo, sr, format="WAV", subtype="PCM_24")

    # 1. Micro-tempo correction: +2.0% slower (time_factor=1.02)
    out_micro = tmp_path / "disco_loop_micro_102.wav"
    r_micro = stretch_wav_offline(in_wav, out_micro, time_factor=1.02, semitones=0.0)
    assert r_micro.original_unchanged is True
    assert r_micro.qa_passed is True
    assert r_micro.duration_error_ms < 2.0
    assert abs(r_micro.rms_delta_db) < 1.0
    assert r_micro.clipping_samples == 0

    # 2. Pitch shift +2 semitones at identical length
    out_pitch = tmp_path / "disco_loop_plus2st.wav"
    r_pitch = stretch_wav_offline(in_wav, out_pitch, time_factor=1.0, semitones=2.0)
    assert r_pitch.original_unchanged is True
    assert r_pitch.qa_passed is True
    assert r_pitch.duration_error_ms < 2.0
