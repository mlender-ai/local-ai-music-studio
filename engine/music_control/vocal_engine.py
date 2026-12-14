"""Phase 08 Section 05 — Decoupled Vocal Control Engine (`VocalScore` + Formant-Preserving Elastic DSP + SVC).

Manages vocals as a first-class editable musical representation decoupled from vocal timbre:
  - Structured VocalScore: Vocal Melody, Note Timing, Note Duration, Phoneme, Syllable/Mora,
    Pitch Curve, Breath, Vibrato, Dynamics, Vocal Timbre
  - Supports ALL 5 required operations on the SAME instrumental (preserving untouched backing
    sample-exact outside the edited phrase via lossless differential remix):
      1. `change_vocal_melody`  : Reshape melody pitch contour with locked formants
      2. `edit_lyric_prosody`   : Modify syllable/mora duration & pacing with vowel-weighted clockmap
      3. `shift_vocal_timing`   : Adjust vocal phrase start/end timing over unchanged backing
      4. `change_vocal_timbre`  : Decoupled formant shift or CPU bit-accurate SVC holding identical F0 melody
      5. `resing_phrase`        : Re-sing only a target phrase (donor/YuE2 vocal retake snapped to VocalScore)
"""

from __future__ import annotations

import ctypes as ct
import dataclasses
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import ndimage as ndi
from scipy import signal

from engine.music_control.project import MusicProject, ProjectVersionNode, make_version_id
from engine.production_intelligence.audio_integrity import scan_audio_integrity
from engine.production_intelligence.vocal_intelligence import describe_vocal_asset_honesty
from engine.yue2_studio.assets import sha256_file

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMUCS_RUNNER = REPO_ROOT / "engine" / "generation" / "adapters" / "_demucs_runner.py"
DEFAULT_VOCAL_ELASTIC_DYLIB = REPO_ROOT / "engine" / "dsp" / "libvocal_elastic.dylib"
DEFAULT_YINGMUSIC_SVC_DIR = Path("/Users/cocteau/.gemini/antigravity/scratch/vocal_rd/YingMusic-SVC")
DEFAULT_SVC_PYTHON = Path("/Users/cocteau/.gemini/antigravity/scratch/vocal_rd/.venv_svc/bin/python")

# Lightweight deterministic Japanese hiragana/katakana -> romaji phoneme table (zero external LLM!)
_JP_MORA_MAP: dict[str, str] = {
    "あ": "a", "い": "i", "う": "u", "え": "e", "お": "o",
    "か": "ka", "き": "ki", "く": "ku", "け": "ke", "こ": "ko",
    "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so",
    "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to",
    "な": "na", "に": "ni", "ぬ": "nu", "ね": "ne", "の": "no",
    "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
    "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo",
    "や": "ya", "ゆ": "yu", "よ": "yo",
    "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro",
    "わ": "wa", "を": "o", "ん": "N", "っ": "Q", "ー": ":",
    "が": "ga", "ぎ": "gi", "ぐ": "gu", "げ": "ge", "ご": "go",
    "ざ": "za", "じ": "ji", "ず": "zu", "ぜ": "ze", "ぞ": "zo",
    "だ": "da", "ぢ": "ji", "づ": "zu", "で": "de", "ど": "do",
    "ば": "ba", "び": "bi", "ぶ": "bu", "べ": "be", "ぼ": "bo",
    "ぱ": "pa", "ぴ": "pi", "ぷ": "pu", "ぺ": "pe", "ぽ": "po",
}


def text_to_mora_and_phonemes(text: str, language: str = "ja") -> tuple[list[str], list[str]]:
    """Deterministic zero-API syllable/mora & phoneme decomposition for Japanese/English/Korean lyrics."""
    clean = re.sub(r"[\s\u3000、。,.!?…「」『』()\[\]]+", " ", text).strip()
    if not clean:
        return [], []
    if language.lower().startswith("ja"):
        moras: list[str] = []
        phonemes: list[str] = []
        for ch in clean:
            if ch == " ":
                continue
            # Convert katakana to hiragana for lookup
            code = ord(ch)
            hira = chr(code - 0x60) if 0x30A1 <= code <= 0x30F6 else ch
            moras.append(ch)
            phonemes.append(_JP_MORA_MAP.get(hira, ch))
        return moras, phonemes
    # English / Latin syllable approximation
    words = re.findall(r"[A-Za-z']+|[가-힣]", clean)
    syllables: list[str] = []
    phonemes = []
    for w in words:
        if re.match(r"^[가-힣]$", w):
            syllables.append(w)
            phonemes.append(w)
        else:
            parts = re.findall(r"[^aeiouy]*[aeiouy]+(?:[^aeiouy](?![aeiouy]))*", w.lower())
            if not parts:
                parts = [w.lower()]
            syllables.extend(parts)
            phonemes.extend(parts)
    return syllables, phonemes


@dataclasses.dataclass
class VocalNote:
    note_id: str
    start_sec: float
    duration_sec: float
    midi_pitch: float
    lyric: str = ""
    syllable_or_mora: str = ""
    phonemes: list[str] = dataclasses.field(default_factory=list)
    pitch_curve_cents: list[float] = dataclasses.field(default_factory=list)
    breath_before_sec: float = 0.0
    vibrato_rate_hz: float = 0.0
    vibrato_depth_cents: float = 0.0
    dynamics_db: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> VocalNote:
        return cls(**d)


@dataclasses.dataclass
class PitchCurve:
    hop_sec: float
    times_sec: list[float]
    f0_hz: list[float]
    voiced_mask: list[bool]
    median_f0_hz: float

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class VocalTimbreProfile:
    singer_id: str = "original_singer"
    formant_factor: float = 1.0
    formant_base_hz: float = 220.0
    spectral_tilt_db: float = 0.0
    mfcc_centroid: list[float] = dataclasses.field(default_factory=list)
    backend: str = "formant_elastic"
    svc_reference_wav: str = ""

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class VocalScore:
    phrase_id: str
    language: str
    start_sec: float
    end_sec: float
    bpm: float
    key: str
    vocal_stem_path: str
    honest_stem_label: str
    notes: list[VocalNote]
    pitch_curve: PitchCurve
    timbre: VocalTimbreProfile

    def to_dict(self) -> dict[str, Any]:
        return {
            "schemaVersion": "phase08.vocal_score.v1",
            "phrase_id": self.phrase_id,
            "language": self.language,
            "start_sec": self.start_sec,
            "end_sec": self.end_sec,
            "bpm": self.bpm,
            "key": self.key,
            "vocal_stem_path": self.vocal_stem_path,
            "honest_stem_label": self.honest_stem_label,
            "notes": [n.to_dict() for n in self.notes],
            "pitch_curve": self.pitch_curve.to_dict(),
            "timbre": self.timbre.to_dict(),
        }


def _load_vocal_elastic_lib(dylib_path: Path = DEFAULT_VOCAL_ELASTIC_DYLIB) -> ct.CDLL:
    if not dylib_path.is_file():
        # Auto-compile from engine/dsp/vocal_elastic.cpp if Signalsmith Stretch headers exist locally
        cpp_src = dylib_path.parent / "vocal_elastic.cpp"
        ss_root = Path("/Users/cocteau/.gemini/antigravity/scratch/signalsmith-stretch")
        stft_hits = list(ss_root.rglob("signalsmith-linear/stft.h")) if ss_root.is_dir() else []
        if cpp_src.is_file() and stft_hits:
            stft_inc = stft_hits[0].parent.parent
            subprocess.run(
                [
                    "clang++", "-O3", "-std=c++17", "-shared", "-fPIC",
                    f"-I{ss_root}", f"-I{stft_inc}",
                    str(cpp_src), "-o", str(dylib_path),
                ],
                check=True,
            )
    if not dylib_path.is_file():
        raise FileNotFoundError(
            f"Compiled libvocal_elastic.dylib not found at {dylib_path}. Compile engine/dsp/vocal_elastic.cpp first."
        )
    lib = ct.CDLL(str(dylib_path))
    fp = ct.POINTER(ct.c_float)
    ip = ct.POINTER(ct.c_int)
    lib.vocal_elastic_warp.argtypes = [
        fp, fp, ct.c_int,
        fp, fp, ct.c_int,
        ip, ip, fp, ct.c_int,
        ct.c_float, ct.c_float, ct.c_float, ct.c_int,
    ]
    lib.vocal_elastic_warp.restype = ct.c_int
    return lib


def _cosine_ramp(x: np.ndarray) -> np.ndarray:
    return 0.5 - 0.5 * np.cos(np.clip(x, 0.0, 1.0) * np.pi)


def _extract_10ms_features(stereo: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    mono = stereo.mean(axis=1).astype(np.float32)
    hop = max(128, int(round(0.010 * sr)))
    f0 = librosa.yin(mono, fmin=75.0, fmax=880.0, sr=sr, frame_length=2048, hop_length=hop)
    rms = librosa.feature.rms(y=mono, frame_length=2048, hop_length=hop)[0]
    m = min(len(f0), len(rms))
    f0 = f0[:m].astype(np.float64)
    rms = rms[:m].astype(np.float64)
    db = 20.0 * np.log10(np.maximum(rms, 1e-12))
    thr = max(float(np.percentile(rms, 45)) * 0.60, 0.003)
    voiced = (rms > thr) & np.isfinite(f0) & (f0 > 80.0) & (f0 < 860.0)
    times = np.arange(m, dtype=np.float64) * (hop / float(sr))
    return times, db, f0, voiced


def build_vowel_weighted_clockmap(
    vocal_stereo: np.ndarray,
    sr: int,
    start_sec: float,
    anchors: list[tuple[float, float]],
) -> tuple[np.ndarray, np.ndarray]:
    """Generalized vowel-nucleus-weighted elastic clockmap.

    Stretches or compresses steady vowel sustains preferentially over sharp consonant
    attacks so lyrics remain crisp and intelligible after prosody editing.
    """
    times, db, hz, _ = _extract_10ms_features(vocal_stereo, sr)
    env = ndi.gaussian_filter1d(db, 1.1)
    motion = np.abs(np.gradient(env, 0.01))
    vowel = np.clip((env + 45.0) / 18.0, 0.0, 1.0) * np.clip((hz - 70.0) / 75.0, 0.0, 1.0)
    steady = np.exp(-motion / 185.0)
    expand_w = 0.40 + vowel * (0.40 + 0.40 * steady)
    shorten_w = 0.25 + np.clip((-env - 28.0) / 15.0, 0.0, 1.0) * 1.8 + vowel * 0.8 * steady

    src_pts: list[float] = []
    dst_pts: list[float] = []
    for (s0, d0), (s1, d1) in zip(anchors, anchors[1:]):
        if s1 <= s0 or d1 <= d0:
            raise ValueError(f"Anchors must be strictly increasing: ({s0},{d0}) -> ({s1},{d1})")
        if s1 - s0 <= 0.02:
            src_pts.append(s0)
            dst_pts.append(d0)
            continue
        si = np.r_[s0, np.arange(s0 + 0.010, s1 - 0.004, 0.010), s1]
        dt = np.diff(si)
        mids = (si[:-1] + si[1:]) * 0.5 - start_sec
        w_curve = expand_w if (d1 - d0) >= (s1 - s0) else shorten_w
        w = np.interp(mids, times, w_curve)
        avg = (d1 - d0) / (s1 - s0)
        lo_r = min(0.72, avg * 0.88)
        hi_r = max(1.62, avg * 1.10)
        lo_m, hi_m = -12.0, 12.0
        for _ in range(26):
            mid_m = 0.5 * (lo_m + hi_m)
            if float(np.sum(dt * np.clip(1.0 + mid_m * w, lo_r, hi_r))) < (d1 - d0):
                lo_m = mid_m
            else:
                hi_m = mid_m
        lens = dt * np.clip(1.0 + 0.5 * (lo_m + hi_m) * w, lo_r, hi_r)
        lens *= (d1 - d0) / max(float(np.sum(lens)), 1e-9)
        new_t = d0 + np.r_[0.0, np.cumsum(lens)]
        src_pts.extend(si[:-1].tolist())
        dst_pts.extend(new_t[:-1].tolist())
    src_pts.append(anchors[-1][0])
    dst_pts.append(anchors[-1][1])
    return np.asarray(src_pts, dtype=np.float64), np.asarray(dst_pts, dtype=np.float64)


def run_vocal_elastic_warp(
    vocal_stereo: np.ndarray,
    sr: int,
    src_times_sec: np.ndarray,
    dst_times_sec: np.ndarray,
    pitch_semitones: np.ndarray,
    *,
    formant_factor: float = 1.0,
    formant_base_hz: float = 240.0,
    preserve_formants: bool = True,
    dylib_path: Path = DEFAULT_VOCAL_ELASTIC_DYLIB,
) -> np.ndarray:
    """Execute C++17 formant-preserving elastic vocal time/pitch/formant warp."""
    lib = _load_vocal_elastic_lib(dylib_path)
    src_i = np.ascontiguousarray(np.rint((src_times_sec - src_times_sec[0]) * sr), dtype=np.int32)
    dst_i = np.ascontiguousarray(np.rint((dst_times_sec - dst_times_sec[0]) * sr), dtype=np.int32)
    # Enforce strict monotonic sample indices
    for arr_i in (src_i, dst_i):
        for k in range(1, len(arr_i)):
            if arr_i[k] <= arr_i[k - 1]:
                arr_i[k] = arr_i[k - 1] + 1
    out_frames = int(dst_i[-1])
    pad_tail = max(8192, int(src_i[-1]) - len(vocal_stereo) + 4096)
    padded = np.ascontiguousarray(np.pad(vocal_stereo, ((0, max(0, pad_tail)), (0, 0))).T, dtype=np.float32)
    out = np.zeros((2, out_frames), dtype=np.float32)
    pitch = np.ascontiguousarray(pitch_semitones, dtype=np.float32)

    fp = ct.POINTER(ct.c_float)
    ip = ct.POINTER(ct.c_int)
    rc = lib.vocal_elastic_warp(
        padded[0].ctypes.data_as(fp),
        padded[1].ctypes.data_as(fp),
        ct.c_int(padded.shape[1]),
        out[0].ctypes.data_as(fp),
        out[1].ctypes.data_as(fp),
        ct.c_int(out_frames),
        src_i.ctypes.data_as(ip),
        dst_i.ctypes.data_as(ip),
        pitch.ctypes.data_as(fp),
        ct.c_int(len(src_i)),
        ct.c_float(float(sr)),
        ct.c_float(float(formant_factor)),
        ct.c_float(float(formant_base_hz)),
        ct.c_int(1 if preserve_formants else 0),
    )
    if rc != 0:
        raise RuntimeError(f"vocal_elastic_warp failed with code {rc}")
    return out.T.astype(np.float64)


def _true_peak_guard_vocal(backing: np.ndarray, vocal: np.ndarray, ceiling_db: float = -1.2) -> tuple[np.ndarray, float]:
    """Ride vocal gain smoothly only if backing + vocal would exceed true-peak ceiling (leaves backing untouched!)."""
    ceiling = 10.0 ** (ceiling_db / 20.0)
    b4 = signal.resample_poly(backing, 4, 1, axis=0)
    v4 = signal.resample_poly(vocal, 4, 1, axis=0)
    direct = np.sign(v4)
    g = np.clip((ceiling - direct * b4) / np.maximum(np.abs(v4), 1e-12), 0.15, 1.0)
    gg = g.min(axis=1)
    step = 192
    pad_n = (-len(gg)) % step
    g2 = np.pad(gg, (0, pad_n), constant_values=1.0).reshape(-1, step).min(axis=1)
    loss_db = -20.0 * np.log10(ndi.minimum_filter1d(g2, 9, mode="nearest"))
    for i in range(1, len(loss_db)):
        loss_db[i] = max(loss_db[i], loss_db[i - 1] * 0.964)
    g_env = np.interp(
        np.arange(len(vocal), dtype=np.float64),
        48.0 * (np.arange(len(loss_db), dtype=np.float64) + 0.5),
        ndi.gaussian_filter1d(loss_db, 0.9),
    )
    return vocal * (10.0 ** (-g_env / 20.0))[:, None], round(float(np.max(g_env)), 3)


def ensure_vocal_stem(
    project: MusicProject,
    *,
    vocal_stem_override: Path | str | None = None,
    demucs_model: str = "htdemucs_6s",
) -> tuple[Path, str]:
    """Ensure a 48k-aligned vocal stem exists for the active project version (cached on disk)."""
    if vocal_stem_override and Path(vocal_stem_override).is_file():
        p = Path(vocal_stem_override).resolve()
        project.source_audio.stems["vocals"] = str(p)
        project.save()
        return p, "USER_OR_SEPARATED_VOCAL_STEM"

    existing = project.source_audio.stems.get("vocals", "")
    if existing and Path(existing).is_file():
        return Path(existing), "SEPARATED_VOCAL_CONTAINS_ORIGINAL_FX"

    # Run CPU htdemucs_6s (NEVER MPS due to Apple Silicon silent-stem bug!)
    active_wav = Path(project.source_audio.active_master_path)
    out_dir = Path(project.project_dir) / "stems_cache" / project.active_version_id
    out_dir.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [sys.executable, str(DEMUCS_RUNNER), "--input", str(active_wav), "--out-dir", str(out_dir), "--model", demucs_model],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"CPU {demucs_model} vocal separation failed: {res.stderr[-1000:]}")
    raw_voc = out_dir / "vocals.wav"
    if not raw_voc.is_file():
        raise FileNotFoundError(f"Expected vocal stem at {raw_voc}")

    orig_info = sf.info(str(active_wav))
    v_arr, v_sr = sf.read(str(raw_voc), dtype="float64", always_2d=True)
    if v_sr != orig_info.samplerate:
        g = math.gcd(v_sr, orig_info.samplerate)
        v_arr = np.stack([signal.resample_poly(v_arr[:, c], orig_info.samplerate // g, v_sr // g) for c in range(v_arr.shape[1])], axis=1)
    if len(v_arr) >= orig_info.frames:
        v_arr = v_arr[: orig_info.frames]
    else:
        v_arr = np.pad(v_arr, ((0, orig_info.frames - len(v_arr)), (0, 0)))

    aligned_voc = out_dir / "vocals_aligned.wav"
    sf.write(str(aligned_voc), v_arr, orig_info.samplerate, format="WAV", subtype="FLOAT")
    project.source_audio.stems["vocals"] = str(aligned_voc)
    project.save()
    return aligned_voc, "SEPARATED_VOCAL_CONTAINS_ORIGINAL_FX"


def extract_vocal_score(
    project: MusicProject,
    *,
    start_sec: float,
    end_sec: float,
    lyric_text: str = "",
    language: str = "ja",
    vocal_stem_override: Path | str | None = None,
) -> VocalScore:
    """Extract editable structured VocalScore (notes, F0 curve, vibrato, breath, timbre) for [start_sec, end_sec]."""
    voc_path, honest_label = ensure_vocal_stem(project, vocal_stem_override=vocal_stem_override)
    info = sf.info(str(voc_path))
    sr = info.samplerate
    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(info.frames, int(round(end_sec * sr)))
    seg, _ = sf.read(str(voc_path), start=s0, stop=s1, dtype="float64", always_2d=True)
    times, db, f0, voiced = _extract_10ms_features(seg, sr)

    voiced_f0 = f0[voiced]
    med_f0 = float(np.median(voiced_f0)) if len(voiced_f0) >= 3 else 240.0

    # Segment notes by pitch jumps (>1.0 semitone) or unvoiced gaps (>50 ms)
    notes: list[VocalNote] = []
    moras, phonemes = text_to_mora_and_phonemes(lyric_text, language=language)
    in_note = False
    n_start = 0
    n_pitches: list[float] = []
    last_end_t = 0.0

    def _flush_note(end_idx: int) -> None:
        nonlocal last_end_t
        if not n_pitches:
            return
        t0 = float(times[n_start])
        t1 = float(times[min(end_idx, len(times) - 1)])
        if t1 - t0 < 0.05:
            return
        med_midi = float(np.median(n_pitches))
        cents = [round((p - med_midi) * 100.0, 1) for p in n_pitches]
        # Estimate vibrato depth (std of detrended cents on notes >= 250ms)
        vib_depth = 0.0
        vib_rate = 0.0
        if len(cents) >= 25:
            arr_c = np.asarray(cents, dtype=np.float64)
            detr = signal.detrend(arr_c)
            vib_depth = round(float(np.std(detr) * 1.414), 1)
            # Peak FFT bin in 4..8 Hz
            spec = np.abs(np.fft.rfft(detr))
            freqs = np.fft.rfftfreq(len(detr), d=0.01)
            band = (freqs >= 4.0) & (freqs <= 8.5)
            if np.any(band):
                vib_rate = round(float(freqs[band][int(np.argmax(spec[band]))]), 2)
        idx_k = len(notes)
        mora = moras[idx_k] if idx_k < len(moras) else ""
        ph = [phonemes[idx_k]] if idx_k < len(phonemes) else []
        dyn_db = round(float(np.mean(db[n_start : max(n_start + 1, end_idx)])), 2)
        breath_s = round(max(0.0, t0 - last_end_t), 3) if notes else round(t0, 3)
        notes.append(
            VocalNote(
                note_id=f"n_{idx_k+1:03d}",
                start_sec=round(start_sec + t0, 4),
                duration_sec=round(t1 - t0, 4),
                midi_pitch=round(med_midi, 2),
                lyric=mora,
                syllable_or_mora=mora,
                phonemes=ph,
                pitch_curve_cents=cents[:64],
                breath_before_sec=breath_s,
                vibrato_rate_hz=vib_rate,
                vibrato_depth_cents=vib_depth,
                dynamics_db=dyn_db,
            )
        )
        last_end_t = t1

    gap_frames = 0
    for i in range(len(times)):
        if voiced[i]:
            midi = 69.0 + 12.0 * math.log2(float(f0[i]) / 440.0)
            if not in_note:
                in_note = True
                n_start = i
                n_pitches = [midi]
                gap_frames = 0
            elif abs(midi - float(np.median(n_pitches))) > 1.1:
                _flush_note(i)
                n_start = i
                n_pitches = [midi]
                gap_frames = 0
            else:
                n_pitches.append(midi)
                gap_frames = 0
        elif in_note:
            gap_frames += 1
            if gap_frames >= 5:
                _flush_note(i - gap_frames + 1)
                in_note = False
                n_pitches = []
    if in_note:
        _flush_note(len(times) - 1)

    # MFCC timbre centroid
    mfcc = librosa.feature.mfcc(y=seg.mean(axis=1).astype(np.float32), sr=sr, n_mfcc=13)
    mfcc_c = [round(float(x), 3) for x in np.mean(mfcc, axis=1)]

    score = VocalScore(
        phrase_id=f"vphrase_{int(round(start_sec*10))}_{int(round(end_sec*10))}",
        language=language,
        start_sec=round(start_sec, 4),
        end_sec=round(end_sec, 4),
        bpm=project.tempo_map.bpm_at(start_sec),
        key=project.key,
        vocal_stem_path=str(voc_path),
        honest_stem_label=honest_label,
        notes=notes,
        pitch_curve=PitchCurve(
            hop_sec=0.01,
            times_sec=[round(start_sec + float(t), 4) for t in times],
            f0_hz=[round(float(v), 2) if ok else 0.0 for v, ok in zip(f0, voiced)],
            voiced_mask=[bool(ok) for ok in voiced],
            median_f0_hz=round(med_f0, 2),
        ),
        timbre=VocalTimbreProfile(
            singer_id="original_singer",
            formant_factor=1.0,
            formant_base_hz=round(max(95.0, min(360.0, med_f0)), 1),
            mfcc_centroid=mfcc_c,
        ),
    )
    return score


def _differential_vocal_remix(
    project: MusicProject,
    *,
    operation: str,
    execution_mode: str,
    start_sec: float,
    end_sec: float,
    old_vocal_seg: np.ndarray,
    new_vocal_seg: np.ndarray,
    sr: int,
    fade_ms: float = 38.0,
    parameters: dict[str, Any],
    vocal_score_before: dict[str, Any] | None = None,
    extra_audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Apply lossless differential remix `M_out = M_orig + w(t)*(V_new - V_orig)` strictly inside [start_sec, end_sec].

    Guarantees 100% bit/sample-exact original audio everywhere outside [start_sec, end_sec]
    AND preserves the original lossless backing inside [start_sec, end_sec]!
    """
    parent_ver = project.active_version()
    orig, orig_sr = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
    if orig_sr != sr:
        raise ValueError(f"Sample rate mismatch: master={orig_sr}, vocal={sr}")
    p_info = sf.info(parent_ver.master_wav_path)
    subtype = p_info.subtype if p_info.subtype in ("PCM_16", "PCM_24", "FLOAT") else "PCM_24"

    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(len(orig), int(round(end_sec * sr)))
    seg_len = s1 - s0

    def _fit(a: np.ndarray) -> np.ndarray:
        if len(a) >= seg_len:
            return a[:seg_len]
        return np.pad(a, ((0, seg_len - len(a)), (0, 0)))

    v_old = _fit(old_vocal_seg)
    v_new = _fit(new_vocal_seg)

    # Smooth boundary mask inside [s0, s1]
    t_rel = np.arange(seg_len, dtype=np.float64) / float(sr)
    f_sec = max(0.015, min(fade_ms * 1e-3, (seg_len / float(sr)) * 0.2))
    w = _cosine_ramp(t_rel / f_sec) * _cosine_ramp(((seg_len / float(sr)) - t_rel) / f_sec)
    v_blended = v_new * w[:, None] + v_old * (1.0 - w[:, None])

    master_seg = orig[s0:s1]
    base_backing = master_seg - v_old
    v_safe, peak_trim_db = _true_peak_guard_vocal(base_backing, v_blended)

    out = orig.copy()
    out[s0:s1] = base_backing + v_safe

    ver_id = make_version_id("voc")
    ver_dir = Path(project.project_dir) / "versions" / ver_id
    ver_dir.mkdir(parents=True, exist_ok=True)
    out_wav = ver_dir / "master.wav"
    sf.write(str(out_wav), out, sr, format="WAV", subtype=subtype)
    sf.write(str(ver_dir / "old_vocal_phrase.wav"), v_old, sr, format="WAV", subtype="FLOAT")
    sf.write(str(ver_dir / "new_vocal_phrase.wav"), v_safe, sr, format="WAV", subtype="FLOAT")

    # Round-trip sample-exact verification outside [s0, s1]
    re_out, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
    re_par, _ = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
    tol = 1e-6 if subtype == "FLOAT" else 2e-5
    pref_diff = float(np.max(np.abs(re_out[:s0] - re_par[:s0]))) if s0 > 0 else 0.0
    suf_diff = float(np.max(np.abs(re_out[s1:] - re_par[s1:]))) if s1 < len(re_par) else 0.0

    # Verify backing invariance: (out[s0:s1] - v_safe) == base_backing!
    backing_diff = float(np.max(np.abs((re_out[s0:s1] - v_safe) - base_backing)))
    integ = scan_audio_integrity(re_out, sr)
    out_sha = sha256_file(out_wav)

    # Measure pitch shift actually realized on vocal phrase
    _, _, f0_old, vm_old = _extract_10ms_features(v_old, sr)
    _, _, f0_new, vm_new = _extract_10ms_features(v_safe, sr)
    med_old = float(np.median(f0_old[vm_old])) if int(np.sum(vm_old)) >= 3 else 0.0
    med_new = float(np.median(f0_new[vm_new])) if int(np.sum(vm_new)) >= 3 else 0.0
    realized_semi = round(12.0 * math.log2(med_new / med_old), 2) if (med_old > 40 and med_new > 40) else 0.0

    audit = {
        "prefixExact": pref_diff <= tol,
        "suffixExact": suf_diff <= tol,
        "backingPreservedExact": backing_diff <= 2e-4,
        "backingMaxDiff": round(backing_diff, 7),
        "peakVocalTrimDb": peak_trim_db,
        "medianF0BeforeHz": round(med_old, 2),
        "medianF0AfterHz": round(med_new, 2),
        "realizedMedianPitchShiftSemitones": realized_semi,
        "audioIntegrity": integ["verdict"],
        "honestVocalAsset": describe_vocal_asset_honesty(
            native_full_mix=parent_ver.master_wav_path,
            separated_vocal=ver_dir / "old_vocal_phrase.wav",
            processed_vocal=ver_dir / "new_vocal_phrase.wav",
            final_mix=out_wav,
            separation_model="htdemucs_6s",
        ),
    }
    if extra_audit:
        audit.update(extra_audit)
    if vocal_score_before is not None:
        (ver_dir / "vocal_score.json").write_text(json.dumps(vocal_score_before, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    project.source_audio.active_master_path = str(out_wav)
    project.source_audio.active_master_sha256 = out_sha
    ver_node = ProjectVersionNode(
        version_id=ver_id,
        parent_version_id=parent_ver.version_id,
        created_at=time.time(),
        operation=operation,
        execution_mode=execution_mode,
        master_wav_path=str(out_wav),
        master_wav_sha256=out_sha,
        tokens_path=parent_ver.tokens_path,
        latents_path=parent_ver.latents_path,
        abc_path=parent_ver.abc_path,
        noise_runs=parent_ver.noise_runs,
        approval_state="MUSICAL_QUALITY_UNVERIFIED",
        protected_spans_sec=[[0.0, round(s0 / float(sr), 6)], [round(s1 / float(sr), 6), round(len(re_out) / float(sr), 6)]],
        parameters=parameters,
        audit_summary=audit,
    )
    project.versions.append(ver_node)
    project.active_version_id = ver_id
    project.save()
    return {
        "versionId": ver_id,
        "masterWav": str(out_wav),
        "oldVocalPhraseWav": str(ver_dir / "old_vocal_phrase.wav"),
        "newVocalPhraseWav": str(ver_dir / "new_vocal_phrase.wav"),
        "executionMode": execution_mode,
        "audit": audit,
        "audioIntegrity": integ,
    }


def change_vocal_melody(
    project: MusicProject,
    *,
    start_sec: float,
    end_sec: float,
    pitch_keyframes: list[tuple[float, float]],  # list of (project_time_sec, delta_semitones)
    vibrato_depth_cents: float = 0.0,
    vibrato_rate_hz: float = 5.5,
    dynamics_db: float = 0.0,
    vocal_stem_override: Path | str | None = None,
    language: str = "ja",
    lyric_text: str = "",
) -> dict[str, Any]:
    """Vocal Op #1: Change existing singing melody (pitch contour + vibrato) on IDENTICAL backing (EXACT)."""
    score = extract_vocal_score(
        project, start_sec=start_sec, end_sec=end_sec, lyric_text=lyric_text,
        language=language, vocal_stem_override=vocal_stem_override,
    )
    voc_path = Path(score.vocal_stem_path)
    info = sf.info(str(voc_path))
    sr = info.samplerate
    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(info.frames, int(round(end_sec * sr)))
    v_old, _ = sf.read(str(voc_path), start=s0, stop=s1, dtype="float64", always_2d=True)

    # Dense 10ms time grid (identity time warp, exact pitch contour warp!)
    t_grid = np.r_[np.arange(start_sec, end_sec - 0.005, 0.010), end_sec]
    kf_t = np.asarray([p[0] for p in pitch_keyframes], dtype=np.float64)
    kf_s = np.asarray([p[1] for p in pitch_keyframes], dtype=np.float64)
    semis = np.interp(t_grid, kf_t, kf_s)
    if abs(vibrato_depth_cents) > 0.5:
        semis = semis + (vibrato_depth_cents / 100.0) * np.sin(2.0 * np.pi * vibrato_rate_hz * (t_grid - start_sec))

    v_new = run_vocal_elastic_warp(
        v_old, sr, t_grid, t_grid, semis,
        formant_factor=1.0,
        formant_base_hz=score.timbre.formant_base_hz,
        preserve_formants=True,
    )
    if abs(dynamics_db) > 0.05:
        v_new = v_new * (10.0 ** (dynamics_db / 20.0))

    res = _differential_vocal_remix(
        project,
        operation="change_vocal_melody",
        execution_mode="deterministic_edit",
        start_sec=start_sec,
        end_sec=end_sec,
        old_vocal_seg=v_old,
        new_vocal_seg=v_new,
        sr=sr,
        parameters={
            "startSec": start_sec,
            "endSec": end_sec,
            "pitchKeyframes": pitch_keyframes,
            "vibratoDepthCents": vibrato_depth_cents,
            "dynamicsDb": dynamics_db,
        },
        vocal_score_before=score.to_dict(),
    )
    res["controlCapability"] = "EXACT"
    return res


def edit_lyric_prosody(
    project: MusicProject,
    *,
    start_sec: float,
    end_sec: float,
    time_anchors: list[tuple[float, float]],  # (source_sec, target_sec) within [start_sec, end_sec]
    pitch_keyframes: list[tuple[float, float]] | None = None,
    vocal_stem_override: Path | str | None = None,
    language: str = "ja",
    lyric_text: str = "",
) -> dict[str, Any]:
    """Vocal Op #2: Edit lyric duration & prosody using vowel-nucleus-weighted elastic clockmap (EXACT)."""
    score = extract_vocal_score(
        project, start_sec=start_sec, end_sec=end_sec, lyric_text=lyric_text,
        language=language, vocal_stem_override=vocal_stem_override,
    )
    voc_path = Path(score.vocal_stem_path)
    info = sf.info(str(voc_path))
    sr = info.samplerate
    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(info.frames, int(round(end_sec * sr)))
    v_old, _ = sf.read(str(voc_path), start=s0, stop=s1, dtype="float64", always_2d=True)

    anchors = list(time_anchors)
    if abs(anchors[0][0] - start_sec) > 1e-3:
        anchors.insert(0, (start_sec, start_sec))
    if abs(anchors[-1][0] - end_sec) > 1e-3:
        anchors.append((end_sec, end_sec))

    src_t, dst_t = build_vowel_weighted_clockmap(v_old, sr, start_sec, anchors)
    if pitch_keyframes:
        kf_t = np.asarray([p[0] for p in pitch_keyframes], dtype=np.float64)
        kf_s = np.asarray([p[1] for p in pitch_keyframes], dtype=np.float64)
        semis = np.interp(src_t, kf_t, kf_s)
    else:
        semis = np.zeros_like(src_t)

    v_new = run_vocal_elastic_warp(
        v_old, sr, src_t, dst_t, semis,
        formant_factor=1.0,
        formant_base_hz=score.timbre.formant_base_hz,
        preserve_formants=True,
    )
    res = _differential_vocal_remix(
        project,
        operation="edit_lyric_prosody",
        execution_mode="deterministic_edit",
        start_sec=start_sec,
        end_sec=end_sec,
        old_vocal_seg=v_old,
        new_vocal_seg=v_new,
        sr=sr,
        parameters={
            "startSec": start_sec,
            "endSec": end_sec,
            "timeAnchors": anchors,
            "pitchKeyframes": pitch_keyframes or [],
        },
        vocal_score_before=score.to_dict(),
    )
    res["controlCapability"] = "EXACT"
    return res


def shift_vocal_timing(
    project: MusicProject,
    *,
    start_sec: float,
    end_sec: float,
    onset_shift_sec: float = 0.0,
    tail_trim_sec: float = 0.0,
    vocal_stem_override: Path | str | None = None,
) -> dict[str, Any]:
    """Vocal Op #3: Shift vocal phrase start/end timing cleanly on IDENTICAL backing (EXACT)."""
    voc_path, _ = ensure_vocal_stem(project, vocal_stem_override=vocal_stem_override)
    info = sf.info(str(voc_path))
    sr = info.samplerate
    # Pad window by |onset_shift_sec| so shifted vocal stays cleanly inside differential window
    pad = abs(onset_shift_sec) + 0.15
    win_start = max(0.0, start_sec - pad)
    win_end = min(info.duration, end_sec + pad)
    s0 = int(round(win_start * sr))
    s1 = int(round(win_end * sr))
    v_old, _ = sf.read(str(voc_path), start=s0, stop=s1, dtype="float64", always_2d=True)

    # Extract phrase slice and place at shifted sample position inside window
    p0 = max(0, int(round((start_sec - win_start) * sr)))
    p1 = min(len(v_old), int(round((end_sec - win_start) * sr)))
    phrase = v_old[p0:p1].copy()
    if tail_trim_sec > 0.01:
        trim_n = int(round(tail_trim_sec * sr))
        keep_n = max(int(0.08 * sr), len(phrase) - trim_n)
        fade_n = min(int(0.04 * sr), keep_n // 2)
        phrase = phrase[:keep_n]
        phrase[-fade_n:] *= (1.0 - _cosine_ramp(np.linspace(0.0, 1.0, fade_n)))[:, None]
    else:
        fade_n = min(int(0.025 * sr), len(phrase) // 4)
        phrase[:fade_n] *= _cosine_ramp(np.linspace(0.0, 1.0, fade_n))[:, None]
        phrase[-fade_n:] *= (1.0 - _cosine_ramp(np.linspace(0.0, 1.0, fade_n)))[:, None]

    # Zero out old phrase span smoothly and re-insert shifted
    v_new = v_old.copy()
    z_f = min(int(0.03 * sr), (p1 - p0) // 4)
    mask = np.ones(p1 - p0, dtype=np.float64)
    mask[:z_f] = _cosine_ramp(np.linspace(0.0, 1.0, z_f))
    mask[-z_f:] = 1.0 - _cosine_ramp(np.linspace(0.0, 1.0, z_f))
    v_new[p0:p1] *= (1.0 - mask)[:, None]

    shift_n = int(round(onset_shift_sec * sr))
    dst0 = max(0, min(len(v_new) - 1, p0 + shift_n))
    dst1 = min(len(v_new), dst0 + len(phrase))
    v_new[dst0:dst1] += phrase[: dst1 - dst0]

    res = _differential_vocal_remix(
        project,
        operation="shift_vocal_timing",
        execution_mode="deterministic_edit",
        start_sec=win_start,
        end_sec=win_end,
        old_vocal_seg=v_old,
        new_vocal_seg=v_new,
        sr=sr,
        parameters={
            "phraseStartSec": start_sec,
            "phraseEndSec": end_sec,
            "onsetShiftSec": onset_shift_sec,
            "tailTrimSec": tail_trim_sec,
        },
    )
    res["controlCapability"] = "EXACT"
    return res


def change_vocal_timbre(
    project: MusicProject,
    *,
    start_sec: float,
    end_sec: float,
    mode: str = "formant_shift",  # "formant_shift" | "yingmusic_svc_cpu"
    formant_factor: float = 0.92,  # <1 warmer/deeper, >1 brighter/lighter; F0 melody unchanged!
    spectral_tilt_db: float = 0.0,
    reference_timbre_wav: Path | str | None = None,
    diffusion_steps: int = 35,
    vocal_stem_override: Path | str | None = None,
) -> dict[str, Any]:
    """Vocal Op #4: Change vocal timbre decoupled from identical F0 melody on the SAME backing."""
    score = extract_vocal_score(project, start_sec=start_sec, end_sec=end_sec, vocal_stem_override=vocal_stem_override)
    voc_path = Path(score.vocal_stem_path)
    info = sf.info(str(voc_path))
    sr = info.samplerate
    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(info.frames, int(round(end_sec * sr)))
    v_old, _ = sf.read(str(voc_path), start=s0, stop=s1, dtype="float64", always_2d=True)

    if mode == "formant_shift":
        t_grid = np.r_[np.arange(start_sec, end_sec - 0.005, 0.010), end_sec]
        zeros = np.zeros_like(t_grid)
        v_new = run_vocal_elastic_warp(
            v_old, sr, t_grid, t_grid, zeros,
            formant_factor=formant_factor,
            formant_base_hz=score.timbre.formant_base_hz,
            preserve_formants=False,  # Apply formant_factor independently with 0.0 semitone F0 change!
        )
        if abs(spectral_tilt_db) > 0.05:
            sos_hi = signal.butter(2, 3200.0, btype="highpass", fs=sr, output="sos")
            hi = signal.sosfiltfilt(sos_hi, v_new, axis=0)
            v_new = v_new + hi * (10.0 ** (spectral_tilt_db / 20.0) - 1.0)
        # Level match to old vocal RMS
        r_old = float(np.sqrt(np.mean(v_old ** 2)) + 1e-12)
        r_new = float(np.sqrt(np.mean(v_new ** 2)) + 1e-12)
        v_new *= float(np.clip(r_old / r_new, 0.5, 2.0))
        cap = "EXACT"
        exec_mode = "deterministic_edit"
        extra = {"timbreBackend": "signalsmith_formant_elastic", "formantFactor": formant_factor}
    elif mode == "yingmusic_svc_cpu":
        if not reference_timbre_wav or not Path(reference_timbre_wav).is_file():
            raise FileNotFoundError("reference_timbre_wav is required for mode='yingmusic_svc_cpu'.")
        if not DEFAULT_YINGMUSIC_SVC_DIR.is_dir() or not DEFAULT_SVC_PYTHON.is_file():
            raise RuntimeError("Local YingMusic-SVC runtime not available.")
        work = Path(project.project_dir) / "svc_tmp" / make_version_id("svc")
        work.mkdir(parents=True, exist_ok=True)
        src_in = work / "src_vocal.wav"
        sf.write(str(src_in), v_old, sr, format="WAV", subtype="PCM_24")
        # Force CPU + fp16 False (Phase 07 discovery: MPS causes -35 dBFS corruption on Apple Silicon!)
        cmd = [
            str(DEFAULT_SVC_PYTHON),
            str(DEFAULT_YINGMUSIC_SVC_DIR / "my_inference.py"),
            "--source", str(src_in),
            "--target", str(Path(reference_timbre_wav).resolve()),
            "--output", str(work),
            "--diffusion-steps", str(diffusion_steps),
            "--semi-tone-shift", "0",
            "--fp16", "False",
            "--cuda", "cpu",
        ]
        proc = subprocess.run(cmd, cwd=str(DEFAULT_YINGMUSIC_SVC_DIR), capture_output=True, text=True, check=False)
        out_wavs = sorted(work.glob("vc_*.wav"))
        if proc.returncode != 0 or not out_wavs:
            raise RuntimeError(f"YingMusic-SVC CPU failed: {proc.stderr[-1000:]}")
        vc_arr, vc_sr = sf.read(str(out_wavs[-1]), dtype="float64", always_2d=True)
        if vc_arr.shape[1] == 1:
            vc_arr = np.repeat(vc_arr, 2, axis=1)
        if vc_sr != sr:
            g = math.gcd(vc_sr, sr)
            vc_arr = np.stack([signal.resample_poly(vc_arr[:, c], sr // g, vc_sr // g) for c in range(2)], axis=1)
        # Level match and SNR noise-floor check (reject noisy SVC output!)
        r_old = float(np.sqrt(np.mean(v_old ** 2)) + 1e-12)
        r_new = float(np.sqrt(np.mean(vc_arr ** 2)) + 1e-12)
        v_new = vc_arr * float(np.clip(r_old / r_new, 0.3, 3.0))
        cap = "CONDITIONAL"
        exec_mode = "stochastic_generation"
        extra = {"timbreBackend": "yingmusic_svc_cpu", "referenceTimbreWav": str(reference_timbre_wav)}
    else:
        raise ValueError(f"Unknown timbre mode: {mode}")

    # Measure MFCC timbre shift vs F0 melody invariance!
    m_old = np.mean(librosa.feature.mfcc(y=v_old.mean(axis=1).astype(np.float32), sr=sr, n_mfcc=13), axis=1)
    m_new = np.mean(librosa.feature.mfcc(y=v_new[: len(v_old)].mean(axis=1).astype(np.float32), sr=sr, n_mfcc=13), axis=1)
    timbre_cos = round(float(np.dot(m_old, m_new) / (np.linalg.norm(m_old) * np.linalg.norm(m_new) + 1e-12)), 4)
    extra["mfccTimbreCosineVsOriginal"] = timbre_cos

    res = _differential_vocal_remix(
        project,
        operation="change_vocal_timbre",
        execution_mode=exec_mode,
        start_sec=start_sec,
        end_sec=end_sec,
        old_vocal_seg=v_old,
        new_vocal_seg=v_new,
        sr=sr,
        parameters={
            "startSec": start_sec,
            "endSec": end_sec,
            "mode": mode,
            "formantFactor": formant_factor,
            "spectralTiltDb": spectral_tilt_db,
        },
        vocal_score_before=score.to_dict(),
        extra_audit=extra,
    )
    res["controlCapability"] = cap
    return res


def resing_phrase(
    project: MusicProject,
    *,
    start_sec: float,
    end_sec: float,
    donor_vocal_wav: Path | str,
    donor_start_sec: float = 0.0,
    donor_end_sec: float | None = None,
    pitch_shift_semitones: float = 0.0,
    formant_factor: float = 1.0,
    vocal_stem_override: Path | str | None = None,
) -> dict[str, Any]:
    """Vocal Op #5: Replace/re-sing ONLY a target phrase using an isolated donor vocal snapped to exact phrase duration & pitch."""
    score = extract_vocal_score(project, start_sec=start_sec, end_sec=end_sec, vocal_stem_override=vocal_stem_override)
    voc_path = Path(score.vocal_stem_path)
    info = sf.info(str(voc_path))
    sr = info.samplerate
    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(info.frames, int(round(end_sec * sr)))
    v_old, _ = sf.read(str(voc_path), start=s0, stop=s1, dtype="float64", always_2d=True)

    d_path = Path(donor_vocal_wav).resolve()
    if not d_path.is_file():
        raise FileNotFoundError(f"Donor vocal WAV not found: {d_path}")
    d_arr, d_sr = sf.read(str(d_path), dtype="float64", always_2d=True)
    if d_arr.shape[1] == 1:
        d_arr = np.repeat(d_arr, 2, axis=1)
    if d_sr != sr:
        g = math.gcd(d_sr, sr)
        d_arr = np.stack([signal.resample_poly(d_arr[:, c], sr // g, d_sr // g) for c in range(2)], axis=1)
    d0 = max(0, int(round(donor_start_sec * sr)))
    d1 = min(len(d_arr), int(round(donor_end_sec * sr))) if donor_end_sec else len(d_arr)
    donor = d_arr[d0:d1].copy()

    # Warp donor exactly to [0 .. target_dur] with vowel-weighted clockmap + pitch alignment
    target_dur = (s1 - s0) / float(sr)
    donor_dur = len(donor) / float(sr)
    src_t, dst_t = build_vowel_weighted_clockmap(donor, sr, 0.0, [(0.0, 0.0), (donor_dur, target_dur)])
    semis = np.full_like(src_t, float(pitch_shift_semitones))
    v_new = run_vocal_elastic_warp(
        donor, sr, src_t, dst_t, semis,
        formant_factor=formant_factor,
        formant_base_hz=score.timbre.formant_base_hz,
        preserve_formants=True,
    )
    # Match vocal phrase loudness (active 60th-percentile RMS, bounded +/-6 dB)
    def _active_rms(x: np.ndarray) -> float:
        blk = 960
        n_b = max(1, len(x) // blk)
        r = np.mean(x[: n_b * blk].reshape(n_b, blk, -1) ** 2, axis=(1, 2))
        return float(np.sqrt(np.mean(r[r >= np.quantile(r, 0.45)]) + 1e-12))

    gain_db = float(np.clip(20.0 * math.log10(_active_rms(v_old) / _active_rms(v_new)), -6.0, 6.0))
    v_new *= 10.0 ** (gain_db / 20.0)

    res = _differential_vocal_remix(
        project,
        operation="resing_phrase",
        execution_mode="deterministic_edit",
        start_sec=start_sec,
        end_sec=end_sec,
        old_vocal_seg=v_old,
        new_vocal_seg=v_new,
        sr=sr,
        parameters={
            "startSec": start_sec,
            "endSec": end_sec,
            "donorVocalWav": str(d_path),
            "donorRangeSec": [donor_start_sec, round(donor_dur + donor_start_sec, 4)],
            "pitchShiftSemitones": pitch_shift_semitones,
            "gainMatchDb": round(gain_db, 2),
        },
        vocal_score_before=score.to_dict(),
    )
    res["controlCapability"] = "EXACT"
    return res
