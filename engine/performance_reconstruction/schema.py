"""Continuous High-Fidelity Performance Representation (IR) for Guitar and Drums."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PitchBendPoint:
    offset_sec: float  # seconds relative to note onset
    cents: float       # pitch deviation in cents relative to base midi_pitch


@dataclass
class VibratoProfile:
    rate_hz: float = 0.0
    depth_cents: float = 0.0
    onset_delay_sec: float = 0.0
    detected: bool = False


@dataclass
class GuitarNoteEvent:
    note_id: str
    onset_sec: float
    offset_sec: float
    duration_sec: float
    midi_pitch: int
    pitch_hz: float
    velocity: float               # 0.0 .. 1.0 calibrated dynamic level
    peak_dbfs: float
    accent_score: float           # relative to local rolling dynamic median
    microtiming_ms: float         # signed ms offset relative to nearest 16th-note beat grid
    picking_attack_ms: float      # 10% -> 90% transient rise time (estimated)
    muting_score: float           # 0.0 (open sustain) .. 1.0 (tight palm mute / dead chuck)
    is_palm_muted: bool = False
    is_dead_chuck: bool = False
    pitch_bend_curve: List[PitchBendPoint] = field(default_factory=list)
    vibrato: VibratoProfile = field(default_factory=VibratoProfile)
    phrase_id: int = 0
    bar_index: int = 0
    beat_position: float = 0.0
    string_index: int = 0         # 0=low E .. 5=high E (heuristic fretboard estimate)
    fret_index: int = 0
    role_tag: str = "extracted"   # "extracted" | "developed_double_stop" | "developed_variation"


@dataclass
class PhraseUnit:
    phrase_id: int
    start_sec: float
    end_sec: float
    bar_start: int
    bar_end: int
    note_count: int
    rest_before_sec: float
    rest_after_sec: float
    peak_dbfs: float
    motif_cluster_id: int = 0


@dataclass
class GuitarPerformanceIR:
    source_wav: str
    sample_rate: int
    duration_sec: float
    bpm: float
    key_estimate: str
    bars: int
    beat_times_sec: List[float]
    notes: List[GuitarNoteEvent]
    phrases: List[PhraseUnit]
    riff_motif_bars: List[List[int]]  # groups of bar indices sharing high pitch/rhythm self-similarity
    extractability_audit: Dict[str, List[str]] = field(default_factory=dict)
    summary_stats: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DrumHitEvent:
    hit_id: str
    drum_class: str               # "kick" | "snare" | "hihat" | "crash" | "tom"
    onset_sec: float
    velocity: float               # 0.0 .. 1.0
    peak_dbfs: float
    is_ghost_note: bool
    microtiming_ms: float         # signed ms offset vs beat/subdivision grid
    bar_index: int
    beat_position: float
    is_fill_in: bool = False


@dataclass
class GroovePocketProfile:
    bpm: float
    snare_mean_layback_ms: float   # positive = laid back behind beat; negative = pushing ahead
    snare_timing_std_ms: float
    kick_mean_offset_ms: float
    kick_timing_std_ms: float
    ghost_note_count: int
    fill_in_bars: List[int]


@dataclass
class DrumPerformanceIR:
    source_wav: str
    sample_rate: int
    duration_sec: float
    bpm: float
    bars: int
    beat_times_sec: List[float]
    hits: List[DrumHitEvent]
    groove_pocket: GroovePocketProfile
    extractability_audit: Dict[str, List[str]] = field(default_factory=dict)
    summary_stats: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
