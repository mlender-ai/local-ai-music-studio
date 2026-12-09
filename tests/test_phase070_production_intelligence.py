"""Phase 07 — Unit & Property Tests for Phases 03-09 Common Production Intelligence Modules."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from hypothesis import given, settings, strategies as st

from engine.production_intelligence import (
    CompositionPlan,
    MotifDevelopmentStep,
    ReferenceFeatureMap,
    ReferenceSourceContribution,
    RevisionHistoryLedger,
    RevisionRequest,
    SectionArrangement,
    analyze_reference_audio_v2,
    audit_audio_dynamic_arc,
    audit_composition_variation,
    audit_instrumental_session_pocket,
    audit_vocal_melodic_contour,
    check_yue2_audio_conditioning_capability,
    compare_parent_vs_candidate,
    compile_yue2_abc_and_lyrics,
    describe_vocal_asset_honesty,
    enforce_change_budget,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
    preserve_parent_prefix_sample_exact,
    probe_yue2_runtime_limits,
    validate_vocal_lyric_spacing,
    validate_yue2_style_prompt,
)

SR = 48000


def _chord_audio(midi_notes: list[int], dur_sec: float, sr: int = SR, amp: float = 0.14) -> np.ndarray:
    t = np.arange(int(round(dur_sec * sr)), dtype=np.float64) / float(sr)
    sig = np.zeros_like(t)
    for m in midi_notes:
        f = 440.0 * (2.0 ** ((m - 69.0) / 12.0))
        sig += amp * np.sin(2.0 * math.pi * f * t)
    return np.stack([sig, sig], axis=1)


# ---------------------------------------------------------------------------
# Phase 03 — Reference Intelligence V2 Guards
# ---------------------------------------------------------------------------
def test_reference_v2_refuses_url_only_inaccessible_audio():
    res = analyze_reference_audio_v2(
        reference_id="ref_missing",
        title="Unavailable Song",
        source_url="https://example.com/watch?v=123",
        audio_path=None,
    )
    assert res["status"] == "AUDIO_INACCESSIBLE"
    assert res["analysisComplete"] is False
    assert res["provenance"]["measured"] is None


def test_reference_feature_map_separates_conflicting_sources_per_section():
    fmap = ReferenceFeatureMap(
        project_name="DemoTrack",
        target_bpm=108.0,
        target_key="E minor",
        chord_progression=["Em9", "A13", "Cmaj9", "B9"],
        sources=[
            ReferenceSourceContribution("core", "Core", "core_identity", ["tight groove"], [], ["ALL"], priority=1),
            ReferenceSourceContribution("ref_solo", "SoloRef", "solo", ["punchy synth lead"], ["violin"], ["Instrumental Solo"], priority=2),
            ReferenceSourceContribution("ref_voc", "VocRef", "vocal", ["relaxed male vocal"], ["crowded rap"], ["Verse"], priority=2),
        ],
        conflict_resolution_rules=["Never overlap synth lead over verse vocal."],
    )
    verse_p = fmap.compile_section_prompt("Verse", base_genre_tags="boogie funk", vocal_mode="smooth male vocal")
    solo_p = fmap.compile_section_prompt("Instrumental Solo", base_genre_tags="boogie funk", vocal_mode="instrumental")
    assert "relaxed male vocal" in verse_p["styleTags"]
    assert "punchy synth lead" not in verse_p["styleTags"]
    assert "punchy synth lead" in solo_p["styleTags"]
    assert "relaxed male vocal" not in solo_p["styleTags"]


def test_yue2_audio_conditioning_honesty_check(tmp_path: Path):
    # Directory containing only backbone + VAE must report externalWavAudioPromptConditioning == False
    (tmp_path / "YuE2-3B-Q8_0.gguf").write_bytes(b"stub")
    (tmp_path / "YuE2-Vae-F32.gguf").write_bytes(b"stub")
    cap = check_yue2_audio_conditioning_capability(tmp_path)
    assert cap["textAndStyleConditioning"] is True
    assert cap["symbolicAbcScoreConditioning"] is True
    assert cap["nativeSemanticTokenContinuation"] is True
    assert cap["externalWavAudioPromptConditioning"] is False


# ---------------------------------------------------------------------------
# Phase 04 & 06 — Composition Plan & 80-Bar Timing Math
# ---------------------------------------------------------------------------
def test_composition_plan_80_bars_at_108bpm_equals_177_778s():
    ch = ["Em9", "A13", "Cmaj9", "B9"]
    br = ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    sections = [
        SectionArrangement("Intro", "Intro", 1, 8, ch, "drums+bass", ["guitar", "rhodes"], ["lead_synth"], 0.45, False),
        SectionArrangement("Verse 1", "Verse", 9, 16, ch, "male_vocal", ["drums", "bass", "guitar"], ["lead_synth"], 0.60, True, ["Late at night", "Just you and me"]),
        SectionArrangement("Chorus 1", "Chorus", 17, 24, ch, "male_vocal", ["drums", "bass", "keys", "guitar"], [], 0.80, True, ["After hours", "Stay with me"]),
        SectionArrangement("Post-Chorus", "Post-Chorus", 25, 32, ch, "guitar+synth", ["drums", "bass"], [], 0.72, False),
        SectionArrangement("Verse 2", "Verse", 33, 44, ch, "male_vocal", ["drums", "bass", "guitar", "perc"], ["lead_synth"], 0.68, True, ["City lights", "Take my hand"]),
        SectionArrangement("Chorus 2", "Chorus", 45, 52, ch, "male_vocal", ["drums", "bass", "keys", "harmony"], [], 0.85, True, ["After hours", "Night and day"]),
        SectionArrangement("Bridge", "Bridge", 53, 60, br, "male_vocal+rhodes", ["bass", "light_drums"], ["brass"], 0.52, True, ["Time stands still"]),
        SectionArrangement("Solo", "Instrumental Solo", 61, 68, ch, "analog_synth_lead", ["drums", "bass", "rhodes", "guitar"], ["lead_vocal"], 0.88, False),
        SectionArrangement("Final Chorus", "Final Chorus", 69, 76, ch, "male_vocal+harmonies", ["full_band"], [], 0.96, True, ["After hours!!"]),
        SectionArrangement("Outro", "Outro", 77, 80, ch, "rhodes+bass", ["drums"], [], 0.40, False),
    ]
    plan = CompositionPlan(
        title="Test80",
        bpm=108.0,
        key="E minor",
        meter="4/4",
        signature_hook="After hours hook",
        main_motif_notes=["E", "G", "B", "A"],
        bassline_identity="Syncopated E-A-C-B analog sub",
        core_chord_cycle=ch,
        rhythmic_identity="108 BPM pocket",
        tension_release_arc="Intro -> Build -> Bridge drop -> Solo -> Climax -> Outro",
        motif_developments=[MotifDevelopmentStep("Verse 2", "call_and_response", "Guitar answers vocal phrases")],
        sections=sections,
        pickup_beats=2.0,
        tail_sec=3.2,
    )
    assert plan.total_bars == 80
    assert abs(plan.expected_music_duration_sec - 177.778) < 0.01
    compiled = compile_yue2_abc_and_lyrics(plan, two_voice_native=True)
    assert compiled["plannedBars"] == 80
    assert '"Em7"' in compiled["abc"] and '"Am7"' in compiled["abc"]
    assert "V: Vocal" in compiled["abc"] and "V: Ins" in compiled["abc"]


# ---------------------------------------------------------------------------
# Phase 05 — Runtime Probe & Hypothesis Sample-Exact Prefix Protection
# ---------------------------------------------------------------------------
def test_probe_yue2_runtime_limits_reports_24576_context():
    info = probe_yue2_runtime_limits()
    assert info["compiledLimits"]["arContextTokens"] == 24576
    assert info["compiledLimits"]["semanticMaxDurationSec"] == 360.0


@given(
    prefix_sec=st.floats(min_value=1.0, max_value=2.0),
    fade_ms=st.integers(min_value=10, max_value=60),
)
@settings(max_examples=12, deadline=None)
def test_hypothesis_continuation_prefix_preserved_sample_exact(tmp_path_factory, prefix_sec: float, fade_ms: int):
    sr = 16000
    d = tmp_path_factory.mktemp("pref")
    parent_p = d / "parent.wav"
    cont_p = d / "continued.wav"
    out_p = d / "out.wav"

    parent_arr = _chord_audio([52, 55, 59], 2.5, sr=sr, amp=0.2)
    cont_arr = _chord_audio([52, 55, 59], 4.0, sr=sr, amp=0.18)
    sf.write(parent_p, parent_arr.astype(np.float32), sr, subtype="FLOAT")
    sf.write(cont_p, cont_arr.astype(np.float32), sr, subtype="FLOAT")

    res = preserve_parent_prefix_sample_exact(
        parent_p, cont_p, out_p, prefix_sec=prefix_sec, fade_samples=int(fade_ms * 1e-3 * sr)
    )
    assert res["parentShaUnchanged"] is True
    assert res["prefixPcmExact"] is True
    assert res["maxPrefixDiff"] <= 1e-6


# ---------------------------------------------------------------------------
# Phase 07 — Vocal Intelligence & Honesty
# ---------------------------------------------------------------------------
def test_vocal_spacing_and_compatibility_gate_and_honest_manifest():
    sp_ok = validate_vocal_lyric_spacing(["Late at night", "Just you and me", "Feel the groove", "So endlessly"], num_bars=8, style_profile="relaxed")
    assert sp_ok["verdict"] == "PASS"

    crowded = validate_vocal_lyric_spacing(
        ["Running super quickly through the boulevard tonight every single syllable packed tightly without a single pause"] * 4,
        num_bars=4,
        style_profile="relaxed",
    )
    assert crowded["verdict"] == "FAIL"

    # Vocal singing E4 (329.6 Hz) over Em9 -> PASS; singing F4 (349.2 Hz) over Em9 -> FAIL!
    bar_sec = 4.0 * 60.0 / 108.0
    backing = _chord_audio([40, 55, 59, 62], bar_sec * 2)
    voc_ok = _chord_audio([64], bar_sec * 2, amp=0.18)
    voc_bad = _chord_audio([65], bar_sec * 2, amp=0.18)  # F4 avoid tone on Em9!
    g_ok = evaluate_vocal_compatibility_gate(voc_ok, backing, SR, bar_chords=["Em9", "Em9"], bpm=108.0)
    g_bad = evaluate_vocal_compatibility_gate(voc_bad, backing, SR, bar_chords=["Em9", "Em9"], bpm=108.0)
    assert g_ok["verdict"] == "PASS"
    assert g_bad["verdict"] == "FAIL"

    man = describe_vocal_asset_honesty(native_full_mix="mix.wav", separated_vocal="demucs_voc.wav")
    assert man["vocalDrynessStatus"] == "SEPARATED_FROM_FULL_MIX_NOT_TRUE_DRY"


# ---------------------------------------------------------------------------
# Phase 08 & 09 — Revision Budget, Rollback & Quality Gate V2 Unverified Rule
# ---------------------------------------------------------------------------
def test_revision_budget_dual_condition_and_rollback_ledger(tmp_path: Path):
    req_multi = RevisionRequest(
        request_id="rev_bad",
        parent_version_id="v1",
        raw_user_feedback="Change guitar, drums, vocal, and harmony all at once",
        liked_elements=["tempo"],
        requested_changes=["everything"],
        must_preserve=["key"],
        target_section="ALL",
        target_variables=["guitar_texture", "drum_fill", "vocal_phrasing"],
        change_method="shotgun",
    )
    assert not enforce_change_budget(req_multi, max_variables=1)["allowed"]

    req_one = RevisionRequest(
        request_id="rev_ok",
        parent_version_id="v1",
        raw_user_feedback="Make solo stronger",
        liked_elements=["F2 groove", "bassline"],
        requested_changes=["stronger synth solo attack"],
        must_preserve=["drums", "bass", "vocal"],
        target_section="Solo",
        target_variables=["solo_expression"],
        change_method="native_continuation",
    )
    assert enforce_change_budget(req_one, max_variables=1)["allowed"]

    p_wav = tmp_path / "parent.wav"
    c_wav = tmp_path / "cand.wav"
    arr = _chord_audio([40, 55, 59, 62], 3.0, sr=SR, amp=0.14)
    sf.write(p_wav, arr, SR, subtype="PCM_24")
    sf.write(c_wav, arr, SR, subtype="PCM_24")

    # Without listening verification -> NEVER auto-apply!
    cmp_unv = compare_parent_vs_candidate(p_wav, c_wav, request=req_one, requested_improvement_verified=None)
    assert cmp_unv["verdict"] == "UNVERIFIED_NEEDS_LISTENING"
    assert cmp_unv["autoApplyAllowed"] is False

    # With verified improvement + preserved strengths -> ACCEPT!
    cmp_ok = compare_parent_vs_candidate(p_wav, c_wav, request=req_one, requested_improvement_verified=True)
    assert cmp_ok["verdict"] == "ACCEPT"
    assert cmp_ok["autoApplyAllowed"] is True

    # Rollback ledger forbids branching from REJECTED version!
    ledger = RevisionHistoryLedger()
    ledger.register("F2", p_wav, status="USER_APPROVED")
    ledger.register("v9", c_wav, parent_version_id="F2", status="REJECTED")
    assert ledger.rollback_target().version_id == "F2"
    with pytest.raises(ValueError, match="Rollback policy violation"):
        ledger.register("v9_fix", c_wav, parent_version_id="v9")

    # Quality Gate V2 keeps subjective musical quality UNVERIFIED until user approves!
    qg = evaluate_production_quality_gate_v2(
        p_wav, expected_bpm=108.0, bar_chords=["Em9"], is_full_mix=True, user_approved=None
    )
    assert qg["technicalGatesPassed"] is True
    assert qg["overallStatus"] == "TECHNICAL_PASS_MUSICAL_UNVERIFIED"
    assert qg["pillars"]["musicalQuality"]["status"] == "MUSICAL_QUALITY_UNVERIFIED"


def test_yue2_prompt_hygiene_and_variation_guards_catch_v2_failures():
    # 1) Prompt hygiene blocks negative-instrument activation traps AND creaky wah/squelchy triggers
    bad_p = validate_yue2_style_prompt("1980s boogie funk, squelchy wah guitar, zero violin, no strings")
    assert bad_p["verdict"] == "FAIL"
    assert not bad_p["safeForYue2"]
    assert bad_p["negativePromptTraps"] and bad_p["resonantWahRisks"]

    clean_p = validate_yue2_style_prompt(
        "1980s french boogie funk, clean muted electric guitar strums, warm rhodes electric piano, vintage talkbox vocoder chorus"
    )
    assert clean_p["verdict"] == "PASS" and clean_p["safeForYue2"]

    # 2) Composition variation catches identical Verse 1/Verse 2 ABC, excessive Post-Chorus stall, and late Chorus 2!
    ch = ["Em9", "A13", "Cmaj9", "B9"]
    same_v = ['"Em7"z4 B4 d4 B4', '"A7"A8 z8']
    bad_plan = CompositionPlan(
        title="FlatLateSong",
        bpm=108.0, key="E minor", meter="4/4", signature_hook="hook", main_motif_notes=["E", "G"],
        bassline_identity="bass", core_chord_cycle=ch, rhythmic_identity="groove", tension_release_arc="flat",
        motif_developments=[],
        sections=[
            SectionArrangement("Intro", "Intro", 1, 8, ch, "drums", ["bass"], [], 0.60, False),
            SectionArrangement("Verse 1", "Verse", 9, 16, ch, "vocal", ["band"], [], 0.65, True, melody_abc_bars=same_v),
            SectionArrangement("Chorus 1", "Chorus", 17, 24, ch, "vocal", ["band"], [], 0.70, True),
            SectionArrangement("Post-Chorus", "Post-Chorus", 25, 40, ch, "wah", ["band"], [], 0.65, False),  # 16-bar stall!
            SectionArrangement("Verse 2", "Verse", 41, 52, ch, "vocal", ["band"], [], 0.66, True, melody_abc_bars=same_v),  # identical V1!
            SectionArrangement("Chorus 2", "Chorus", 53, 60, ch, "vocal", ["band"], [], 0.72, True),  # starts at 65%+ (late!)
            SectionArrangement("Outro", "Outro", 61, 68, ch, "keys", ["band"], [], 0.55, False),
        ],
    )
    v_bad = audit_composition_variation(bad_plan)
    assert v_bad["verdict"] == "FAIL"
    assert any("IDENTICAL_VERSE" in x for x in v_bad["issues"])
    assert any("CHORUS2_TOO_LATE" in x for x in v_bad["issues"])
    assert any("POST_CHORUS_STALL" in x for x in v_bad["issues"])
    assert any("FLAT_DYNAMIC_ARC" in x for x in v_bad["issues"])

    # 3) Well-structured plan with distinct rhythmic V2, mid-song Chorus 2, stripped Bridge, & earned Climax PASSES!
    rap_v2 = ['"Em7"z2 B1B1 d1B1 G1A1 B2 d1B1 e2d2', '"A7"^c1^c1 A1G1 E1G1 A2 ^c1B1 A2 z4']
    good_plan = CompositionPlan(
        title="DynamicSong",
        bpm=108.0, key="E minor", meter="4/4", signature_hook="hook", main_motif_notes=["E", "G"],
        bassline_identity="bass", core_chord_cycle=ch, rhythmic_identity="groove", tension_release_arc="dynamic",
        motif_developments=[],
        sections=[
            SectionArrangement("Intro", "Intro", 1, 4, ch, "drums+bass", ["clean_guitar"], [], 0.45, False),
            SectionArrangement("Verse 1", "Verse", 5, 12, ch, "smooth_vocal", ["band"], [], 0.58, True, melody_abc_bars=same_v),
            SectionArrangement("Chorus 1", "Chorus", 13, 20, ch, "vocal+vocoder", ["band"], [], 0.80, True),
            SectionArrangement("Verse 2", "Verse", 21, 28, ch, "rhythmic_rap_vocal", ["band"], [], 0.72, True, melody_abc_bars=rap_v2),
            SectionArrangement("Chorus 2", "Chorus", 29, 36, ch, "vocal+vocoder", ["band"], [], 0.86, True),
            SectionArrangement("Bridge", "Bridge", 37, 44, ["Am9", "D13", "Gmaj9", "B7"], "airy_vocal", ["rhodes", "snaps"], [], 0.42, True),
            SectionArrangement("Solo", "Instrumental Solo", 45, 52, ch, "analog_lead", ["band"], [], 0.84, False),
            SectionArrangement("Final Chorus", "Final Chorus", 53, 62, ch, "soaring_vocal+vocoder", ["full_band"], [], 0.98, True),
            SectionArrangement("Outro", "Outro", 63, 68, ch, "rhodes+vocoder", ["bass"], [], 0.35, False),
        ],
    )
    v_good = audit_composition_variation(good_plan)
    assert v_good["verdict"] == "PASS", f"Good dynamic plan should pass: {v_good['issues']}"

    # 4) Audio dynamic arc detects flat RMS across sections
    flat_aud = _chord_audio([40, 52, 55, 59], 9.0, sr=SR, amp=0.14)
    dyn_flat = audit_audio_dynamic_arc(flat_aud, SR, {"v1": (0.0, 3.0), "br": (3.0, 6.0), "clx": (6.0, 9.0)})
    assert dyn_flat["verdict"] == "FAIL"


def test_vocal_melodic_contour_and_session_pocket_detectors():
    # 1) Monotone single-note vocal fails melodic contour ('음율' check)
    mono_flat = _chord_audio([64], 4.0, sr=SR, amp=0.20)
    res_flat = audit_vocal_melodic_contour(mono_flat, SR)
    assert res_flat["verdict"] == "FAIL"
    assert any("MONOTONE_FLAT_VOCAL" in i for i in res_flat["issues"])

    # 2) Singing melody with sustained hook + melodic arch + breathing space PASSES
    sr_t = SR
    segs = []
    # 0.9s sustained B4 -> 0.5s rest -> 0.5s G4 -> 0.4s A4 -> 0.6s E4 -> 0.7s rest -> 0.8s D4 -> 0.6s rest
    for midi_n, dur_s in [(71, 0.9), (None, 0.5), (67, 0.5), (69, 0.4), (64, 0.6), (None, 0.7), (62, 0.8), (None, 0.6)]:
        n = int(round(dur_s * sr_t))
        if midi_n is None:
            segs.append(np.zeros((n, 2), dtype=np.float64))
        else:
            segs.append(_chord_audio([midi_n], dur_s, sr=sr_t, amp=0.20))
    melodic_voc = np.concatenate(segs, axis=0)
    res_mel = audit_vocal_melodic_contour(melodic_voc, sr_t)
    assert res_mel["verdict"] == "PASS", f"Expected expressive melodic contour PASS, got {res_mel}"
    assert res_mel["pitchSpanP90P10Semitones"] >= 5.0
    assert res_mel["maxSustainedNoteSec"] >= 0.7

    # 3) Frantic dense 16th-note arpeggio solo fails session pocket check, while spacious funk solo passes
    busy_parts = []
    for i in range(48):  # 8 notes/sec for 6s with almost zero rests
        midi_n = [64, 67, 71, 74, 76, 74, 71, 67][i % 8]
        seg = _chord_audio([midi_n], 0.125, sr=sr_t, amp=0.22)
        env = np.linspace(1.0, 0.15, len(seg))[:, None]
        busy_parts.append(seg * env)
    busy_solo = np.concatenate(busy_parts, axis=0)
    res_busy = audit_instrumental_session_pocket(busy_solo, sr_t)
    assert res_busy["verdict"] == "FAIL", f"Expected overly dense solo FAIL, got {res_busy}"

    spacious_parts = []
    for midi_n, dur_s in [(71, 0.6), (None, 0.9), (74, 0.35), (76, 0.55), (None, 1.1), (67, 0.45), (None, 1.0)]:
        n = int(round(dur_s * sr_t))
        spacious_parts.append(np.zeros((n, 2)) if midi_n is None else _chord_audio([midi_n], dur_s, sr=sr_t, amp=0.22))
    spacious_solo = np.concatenate(spacious_parts, axis=0)
    res_sp = audit_instrumental_session_pocket(spacious_solo, sr_t)
    assert res_sp["verdict"] == "PASS", f"Expected spacious funk session PASS, got {res_sp}"


