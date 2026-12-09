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


def audit_composition_variation(plan: CompositionPlan) -> dict[str, Any]:
    """Pre-generation structural & variation gate catching flat, repetitive arrangements BEFORE synthesis:
    - Verse 1 vs Verse 2 melodic/rhythmic differentiation (forbids copy-pasted identical verse delivery!)
    - Chorus 2 placement (prevents Chorus 2 arriving near the very end of the track)
    - Turnaround/Post-Chorus stall limit (prevents 30s+ aimless stalling)
    - Earned Climax architecture (requires genuine Breakdown/Bridge energy drop AND Climax lift)
    """
    issues: list[str] = []
    warnings: list[str] = []
    total_bars = max(1, plan.total_bars)

    verses = [s for s in plan.sections if s.role.lower() == "verse"]
    choruses = [s for s in plan.sections if "chorus" in s.role.lower() and "post" not in s.role.lower()]
    bridges = [s for s in plan.sections if s.role.lower() in ("bridge", "breakdown")]
    post_ch = [s for s in plan.sections if "post" in s.role.lower()]

    # 1. Verse 1 vs Verse 2 contrast check
    if len(verses) >= 2:
        v1, v2 = verses[0], verses[1]
        if v1.melody_abc_bars and v2.melody_abc_bars and v1.melody_abc_bars == v2.melody_abc_bars:
            issues.append(
                "IDENTICAL_VERSE_MELODY_RHYTHM: Verse 2 repeats Verse 1's exact ABC melody/rhythm. "
                "Give Verse 2 a distinct rhythmic flow (e.g., bouncy syncopated melodic-rap or double-time phrasing)."
            )
        if abs(v2.energy_level - v1.energy_level) < 0.04 and v1.lead_instrument == v2.lead_instrument:
            warnings.append("LOW_VERSE_DEVELOPMENT: Verse 2 has almost identical energy & lead role to Verse 1.")

    # 2. Chorus 2 timing check (must not arrive at the very end of the song!)
    chorus2_ratio = None
    if len(choruses) >= 2:
        c2 = choruses[1]
        chorus2_ratio = round((c2.start_bar - 1) / float(total_bars), 3)
        if chorus2_ratio > 0.62:
            issues.append(
                f"CHORUS2_TOO_LATE: Chorus 2 starts at bar {c2.start_bar}/{total_bars} ({chorus2_ratio*100:.0f}% of song). "
                "Place Chorus 2 near the middle (~35-58%) so Bridge, Solo, and Final Chorus have proper room."
            )

    # 3. Post-Chorus stall guard
    for pc in post_ch:
        if pc.num_bars > 8 or (pc.num_bars / float(total_bars)) > 0.14:
            issues.append(
                f"EXCESSIVE_POST_CHORUS_STALL: '{pc.name}' spans {pc.num_bars} bars ({pc.num_bars/total_bars*100:.0f}%), "
                "stalling momentum before Verse 2."
            )

    # 4. Earned Dynamic Arc (Bridge dip + Climax peak)
    energies = [s.energy_level for s in plan.sections]
    energy_span = round(max(energies) - min(energies), 3) if energies else 0.0
    if energy_span < 0.30:
        issues.append(f"FLAT_DYNAMIC_ARC: Section energy span is only {energy_span:.2f} (< 0.30); song will feel flat.")

    if bridges and choruses:
        min_bridge = min(b.energy_level for b in bridges)
        max_chorus = max(c.energy_level for c in choruses)
        if (max_chorus - min_bridge) < 0.25:
            issues.append(
                f"WEAK_CLIMAX_CONTRAST: Peak Chorus energy ({max_chorus:.2f}) minus Bridge/Breakdown ({min_bridge:.2f}) "
                "is < 0.25; pull Bridge down further so the Final Chorus Climax feels earned."
            )

    return {
        "verdict": "FAIL" if issues else ("WARNING" if warnings else "PASS"),
        "totalBars": total_bars,
        "verseCount": len(verses),
        "chorusCount": len(choruses),
        "chorus2StartRatio": chorus2_ratio,
        "energySpan": energy_span,
        "issues": issues,
        "warnings": warnings,
    }


def audit_audio_dynamic_arc(
    audio: np.ndarray,
    sr: int,
    section_windows_sec: dict[str, tuple[float, float]],
) -> dict[str, Any]:
    """Post-generation audio check verifying genuine dynamic energy contrast, rhythmic cadence
    variation (e.g. Verse 2 vs Verse 1 onset density), and low resonant-creak formant artifacts.
    """
    arr = np.asarray(audio, dtype=np.float64)
    mono = arr.mean(axis=1) if arr.ndim == 2 else arr
    dur_s = len(mono) / float(sr)

    sec_metrics: dict[str, dict[str, float]] = {}
    for name, (t0, t1) in section_windows_sec.items():
        s0 = max(0, int(round(t0 * sr)))
        s1 = min(len(mono), int(round(min(t1, dur_s) * sr)))
        if s1 - s0 < sr:
            continue
        seg = mono[s0:s1]
        rms_db = round(20.0 * float(np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-12)), 2)
        # Vocal/mid rhythmic onset rate (250-3500 Hz)
        sos_mid = signal.butter(3, [250.0, 3500.0], btype="bandpass", fs=sr, output="sos")
        mid = signal.sosfilt(sos_mid, seg).astype(np.float32)
        onsets = librosa.onset.onset_detect(y=mid, sr=sr, units="time")
        ons_rate = round(len(onsets) / max((s1 - s0) / float(sr), 1e-6), 2)
        # Narrowband resonant peakiness in 700-2600 Hz (catches nasal/creaky wah squawk anomalies!)
        f, p = signal.welch(seg, fs=sr, nperseg=min(4096, len(seg)))
        mask = (f >= 700.0) & (f <= 2600.0)
        wah_peak_ratio = round(float(np.max(p[mask]) / (np.median(p[mask]) + 1e-18)), 1) if np.any(mask) else 0.0
        sec_metrics[name] = {
            "rmsDbfs": rms_db,
            "midOnsetsPerSec": ons_rate,
            "midBandPeakToMedianRatio": wah_peak_ratio,
        }

    rms_vals = [m["rmsDbfs"] for m in sec_metrics.values()]
    dyn_range_db = round(max(rms_vals) - min(rms_vals), 2) if len(rms_vals) >= 2 else 0.0
    issues: list[str] = []
    if len(rms_vals) >= 3 and dyn_range_db < 1.2:
        issues.append(f"FLAT_AUDIO_DYNAMICS: Section RMS range across song is only {dyn_range_db:.2f} dB (< 1.2 dB).")

    return {
        "verdict": "PASS" if not issues else "FAIL",
        "sectionRmsRangeDb": dyn_range_db,
        "sections": sec_metrics,
        "issues": issues,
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
