"""Phase 08 Section 05 — Trainable Proprietary Singing Vocal Dataset Schema & Feature Extractor.

Prepares user-authorized singing audio + symbolic VocalScore into deterministic training
samples (48 kHz audio, 10 ms F0 curve, voiced mask, 80-bin log-mel, phoneme/mora tokens,
note MIDI, breath/vibrato descriptors, and explicit rights/consent verification).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf


@dataclasses.dataclass
class VocalTrainingSampleRecord:
    sample_id: str
    singer_id: str
    language: str
    rights_verified: bool
    license_name: str
    source_audio_path: str
    source_audio_sha256: str
    feature_npz_path: str
    duration_sec: float
    sample_rate: int
    frame_hop_sec: float
    num_frames: int
    median_f0_hz: float
    voiced_ratio: float
    note_count: int
    phoneme_tokens: list[str]

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def prepare_vocal_training_sample(
    *,
    dataset_dir: Path | str,
    sample_id: str,
    singer_id: str,
    vocal_wav: Path | str,
    notes: list[dict[str, Any]],
    language: str = "ja",
    rights_verified: bool = False,
    license_name: str = "UNVERIFIED",
) -> VocalTrainingSampleRecord:
    """Extract aligned acoustic + symbolic singing features for future proprietary vocal model training.

    Refuses export unless `rights_verified=True` (strict Phase 08 Section 05 rights governance).
    """
    if not rights_verified:
        raise PermissionError(
            "Refusing to add vocal audio to trainable dataset without explicit rights_verified=True consent."
        )
    src = Path(vocal_wav).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Vocal WAV not found: {src}")

    arr, sr = sf.read(str(src), dtype="float32", always_2d=True)
    mono = arr.mean(axis=1)
    hop = max(128, int(round(0.010 * sr)))  # 10 ms hop
    f0 = librosa.yin(mono, fmin=75.0, fmax=900.0, sr=sr, frame_length=2048, hop_length=hop)
    rms = librosa.feature.rms(y=mono, frame_length=2048, hop_length=hop)[0]
    mel = librosa.feature.melspectrogram(y=mono, sr=sr, n_fft=2048, hop_length=hop, n_mels=80, fmin=40.0, fmax=16000.0)
    log_mel = np.log(np.maximum(mel, 1e-6)).astype(np.float32)

    m = min(len(f0), len(rms), log_mel.shape[1])
    f0 = f0[:m].astype(np.float32)
    rms = rms[:m].astype(np.float32)
    log_mel = log_mel[:, :m]
    thr = max(float(np.percentile(rms, 45)) * 0.6, 0.003)
    voiced = (rms > thr) & np.isfinite(f0) & (f0 > 80.0) & (f0 < 880.0)

    # Rasterize symbolic notes onto 10 ms frame grid
    note_midi_grid = np.zeros((m,), dtype=np.float32)
    breath_grid = np.zeros((m,), dtype=np.uint8)
    phonemes: list[str] = []
    for n in notes:
        i0 = max(0, min(m, int(round(float(n.get("start_sec", 0.0)) / 0.010))))
        i1 = max(i0, min(m, int(round((float(n.get("start_sec", 0.0)) + float(n.get("duration_sec", 0.0))) / 0.010))))
        note_midi_grid[i0:i1] = float(n.get("midi_pitch", 0.0))
        b_sec = float(n.get("breath_before_sec", 0.0))
        if b_sec > 0.02:
            b0 = max(0, i0 - int(round(b_sec / 0.010)))
            breath_grid[b0:i0] = 1
        phonemes.extend([str(p) for p in n.get("phonemes", [])])

    ddir = Path(dataset_dir).resolve()
    feat_dir = ddir / "features"
    feat_dir.mkdir(parents=True, exist_ok=True)
    npz_path = feat_dir / f"{sample_id}.npz"
    np.savez_compressed(
        npz_path,
        f0_hz=f0,
        voiced=voiced.astype(np.uint8),
        rms=rms,
        log_mel=log_mel,
        note_midi=note_midi_grid,
        breath_mask=breath_grid,
        sample_rate=np.int32(sr),
        hop_samples=np.int32(hop),
    )

    h = hashlib.sha256()
    with src.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)

    med_f0 = float(np.median(f0[voiced])) if int(np.sum(voiced)) >= 3 else 0.0
    rec = VocalTrainingSampleRecord(
        sample_id=sample_id,
        singer_id=singer_id,
        language=language,
        rights_verified=True,
        license_name=license_name,
        source_audio_path=str(src),
        source_audio_sha256=h.hexdigest(),
        feature_npz_path=str(npz_path),
        duration_sec=round(len(mono) / float(sr), 4),
        sample_rate=sr,
        frame_hop_sec=round(hop / float(sr), 6),
        num_frames=m,
        median_f0_hz=round(med_f0, 2),
        voiced_ratio=round(float(np.mean(voiced)), 4),
        note_count=len(notes),
        phoneme_tokens=phonemes,
    )
    manifest = ddir / "manifest.jsonl"
    with manifest.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec.to_dict(), ensure_ascii=False) + "\n")
    return rec
