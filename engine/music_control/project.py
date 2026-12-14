"""Phase 08 Section 04 — Editable Structured MusicProject Schema & CoordinateMapper.

Represents any song as structured, versioned, editable musical data without hardcoding
song filenames or timestamps:
  - TempoMap & BeatMap
  - ChordTimeline
  - MelodyEvents
  - Motif & Phrase list
  - InstrumentActivity
  - Arrangement sections
  - Dynamics contour
  - SemanticTokenMap (25 Hz YuE2 codec token coordinate links)
  - AcousticLatentMap ([T_lat, 64] float32 latents + noise runs)
  - SourceAudioMapping (immutable root + piecewise clip provenance + protected spans)
  - VersionHistory (lineage, deterministic vs stochastic provenance, approval states)
"""

from __future__ import annotations

import dataclasses
import json
import math
import time
import uuid
from pathlib import Path
from typing import Any

import numpy as np

from engine.yue2_studio.assets import sha256_file

YUE2_FRAME_RATE = 25
YUE2_HOP_SAMPLES = 1920
DEFAULT_SAMPLE_RATE = 48000


class UnsupportedControlError(RuntimeError):
    """Raised when an operation is structurally unsupported or missing required representations."""


@dataclasses.dataclass
class TempoSegment:
    start_sec: float
    end_sec: float
    bpm: float
    time_signature: str = "4/4"

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> TempoSegment:
        return cls(**d)


@dataclasses.dataclass
class TempoMap:
    nominal_bpm: float
    segments: list[TempoSegment] = dataclasses.field(default_factory=list)
    is_variable: bool = False

    def bpm_at(self, sec: float) -> float:
        for seg in self.segments:
            if seg.start_sec <= sec <= seg.end_sec:
                return seg.bpm
        return self.nominal_bpm

    def to_dict(self) -> dict[str, Any]:
        return {
            "nominal_bpm": self.nominal_bpm,
            "segments": [s.to_dict() for s in self.segments],
            "is_variable": self.is_variable,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> TempoMap:
        return cls(
            nominal_bpm=float(d["nominal_bpm"]),
            segments=[TempoSegment.from_dict(s) for s in d.get("segments", [])],
            is_variable=bool(d.get("is_variable", False)),
        )


@dataclasses.dataclass
class BeatMap:
    beats_sec: list[float]
    downbeats_sec: list[float]
    beats_per_bar: int = 4
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> BeatMap:
        return cls(
            beats_sec=[float(x) for x in d.get("beats_sec", [])],
            downbeats_sec=[float(x) for x in d.get("downbeats_sec", [])],
            beats_per_bar=int(d.get("beats_per_bar", 4)),
            confidence=float(d.get("confidence", 0.0)),
        )


@dataclasses.dataclass
class ChordEvent:
    bar_index: int
    start_sec: float
    end_sec: float
    symbol: str
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ChordEvent:
        return cls(**d)


@dataclasses.dataclass
class MelodyEvent:
    start_sec: float
    duration_sec: float
    midi_pitch: float
    voice: str = "vocal"
    velocity: float = 0.8
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> MelodyEvent:
        return cls(**d)


@dataclasses.dataclass
class MotifSpec:
    motif_id: str
    role: str
    start_bar: int
    end_bar: int
    pitch_classes: list[int] = dataclasses.field(default_factory=list)
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> MotifSpec:
        return cls(**d)


@dataclasses.dataclass
class PhraseSpec:
    phrase_id: str
    section_id: str
    start_sec: float
    end_sec: float
    start_bar: int
    end_bar: int
    lyric_text: str = ""
    has_vocal: bool = True
    breathing_tail_sec: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> PhraseSpec:
        return cls(**d)


@dataclasses.dataclass
class InstrumentActivityWindow:
    start_sec: float
    end_sec: float
    stem_rms_db: dict[str, float] = dataclasses.field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> InstrumentActivityWindow:
        return cls(
            start_sec=float(d["start_sec"]),
            end_sec=float(d["end_sec"]),
            stem_rms_db={str(k): float(v) for k, v in d.get("stem_rms_db", {}).items()},
        )


@dataclasses.dataclass
class ArrangementSection:
    section_id: str
    name: str
    role: str
    start_bar: int
    end_bar: int
    start_sec: float
    end_sec: float
    energy_level: str = "medium"
    active_instruments: list[str] = dataclasses.field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ArrangementSection:
        return cls(**d)


@dataclasses.dataclass
class DynamicsPoint:
    bar_index: int
    time_sec: float
    rms_db: float
    peak_db: float

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> DynamicsPoint:
        return cls(**d)


@dataclasses.dataclass
class TokenSpanLink:
    project_start_sec: float
    project_end_sec: float
    source_start_frame: int
    source_end_frame: int
    source_id: str = "root"

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> TokenSpanLink:
        return cls(**d)


@dataclasses.dataclass
class SemanticTokenMap:
    tokens_path: str = ""
    frame_rate_hz: int = YUE2_FRAME_RATE
    total_frames: int = 0
    links: list[TokenSpanLink] = dataclasses.field(default_factory=list)

    def available(self) -> bool:
        return bool(self.tokens_path) and Path(self.tokens_path).is_file() and self.total_frames > 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "tokens_path": self.tokens_path,
            "frame_rate_hz": self.frame_rate_hz,
            "total_frames": self.total_frames,
            "links": [l.to_dict() for l in self.links],
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> SemanticTokenMap:
        return cls(
            tokens_path=str(d.get("tokens_path", "")),
            frame_rate_hz=int(d.get("frame_rate_hz", YUE2_FRAME_RATE)),
            total_frames=int(d.get("total_frames", 0)),
            links=[TokenSpanLink.from_dict(x) for x in d.get("links", [])],
        )


@dataclasses.dataclass
class AcousticLatentMap:
    latents_path: str = ""
    latent_dim: int = 64
    total_frames: int = 0
    noise_runs: list[list[int]] = dataclasses.field(default_factory=list)

    def available(self) -> bool:
        return bool(self.latents_path) and Path(self.latents_path).is_file() and self.total_frames > 0

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> AcousticLatentMap:
        return cls(
            latents_path=str(d.get("latents_path", "")),
            latent_dim=int(d.get("latent_dim", 64)),
            total_frames=int(d.get("total_frames", 0)),
            noise_runs=[[int(v) for v in row] for row in d.get("noise_runs", [])],
        )


@dataclasses.dataclass
class SourceAudioSpan:
    project_start_sec: float
    project_end_sec: float
    source_path: str
    source_start_sec: float
    source_end_sec: float
    protected: bool = True

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> SourceAudioSpan:
        return cls(**d)


@dataclasses.dataclass
class SourceAudioMapping:
    root_master_path: str
    root_master_sha256: str
    active_master_path: str
    active_master_sha256: str
    sample_rate: int
    channels: int
    duration_sec: float
    stems: dict[str, str] = dataclasses.field(default_factory=dict)
    spans: list[SourceAudioSpan] = dataclasses.field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root_master_path": self.root_master_path,
            "root_master_sha256": self.root_master_sha256,
            "active_master_path": self.active_master_path,
            "active_master_sha256": self.active_master_sha256,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "duration_sec": self.duration_sec,
            "stems": dict(self.stems),
            "spans": [s.to_dict() for s in self.spans],
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> SourceAudioMapping:
        return cls(
            root_master_path=str(d["root_master_path"]),
            root_master_sha256=str(d["root_master_sha256"]),
            active_master_path=str(d["active_master_path"]),
            active_master_sha256=str(d["active_master_sha256"]),
            sample_rate=int(d["sample_rate"]),
            channels=int(d["channels"]),
            duration_sec=float(d["duration_sec"]),
            stems={str(k): str(v) for k, v in d.get("stems", {}).items()},
            spans=[SourceAudioSpan.from_dict(s) for s in d.get("spans", [])],
        )


@dataclasses.dataclass
class ProjectVersionNode:
    version_id: str
    parent_version_id: str | None
    created_at: float
    operation: str
    execution_mode: str  # "deterministic_edit" | "stochastic_generation" | "import"
    master_wav_path: str
    master_wav_sha256: str
    tokens_path: str = ""
    latents_path: str = ""
    abc_path: str = ""
    noise_runs: list[list[int]] = dataclasses.field(default_factory=list)
    approval_state: str = "MUSICAL_QUALITY_UNVERIFIED"
    protected_spans_sec: list[list[float]] = dataclasses.field(default_factory=list)
    parameters: dict[str, Any] = dataclasses.field(default_factory=dict)
    audit_summary: dict[str, Any] = dataclasses.field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ProjectVersionNode:
        return cls(**d)


@dataclasses.dataclass
class ResolvedCoordinate:
    project_sec: float
    source_sec: float
    bar_index: int
    beat_in_bar: float
    token_frame: int
    latent_frame: int
    sample_index: int

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


class CoordinateMapper:
    """Bidirectional mapper linking project time <-> original generation time <-> bar/beat <-> 25 Hz token <-> sample."""

    def __init__(self, project: MusicProject) -> None:
        self.project = project

    def project_sec_to_coords(self, project_sec: float) -> ResolvedCoordinate:
        sec = max(0.0, min(float(project_sec), float(self.project.source_audio.duration_sec)))
        sr = int(self.project.source_audio.sample_rate)
        sample_idx = int(round(sec * sr))

        # Resolve source_sec via piecewise SourceAudioSpan links
        src_sec = sec
        for sp in self.project.source_audio.spans:
            if sp.project_start_sec - 1e-6 <= sec <= sp.project_end_sec + 1e-6:
                span_len = max(sp.project_end_sec - sp.project_start_sec, 1e-9)
                frac = (sec - sp.project_start_sec) / span_len
                src_sec = sp.source_start_sec + frac * (sp.source_end_sec - sp.source_start_sec)
                break

        # Resolve token_frame via piecewise SemanticTokenMap links (or direct 25 Hz fallback)
        tok_frame = int(round(src_sec * self.project.semantic_tokens.frame_rate_hz))
        for lk in self.project.semantic_tokens.links:
            if lk.project_start_sec - 1e-6 <= sec <= lk.project_end_sec + 1e-6:
                span_len = max(lk.project_end_sec - lk.project_start_sec, 1e-9)
                frac = (sec - lk.project_start_sec) / span_len
                tok_frame = int(round(lk.source_start_frame + frac * (lk.source_end_frame - lk.source_start_frame)))
                break
        if self.project.semantic_tokens.total_frames > 0:
            tok_frame = max(0, min(tok_frame, self.project.semantic_tokens.total_frames))

        lat_frame = tok_frame
        if self.project.acoustic_latents.total_frames > 0:
            lat_frame = max(0, min(lat_frame, self.project.acoustic_latents.total_frames))

        # Resolve bar & beat via BeatMap downbeats (or nominal tempo fallback)
        bar_idx, beat_in_bar = self._sec_to_bar_beat(sec)
        return ResolvedCoordinate(
            project_sec=round(sec, 6),
            source_sec=round(src_sec, 6),
            bar_index=bar_idx,
            beat_in_bar=round(beat_in_bar, 4),
            token_frame=tok_frame,
            latent_frame=lat_frame,
            sample_index=sample_idx,
        )

    def _sec_to_bar_beat(self, sec: float) -> tuple[int, float]:
        bm = self.project.beat_map
        bpb = max(1, bm.beats_per_bar)
        if bm.downbeats_sec and len(bm.downbeats_sec) >= 2:
            arr = np.asarray(bm.downbeats_sec, dtype=np.float64)
            idx = int(np.searchsorted(arr, sec, side="right")) - 1
            if idx < 0:
                bar_dur = max(arr[1] - arr[0], 0.25)
                beat_pos = 1.0 + max(0.0, (sec - (arr[0] - bar_dur)) / bar_dur) * bpb
                return 1, min(float(bpb) + 0.999, beat_pos)
            if idx >= len(arr) - 1:
                bar_dur = max(arr[-1] - arr[-2], 0.25)
                extra = (sec - arr[-1]) / bar_dur
                extra_bars = int(math.floor(extra))
                rem = (extra - extra_bars) * bpb
                return len(arr) + extra_bars, 1.0 + rem
            bar_dur = max(arr[idx + 1] - arr[idx], 0.25)
            rem_beats = ((sec - arr[idx]) / bar_dur) * bpb
            return idx + 1, 1.0 + rem_beats
        bpm = max(40.0, self.project.tempo_map.bpm_at(sec))
        beat_sec = 60.0 / bpm
        total_beats = sec / beat_sec
        bar_idx = int(total_beats // bpb) + 1
        beat_in_bar = 1.0 + (total_beats % bpb)
        return bar_idx, beat_in_bar

    def bar_beat_to_coords(self, bar_index: int, beat_in_bar: float = 1.0) -> ResolvedCoordinate:
        bm = self.project.beat_map
        bpb = max(1, bm.beats_per_bar)
        bar_i = max(1, int(bar_index))
        b_off = max(0.0, float(beat_in_bar) - 1.0)
        if bm.downbeats_sec and len(bm.downbeats_sec) >= 2:
            arr = bm.downbeats_sec
            if bar_i <= len(arr):
                t0 = arr[bar_i - 1]
                bar_dur = (arr[bar_i] - t0) if bar_i < len(arr) else (arr[-1] - arr[-2])
                sec = t0 + (b_off / bpb) * max(bar_dur, 0.25)
            else:
                bar_dur = max(arr[-1] - arr[-2], 0.25)
                sec = arr[-1] + ((bar_i - len(arr)) + b_off / bpb) * bar_dur
        else:
            beat_sec = 60.0 / max(40.0, self.project.tempo_map.nominal_bpm)
            sec = ((bar_i - 1) * bpb + b_off) * beat_sec
        return self.project_sec_to_coords(sec)

    def beat_aligned_frame_counts(
        self,
        target_frames: int,
        *,
        at_sec: float = 0.0,
        max_delta_beats: float = 2.0,
        step_beats: float = 0.5,
    ) -> list[int]:
        """Compute exact beat-phase-preserving frame counts for yue-edit allowed_counts."""
        bpm = max(40.0, self.project.tempo_map.bpm_at(at_sec))
        frames_per_beat = (60.0 / bpm) * float(self.project.semantic_tokens.frame_rate_hz)
        step = max(0.25, float(step_beats))
        n_steps = int(round(max_delta_beats / step))
        counts: set[int] = set()
        for k in range(-n_steps, n_steps + 1):
            c = int(round(target_frames + k * step * frames_per_beat))
            if c >= 1:
                counts.add(c)
        return sorted(counts)

    def shift_coordinates_after_delta(self, pivot_sec: float, delta_sec: float) -> None:
        """Shift downstream BeatMap, Arrangement, Phrases, Chords, Dynamics, and Spans after a duration edit."""
        if abs(delta_sec) < 1e-9:
            return
        self.project.source_audio.duration_sec = round(self.project.source_audio.duration_sec + delta_sec, 6)
        self.project.beat_map.beats_sec = [
            round(t + delta_sec, 6) if t >= pivot_sec else t for t in self.project.beat_map.beats_sec
        ]
        self.project.beat_map.downbeats_sec = [
            round(t + delta_sec, 6) if t >= pivot_sec else t for t in self.project.beat_map.downbeats_sec
        ]
        for sec in self.project.arrangement:
            if sec.start_sec >= pivot_sec:
                sec.start_sec = round(sec.start_sec + delta_sec, 6)
            if sec.end_sec >= pivot_sec:
                sec.end_sec = round(sec.end_sec + delta_sec, 6)
        for ph in self.project.phrases:
            if ph.start_sec >= pivot_sec:
                ph.start_sec = round(ph.start_sec + delta_sec, 6)
            if ph.end_sec >= pivot_sec:
                ph.end_sec = round(ph.end_sec + delta_sec, 6)
        for ch in self.project.chord_timeline:
            if ch.start_sec >= pivot_sec:
                ch.start_sec = round(ch.start_sec + delta_sec, 6)
            if ch.end_sec >= pivot_sec:
                ch.end_sec = round(ch.end_sec + delta_sec, 6)
        for dp in self.project.dynamics:
            if dp.time_sec >= pivot_sec:
                dp.time_sec = round(dp.time_sec + delta_sec, 6)


@dataclasses.dataclass
class MusicProject:
    project_id: str
    title: str
    project_dir: str
    created_at: float
    key: str
    style_prompt: str
    lyrics: str
    abc_path: str
    tempo_map: TempoMap
    beat_map: BeatMap
    chord_timeline: list[ChordEvent]
    melody_events: list[MelodyEvent]
    motifs: list[MotifSpec]
    phrases: list[PhraseSpec]
    instrument_activity: list[InstrumentActivityWindow]
    arrangement: list[ArrangementSection]
    dynamics: list[DynamicsPoint]
    semantic_tokens: SemanticTokenMap
    acoustic_latents: AcousticLatentMap
    source_audio: SourceAudioMapping
    active_version_id: str
    versions: list[ProjectVersionNode] = dataclasses.field(default_factory=list)
    metadata: dict[str, Any] = dataclasses.field(default_factory=dict)

    @property
    def mapper(self) -> CoordinateMapper:
        return CoordinateMapper(self)

    def get_version(self, version_id: str) -> ProjectVersionNode:
        for v in self.versions:
            if v.version_id == version_id:
                return v
        raise KeyError(f"Unknown version_id: {version_id}")

    def active_version(self) -> ProjectVersionNode:
        return self.get_version(self.active_version_id)

    def last_approved_version(self) -> ProjectVersionNode:
        for v in reversed(self.versions):
            if v.approval_state == "USER_APPROVED":
                return v
        return self.versions[0]

    def manifest_path(self) -> Path:
        return Path(self.project_dir) / "music_project.json"

    def save(self) -> Path:
        p = self.manifest_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(p)
        return p

    def to_dict(self) -> dict[str, Any]:
        return {
            "schemaVersion": "phase08.music_project.v1",
            "project_id": self.project_id,
            "title": self.title,
            "project_dir": self.project_dir,
            "created_at": self.created_at,
            "key": self.key,
            "style_prompt": self.style_prompt,
            "lyrics": self.lyrics,
            "abc_path": self.abc_path,
            "tempo_map": self.tempo_map.to_dict(),
            "beat_map": self.beat_map.to_dict(),
            "chord_timeline": [c.to_dict() for c in self.chord_timeline],
            "melody_events": [m.to_dict() for m in self.melody_events],
            "motifs": [m.to_dict() for m in self.motifs],
            "phrases": [p.to_dict() for p in self.phrases],
            "instrument_activity": [a.to_dict() for a in self.instrument_activity],
            "arrangement": [s.to_dict() for s in self.arrangement],
            "dynamics": [d.to_dict() for d in self.dynamics],
            "semantic_tokens": self.semantic_tokens.to_dict(),
            "acoustic_latents": self.acoustic_latents.to_dict(),
            "source_audio": self.source_audio.to_dict(),
            "active_version_id": self.active_version_id,
            "versions": [v.to_dict() for v in self.versions],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> MusicProject:
        return cls(
            project_id=str(d["project_id"]),
            title=str(d["title"]),
            project_dir=str(d["project_dir"]),
            created_at=float(d["created_at"]),
            key=str(d.get("key", "C major")),
            style_prompt=str(d.get("style_prompt", "")),
            lyrics=str(d.get("lyrics", "")),
            abc_path=str(d.get("abc_path", "")),
            tempo_map=TempoMap.from_dict(d["tempo_map"]),
            beat_map=BeatMap.from_dict(d["beat_map"]),
            chord_timeline=[ChordEvent.from_dict(x) for x in d.get("chord_timeline", [])],
            melody_events=[MelodyEvent.from_dict(x) for x in d.get("melody_events", [])],
            motifs=[MotifSpec.from_dict(x) for x in d.get("motifs", [])],
            phrases=[PhraseSpec.from_dict(x) for x in d.get("phrases", [])],
            instrument_activity=[InstrumentActivityWindow.from_dict(x) for x in d.get("instrument_activity", [])],
            arrangement=[ArrangementSection.from_dict(x) for x in d.get("arrangement", [])],
            dynamics=[DynamicsPoint.from_dict(x) for x in d.get("dynamics", [])],
            semantic_tokens=SemanticTokenMap.from_dict(d["semantic_tokens"]),
            acoustic_latents=AcousticLatentMap.from_dict(d["acoustic_latents"]),
            source_audio=SourceAudioMapping.from_dict(d["source_audio"]),
            active_version_id=str(d["active_version_id"]),
            versions=[ProjectVersionNode.from_dict(v) for v in d.get("versions", [])],
            metadata=dict(d.get("metadata", {})),
        )

    @classmethod
    def load(cls, project_dir_or_manifest: Path | str) -> MusicProject:
        p = Path(project_dir_or_manifest)
        if p.is_dir():
            p = p / "music_project.json"
        return cls.from_dict(json.loads(p.read_text(encoding="utf-8")))


def make_version_id(prefix: str = "ver") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"
