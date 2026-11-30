"""YuE2 Reference Compiler, 6-Axis Reference Similarity Engine, Anti-Copy Check & Analysis-Driven Refinement (Sections 30-39).

Key laws:
- NEVER builds prompts from artist name + genre alone; compiles concrete measured rhythm, harmony, instrumentation,
  performance, arrangement, and spatial features from `ReferenceDNA` into YuE2 Style Prompt + validated ABC Score.
- In `style_reference` / `musical_structure_reference` modes, designs a FRESH original melodic motif inspired by
  reference contour/register/phrasing — NEVER copies reference melody verbatim!
- Enforces YuE2 First & Native Audio Quality Protection (zero silent MIDI/SF3 substitution).
- Re-analyzes generated WAV into Observed DNA and compares across all 6 axes (Rhythm, Harmony, Melody, Arrangement,
  Sound, Semantic Neural Embedding) with honest feature-specific verdicts (`VERIFIED | STRONG_MATCH | PARTIAL_MATCH | DIFFERENT | UNCERTAIN | UNSUPPORTED`).
- Connects directly to Phase 05.4 Music Continuity so follow-up edits preserve Reference-derived Music DNA!
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.composition.schemas import CompositionPlan, PlannedSection
from engine.continuity import (
    MusicDNA,
    create_music_revision_plan,
    load_continuity_state,
    register_root_version,
)
from engine.continuity.schema import IdentityBlock, InstrumentDNAItem, MusicalStructureDNA, VocalProfileDNA
from engine.daw_workspace import store
from engine.generation.adapters.yue2_adapter import (
    check_resting_voice,
    normalize_chord_for_yue2,
    run_panns_audio_tags,
)
from engine.transcription.chord_tracker import NOTE_NAMES_SHARP, NOTE_TO_PC

from .arrangement_sound import analyze_arrangement_and_transitions, analyze_sound_fx_and_mix
from .melody_performance import analyze_melody_and_motifs
from .rhythm_harmony import analyze_deep_harmony, analyze_deep_rhythm
from .schema import (
    FeatureMatchStatus,
    ReferenceDNA,
    ReferenceMappingItem,
    SimilarityMode,
)
from .semantic_dna import extract_music_embeddings, validate_reference_influences


def _key_to_abc_token(key_str: str) -> str:
    parts = str(key_str or "G minor").strip().split()
    if not parts or parts[0] == "Uncertain":
        return "Gm"
    root = parts[0]
    mode = parts[1].lower() if len(parts) > 1 else "minor"
    if mode.startswith("min"):
        return f"{root}m"
    if mode.startswith("dor"):
        return f"{root}dor"
    if mode.startswith("mix"):
        return f"{root}mix"
    return root


def _midi_to_abc_note(pitch: int) -> str:
    p = max(48, min(88, int(pitch)))
    pc = p % 12
    octv = (p // 12) - 1
    nm = ["C", "^C", "D", "^D", "E", "F", "^F", "G", "^G", "A", "^A", "B"][pc]
    if octv == 4:
        return nm
    if octv == 5:
        return nm.lower()
    if octv > 5:
        return nm.lower() + ("'" * (octv - 5))
    return nm + ("," * (4 - octv))


def _build_inspired_original_abc(
    dna: ReferenceDNA,
    *,
    bars: int = 12,
    similarity_mode: SimilarityMode = "style_reference",
    instrumental_only: bool = True,
    seed: int = 42,
) -> dict[str, Any]:
    """Compile a YuE2-validated resting-voice ABC score grounded in ReferenceDNA harmony, BPM, meter & phrasing.

    Strictly composes a FRESH original motif (shifted/inverted contour intervals in the reference's key/chords)
    so Style Reference & Structure Reference NEVER copy the reference melody verbatim!
    """
    r = dna.rhythm or {}
    h = dna.harmony or {}
    hc = h.get("harmonicCharacter") or {}
    m = dna.melody or {}
    bpm = int(round(max(48.0, min(190.0, float(r.get("globalBpm") or 90.0)))))
    raw_ts = str(r.get("timeSignature") or "4/4").split()[0]
    meter = raw_ts if raw_ts in ("4/4", "3/4", "6/8", "5/4") else "4/4"
    bpb = {"4/4": 4, "3/4": 3, "6/8": 6, "5/4": 5}.get(meter, 4)
    units_per_bar = bpb * 2  # L:1/8

    key_str = str(h.get("key") or "G minor")
    abc_key = _key_to_abc_token(key_str)
    root_name = key_str.split()[0] if key_str.split() else "G"
    root_pc = NOTE_TO_PC.get(root_name, 7)
    is_minor = any(k in key_str.lower() for k in ("minor", "dorian"))
    scale_ivs = [0, 2, 3, 5, 7, 8, 10] if is_minor else [0, 2, 4, 5, 7, 9, 11]

    # Extract clean YuE2-legal representative chord progression from ReferenceDNA
    top_genres_low = " ".join(g["genre"].lower() for g in (dna.identity.genreCandidates or [])[:3])
    fb_mix = ((dna.sound or {}).get("mixProfile") or {}).get("frequencyBalancePct") or {}
    is_rock_guitar = any(k in top_genres_low for k in ("rock", "punk", "grunge", "metal")) and (
        float(fb_mix.get("presence_2k_6k") or 0.0) >= 11.0 or bool(((dna.performance or {}).get("guitar") or {}).get("detected"))
    )

    def _clean_chord_for_style(sym: str) -> str:
        c = normalize_chord_for_yue2(sym)
        if not is_rock_guitar:
            return c
        # Distortion overtones can trigger spurious jazz extensions (13/maj9/slash); keep rock triads, 7, dim, aug, m
        base = c.split("/")[0]
        if base.endswith("maj7") and len(base) > 4:
            return base[:-4]
        if base.endswith("m7") and len(base) > 2:
            return base[:-1]
        if base.endswith("7") and not base.endswith("dim7") and len(base) > 1:
            return base[:-1]
        return base

    raw_rep = [_clean_chord_for_style(c) for c in (hc.get("representativeProgression") or []) if c and c not in ("N/C", "uncertain")]
    # Deduplicate consecutive identical chords so chord motion stays dynamic
    rep_chords: list[str] = []
    for ch in raw_rep:
        if not rep_chords or rep_chords[-1] != ch:
            rep_chords.append(ch)
    if len(rep_chords) < 2:
        rep_chords = [f"{root_name}m", f"{NOTE_NAMES_SHARP[(root_pc + 7) % 12]}7", f"{NOTE_NAMES_SHARP[(root_pc + 8) % 12]}maj7", f"{NOTE_NAMES_SHARP[(root_pc + 5) % 12]}m7"] if is_minor else [root_name, NOTE_NAMES_SHARP[(root_pc + 7) % 12], f"{NOTE_NAMES_SHARP[(root_pc + 9) % 12]}m", NOTE_NAMES_SHARP[(root_pc + 5) % 12]]

    # Build a FRESH original motif inspired by reference register & stepwise/leap balance (never verbatim note copy!)
    rng = np.random.default_rng(int(seed) + 7919)
    reg_med = int(((m.get("register") or {}).get("medianPitch")) or (60 + root_pc))
    base_oct = max(55, min(72, (reg_med // 12) * 12 + root_pc))
    stepwise_pref = float((m.get("intervalDistribution") or {}).get("stepwiseRatio") or 0.6)

    motif_degrees = [0, 2, 4, 3, 1, 2, 5, 4]
    if stepwise_pref < 0.45:
        motif_degrees = [0, 4, 2, 6, 4, 1, 5, 0]  # wider interval contour matching leap-heavy reference
    # Deterministic seed rotation so different seeds craft fresh original motifs
    shift = int(rng.integers(0, len(motif_degrees)))
    motif_degrees = motif_degrees[shift:] + motif_degrees[:shift]

    # Instrumental YuE2-safe section markers (Phase 05.3 finding: % intro / % instrumental / % interlude / % outro!)
    n_bars = max(8, min(48, int(bars)))
    lines = [
        "X:1",
        "T:",
        f"M:{meter}",
        "L:1/8",
        f"Q:1/4={bpm}",
        "V:Vocal",
        "V:Ins",
        f"K:{abc_key}",
    ]

    for blk_start in range(0, n_bars, 4):
        blk_len = min(4, n_bars - blk_start)
        sec_tag = "intro" if blk_start == 0 else ("outro" if blk_start + blk_len >= n_bars else ("interlude" if blk_start >= 8 else "instrumental"))
        lines.append(f"% {sec_tag}")
        lines.append("V:Vocal")
        lines.append(" | ".join([f"z{units_per_bar}"] * blk_len) + " |")
        lines.append("V:Ins")

        ins_bars: list[str] = []
        for b_off in range(blk_len):
            g_bar = blk_start + b_off
            ch_sym = rep_chords[g_bar % len(rep_chords)]
            d0 = motif_degrees[(g_bar * 2) % len(motif_degrees)]
            d1 = motif_degrees[(g_bar * 2 + 1) % len(motif_degrees)]
            d2 = motif_degrees[(g_bar * 2 + 2) % len(motif_degrees)]
            oct_lift = 12 if (sec_tag == "interlude" and b_off >= 2) else 0
            p0 = base_oct + scale_ivs[d0 % 7] + oct_lift
            p1 = base_oct + scale_ivs[d1 % 7] + oct_lift
            p2 = base_oct + scale_ivs[d2 % 7] + oct_lift

            if units_per_bar == 8:
                if is_rock_guitar:
                    # Driving syncopated 8th-note alt-rock guitar riff contour (never sleepy ballad rests!)
                    p3 = base_oct + scale_ivs[(d2 + 1) % 7] + oct_lift
                    if b_off % 2 == 0:
                        bar_str = f'"{ch_sym}" {_midi_to_abc_note(p0)}2 {_midi_to_abc_note(p0)}{_midi_to_abc_note(p1)} {_midi_to_abc_note(p2)}2 {_midi_to_abc_note(p1)}{_midi_to_abc_note(p3)}'
                    else:
                        bar_str = f'"{ch_sym}" {_midi_to_abc_note(p2)}2 {_midi_to_abc_note(p1)}{_midi_to_abc_note(p0)} {_midi_to_abc_note(p3)}2 {_midi_to_abc_note(p2)}2'
                elif b_off % 2 == 0:
                    bar_str = f'"{ch_sym}" z2 {_midi_to_abc_note(p0)}2 {_midi_to_abc_note(p1)}2 {_midi_to_abc_note(p2)}2'
                else:
                    bar_str = f'"{ch_sym}" {_midi_to_abc_note(p1)}3 {_midi_to_abc_note(p2)}3 z2'
            elif units_per_bar == 6:
                bar_str = f'"{ch_sym}" {_midi_to_abc_note(p0)}2 {_midi_to_abc_note(p1)}2 {_midi_to_abc_note(p2)}2'
            else:
                rem = max(1, units_per_bar - 4)
                bar_str = f'"{ch_sym}" {_midi_to_abc_note(p0)}2 {_midi_to_abc_note(p1)}2 z{rem}'
            ins_bars.append(bar_str)
        lines.append(" | ".join(ins_bars) + " |")

    abc_text = "\n".join(lines) + "\n"
    ok, issues = check_resting_voice(abc_text)
    return {
        "abc": abc_text,
        "validInstrumentalYuE2": ok,
        "validationIssues": issues,
        "bars": n_bars,
        "bpm": bpm,
        "meter": meter,
        "key": key_str,
        "chords": rep_chords[:8],
        "originalMotifGuarantee": similarity_mode != "authorized_reconstruction",
    }


def compile_reference_to_yue2(
    dna: ReferenceDNA,
    instruction: str = "이 레퍼런스의 음악적 특징을 반영해 새로운 음악을 만들어줘.",
    *,
    similarity_mode: SimilarityMode = "style_reference",
    feature_influences: dict[str, str] | None = None,
    duration_sec: float = 30.0,
    seed: int = 2026,
    instrumental_only: bool = True,
    cot: str = "full",
) -> dict[str, Any]:
    """Audio-to-Composition Compiler (Sections 30-33): converts ReferenceDNA into YuE2 Style Prompt, ABC & Provenance."""
    val = validate_reference_influences(feature_influences, engine_id="yue2-native", similarity_mode=similarity_mode)
    eff_inf = val["effectiveInfluences"]

    r = dna.rhythm or {}
    h = dna.harmony or {}
    hc = h.get("harmonicCharacter") or {}
    m = dna.melody or {}
    p = dna.performance or {}
    drums = p.get("drums") or {}
    guitar = p.get("guitar") or {}
    piano = p.get("piano") or {}
    bass = p.get("bass") or {}
    snd = dna.sound or {}
    mix = snd.get("mixProfile") or {}
    spat = snd.get("spatialProfile") or {}
    arr = dna.arrangement or {}

    bpm = round(float(r.get("globalBpm") or 90.0), 1)
    meter = str(r.get("timeSignature") or "4/4").split()[0]
    if meter not in ("4/4", "3/4", "6/8", "5/4"):
        meter = "4/4"
    key = str(h.get("key") or "G minor")
    chords = [normalize_chord_for_yue2(c) for c in (hc.get("representativeProgression") or [])[:6] if c and c not in ("N/C", "uncertain")]

    # Build deep, evidence-grounded Style Prompt (NEVER generic artist+genre text!)
    prompt_parts: list[str] = []
    if instrumental_only:
        prompt_parts.append("Strictly instrumental")

    top_genres = [g["genre"] for g in (dna.identity.genreCandidates or [])[:2]]
    genre_label = ", ".join(top_genres) if top_genres else "organic studio alternative music"
    prompt_parts.append(f"{genre_label}, {int(round(bpm))} BPM, {meter}, {key}")

    # Harmony character
    if eff_inf.get("harmonic_character") in ("LOCKED", "REFERENCE") or eff_inf.get("chord_progression") in ("LOCKED", "REFERENCE"):
        h_desc = f"Harmonic character: {str(hc.get('harmonyStyle') or 'expressive harmony').replace('_', ' ')}"
        if chords:
            h_desc += f" moving through {' - '.join(chords[:5])}"
        if float(hc.get("harmonicTensionScore") or 0.0) >= 0.30:
            h_desc += " with poignant chromatic tension and modal color"
        prompt_parts.append(h_desc)

    # Instrumentation & real analyzed playing styles!
    perf_bits: list[str] = []
    if guitar.get("detected") and eff_inf.get("guitar_performance") in ("LOCKED", "REFERENCE"):
        g_styles = ", ".join(s.replace("_", " ") for s in (guitar.get("playingStyleCandidates") or [])[:2])
        g_tone = str(guitar.get("toneCharacter") or "warm clean").replace("_", " ")
        perf_bits.append(f"{str(guitar.get('guitarTypeCandidate', 'electric guitar')).replace('_', ' ')} playing {g_styles} with {g_tone}")
    if piano.get("detected") and eff_inf.get("piano_performance") in ("LOCKED", "REFERENCE"):
        p_inst = str(piano.get("instrumentCandidate") or "acoustic piano").replace("_", " ")
        p_voic = str(piano.get("voicingStyle") or "expressive chords").replace("_", " ")
        p_sus = str(piano.get("sustainCharacter") or "natural sustain").replace("_", " ")
        perf_bits.append(f"{p_inst} with {p_voic} and {p_sus}")
    if drums.get("hasDrums") and eff_inf.get("drum_groove") in ("LOCKED", "REFERENCE"):
        d_feel = str(drums.get("snareFeel") or "organic pocket").replace("_", " ")
        g_feel = str(r.get("grooveFeel") or "natural groove").replace("_", " ")
        perf_bits.append(f"organic live drums with {d_feel} snare and {g_feel}")
    if bass.get("detected") and eff_inf.get("bass_movement") in ("LOCKED", "REFERENCE"):
        b_char = str(bass.get("playingCharacter") or "warm bass").replace("_", " ")
        kb_rel = str((drums.get("kickBassInteraction") or {}).get("relationshipCharacter") or "").replace("_", " ")
        perf_bits.append(f"{b_char}" + (f" ({kb_rel})" if kb_rel else ""))

    if perf_bits:
        prompt_parts.append("Performance and ensemble: " + "; ".join(perf_bits))

    # Mood, timbre & spatial profile (avoid soft-ambient contradictions on high-energy rock guitars!)
    top_g_low = " ".join(g.lower() for g in top_genres)
    fb_mix_c = (mix.get("frequencyBalancePct") or {})
    is_energetic_rock = any(k in top_g_low for k in ("rock", "punk", "grunge", "metal")) and (
        float(fb_mix_c.get("presence_2k_6k") or 0.0) >= 11.0 or float(mix.get("integratedLufs") or -20.0) > -13.0
    )
    if is_energetic_rock:
        prompt_parts.append(
            "Front-and-center twin overdriven and distorted electric guitars carrying jagged chromatic riffs and crunchy chords, "
            "explosive quiet-to-loud dynamic contrast, punchy live rock drums and growling electric bass, raw urgent 1990s alternative rock studio punch"
        )
    else:
        if dna.identity.mood:
            prompt_parts.append("Mood: " + ", ".join(dna.identity.mood[:4]))
        if eff_inf.get("sound_design") in ("LOCKED", "REFERENCE") or eff_inf.get("spatial_character") in ("LOCKED", "REFERENCE"):
            tone_c = str(mix.get("tonalCharacter") or "warm analog").replace("_", " ")
            space_c = str(spat.get("reverbCharacterCandidate") or "intimate room").replace("_", " ")
            dyn_c = str(mix.get("dynamicCharacter") or "natural dynamics").replace("_", " ")
            prompt_parts.append(f"Production character: {tone_c} tone, {space_c} acoustics, {dyn_c}")

    if instrumental_only:
        prompt_parts.append("Acoustic and electric instruments only, instrumental studio recording")

    effective_style_prompt = ". ".join(x.strip().rstrip(".") for x in prompt_parts if x and x.strip()) + "."
    if len(effective_style_prompt) > 680:
        effective_style_prompt = effective_style_prompt[:676].rsplit(" ", 1)[0].rstrip(".,; ") + "."

    # Compile validated ABC score aligned to requested duration (up to 48 bars for high-BPM single-chunk Verse 1)
    bpb_n = {"4/4": 4, "3/4": 3, "6/8": 6, "5/4": 5}.get(meter, 4)
    bar_sec = bpb_n * (60.0 / max(45.0, bpm))
    est_bars = max(8, min(48, int(round(duration_sec / bar_sec))))
    est_bars = max(8, min(48, ((est_bars + 3) // 4) * 4))
    abc_bundle = _build_inspired_original_abc(
        dna,
        bars=est_bars,
        similarity_mode=similarity_mode,
        instrumental_only=instrumental_only,
        seed=seed,
    )

    # Full Reference Mapping Provenance (Section 32)
    mappings: list[ReferenceMappingItem] = []
    target_channel_map = {
        "tempo": ("abc_tempo + style_prompt", f"{bpm} BPM"),
        "time_signature": ("abc_meter + style_prompt", meter),
        "chord_progression": ("abc_chords + style_prompt", " - ".join(chords[:6]) or "inferred"),
        "harmonic_character": ("style_prompt", str(hc.get("harmonyStyle") or "")),
        "drum_groove": ("style_prompt", f"{r.get('grooveFeel')} / {drums.get('snareFeel')}"),
        "bass_movement": ("style_prompt", str(bass.get("playingCharacter") or "not_detected")),
        "guitar_performance": ("style_prompt", str(guitar.get("toneCharacter") if guitar.get("detected") else "not_detected")),
        "piano_performance": ("style_prompt", str(piano.get("voicingStyle") if piano.get("detected") else "not_detected")),
        "melody_character": ("abc_fresh_inspired_motif", f"fresh original motif in {(m.get('register') or {}).get('noteRange', 'mid register')}"),
        "instrumentation": ("style_prompt", ", ".join(i["role"] for i in dna.instrumentation)),
        "arrangement": ("abc_sections", f"{len(arr.get('sections') or [])} analyzed sections -> {est_bars} bars"),
        "energy_curve": ("style_prompt", str(mix.get("dynamicCharacter") or "")),
        "sound_design": ("style_prompt + optional_post_daw_fx", str(mix.get("tonalCharacter") or "")),
        "spatial_character": ("style_prompt + optional_post_daw_fx", str(spat.get("reverbCharacterCandidate") or "")),
        "vocal_character": ("vocal_policy", "instrumental_strict" if instrumental_only else "vocal_enabled"),
    }
    for feat, inf_state in eff_inf.items():
        chan, summ = target_channel_map.get(feat, ("style_prompt", ""))
        stage = "UNSUPPORTED" if inf_state == "UNSUPPORTED" else ("MAPPED" if inf_state in ("LOCKED", "REFERENCE") else "ANALYZED")
        mappings.append(
            ReferenceMappingItem(
                feature=feat,
                influence=inf_state,  # type: ignore[arg-type]
                stage=stage,  # type: ignore[arg-type]
                targetChannel=chan if stage == "MAPPED" else ("unsupported" if stage == "UNSUPPORTED" else "free_not_forced"),
                mappedValueSummary=summ,
                honestNote=(
                    "YuE2 Native Audio는 이 항목의 음표/파형 단위 완전 고정을 지원하지 않습니다."
                    if stage == "UNSUPPORTED"
                    else ""
                ),
            )
        )

    yue2_request = {
        "style": effective_style_prompt,
        "lyrics": "",
        "abc": abc_bundle["abc"] if cot != "off" else "",
        "cot": cot,
        "duration": round(float(duration_sec), 1),
        "seed": int(seed),
        "lm_seed": int(seed),
        "steps": 32,
        "cfg_scale": 2.1,
        "semantic_sampling": {"temperature": 0.80},
        "output_format": "wav32",
    }

    # Build a ready-to-use CompositionPlan compatible with `run_yue2_generation` and Phase 05.4 Continuity!
    primary_genre = _map_audioset_to_canonical_genre(top_genres)
    comp_plan = CompositionPlan(
        projectId="",
        instruction=instruction,
        mode="full_music",
        musicalIdentity={
            "title": f"Ref-Conditioned · {dna.source.title or dna.referenceId}",
            "genre": primary_genre,
            "mood": ", ".join(dna.identity.mood[:4]) or "expressive",
            "tempoBpm": bpm,
            "timeSignature": meter,
            "key": key,
            "scale": "natural_minor" if "minor" in key.lower() else "major",
            "barCount": est_bars,
            "durationSec": round(float(duration_sec), 1),
            "instrumentalOnly": instrumental_only,
        },
        signatureMotif={
            "concept": f"Fresh original motif inspired by reference contour ({(m.get('register') or {}).get('noteRange', 'mid')})",
            "scaleDegrees": [1, 3, 5, 4, 2, 3, 6, 5],
        },
        harmonyAndGroove={
            "key": key,
            "scale": "natural_minor" if "minor" in key.lower() else "major",
            "chordProgression": chords[:8] or ["Gm", "Daug", "Ebmaj7", "D7"],
            "grooveFeel": str(r.get("grooveFeel") or "organic_groove"),
            "swingRatio": float(r.get("swingRatio") or 0.50),
        },
        arrangement=[
            PlannedSection(name="INTRO", startBar=1, endBar=4, bars=4, energy=0.45, activeRoles=["keys", "guitar"]),
            PlannedSection(name="MAIN", startBar=5, endBar=max(8, est_bars - 4), bars=max(4, est_bars - 8), energy=0.80, activeRoles=["drums", "bass", "guitar", "keys"]),
            PlannedSection(name="OUTRO", startBar=max(9, est_bars - 3), endBar=est_bars, bars=min(4, est_bars), energy=0.45, activeRoles=["keys", "guitar"]),
        ],
        generationStrategy={
            "mode": "full_music",
            "productionMode": "neural_audio",
            "actualEngine": "yue2-native",
            "referenceIntelligence": {
                "referenceId": dna.referenceId,
                "similarityMode": similarity_mode,
                "effectiveInfluences": eff_inf,
                "warningsKo": val["warningsKo"],
            },
            "continuity": {
                "inheritedFromMusicDna": True,
                "effectiveStylePrompt": effective_style_prompt,
            },
        },
        summaryKo=f"[Reference Compiler · {similarity_mode}] {bpm} BPM · {meter} · {key} · 코드 {'-'.join(chords[:4])} · YuE2 Native Audio",
        summaryEn=f"[Reference Compiler · {similarity_mode}] {bpm} BPM · {meter} · {key} · YuE2 Native Audio",
    )

    return {
        "referenceId": dna.referenceId,
        "similarityMode": similarity_mode,
        "effectiveInfluences": eff_inf,
        "influenceWarningsKo": val["warningsKo"],
        "musicBrief": {
            "bpm": bpm,
            "meter": meter,
            "key": key,
            "chords": chords[:8],
            "canonicalGenre": primary_genre,
            "harmonicCharacter": hc.get("harmonyStyle"),
            "grooveFeel": r.get("grooveFeel"),
            "tonalCharacter": mix.get("tonalCharacter"),
            "spatialCharacter": spat.get("reverbCharacterCandidate"),
            "originalMotifOnly": similarity_mode != "authorized_reconstruction",
        },
        "effectiveStylePrompt": effective_style_prompt,
        "abcScore": abc_bundle,
        "yue2Request": yue2_request,
        "compositionPlan": comp_plan.model_dump(),
        "mappingProvenance": [item.model_dump() for item in mappings],
        "nativeAudioProtection": {
            "engine": "yue2-native",
            "silentMidiFallbackBlocked": True,
            "soundFontSubstitutionBlocked": True,
        },
    }


def _map_audioset_to_canonical_genre(top_genres: list[str]) -> str:
    joined = " ".join(top_genres).lower()
    if any(k in joined for k in ("alternative rock", "indie rock", "progressive rock", "psychedelic rock")):
        return "alternative_rock"
    if "rock" in joined:
        return "indie_rock"
    if any(k in joined for k in ("rhythm and blues", "soul", "funk", "jazz")):
        return "rnb_neosoul"
    if "hip hop" in joined:
        return "hiphop"
    if any(k in joined for k in ("house", "techno", "electronic")):
        return "house"
    if "ambient" in joined or "classical" in joined:
        return "ambient"
    if "pop" in joined:
        return "pop"
    return "alternative_rock"


def build_music_dna_from_reference_dna(
    project_id: str,
    ref_dna: ReferenceDNA,
    compiled: dict[str, Any],
    *,
    user_instruction: str,
) -> MusicDNA:
    """Bridge Phase 05.5 ReferenceDNA -> Phase 05.4 MusicDNA so follow-up edits NEVER lose reference identity (Section 34)."""
    brief = compiled["musicBrief"]
    insts: list[InstrumentDNAItem] = []
    for item in ref_dna.instrumentation:
        role = str(item.get("role") or "other")
        if role == "piano_keys":
            role = "piano"
        if role == "vocals":
            continue
        insts.append(
            InstrumentDNAItem(
                role=role,
                name=role.title(),
                prominence="featured",
                playingStyle=str(item.get("character") or ""),
            )
        )
    ident = IdentityBlock(
        genre=str(brief["canonicalGenre"]),
        subgenres=[g["genre"] for g in (ref_dna.identity.genreCandidates or [])[:3]],
        styleDescriptors=list(ref_dna.identity.styleDescriptors),
        mood=list(ref_dna.identity.mood),
        musicalIntent=user_instruction,
        aestheticSummary=ref_dna.identity.musicalCharacter,
    )
    return MusicDNA(
        projectId=project_id,
        identity=ident,
        plannedIdentity=ident.model_copy(deep=True),
        musicalStructure=MusicalStructureDNA(
            bpm=float(brief["bpm"]),
            timeSignature=str(brief["meter"]),
            key=str(brief["key"]),
            scale="natural_minor" if "minor" in str(brief["key"]).lower() else "major",
            chordProgression=list(brief["chords"]),
            grooveProfile={"feel": brief.get("grooveFeel"), "swingRatio": (ref_dna.rhythm or {}).get("swingRatio", 0.5)},
            arrangement=list((ref_dna.arrangement or {}).get("sections") or []),
        ),
        instrumentation=insts,
        soundProfile={
            "referenceId": ref_dna.referenceId,
            "tonalCharacter": brief.get("tonalCharacter"),
            "spatialCharacter": brief.get("spatialCharacter"),
        },
        vocalProfile=VocalProfileDNA(hasVocals=False, instrumentalPolicy="instrumental_strict"),
    )


def _cosine(a: np.ndarray | None, b: np.ndarray | None) -> float | None:
    if a is None or b is None or len(a) != len(b):
        return None
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom < 1e-12:
        return None
    return round(float(np.dot(a, b) / denom), 4)


def compare_audio_to_reference(
    reference_wav: Path,
    generated_wav: Path,
    *,
    reference_dna: ReferenceDNA | None = None,
    feature_influences: dict[str, str] | None = None,
    similarity_mode: SimilarityMode = "style_reference",
) -> dict[str, Any]:
    """6-Axis Reference Similarity Engine, Style Drift Detection & Anti-Copy Originality Check (Sections 36-39)."""
    ref_rhythm = (reference_dna.rhythm if reference_dna else None) or analyze_deep_rhythm(reference_wav)
    gen_rhythm = analyze_deep_rhythm(generated_wav)

    ref_harm = (reference_dna.harmony if reference_dna else None) or analyze_deep_harmony(reference_wav, rhythm_profile=ref_rhythm)
    gen_harm = analyze_deep_harmony(generated_wav, rhythm_profile=gen_rhythm)

    ref_arr = (reference_dna.arrangement if reference_dna else None) or analyze_arrangement_and_transitions(reference_wav, rhythm_profile=ref_rhythm)
    gen_arr = analyze_arrangement_and_transitions(generated_wav, rhythm_profile=gen_rhythm)

    ref_snd = (reference_dna.sound if reference_dna else None) or analyze_sound_fx_and_mix(reference_wav, rhythm_profile=ref_rhythm)
    gen_snd = analyze_sound_fx_and_mix(generated_wav, rhythm_profile=gen_rhythm)

    # Real neural PANNs 1024-d embeddings + 24-d spectral embeddings + AudioSet tags
    ref_emb = extract_music_embeddings(reference_wav)
    gen_emb = extract_music_embeddings(generated_wav)
    panns_emb_cos = _cosine(ref_emb.get("pannsGlobalEmbedding"), gen_emb.get("pannsGlobalEmbedding"))
    spec_emb_cos = _cosine(ref_emb.get("spectralChromaEmbedding"), gen_emb.get("spectralChromaEmbedding"))

    # AudioSet tag distribution cosine
    r_tags = ref_emb.get("allTags") or {}
    g_tags = gen_emb.get("allTags") or {}
    tag_keys = sorted(set(r_tags.keys()) | set(g_tags.keys()))
    tag_cos = None
    if tag_keys:
        va = np.array([float(r_tags.get(k, 0.0)) for k in tag_keys])
        vb = np.array([float(g_tags.get(k, 0.0)) for k in tag_keys])
        tag_cos = _cosine(va, vb)

    # 1. Rhythm Similarity
    r_bpm, g_bpm = float(ref_rhythm.get("globalBpm") or 100.0), float(gen_rhythm.get("globalBpm") or 100.0)
    # Check direct, half-time, and double-time distance honestly
    bpm_diff_direct = abs(r_bpm - g_bpm)
    bpm_diff_min = min(bpm_diff_direct, abs(r_bpm - g_bpm * 2.0), abs(r_bpm * 2.0 - g_bpm))
    swing_diff = abs(float(ref_rhythm.get("swingRatio") or 0.5) - float(gen_rhythm.get("swingRatio") or 0.5))
    rhythm_status: FeatureMatchStatus = (
        "STRONG_MATCH" if (bpm_diff_direct <= 3.5 and swing_diff <= 0.05) else (
            "PARTIAL_MATCH" if bpm_diff_min <= 6.0 else "DIFFERENT"
        )
    )

    # 2. Harmonic Similarity (global chroma cosine + key match + harmonic tension delta)
    ra, rsr = sf.read(str(reference_wav), dtype="float32", always_2d=True)
    ga, gsr = sf.read(str(generated_wav), dtype="float32", always_2d=True)
    rm = ra.mean(axis=1)
    gm = ga.mean(axis=1)
    rc_mat = librosa.feature.chroma_cqt(y=rm[: min(len(rm), 60 * rsr)], sr=rsr)
    gc_mat = librosa.feature.chroma_cqt(y=gm[: min(len(gm), 60 * gsr)], sr=gsr)
    chroma_cos = _cosine(np.mean(rc_mat, axis=1), np.mean(gc_mat, axis=1)) or 0.0
    r_key = str(ref_harm.get("key") or "")
    g_key = str(gen_harm.get("key") or "")
    key_same = r_key.split()[0] == g_key.split()[0] if (r_key and g_key) else False
    r_tens = float((ref_harm.get("harmonicCharacter") or {}).get("harmonicTensionScore") or 0.0)
    g_tens = float((gen_harm.get("harmonicCharacter") or {}).get("harmonicTensionScore") or 0.0)
    harmony_status: FeatureMatchStatus = (
        "STRONG_MATCH" if (chroma_cos >= 0.85 and abs(r_tens - g_tens) <= 0.25) else (
            "PARTIAL_MATCH" if chroma_cos >= 0.68 else "DIFFERENT"
        )
    )

    # 3. Melody & Anti-Copy Originality Check (Section 39!)
    # Compare windowed chroma sequences to detect excessive verbatim copying (e.g. >0.97 across entire piece)
    ref_sha = hashlib.sha256(reference_wav.read_bytes()).hexdigest()
    gen_sha = hashlib.sha256(generated_wav.read_bytes()).hexdigest()
    exact_file_copy = ref_sha == gen_sha
    # Sliding 2-sec chroma alignment max overlap
    L_c = min(rc_mat.shape[1], gc_mat.shape[1])
    seq_sims = []
    if L_c >= 16:
        step = max(1, L_c // 12)
        for k in range(0, L_c - step + 1, step):
            c1 = np.mean(rc_mat[:, k : k + step], axis=1)
            c2 = np.mean(gc_mat[:, k : k + step], axis=1)
            s = _cosine(c1, c2)
            if s is not None:
                seq_sims.append(s)
    mean_seq_chroma = round(float(np.mean(seq_sims)), 4) if seq_sims else chroma_cos
    copy_risk = (
        "HIGH_COPY_RISK"
        if (exact_file_copy or (mean_seq_chroma >= 0.96 and (panns_emb_cos or 0.0) >= 0.98))
        else ("MODERATE_OVERLAP" if mean_seq_chroma >= 0.90 else "ORIGINAL_REINTERPRETATION")
    )
    melody_status: FeatureMatchStatus = (
        "STRONG_MATCH" if (similarity_mode == "authorized_reconstruction" and mean_seq_chroma >= 0.85) else (
            "VERIFIED" if (similarity_mode != "authorized_reconstruction" and copy_risk == "ORIGINAL_REINTERPRETATION") else "UNCERTAIN"
        )
    )

    # 4. Arrangement Similarity
    r_secs = len(ref_arr.get("sections") or [])
    g_secs = len(gen_arr.get("sections") or [])
    arr_status: FeatureMatchStatus = "STRONG_MATCH" if abs(r_secs - g_secs) <= 1 else ("PARTIAL_MATCH" if abs(r_secs - g_secs) <= 3 else "DIFFERENT")

    # 5. Sound & Spatial Similarity
    r_mix, g_mix = ref_snd.get("mixProfile") or {}, gen_snd.get("mixProfile") or {}
    r_spat, g_spat = ref_snd.get("spatialProfile") or {}, gen_snd.get("spatialProfile") or {}
    centroid_delta = round(float(g_mix.get("spectralCentroidHz") or 0.0) - float(r_mix.get("spectralCentroidHz") or 0.0), 1)
    width_delta = round(float(g_mix.get("stereoWidth") or 0.0) - float(r_mix.get("stereoWidth") or 0.0), 3)
    rt60_delta = round(float(g_spat.get("reverbTailSecEstimate") or 0.0) - float(r_spat.get("reverbTailSecEstimate") or 0.0), 2)
    sound_status: FeatureMatchStatus = (
        "STRONG_MATCH" if (abs(centroid_delta) <= 450.0 and abs(width_delta) <= 0.25) else (
            "PARTIAL_MATCH" if abs(centroid_delta) <= 950.0 else "DIFFERENT"
        )
    )

    # 6. Semantic Neural Embedding Similarity & Style Drift Detection (Section 38)
    sem_status: FeatureMatchStatus = (
        "STRONG_MATCH" if ((panns_emb_cos or 0.0) >= 0.80 and (tag_cos or 0.0) >= 0.72) else (
            "PARTIAL_MATCH" if ((panns_emb_cos or 0.0) >= 0.62 or (tag_cos or 0.0) >= 0.55) else "DIFFERENT"
        )
    )
    drift_reasons: list[str] = []
    if (panns_emb_cos is not None and panns_emb_cos < 0.60) or (tag_cos is not None and tag_cos < 0.50):
        drift_reasons.append(f"Neural style embedding/tag distance elevated (pannsEmb={panns_emb_cos}, tagCos={tag_cos}).")
    if centroid_delta > 900.0:
        drift_reasons.append(f"Output is noticeably brighter than reference ({centroid_delta:+.0f} Hz spectral centroid).")
    elif centroid_delta < -900.0:
        drift_reasons.append(f"Output is noticeably darker than reference ({centroid_delta:+.0f} Hz spectral centroid).")
    if bpm_diff_min > 8.0:
        drift_reasons.append(f"Tempo drifted significantly from reference ({r_bpm:.1f} -> {g_bpm:.1f} BPM).")

    style_drift_status = "WARNING" if len(drift_reasons) >= 1 else "PASS"
    if len(drift_reasons) >= 2:
        style_drift_status = "USER_REVIEW_REQUIRED"

    # Build concrete detected musical gaps for Section 35 Analysis-Driven Iteration!
    gaps: list[dict[str, Any]] = []
    if centroid_delta > 450.0:
        gaps.append({"axis": "sound", "gap": "too_bright", "detail": f"생성 음원이 레퍼런스보다 밝음(Centroid {centroid_delta:+.0f} Hz). 따뜻한 저중역 유지 및 고역 롤오프 권장."})
    elif centroid_delta < -450.0:
        gaps.append({"axis": "sound", "gap": "too_dark", "detail": f"생성 음원이 레퍼런스보다 어두움(Centroid {centroid_delta:+.0f} Hz). 3-6kHz 선명도 보강 권장."})
    if bpm_diff_direct > 4.0:
        gaps.append({"axis": "rhythm", "gap": "tempo_drift", "detail": f"템포 편차 발생(레퍼런스 {r_bpm:.1f} vs 생성 {g_bpm:.1f} BPM)."})
    if chroma_cos < 0.72:
        gaps.append({"axis": "harmony", "gap": "harmonic_distance", "detail": f"화성 크로마 유사도 낮음({chroma_cos:.3f}). ABC 코드 타임라인 및 조성 고정 강화 권장."})
    if rt60_delta < -0.35:
        gaps.append({"axis": "spatial", "gap": "too_dry", "detail": f"레퍼런스보다 공간감이 건조함(잔향 차이 {rt60_delta:+.2f}s). DAW Studio Reverb로 보강 가능(재생성 불필요)."})

    return {
        "schemaVersion": 1,
        "similarityMode": similarity_mode,
        "axes": {
            "rhythm": {
                "status": rhythm_status,
                "referenceBpm": r_bpm,
                "generatedBpm": g_bpm,
                "bpmDiffDirect": round(bpm_diff_direct, 2),
                "bpmDiffHalfDoubleMin": round(bpm_diff_min, 2),
                "referenceSwing": ref_rhythm.get("swingRatio"),
                "generatedSwing": gen_rhythm.get("swingRatio"),
                "referenceMeter": ref_rhythm.get("timeSignature"),
                "generatedMeter": gen_rhythm.get("timeSignature"),
            },
            "harmony": {
                "status": harmony_status,
                "referenceKey": r_key,
                "generatedKey": g_key,
                "sameTonic": key_same,
                "chromaCosine": chroma_cos,
                "referenceTension": r_tens,
                "generatedTension": g_tens,
                "referenceHarmonyStyle": (ref_harm.get("harmonicCharacter") or {}).get("harmonyStyle"),
                "generatedHarmonyStyle": (gen_harm.get("harmonicCharacter") or {}).get("harmonyStyle"),
            },
            "melodyAndOriginality": {
                "status": melody_status,
                "windowedChromaOverlap": mean_seq_chroma,
                "exactFileCopy": exact_file_copy,
                "originalityVerdict": copy_risk,
                "note": "Style/Structure 모드에서는 원곡과 동일한 음표 복제가 아닌 독창적 재해석이 목표입니다.",
            },
            "arrangement": {
                "status": arr_status,
                "referenceSections": r_secs,
                "generatedSections": g_secs,
            },
            "sound": {
                "status": sound_status,
                "referenceCentroidHz": r_mix.get("spectralCentroidHz"),
                "generatedCentroidHz": g_mix.get("spectralCentroidHz"),
                "centroidDeltaHz": centroid_delta,
                "referenceStereoWidth": r_mix.get("stereoWidth"),
                "generatedStereoWidth": g_mix.get("stereoWidth"),
                "stereoWidthDelta": width_delta,
                "referenceReverbTailSec": r_spat.get("reverbTailSecEstimate"),
                "generatedReverbTailSec": g_spat.get("reverbTailSecEstimate"),
                "reverbTailDeltaSec": rt60_delta,
                "referenceLufs": r_mix.get("integratedLufs"),
                "generatedLufs": g_mix.get("integratedLufs"),
            },
            "semantic": {
                "status": sem_status,
                "pannsNeuralEmbeddingCosine": panns_emb_cos,
                "spectralChromaEmbeddingCosine": spec_emb_cos,
                "audioSetTagCosine": tag_cos,
                "referenceTopTags": dict(list(r_tags.items())[:6]),
                "generatedTopTags": dict(list(g_tags.items())[:6]),
            },
        },
        "observedGeneratedDnaSummary": {
            "measuredBpm": g_bpm,
            "estimatedKey": g_key,
            "tonalCharacter": g_mix.get("tonalCharacter"),
            "spatialCharacter": g_spat.get("reverbCharacterCandidate"),
            "integratedLufs": g_mix.get("integratedLufs"),
        },
        "styleDrift": {
            "observedAudioDriftStatus": style_drift_status,
            "reasons": drift_reasons,
        },
        "detectedGaps": gaps,
        "userListeningStatus": "UNVERIFIED",
        "honestyNote": "단일 유사도 점수로 판단하지 않으며 6개 축의 독립 실측치입니다. 최종 음악적 유사성과 품질은 사용자 직접 청취 전까지 UNVERIFIED입니다.",
    }


def plan_analysis_driven_refinement(
    project_id: str,
    similarity_report: dict[str, Any],
    user_feedback: str = "",
) -> dict[str, Any]:
    """Convert detected reference-vs-output gaps + user feedback into a targeted Phase 05.4 Continuity Revision Plan (Section 35)."""
    gaps = list(similarity_report.get("detectedGaps") or [])
    sound_only = bool(gaps) and all(g.get("axis") in ("sound", "spatial") for g in gaps) and not any(
        k in user_feedback.lower() for k in ("드럼", "리프", "멜로디", "브릿지", "화성", "코드", "drum", "riff", "melody", "bridge", "chord")
    )

    if user_feedback.strip():
        instruction = user_feedback.strip()
    elif sound_only:
        instruction = "지금 음악은 유지하고 레퍼런스에 맞춰 공간감과 음색 균형을 DAW FX로 다듬어줘."
    elif gaps:
        instruction = "기존 음악의 정체성은 유지하면서 다음 차이를 개선해줘: " + "; ".join(g["detail"] for g in gaps[:2])
    else:
        instruction = "기존 음악의 정체성은 유지하면서 중심 악기 연주의 표현력을 조금 더 발전시켜줘."

    rev_plan = create_music_revision_plan(project_id, instruction)
    return {
        "projectId": project_id,
        "derivedInstruction": instruction,
        "recommendedSoundDesignOnlyNoRegen": sound_only,
        "detectedGaps": gaps,
        "continuityRevisionPlan": rev_plan,
        "autoLoopBlocked": True,
        "honestyNote": "자동 무한 재생성을 실행하지 않으며, 사용자 확인 후 다음 버전 후보를 생성/적용합니다.",
    }
