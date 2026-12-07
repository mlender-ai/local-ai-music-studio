"""Phase 07 Gate 1 — Failure Reproduction & Pipeline Integrity Verification Suite.

Verifies BEFORE generating any new music that `engine.production_intelligence`
reliably detects the concrete defects reported on AFTER HOURS v8, v9, and v10
while passing clean approved baseline audio (F2) and respecting Hypothesis invariants.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from hypothesis import given, settings, strategies as st

from engine.production_intelligence import (
    align_segment_pitch_preserving,
    audit_bar_harmonic_context,
    audit_drum_fill_transition,
    audit_rendered_pitch_probes,
    audit_rhythm_layer_compatibility,
    audit_splice_boundaries,
    audit_time_alignment_plan,
    classify_melodic_notes_against_chords,
    classify_percussion_role,
    compare_time_alignment_quality,
    parse_chord_symbol,
    place_section_with_overlap_guard,
    probe_vst3_preset_tuning,
    scan_audio_integrity,
    validate_crossfade_context,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
AH_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
SR = 48000
BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM
BAR_N = int(round(BAR_SEC * SR))
BLOCK4_N = 4 * BAR_N
PICKUP_N = int(round(2.0 * 60.0 / BPM * SR))


def _sine_stereo(freq_hz: float, dur_sec: float, sr: int = SR, amp: float = 0.25) -> np.ndarray:
    t = np.arange(int(round(dur_sec * sr)), dtype=np.float64) / float(sr)
    sig = amp * np.sin(2.0 * math.pi * freq_hz * t)
    return np.stack([sig, sig], axis=1)


def _chord_bar_audio(midi_notes: list[int], dur_sec: float, sr: int = SR, amp: float = 0.14) -> np.ndarray:
    t = np.arange(int(round(dur_sec * sr)), dtype=np.float64) / float(sr)
    sig = np.zeros_like(t)
    for m in midi_notes:
        f = 440.0 * (2.0 ** ((m - 69.0) / 12.0))
        sig += amp * (np.sin(2.0 * math.pi * f * t) + 0.35 * np.sin(4.0 * math.pi * f * t))
    return np.stack([sig, sig], axis=1)


# ---------------------------------------------------------------------------
# 1. Phase 02.1 — Time Alignment & np.interp Detection
# ---------------------------------------------------------------------------
def test_time_alignment_blocks_np_interp_and_over_1pct():
    # Simulate v8_bridge_climax_s2's actual +1.865% block jump!
    walls = [0, BLOCK4_N, 2 * BLOCK4_N, int(round(3 * BLOCK4_N + 0.01865 * BLOCK4_N))]
    rep_lin = audit_time_alignment_plan(walls, BLOCK4_N, method="linear_resample")
    assert rep_lin.verdict == "FAIL"
    assert rep_lin.action == "REJECT_REGENERATE"
    assert not rep_lin.pitch_preserving
    assert rep_lin.blocks_exceeding_limit == 1
    assert rep_lin.max_abs_pitch_cents > 30.0

    # Even with Signalsmith Stretch, >1% without exception must recommend regenerate
    rep_ss = audit_time_alignment_plan(walls, BLOCK4_N, method="signalsmith_stretch", max_stretch_pct=1.0)
    assert rep_ss.verdict == "FAIL"
    assert rep_ss.action == "REJECT_REGENERATE"

    # Within ±1% with Signalsmith Stretch passes cleanly
    walls_ok = [0, int(round(BLOCK4_N * 1.003)), int(round(BLOCK4_N * 2.005))]
    rep_ok = audit_time_alignment_plan(walls_ok, BLOCK4_N, method="signalsmith_stretch", max_stretch_pct=1.0)
    assert rep_ok.verdict == "PASS"
    assert rep_ok.action == "STRETCH_WITH_SIGNALSMITH"


def test_signalsmith_stretch_preserves_pitch_while_np_interp_shifts_pitch():
    # Pure A3 (220 Hz) tone stretched by +2.0% via audited exception vs np.interp
    orig = _sine_stereo(220.0, 2.0, sr=SR)
    target_n = int(round(len(orig) * 1.02))

    # Naive np.interp (v8 _conform_range bug!) shifts pitch ~ -34 cents
    src_grid = np.linspace(0, len(orig) - 1, target_n)
    lin_out = np.stack([np.interp(src_grid, np.arange(len(orig)), orig[:, c]) for c in range(2)], axis=1)
    q_lin = compare_time_alignment_quality(orig, lin_out, SR)
    assert q_lin["pitchShiftCents"] is not None
    assert abs(q_lin["pitchShiftCents"]) > 25.0
    assert not q_lin["passed"]

    # Signalsmith Stretch preserves pitch within a few cents!
    ss_out, meta = align_segment_pitch_preserving(orig, SR, target_n, max_stretch_pct=1.0, allow_exception=True)
    assert len(ss_out) == target_n
    assert meta["method"] == "signalsmith_stretch"
    assert abs(meta["quality"]["pitchShiftCents"]) < 8.0


# ---------------------------------------------------------------------------
# 2. Phase 02.2 — Empty-Timeline Crossfade Blocking & Hypothesis Downbeat Guard
# ---------------------------------------------------------------------------
def test_crossfade_guard_blocks_empty_timeline_and_preserves_beat1():
    empty_tail = np.zeros((2400, 2), dtype=np.float64)
    active_beat1 = _sine_stereo(82.4, 0.05, sr=SR, amp=0.5)
    chk = validate_crossfade_context(empty_tail, active_beat1)
    assert not chk.valid
    assert chk.reason_code == "EMPTY_TIMELINE_CROSSFADE"

    # Build a synthetic timeline where Section 1 stops cleanly at s0 (empty after s0)
    tl_bad = np.zeros((SR * 4, 2), dtype=np.float64)
    tl_good = np.zeros((SR * 4, 2), dtype=np.float64)
    s0 = SR * 2
    sec1 = _sine_stereo(110.0, 2.0, sr=SR, amp=0.3)
    sec2 = _sine_stereo(110.0, 1.5, sr=SR, amp=0.3)
    tl_bad[:s0] = sec1
    tl_good[:s0] = sec1

    # Old buggy v8 crossfade over 55ms into empty zeros
    xf = int(0.055 * SR)
    r = np.linspace(0.0, 1.0, xf)[:, None]
    tl_bad[s0 : s0 + xf] = tl_bad[s0 : s0 + xf] * (1.0 - r) + sec2[:xf] * r
    tl_bad[s0 + xf : s0 + len(sec2)] = sec2[xf:]

    # Fixed guarded placement
    res = place_section_with_overlap_guard(tl_good, sec2, s0, preroll_samples=0, sr=SR)
    assert res["downbeatProtected"]

    aud_bad = audit_splice_boundaries(tl_bad, SR, [s0], reference_downbeat_samples=[SR])
    aud_good = audit_splice_boundaries(tl_good, SR, [s0], reference_downbeat_samples=[SR])
    assert aud_bad["verdict"] == "FAIL"
    assert aud_bad["boundaries"][0]["attackVsPostDb"] < -10.0
    assert aud_good["verdict"] == "PASS"


@given(
    downbeat_ms=st.integers(min_value=400, max_value=1400),
    preroll_ms=st.integers(min_value=0, max_value=80),
    xfade_ms=st.integers(min_value=5, max_value=40),
)
@settings(max_examples=20, deadline=None)
def test_hypothesis_downbeat_never_attenuated_by_crossfade_guard(downbeat_ms: int, preroll_ms: int, xfade_ms: int):
    sr = 16000
    tl = np.zeros((sr * 3, 2), dtype=np.float64)
    s0 = int(downbeat_ms * 1e-3 * sr)
    pre_n = int(preroll_ms * 1e-3 * sr)
    xf_n = int(xfade_ms * 1e-3 * sr)
    tl[:s0] = 0.25
    # Incoming section with full-amplitude downbeat kick at index pre_n
    seg = np.full((pre_n + sr, 2), 0.30, dtype=np.float64)
    place_section_with_overlap_guard(tl, seg, s0, preroll_samples=pre_n, xfade_samples=xf_n, sr=sr)
    # First 15ms right at Beat 1 must retain >= 90% of incoming amplitude!
    beat1_rms = float(np.sqrt(np.mean(tl[s0 : s0 + int(0.015 * sr)] ** 2)))
    assert beat1_rms >= 0.27


# ---------------------------------------------------------------------------
# 3. Phase 02.3 — Duplicate Rhythm Blocking & Fill Muffling/Timbre Guard
# ---------------------------------------------------------------------------
def test_rhythm_collision_distinguishes_shaker_from_full_drum_break():
    t = np.arange(SR * 4, dtype=np.float64) / float(SR)
    rng = np.random.default_rng(42)

    # Synthetic clean 4-on-the-floor kick (65 Hz) + backbeat snare (220 Hz)
    base = np.zeros_like(t)
    beat_sec = 60.0 / BPM
    for b in range(7):
        idx = int(round(b * beat_sec * SR))
        env_k = np.exp(-np.arange(int(0.18 * SR)) / (0.04 * SR))
        tk = np.arange(len(env_k)) / float(SR)
        L = min(len(env_k), len(base) - idx)
        base[idx : idx + L] += 0.65 * env_k[:L] * np.sin(2.0 * math.pi * (55.0 + 45.0 * np.exp(-tk[:L] / 0.02)) * tk[:L])
        if b % 2 == 1:
            base[idx : idx + L] += 0.40 * env_k[:L] * np.sin(2.0 * math.pi * 220.0 * tk[:L])

    # A) Clean high-frequency shaker (>4 kHz, -13 dB below base drums) -> PASS!
    from scipy import signal
    sos_hi = signal.butter(3, 4500.0, btype="highpass", fs=SR, output="sos")
    shaker = signal.sosfilt(sos_hi, rng.normal(0.0, 1.0, len(t)))
    shaker *= (0.5 + 0.5 * np.sin(2.0 * math.pi * (BPM / 60.0 * 2.0) * t))
    shaker *= (0.20 * np.sqrt(np.mean(base**2))) / (np.sqrt(np.mean(shaker**2)) + 1e-12)

    role_sh = classify_percussion_role(shaker, SR)
    assert role_sh.role == "SINGLE_PERCUSSION"
    compat_sh = audit_rhythm_layer_compatibility(base, shaker, SR)
    assert compat_sh["verdict"] == "PASS"

    # B) Competing full drum break shifted by 35ms (flamming!) at -2 dB -> FAIL!
    shift_n = int(0.035 * SR)
    break_loop = np.roll(base, shift_n) * 0.80
    role_br = classify_percussion_role(break_loop, SR)
    assert role_br.role == "FULL_DRUM_BREAK"
    compat_br = audit_rhythm_layer_compatibility(base, break_loop, SR)
    assert compat_br["verdict"] == "FAIL"
    assert not compat_br["autoApplyAllowed"]


def test_drum_fill_audit_catches_v7_band_ducking():
    # 6s steady bass+chord mix, ducked by -12 dB (* 0.25) during 2s..3s fill window
    mix = _chord_bar_audio([40, 52, 55, 59, 62], 6.0, sr=SR)
    mix[2 * SR : 3 * SR] *= 0.25
    rep = audit_drum_fill_transition(mix, SR, 2 * SR, 3 * SR)
    assert rep["verdict"] == "FAIL"
    assert any("BAND_DUCKING" in x or "FILL_ENERGY_DROP" in x for x in rep["issues"])


# ---------------------------------------------------------------------------
# 4. Phase 02.4 — Instrument & VST3 Tuning Gate
# ---------------------------------------------------------------------------
def test_instrument_tuning_catches_detune_octave_and_pb24():
    # Clean in-tune synth (+2/-2st bend) -> PASS
    clean_notes = {m: _sine_stereo(440.0 * 2 ** ((m - 69) / 12.0), 0.7) for m in (52, 57, 64)}
    clean_up = (57, _sine_stereo(440.0 * 2 ** ((59 - 69) / 12.0), 0.7))
    clean_dn = (57, _sine_stereo(440.0 * 2 ** ((55 - 69) / 12.0), 0.7))
    res_ok = audit_rendered_pitch_probes("TestSynth", "CleanLead", clean_notes, SR, bend_up_buffer=clean_up, bend_down_buffer=clean_dn)
    assert res_ok.verified and res_ok.verdict == "PASS"

    # Replicate v9 bugs: Taped Plucks -53 cents + Funky Sine -24st PB down + -12st octave offset
    bad_notes = {m: _sine_stereo(440.0 * 2 ** ((m - 12 - 0.53 - 69) / 12.0), 0.7) for m in (52, 57, 64)}
    bad_dn = (57, _sine_stereo(440.0 * 2 ** ((57 - 12 - 24 - 0.53 - 69) / 12.0), 0.7))
    res_bad = audit_rendered_pitch_probes("SurgeXT", "BuggyPatch", bad_notes, SR, bend_down_buffer=bad_dn)
    assert not res_bad.verified and res_bad.verdict == "FAIL"
    assert res_bad.octave_offset == -1
    assert abs(res_bad.mean_fine_tuning_cents + 53.0) < 5.0
    assert any("PITCH_BEND_DOWN_MISMATCH" in x for x in res_bad.issues)


# ---------------------------------------------------------------------------
# 5. Phase 02.5 — Context-Aware Harmony (A13 C# & B9 D# are Chord Tones!)
# ---------------------------------------------------------------------------
def test_harmonic_context_credits_a13_csharp_and_b9_dsharp_and_classifies_motion():
    a13 = parse_chord_symbol("A13")
    b9 = parse_chord_symbol("B9")
    assert 1 in a13.chord_tones  # C# = pitch class 1
    assert 3 in b9.chord_tones   # D# = pitch class 3

    # Build clean Em9 -> A13 -> Cmaj9 -> B9 audio (4 bars)
    chords = ["Em9", "A13", "Cmaj9", "B9"]
    voicings = [
        [40, 55, 59, 62, 66],  # Em9 (E, G, B, D, F#)
        [45, 55, 61, 64, 66],  # A13 (A, G, C#, E, F#) -> C# is a CHORD TONE!
        [48, 55, 59, 62, 64],  # Cmaj9 (C, G, B, D, E)
        [47, 57, 61, 63, 66],  # B9 (B, A, C#, D#, F#) -> D# is a CHORD TONE!
    ]
    clean_prog = np.concatenate([_chord_bar_audio(v, BAR_SEC) for v in voicings], axis=0)
    rep_clean = audit_bar_harmonic_context(clean_prog, SR, chords, BAR_SEC)
    assert rep_clean["verdict"] == "PASS"
    assert rep_clean["meanChordPlusTensionPct"] > 80.0
    assert rep_clean["meanAvoidClashPct"] < 15.0

    # Now play dissonant F + Bb + G# over Em9 -> MUST FAIL!
    bad_prog = np.concatenate([_chord_bar_audio([53, 56, 58, 61], BAR_SEC) for _ in range(4)], axis=0)
    rep_bad = audit_bar_harmonic_context(bad_prog, SR, chords, BAR_SEC)
    assert rep_bad["verdict"] == "FAIL"

    # Note-level classification: chromatic approach (F -> F#) vs unresolved sustained clash (F)
    notes = [
        {"startSec": 0.0, "endSec": 0.5, "midi": 64},   # E over Em9 -> CHORD_TONE
        {"startSec": 0.5, "endSec": 0.65, "midi": 65},  # brief F -> resolves by semitone to F# -> CHROMATIC_APPROACH!
        {"startSec": 0.65, "endSec": 1.2, "midi": 66},  # F# over Em9 -> CHORD_TONE
        {"startSec": 1.2, "endSec": 2.1, "midi": 58},   # sustained Bb over Em9 -> UNRESOLVED_CLASH!
    ]
    cls = classify_melodic_notes_against_chords(notes, ["Em9"], BAR_SEC)
    roles = [n["harmonicRole"] for n in cls["notes"]]
    assert roles == ["CHORD_TONE", "CHROMATIC_APPROACH", "CHORD_TONE", "UNRESOLVED_CLASH"]


# ---------------------------------------------------------------------------
# 6. Phase 09.1 — Audio Integrity Detector
# ---------------------------------------------------------------------------
def test_audio_integrity_catches_defects_and_passes_clean_audio():
    clean = _chord_bar_audio([40, 52, 55, 59], 4.0, sr=SR, amp=0.12)
    assert scan_audio_integrity(clean, SR)["verdict"] == "PASS"

    # Interior 1.0s silence
    sil = clean.copy()
    sil[int(1.6 * SR) : int(2.7 * SR)] = 0.0
    r_sil = scan_audio_integrity(sil, SR)
    assert r_sil["verdict"] == "FAIL" and any("INTERIOR_SILENCE" in x for x in r_sil["issues"])

    # Hard clipping
    clp = np.clip(clean * 12.0, -1.0, 1.0)
    r_clp = scan_audio_integrity(clp, SR)
    assert r_clp["verdict"] == "FAIL" and any("CLIPPING" in x for x in r_clp["issues"])

    # Stereo phase inversion
    inv = np.stack([clean[:, 0], -clean[:, 0]], axis=1)
    r_inv = scan_audio_integrity(inv, SR)
    assert r_inv["verdict"] == "FAIL" and any("STEREO_PHASE_INVERSION" in x for x in r_inv["issues"])

    # Frame repeat stutter (identical 250ms loop)
    stut = clean.copy()
    blk = SR // 4
    stut[SR + blk : SR + 2 * blk] = stut[SR : SR + blk]
    r_stut = scan_audio_integrity(stut, SR)
    assert r_stut["verdict"] == "FAIL" and any("FRAME_REPETITION" in x for x in r_stut["issues"])


# ---------------------------------------------------------------------------
# 7. REAL-AUDIO GATE 1 REPRODUCTION ON AFTER HOURS F2, v8, v9, v10
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not (AH_DIR / "03_Approved_Core_Groove.wav").is_file(), reason="Local AFTER HOURS exports absent")
def test_gate1_real_f2_approved_baseline_passes():
    f2_path = AH_DIR / "03_Approved_Core_Groove.wav"
    f2, sr = sf.read(str(f2_path), dtype="float64", always_2d=True)
    integ = scan_audio_integrity(f2, sr)
    assert integ["verdict"] == "PASS", f"Approved F2 failed integrity: {integ['issues']}"

    harm = audit_bar_harmonic_context(
        f2, sr, ["Em9", "A13", "Cmaj9", "B9"], BAR_SEC,
        start_offset_sec=0.10 + 4 * BAR_SEC, max_bars=12, is_full_mix=True,
    )
    assert harm["verdict"] == "PASS", f"Approved F2 failed context-aware harmony: {harm['issues']} | worst={harm['worstBars'][:3]}"
    assert harm["meanChordPlusTensionPct"] >= 78.0


@pytest.mark.skipif(not (AH_DIR / "08e_Instrumental_VocalReady_Bed.wav").is_file(), reason="Local v8 export absent")
def test_gate1_real_v8_defects_detected():
    # 1) Empty-timeline crossfade downbeat cuts at all 7 v8 splice boundaries!
    v8_bed, sr = sf.read(str(AH_DIR / "08e_Instrumental_VocalReady_Bed.wav"), dtype="float64", always_2d=True)
    splice_bars = [32, 44, 52, 60, 64, 68, 76]
    nat_bars = [12, 16, 20, 24, 28]
    aud = audit_splice_boundaries(
        v8_bed,
        sr,
        [PICKUP_N + b * BAR_N for b in splice_bars],
        reference_downbeat_samples=[PICKUP_N + b * BAR_N for b in nat_bars],
    )
    assert aud["verdict"] == "FAIL"
    assert aud["failingBoundaryCount"] >= 6, f"Expected v8 empty-timeline dips at splice boundaries, got: {aud}"

    # 2) Bright external drum-fill timbre jump on v8 master (into bar 32 & bar 68)
    v8_m, _ = sf.read(str(AH_DIR / "08d_AFTER_HOURS_F2_With_Dreamy_Vocal_Master.wav"), dtype="float64", always_2d=True)
    f_end = PICKUP_N + 68 * BAR_N
    f_rep = audit_drum_fill_transition(v8_m, sr, f_end - PICKUP_N, f_end)
    assert f_rep["verdict"] == "FAIL"
    assert any("FILL_TIMBRE_MISMATCH" in x for x in f_rep["issues"])

    # 3) _conform_range() np.interp + >1% speed warp on v8_bridge_climax_s2!
    clx_drm_p = AH_DIR / "work/step11_v8_release/v8_bridge_climax_s2/stems/aligned_48k/drums.wav"
    if clx_drm_p.is_file():
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from scripts.production.phase062_after_hours_step8_dreamy_vocals import _detect_all_4bar_walls
        clx_drm, _ = sf.read(str(clx_drm_p), dtype="float64", always_2d=True)
        walls = _detect_all_4bar_walls(clx_drm)
        t_rep = audit_time_alignment_plan(walls, BLOCK4_N, method="linear_resample", max_stretch_pct=1.0)
        assert t_rep.verdict == "FAIL"
        assert t_rep.blocks_exceeding_limit >= 1
        assert t_rep.max_abs_pitch_cents > 25.0


@pytest.mark.skipif(not (AH_DIR / "stems_final_v9_instrumental").is_dir(), reason="Local v9 stems absent")
def test_gate1_real_v9_catastrophic_defects_detected():
    v9_dir = AH_DIR / "stems_final_v9_instrumental"
    drm, sr = sf.read(str(v9_dir / "01_Drums_LinnDrum_RealStudioFills.wav"), dtype="float64", always_2d=True)
    perc, _ = sf.read(str(v9_dir / "04_Studio_Percussion_WindChimes.wav"), dtype="float64", always_2d=True)
    s0, s1 = PICKUP_N + 12 * BAR_N, PICKUP_N + 28 * BAR_N

    # 1) v9 percussion ate F2 drums (snare band +4.46 dB louder, full level -3.81 dB!)
    r_rep = audit_rhythm_layer_compatibility(drm[s0:s1], perc[s0:s1], sr)
    assert r_rep["verdict"] == "FAIL"
    assert not r_rep["autoApplyAllowed"]
    assert any("SNARE_BAND_MASKING" in x or "BEAT_MASKING_OVERLOUD" in x for x in r_rep["issues"])

    # 2) Raw v9 Apple Loops guitar clashed heavily even under chord-aware harmony!
    gtr, _ = sf.read(str(v9_dir / "03_Sticky_Wah_Funk_Guitars.wav"), dtype="float64", always_2d=True)
    h_gtr = audit_bar_harmonic_context(gtr, sr, ["Em9", "A13", "Cmaj9", "B9"], BAR_SEC, start_offset_sec=PICKUP_N / SR + 12 * BAR_SEC, max_bars=16)
    assert h_gtr["verdict"] == "FAIL", f"Expected v9 Apple-loop guitar dissonance to FAIL, got {h_gtr}"


@pytest.mark.skipif(not (AH_DIR / "stems_final_v10_instrumental").is_dir(), reason="Local v10 stems absent")
def test_gate1_real_v10_fixed_perc_and_reverb_bleed_diagnosis():
    v10_dir = AH_DIR / "stems_final_v10_instrumental"
    drm, sr = sf.read(str(v10_dir / "01_Drums_F2_Clean_StudioFills.wav"), dtype="float64", always_2d=True)
    perc, _ = sf.read(str(v10_dir / "04_Surgical_Studio_Percussion.wav"), dtype="float64", always_2d=True)
    s0, s1 = PICKUP_N + 12 * BAR_N, PICKUP_N + 28 * BAR_N

    # 1) v10 surgical one-shot perc DOES pass rhythm collision (proving detector isn't over-blocking!)
    r_rep = audit_rhythm_layer_compatibility(drm[s0:s1], perc[s0:s1], sr)
    assert r_rep["verdict"] == "PASS", f"v10 clean perc should pass rhythm gate, got {r_rep['issues']}"

    # 2) v10 Vintage Strat guitar passes chord-aware harmony much better once A13 C# & B9 D# are credited!
    gtr, _ = sf.read(str(v10_dir / "03_VintageStrat_MutronWah_Guitars.wav"), dtype="float64", always_2d=True)
    h_gtr = audit_bar_harmonic_context(gtr, sr, ["Em9", "A13", "Cmaj9", "B9"], BAR_SEC, start_offset_sec=PICKUP_N / SR + 12 * BAR_SEC, max_bars=16)
    assert h_gtr["meanAvoidClashPct"] < 18.0

    # 3) v10 Brass/Pads B9->Em9 reverb bleed detected on bar 28/40/52!
    brass, _ = sf.read(str(v10_dir / "06_Analog_80sBrass_Juno60_Pads.wav"), dtype="float64", always_2d=True)
    h_br = audit_bar_harmonic_context(brass, sr, ["Em9", "A13", "Cmaj9", "B9"], BAR_SEC, start_offset_sec=PICKUP_N / SR + 24 * BAR_SEC, max_bars=32)
    assert h_br["reverbBleedBarCount"] >= 2 or h_br["unresolvedClashBarCount"] >= 2


@pytest.mark.skipif(
    not (
        Path.home().joinpath("Library/Audio/Plug-Ins/VST3/Surge XT.vst3").exists()
        and Path("/tmp/synth_dl/surge_repo/resources/data/patches_3rdparty/A.Liv/Plucks/Taped Plucks.fxp").is_file()
    ),
    reason="Local Surge XT or 3rd-party patches absent",
)
def test_gate1_real_surge_xt_v9_tuning_defects_caught():
    vst3 = Path.home() / "Library/Audio/Plug-Ins/VST3/Surge XT.vst3"
    root = Path("/tmp/synth_dl/surge_repo/resources/data")

    # 1) Warm One.fxp: -12st octave offset AND -24st pitch-bend down dive-bomb!
    warm_matches = list(root.rglob("Warm One.fxp"))
    if warm_matches:
        res_warm = probe_vst3_preset_tuning(vst3, fxp_path=warm_matches[0], probe_midi_notes=(60, 64), expected_bend_semitones=2.0)
        assert not res_warm.verified
        assert res_warm.octave_offset == -1
        assert any("PITCH_BEND_DOWN_MISMATCH" in x for x in res_warm.issues)

    # 2) Taped Plucks.fxp: fine-tuning detune & tape pitch wobble!
    res_dt = probe_vst3_preset_tuning(
        vst3,
        fxp_path=root / "patches_3rdparty/A.Liv/Plucks/Taped Plucks.fxp",
        probe_midi_notes=(57, 64),
        expected_bend_semitones=2.0,
    )
    assert not res_dt.verified
    assert any("FINE_TUNING" in x for x in res_dt.issues)

    # 3) Clean in-tune patch (Funky Sine.fxp) passes verification!
    clean_p = root / "patches_3rdparty/Cybersoda/Leads/Funky Sine.fxp"
    if clean_p.is_file():
        res_clean = probe_vst3_preset_tuning(vst3, fxp_path=clean_p, probe_midi_notes=(60, 64), expected_bend_semitones=2.0)
        assert res_clean.verified and res_clean.verdict == "PASS"
