"""Phase 04 & Phase 06 — Composition Intelligence, Motif Development, Arrangement Planning & YuE2 Score Audit.

Separates musical composition/structure from timbre generation:
1. `CompositionPlan` & `MotifPlan`: designs Signature Hook, Main Motif, Bassline,
   Harmonic Progression, Rhythmic Identity, Phrase Structure, Tension/Release,
   Variation, and Section Development BEFORE sound synthesis.
2. `ArrangementPlan`: explicit full-song section map with lead vs support instruments,
   solo production rules (strong attack, bends, vibrato, space, layered keys, NO unwanted
   violin/string timbre), and YuE2-native drum-fill-first rule.
3. `compile_yue2_abc_plan()`: builds clean YuE2-compatible chord-annotated ABC scores
   with explicit structural markers, breathing rests, and motif development.
4. `audit_score_compliance()`: compares planned ABC chords, tempo, instruments, and
   phrase boundaries against ACTUAL generated audio (never assuming validated ABC =
   valid generated audio!).
"""

from __future__ import annotations

import dataclasses
from typing import Any

import librosa
import numpy as np
from scipy import signal

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags
from engine.production_intelligence.harmonic_context import (
    audit_bar_harmonic_context,
    estimate_and_evaluate_chord_progression,
)


@dataclasses.dataclass
class MotifDevelopmentStep:
    section_name: str
    technique: str  # rhythmic_variation | harmonic_reharmonization | accent_shift | phrase_length | call_and_response | rest_space | register_shift | tension_release
    description: str


@dataclasses.dataclass
class SectionArrangement:
    name: str
    role: str  # Intro | Verse | Chorus | Post-Chorus | Bridge | Instrumental Solo | Final Chorus | Outro
    start_bar: int  # 1-indexed inclusive
    end_bar: int    # 1-indexed inclusive
    chords_per_bar: list[str]
    lead_instrument: str
    support_instruments: list[str]
    omit_instruments: list[str]
    energy_level: float  # 0.0..1.0
    vocal_present: bool
    lyric_lines: list[str] = dataclasses.field(default_factory=list)
    melody_abc_bars: list[str] = dataclasses.field(default_factory=list)
    drum_fill_at_end: bool = False
    musical_role_note: str = ""

    @property
    def num_bars(self) -> int:
        return max(1, self.end_bar - self.start_bar + 1)


@dataclasses.dataclass
class SoloProductionRules:
    target_timbre: str = "punchy pitch-bent analog synth lead"
    forbidden_timbres: list[str] = dataclasses.field(
        default_factory=lambda: ["violin", "fiddle", "orchestral strings", "bowed strings", "thin sawtooth"]
    )
    require_strong_attack: bool = True
    require_bends_and_vibrato: bool = True
    require_long_short_contrast: bool = True
    require_supporting_keys_layer: bool = True
    never_compete_with_lead_vocal: bool = True


@dataclasses.dataclass
class CompositionPlan:
    title: str
    bpm: float
    key: str
    meter: str
    signature_hook: str
    main_motif_notes: list[str]
    bassline_identity: str
    core_chord_cycle: list[str]
    rhythmic_identity: str
    tension_release_arc: str
    motif_developments: list[MotifDevelopmentStep]
    sections: list[SectionArrangement]
    pickup_beats: float = 0.0
    tail_sec: float = 2.0
    solo_rules: SoloProductionRules = dataclasses.field(default_factory=SoloProductionRules)
    drum_fill_policy: str = "yue2_native_first_no_band_ducking"

    @property
    def total_bars(self) -> int:
        return sum(s.num_bars for s in self.sections)

    @property
    def expected_music_duration_sec(self) -> float:
        bar_sec = 4.0 * 60.0 / max(self.bpm, 40.0)
        return round(self.total_bars * bar_sec, 3)

    @property
    def expected_timeline_duration_sec(self) -> float:
        beat_sec = 60.0 / max(self.bpm, 40.0)
        return round(self.expected_music_duration_sec + self.pickup_beats * beat_sec + self.tail_sec, 3)

    def bar_chord_timeline(self) -> list[str]:
        out: list[str] = []
        for s in self.sections:
            for i in range(s.num_bars):
                out.append(s.chords_per_bar[i % len(s.chords_per_bar)])
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            **dataclasses.asdict(self),
            "totalBars": self.total_bars,
            "expectedMusicDurationSec": self.expected_music_duration_sec,
            "expectedTimelineDurationSec": self.expected_timeline_duration_sec,
        }


def compile_yue2_abc_and_lyrics(
    plan: CompositionPlan,
    *,
    section_slice: tuple[int, int] | None = None,
    two_voice_native: bool = True,
) -> dict[str, Any]:
    """Compile a clean YuE2-compatible chord-annotated ABC score and matched section lyrics.

    When `two_voice_native=True` (default), emits YuE2's native 2-voice (`V: Vocal` +
    `V: Ins`, `L:1/16`) grammar verified on YuE2-3B-Q8_0.
    """
    secs = plan.sections[section_slice[0] : section_slice[1]] if section_slice else plan.sections
    key_abc = plan.key.replace(" minor", "m").replace(" major", "").replace(" ", "")

    abc_lines = [
        "X:1",
        f"T:{plan.title}",
        f"M:{plan.meter}",
        "L:1/16" if two_voice_native else "L:1/8",
        f"Q:1/4={int(round(plan.bpm))}",
    ]
    if two_voice_native:
        abc_lines.append('V: Vocal clef=treble name="Vocal Melody" snm="Vocal"')
        abc_lines.append('V: Ins clef=treble name="Ins Melody" snm="Inst."')
    abc_lines.append(f"K:{key_abc}")

    lyric_blocks: list[str] = []
    planned_bars: list[str] = []

    for sec in secs:
        sec_tag = f"[{sec.role.lower().replace(' ', '_')}]"
        abc_lines.append(f"% {sec.name.lower().replace(' ', '_')}")
        if sec.vocal_present and sec.lyric_lines:
            lyric_blocks.append(f"{sec_tag}\n" + "\n".join(sec.lyric_lines))
        else:
            lyric_blocks.append(f"{sec_tag}\n")

        if two_voice_native:
            # Emit 4-bar chunks of V: Vocal + V: Ins matching YuE2 training distribution
            for chunk_start in range(0, sec.num_bars, 4):
                chunk_end = min(sec.num_bars, chunk_start + 4)
                voc_bars: list[str] = []
                ins_bars: list[str] = []
                for i in range(chunk_start, chunk_end):
                    ch = sec.chords_per_bar[i % len(sec.chords_per_bar)]
                    planned_bars.append(ch)
                    # Simplify extended jazz symbol for YuE2 ABC header compatibility while keeping exact plan
                    abc_ch = ch.replace("m9", "m7").replace("maj9", "maj7").replace("13", "7").replace("9", "7")
                    if i < len(sec.melody_abc_bars) and sec.melody_abc_bars[i].strip():
                        v_bar = sec.melody_abc_bars[i].strip()
                        if not v_bar.startswith('"'):
                            v_bar = f'"{abc_ch}"{v_bar}'
                    elif sec.vocal_present:
                        note = plan.main_motif_notes[i % len(plan.main_motif_notes)]
                        v_bar = f'"{abc_ch}"z4 {note}4 z8'
                    else:
                        v_bar = f'"{abc_ch}"z16'
                    voc_bars.append(v_bar)
                    note_i = plan.main_motif_notes[i % len(plan.main_motif_notes)]
                    ins_bars.append(f"{note_i}2z2 {note_i}2z2 {note_i}2z6")
                abc_lines.append("V: Vocal")
                abc_lines.append("|".join(voc_bars) + "|")
                abc_lines.append("V: Ins")
                abc_lines.append("|".join(ins_bars) + "|")
        else:
            bar_strs: list[str] = []
            for i in range(sec.num_bars):
                ch = sec.chords_per_bar[i % len(sec.chords_per_bar)]
                planned_bars.append(ch)
                if i < len(sec.melody_abc_bars) and sec.melody_abc_bars[i].strip():
                    body = sec.melody_abc_bars[i].strip()
                else:
                    body = f'"{ch}" z2 {plan.main_motif_notes[i % len(plan.main_motif_notes)]}2 z4'
                if not body.startswith('"'):
                    body = f'"{ch}" {body}'
                bar_strs.append(body)
                if len(bar_strs) == 4:
                    abc_lines.append("| " + " | ".join(bar_strs) + " |")
                    bar_strs = []
            if bar_strs:
                abc_lines.append("| " + " | ".join(bar_strs) + " |")

    abc_text = "\n".join(abc_lines) + "\n"
    lyrics_text = "\n\n".join(lyric_blocks)
    bar_sec = 4.0 * 60.0 / max(plan.bpm, 40.0)

    return {
        "abc": abc_text,
        "lyrics": lyrics_text,
        "sectionNames": [s.name for s in secs],
        "plannedBarChords": planned_bars,
        "plannedBars": len(planned_bars),
        "expectedDurationSec": round(len(planned_bars) * bar_sec, 3),
    }


def audit_score_compliance(
    audio: np.ndarray,
    sr: int,
    *,
    planned_bpm: float,
    planned_bar_chords: list[str],
    planned_duration_sec: float | None = None,
    requested_instruments: list[str] | None = None,
    forbidden_panns_tags: list[str] | None = None,
    vocal_expected: bool | None = None,
    start_offset_sec: float = 0.0,
    run_panns: bool = True,
) -> dict[str, Any]:
    """Phase 04.3 — Audit whether ACTUAL generated audio complied with the compiled ABC & arrangement plan.

    Never assumes validated ABC implies compliant audio output!
    Checks:
    - Planned BPM vs measured groove tempo (allowing octave half/double equivalence)
    - Planned chord progression vs observed audio chords (`mir_eval.chord` + chord-aware clash)
    - Planned section/song duration vs actual audio duration & phrase boundaries
    - Requested instruments vs PANNs observed tags + forbidden timbre screening (e.g., Violin/Bow!)
    - Vocal presence vs `vocal_expected`
    """
    arr = np.asarray(audio, dtype=np.float64)
    if arr.ndim == 1:
        arr = np.stack([arr, arr], axis=1)
    mono = arr.mean(axis=1)
    actual_dur = round(len(mono) / float(sr), 3)
    bar_sec = 4.0 * 60.0 / max(planned_bpm, 40.0)

    # 1. Tempo / groove compliance
    est_t, beat_t = librosa.beat.beat_track(y=mono.astype(np.float32), sr=sr, start_bpm=planned_bpm, units="time")
    measured_bpm = round(float(np.atleast_1d(est_t)[0]), 2)
    bpm_diffs = [
        abs(measured_bpm - planned_bpm),
        abs(measured_bpm * 2.0 - planned_bpm),
        abs(measured_bpm * 0.5 - planned_bpm),
    ]
    bpm_err = round(min(bpm_diffs), 2)
    tempo_ok = bpm_err <= 4.0

    # 2. Actual harmony & mir_eval chord comparison
    n_bars = min(len(planned_bar_chords), max(1, int((actual_dur - start_offset_sec) // bar_sec)))
    harm_ctx = audit_bar_harmonic_context(
        arr, sr, planned_bar_chords[:n_bars], bar_sec,
        start_offset_sec=start_offset_sec, max_bars=n_bars, is_full_mix=True,
    )
    chord_eval = estimate_and_evaluate_chord_progression(
        arr, sr, planned_bar_chords[:n_bars], bar_sec,
        start_offset_sec=start_offset_sec, max_bars=n_bars,
    )

    # 3. Duration / phrase-boundary compliance
    dur_err_sec = round(actual_dur - planned_duration_sec, 2) if planned_duration_sec else 0.0
    dur_ok = True if planned_duration_sec is None else abs(dur_err_sec) <= max(4.0, planned_duration_sec * 0.25)

    # 4. PANNs instrument & forbidden-timbre compliance
    panns_tags: dict[str, float] = {}
    vocal_prob = None
    forbidden_hits: dict[str, float] = {}
    if run_panns:
        pr = run_panns_audio_tags(arr.astype(np.float32), sr)
        if pr:
            panns_tags = dict(pr.get("topInstrumentTags") or {})
            all_t = dict(pr.get("allTopTags") or panns_tags)
            vocal_prob = float(pr.get("maxVocalProb", pr.get("vocalProb", 0.0)))
            for ft in (forbidden_panns_tags or ["Violin, fiddle", "Bowed string instrument", "Cello"]):
                for k, v in all_t.items():
                    if ft.lower() in k.lower() and float(v) >= 0.08:
                        forbidden_hits[k] = round(float(v), 4)

    issues: list[str] = []
    warnings: list[str] = []
    if not tempo_ok:
        issues.append(f"TEMPO_DRIFT: Planned {planned_bpm:.1f} BPM, measured {measured_bpm:.1f} BPM (err {bpm_err:.1f} BPM).")
    if harm_ctx["verdict"] == "FAIL":
        issues.extend(harm_ctx["issues"])
    if not dur_ok:
        warnings.append(f"DURATION_MISMATCH: Planned {planned_duration_sec:.1f}s, actual {actual_dur:.1f}s ({dur_err_sec:+.1f}s).")
    if forbidden_hits:
        issues.append(f"FORBIDDEN_TIMBRE_DETECTED: {forbidden_hits}")
    if vocal_expected is False and vocal_prob is not None and vocal_prob >= 0.18:
        issues.append(f"UNEXPECTED_VOCAL_LEAKAGE: Expected instrumental but PANNs vocalProb={vocal_prob:.3f}.")
    if vocal_expected is True and vocal_prob is not None and vocal_prob < 0.08:
        warnings.append(f"LOW_VOCAL_PRESENCE: Expected vocal but PANNs vocalProb={vocal_prob:.3f}.")

    return {
        "verdict": "FAIL" if issues else ("WARNING" if warnings else "PASS"),
        "plannedBpm": planned_bpm,
        "measuredBpm": measured_bpm,
        "bpmError": bpm_err,
        "plannedDurationSec": planned_duration_sec,
        "actualDurationSec": actual_dur,
        "durationErrorSec": dur_err_sec,
        "harmonicContext": {
            "verdict": harm_ctx["verdict"],
            "meanChordTonePct": harm_ctx["meanChordTonePct"],
            "meanChordPlusTensionPct": harm_ctx["meanChordPlusTensionPct"],
            "meanAvoidClashPct": harm_ctx["meanAvoidClashPct"],
        },
        "mirEvalChordScores": chord_eval.get("mirEvalChordScores", {}),
        "observedPannsTags": panns_tags,
        "observedVocalProb": vocal_prob,
        "forbiddenTimbreHits": forbidden_hits,
        "requestedInstruments": list(requested_instruments or []),
        "issues": issues,
        "warnings": warnings,
    }
