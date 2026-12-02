"""Immutable Song Asset, Selective Edit Asset, Edit Contract, and Cross-Agent Store (Phase 06.0)."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import tempfile
import time
import uuid
from enum import Enum
from pathlib import Path
from typing import Any


class ApprovalState(str, Enum):
    MUSICAL_QUALITY_UNVERIFIED = "MUSICAL_QUALITY_UNVERIFIED"
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


def sha256_file(path: Path | str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=str(path.parent), delete=False, suffix=".tmp"
    ) as tmp:
        json.dump(payload, tmp, ensure_ascii=False, indent=2)
        tmp.flush()
        os.fsync(tmp.fileno())
        tmp_path = Path(tmp.name)
    os.replace(tmp_path, path)


@dataclasses.dataclass
class EditScopeReport:
    """Explicit 3-way scope separation required by Phase 06.0 Section 7.4."""

    ar_context_frames: int
    ar_generated_frames: int
    ar_chosen_frames: int
    nar_windows_frames: list[list[int]]
    changed_latent_range_frames: list[int]
    held_latent_frames: int
    decode_window_frames: list[int]
    audio_modified_range_sec: list[float]
    protected_prefix_sec: float
    protected_suffix_start_sec: float

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EditScopeReport":
        return cls(**data)


@dataclasses.dataclass
class SongAsset:
    """Persistent internal representation of a YuE2 song version (Phase 06.0 Section 5.1)."""

    song_id: str
    root_song_id: str
    parent_version_id: str | None
    version_number: int
    title: str
    created_at: float

    # Immutable master & active version WAV
    original_master_path: str
    original_master_sha256: str
    master_wav_path: str
    master_wav_sha256: str

    # YuE2 internal artifacts
    abc_score_path: str
    semantic_tokens_path: str
    acoustic_latents_path: str
    noise_runs: list[list[int]]
    frame_count: int
    sample_rate: int
    channels: int
    duration_sec: float

    # Musical prompt & generation config
    lyrics: str
    style_prompt: str
    cot: str
    lm_seed: int
    noise_seed: int
    steps: int
    cfg_scale: float
    model_version: str
    sampling_config: dict[str, Any]

    # Structural analysis & history
    bar_alignment_map: dict[str, Any] = dataclasses.field(default_factory=dict)
    section_map: list[dict[str, Any]] = dataclasses.field(default_factory=list)
    generation_lineage: list[str] = dataclasses.field(default_factory=list)
    edit_history: list[str] = dataclasses.field(default_factory=list)
    stems: dict[str, str] = dataclasses.field(default_factory=dict)
    approval_state: str = ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SongAsset":
        return cls(**data)


@dataclasses.dataclass
class SelectiveEditAsset:
    """Persistent record of one selective edit / take (Phase 06.0 Section 5.2)."""

    edit_id: str
    parent_song_id: str
    result_song_id: str
    created_at: float
    op: str
    edit_scope_label: str  # e.g. "full_mix_section_retake", "score_conditioned_edit", "stem_extracted_replacement"

    target_bars: list[int] | None
    target_time_range_sec: list[float]
    target_frame_range: list[int]
    original_context: dict[str, Any]
    requested_changes: dict[str, Any]

    updated_score_path: str
    generated_tokens_path: str
    updated_latents_path: str
    rendered_audio_path: str
    rendered_audio_sha256: str

    splice_boundary: dict[str, Any]
    protected_regions: dict[str, Any]
    scope_report: dict[str, Any]
    metrics: dict[str, Any]

    take_version: str
    approval_state: str = ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value
    listening_status: str = ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SelectiveEditAsset":
        return cls(**data)


@dataclasses.dataclass
class EditContract:
    """Explicit validated edit contract for AI Producer & DAW operations (Section 11.4)."""

    contract_id: str
    project_id: str
    parent_song_id: str
    op: str
    target_track: str  # "full_mix" | "guitar" | "drums" | "bass" | "vocals" | "piano" | "other"
    target_bars: list[int] | None
    protected_regions: str
    requested_changes: dict[str, Any]
    raw_prompt: str
    supported: bool
    unsupported_reason: str | None = None
    edit_scope_label: str = "full_mix_section_retake"

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


class YuE2StudioStore:
    """Disk-backed, cross-agent persistent store for YuE2 SongAssets & SelectiveEditAssets (Gate 08)."""

    MANIFEST_NAME = "studio_manifest.json"

    def __init__(self, project_dir: Path | str, project_id: str | None = None) -> None:
        self.project_dir = Path(project_dir).resolve()
        self.project_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.project_dir / self.MANIFEST_NAME
        if self.manifest_path.is_file():
            self._manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        else:
            self._manifest = {
                "schemaVersion": "phase060.yue2_studio.v1",
                "projectId": project_id or f"yue2proj_{uuid.uuid4().hex[:10]}",
                "createdAt": time.time(),
                "rootSongId": None,
                "activeSongId": None,
                "approvedSongId": None,
                "songs": {},
                "edits": {},
                "takeGroups": {},
            }
            self.save()

    @classmethod
    def open(cls, project_dir: Path | str) -> "YuE2StudioStore":
        """Open an existing project without any prior chat or process context (Gate 08)."""
        p = Path(project_dir).resolve()
        if not (p / cls.MANIFEST_NAME).is_file():
            raise FileNotFoundError(f"No YuE2 studio manifest found in {p}")
        return cls(p)

    @property
    def project_id(self) -> str:
        return str(self._manifest["projectId"])

    @property
    def root_song_id(self) -> str | None:
        return self._manifest.get("rootSongId")

    @property
    def active_song_id(self) -> str | None:
        return self._manifest.get("activeSongId")

    def save(self) -> None:
        _atomic_write_json(self.manifest_path, self._manifest)

    def register_song(self, song: SongAsset, *, set_active: bool = True) -> SongAsset:
        if song.song_id in self._manifest["songs"]:
            raise ValueError(f"Immutable SongAsset already exists: {song.song_id}")
        # Verify master WAV exists and matches hash
        wav = Path(song.master_wav_path)
        if not wav.is_file():
            raise FileNotFoundError(f"Master WAV missing: {wav}")
        actual_sha = sha256_file(wav)
        if actual_sha != song.master_wav_sha256:
            raise ValueError(f"Master WAV SHA-256 mismatch for {song.song_id}")
        if self._manifest["rootSongId"] is None:
            self._manifest["rootSongId"] = song.song_id
        self._manifest["songs"][song.song_id] = song.to_dict()
        if set_active:
            self._manifest["activeSongId"] = song.song_id
        self.save()
        return song

    def register_edit(self, edit: SelectiveEditAsset, *, group_key: str | None = None) -> SelectiveEditAsset:
        self._manifest["edits"][edit.edit_id] = edit.to_dict()
        if group_key:
            groups = self._manifest.setdefault("takeGroups", {})
            groups.setdefault(group_key, []).append(edit.edit_id)
        self.save()
        return edit

    def get_song(self, song_id: str | None = None) -> SongAsset:
        sid = song_id or self.active_song_id
        if not sid or sid not in self._manifest["songs"]:
            raise KeyError(f"SongAsset not found: {sid}")
        return SongAsset.from_dict(self._manifest["songs"][sid])

    def get_edit(self, edit_id: str) -> SelectiveEditAsset:
        if edit_id not in self._manifest["edits"]:
            raise KeyError(f"SelectiveEditAsset not found: {edit_id}")
        return SelectiveEditAsset.from_dict(self._manifest["edits"][edit_id])

    def list_songs(self) -> list[SongAsset]:
        return [
            SongAsset.from_dict(v)
            for v in sorted(self._manifest["songs"].values(), key=lambda x: x["version_number"])
        ]

    def list_edits(self) -> list[SelectiveEditAsset]:
        return [
            SelectiveEditAsset.from_dict(v)
            for v in sorted(self._manifest["edits"].values(), key=lambda x: x["created_at"])
        ]

    def set_active_song(self, song_id: str) -> SongAsset:
        song = self.get_song(song_id)
        # Verify immutable original master integrity on every switch/restore
        root = self.get_song(self.root_song_id)
        orig_sha = sha256_file(root.original_master_path)
        if orig_sha != root.original_master_sha256:
            raise ValueError("Immutable original master WAV hash has been corrupted!")
        self._manifest["activeSongId"] = song.song_id
        self.save()
        return song

    def update_song_stems(self, song_id: str, stems: dict[str, str]) -> SongAsset:
        if song_id not in self._manifest["songs"]:
            raise KeyError(f"SongAsset not found: {song_id}")
        self._manifest["songs"][song_id]["stems"] = dict(stems)
        self.save()
        return self.get_song(song_id)

    def update_song_alignment(self, song_id: str, bar_alignment_map: dict[str, Any], section_map: list[dict[str, Any]]) -> SongAsset:
        if song_id not in self._manifest["songs"]:
            raise KeyError(f"SongAsset not found: {song_id}")
        self._manifest["songs"][song_id]["bar_alignment_map"] = dict(bar_alignment_map)
        self._manifest["songs"][song_id]["section_map"] = list(section_map)
        self.save()
        return self.get_song(song_id)

    def set_approval(self, song_id: str, state: ApprovalState) -> SongAsset:
        if song_id not in self._manifest["songs"]:
            raise KeyError(f"SongAsset not found: {song_id}")
        self._manifest["songs"][song_id]["approval_state"] = state.value
        if state == ApprovalState.APPROVED:
            self._manifest["approvedSongId"] = song_id
        self.save()
        return self.get_song(song_id)

    def verify_integrity(self) -> dict[str, Any]:
        """Verify all persisted SongAssets and immutable original master hashes."""
        root = self.get_song(self.root_song_id)
        root_ok = Path(root.original_master_path).is_file() and (
            sha256_file(root.original_master_path) == root.original_master_sha256
        )
        song_checks = {}
        for s in self.list_songs():
            wav_ok = Path(s.master_wav_path).is_file() and sha256_file(s.master_wav_path) == s.master_wav_sha256
            tok_ok = Path(s.semantic_tokens_path).is_file()
            lat_ok = Path(s.acoustic_latents_path).is_file()
            abc_ok = (not s.abc_score_path) or Path(s.abc_score_path).is_file()
            song_checks[s.song_id] = {
                "wavOk": wav_ok,
                "tokensOk": tok_ok,
                "latentsOk": lat_ok,
                "abcOk": abc_ok,
                "allOk": wav_ok and tok_ok and lat_ok and abc_ok,
            }
        return {
            "projectId": self.project_id,
            "rootSongId": self.root_song_id,
            "activeSongId": self.active_song_id,
            "immutableOriginalMasterValid": root_ok,
            "songCount": len(song_checks),
            "editCount": len(self._manifest["edits"]),
            "songs": song_checks,
            "allValid": root_ok and all(v["allOk"] for v in song_checks.values()),
        }
