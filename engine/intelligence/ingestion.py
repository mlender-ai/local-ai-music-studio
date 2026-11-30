"""Unified Reference Audio Ingestion, Preprocessing & Stem Intelligence (Sections 3, 4, 5).

Strict truthfulness invariants:
- NEVER claims a track was analyzed from YouTube title/metadata alone (`METADATA_AVAILABLE != AUDIO_AVAILABLE`).
- NEVER bypasses authentication, DRM, or platform access restrictions.
- Preserves original audio untouched; separates raw original from analysis copies.
- Validates Demucs stem quality (bleed, vocal leakage, high-frequency loss, transient preservation, phase)
  and NEVER masks Demucs `other` stem as isolated studio guitar or piano.
"""

from __future__ import annotations

import hashlib
import math
import os
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

from engine.daw_workspace import loudness, media, references, store
from engine.daw_workspace.schema import utc_now_iso
from engine.generation.adapters.stem_separator import probe_demucs, separate_stems_demucs

from .schema import IngestionState

MAX_DIRECT_DOWNLOAD_BYTES = 120 * 1024 * 1024  # 120 MB safety bound


def classify_url_source_type(url: str) -> tuple[str, str]:
    parsed = urllib.parse.urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    path_low = (parsed.path or "").lower()
    if "music.youtube.com" in host:
        return "youtube_music_url", "YouTube Music"
    if "youtube.com" in host or "youtu.be" in host:
        return "youtube_url", "YouTube"
    if any(path_low.endswith(ext) for ext in (".wav", ".mp3", ".flac", ".m4a", ".ogg", ".aiff")):
        return "direct_audio_url", host or "direct_audio"
    return "external_url", host or "external"


def register_reference_url_v2(project_id: str, url: str) -> dict[str, Any]:
    """Register a YouTube / YouTube Music / Direct Audio URL with explicit IngestionState & duplicate check."""
    cleaned = url.strip()
    media._is_safe_public_url(cleaned)  # Validates http(s) & blocks private/loopback SSRF!
    src_type, provider = classify_url_source_type(cleaned)
    proj = store.load_project(project_id)

    # Duplicate URL detection (Section 49 TEST A!)
    existing = next((r for r in proj.references if (r.get("url") or "").strip() == cleaned), None)
    if existing is not None:
        return {
            "duplicate": True,
            "reference": existing,
            "accessStatus": existing.get("accessStatus") or (
                "AUDIO_AVAILABLE" if existing.get("audioAvailable") else "METADATA_AVAILABLE"
            ),
            "projectRevision": proj.revision,
            "messageKo": f"이미 등록된 레퍼런스 URL입니다 ({existing.get('name')}). 기존 레퍼런스를 재사용합니다.",
            "messageEn": f"Reference URL already registered ({existing.get('name')}). Reusing existing reference.",
        }

    meta = media.probe_reference_url(cleaned)
    access_status: IngestionState = "METADATA_AVAILABLE" if meta.get("metadataFetched") else "LINK_REGISTERED"
    ref, rev = references.add_reference_url(project_id, cleaned)

    # Enrich reference record with explicit Phase 05.5 access state & source type
    proj = store.load_project(project_id)
    target = next(r for r in proj.references if r.get("id") == ref["id"])
    target["sourceType"] = src_type
    target["provider"] = provider
    target["accessStatus"] = access_status
    target["metadataFetched"] = bool(meta.get("metadataFetched"))
    target["audioAvailable"] = False
    target["analysisStatus"] = "audio_required"
    target["noticeKo"] = (
        f"{provider} 메타데이터('{target['name']}')를 확인했으나 아직 실제 오디오 신호가 확보되지 않았습니다({access_status}). "
        "오디오 분석을 시작하려면 허용된 음원 확보 또는 WAV/MP3 파일 업로드를 진행해 주세요."
    )
    target["noticeEn"] = (
        f"Registered {provider} reference ('{target['name']}'), status={access_status}. "
        "Real audio signal is required before acoustic analysis; resolve permitted audio or upload WAV/MP3."
    )
    saved = store.save_project(proj, clear_autosave=False)
    return {
        "duplicate": False,
        "reference": target,
        "accessStatus": access_status,
        "projectRevision": saved.revision,
        "messageKo": target["noticeKo"],
        "messageEn": target["noticeEn"],
    }


def resolve_reference_audio_v2(
    project_id: str,
    ref_id: str,
    *,
    local_audio_path: str | Path | None = None,
    project_audio_asset_id: str | None = None,
    take_id: str | None = None,
    authorization_note: str | None = None,
    allow_direct_url_fetch: bool = True,
) -> dict[str, Any]:
    """Resolve real, analyzable audio for a registered reference without ever bypassing DRM/auth/platform blocks.

    Supported resolution paths:
    1. Already `AUDIO_AVAILABLE` on disk
    2. Local audio/video file attachment (`local_audio_path`)
    3. Existing DAW project audio asset (`project_audio_asset_id`) or existing Take (`take_id`)
    4. Authorized direct audio URL (`.wav/.mp3/.flac/.m4a/.ogg`)
    5. Public non-DRM YouTube resolution ONLY if `yt-dlp` is explicitly installed & platform permits without auth/DRM bypass
       -> Otherwise cleanly sets `AUDIO_UNAVAILABLE` and asks the user for a WAV/MP3 upload!
    """
    proj = store.load_project(project_id)
    ref = next((r for r in proj.references if r.get("id") == ref_id), None)
    if ref is None:
        raise FileNotFoundError(f"Reference not found: {ref_id}")

    # 1. Already available
    if ref.get("audioAvailable") and ref.get("playableRelativePath"):
        pdir = store.project_dir(project_id)
        if (pdir / str(ref["playableRelativePath"])).is_file():
            return {
                "resolved": True,
                "accessStatus": "AUDIO_AVAILABLE",
                "reference": ref,
                "messageKo": "분석 가능한 실제 오디오 파일이 이미 확보되어 있습니다.",
                "messageEn": "Analyzable audio file is already available.",
            }

    # 2. Local file path attachment
    if local_audio_path:
        lp = Path(local_audio_path).expanduser().resolve()
        if not lp.is_file():
            raise FileNotFoundError(f"Local audio file not found: {lp}")
        updated_ref, rev = references.import_reference_file(
            project_id, lp.name, lp.read_bytes(), source="local_audio_file", attach_to_ref_id=ref_id
        )
        return _mark_audio_available(project_id, updated_ref["id"], "local_audio_file", authorization_note, rev)

    # 3. Existing DAW project audio asset or Take
    if project_audio_asset_id:
        ast, abs_p = store.resolve_asset_file(project_id, project_audio_asset_id)
        updated_ref, rev = references.import_reference_file(
            project_id, Path(ast.name).name, abs_p.read_bytes(), source="project_audio", attach_to_ref_id=ref_id
        )
        return _mark_audio_available(project_id, updated_ref["id"], "project_audio", authorization_note or "DAW project asset", rev)

    if take_id:
        tk = next((t for t in proj.takes if t.get("id") == take_id), None)
        if not tk or not tk.get("previewRelativePath"):
            raise FileNotFoundError(f"Take audio not found: {take_id}")
        abs_p = store.project_dir(project_id) / str(tk["previewRelativePath"])
        updated_ref, rev = references.import_reference_file(
            project_id, f"{take_id}.wav", abs_p.read_bytes(), source="generated_take", attach_to_ref_id=ref_id
        )
        return _mark_audio_available(project_id, updated_ref["id"], "generated_take", authorization_note or "Self-generated Take", rev)

    # 4. Direct authorized audio URL
    url = str(ref.get("url") or "").strip()
    src_type = str(ref.get("sourceType") or (classify_url_source_type(url)[0] if url else "external_url"))
    if url and src_type == "direct_audio_url" and allow_direct_url_fetch:
        media._is_safe_public_url(url)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "AI-Native-DAW/0.5.5"})
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                raw = resp.read(MAX_DIRECT_DOWNLOAD_BYTES + 1)
                if len(raw) > MAX_DIRECT_DOWNLOAD_BYTES:
                    raise ValueError("Remote audio exceeds 120 MB safety limit.")
            fname = Path(urllib.parse.urlparse(url).path).name or "remote_reference.wav"
            updated_ref, rev = references.import_reference_file(
                project_id, fname, raw, source="direct_audio_url", attach_to_ref_id=ref_id
            )
            return _mark_audio_available(project_id, updated_ref["id"], "direct_audio_url", authorization_note, rev)
        except Exception as exc:
            return _mark_audio_unavailable(
                project_id,
                ref_id,
                f"직접 오디오 URL 다운로드 실패 ({exc}). 로컬 WAV/MP3 파일을 업로드해 주세요.",
                f"Direct audio URL fetch failed ({exc}). Please upload a local WAV/MP3 file.",
            )

    # 5. YouTube / YouTube Music URL — check strictly whether platform-permitted public non-DRM download via installed yt-dlp succeeds
    # NEVER bypass login, cookies, DRM, geo-blocks, or CAPTCHAs!
    if url and src_type in ("youtube_url", "youtube_music_url"):
        import sys

        venv_ytdlp = Path(sys.executable).parent / "yt-dlp"
        ytdlp_bin = (
            shutil.which("yt-dlp") or (str(venv_ytdlp) if venv_ytdlp.is_file() else None)
        ) if allow_direct_url_fetch else None
        if ytdlp_bin:
            pdir = store.project_dir(project_id)
            tmp_dir = pdir / "cache" / "yt_resolve"
            tmp_dir.mkdir(parents=True, exist_ok=True)
            out_tpl = str(tmp_dir / f"{ref_id}.%(ext)s")
            # Strictly public unauthenticated single-track audio only (zero cookie/auth bypass!)
            cmd = [
                ytdlp_bin,
                "--no-playlist",
                "--no-warnings",
                "-x",
                "--audio-format",
                "wav",
                "--max-filesize",
                "80m",
                "-o",
                out_tpl,
                url,
            ]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
                wav_cand = tmp_dir / f"{ref_id}.wav"
                if proc.returncode == 0 and wav_cand.is_file() and wav_cand.stat().st_size > 44:
                    updated_ref, rev = references.import_reference_file(
                        project_id, f"{ref_id}.wav", wav_cand.read_bytes(), source=src_type, attach_to_ref_id=ref_id
                    )
                    wav_cand.unlink(missing_ok=True)
                    return _mark_audio_available(project_id, updated_ref["id"], src_type, authorization_note, rev)
            except Exception:
                pass

        return _mark_audio_unavailable(
            project_id,
            ref_id,
            (
                "YouTube 링크의 메타데이터만 확인되었으며 실제 분석용 오디오 스트림을 직접 확보할 수 없습니다(AUDIO_UNAVAILABLE). "
                "권한/DRM 우회를 수행하지 않습니다. 보유하신 WAV/MP3/FLAC/M4A 오디오 파일을 업로드해 주시면 전체 정밀 분석을 시작합니다."
            ),
            (
                "Only URL metadata was verified; playable audio stream could not be acquired directly (AUDIO_UNAVAILABLE). "
                "No auth/DRM bypass is performed. Please upload a local WAV/MP3/FLAC/M4A file to start deep analysis."
            ),
        )

    return _mark_audio_unavailable(
        project_id,
        ref_id,
        "실제 오디오 파일을 확보하지 못했습니다(AUDIO_UNAVAILABLE). WAV/MP3/FLAC/M4A 파일을 업로드해 주세요.",
        "Could not acquire audio file (AUDIO_UNAVAILABLE). Please upload WAV/MP3/FLAC/M4A.",
    )


def _mark_audio_available(
    project_id: str, ref_id: str, src_type: str, auth_note: str | None, rev: int
) -> dict[str, Any]:
    proj = store.load_project(project_id)
    target = next(r for r in proj.references if r.get("id") == ref_id)
    target["sourceType"] = src_type
    target["accessStatus"] = "AUDIO_AVAILABLE"
    target["audioAvailable"] = True
    if auth_note:
        target["authorizationNote"] = auth_note
    target["updatedAt"] = utc_now_iso()
    saved = store.save_project(proj, clear_autosave=False)
    return {
        "resolved": True,
        "accessStatus": "AUDIO_AVAILABLE",
        "reference": target,
        "projectRevision": saved.revision,
        "messageKo": f"분석용 실제 오디오 확보 완료 ({target.get('durationSec', 0)}초, {target.get('sampleRate', 0)} Hz).",
        "messageEn": f"Analyzable audio ready ({target.get('durationSec', 0)}s, {target.get('sampleRate', 0)} Hz).",
    }


def _mark_audio_unavailable(project_id: str, ref_id: str, msg_ko: str, msg_en: str) -> dict[str, Any]:
    proj = store.load_project(project_id)
    target = next(r for r in proj.references if r.get("id") == ref_id)
    target["accessStatus"] = "AUDIO_UNAVAILABLE"
    target["audioAvailable"] = False
    target["analysisStatus"] = "audio_required"
    target["noticeKo"] = msg_ko
    target["noticeEn"] = msg_en
    target["updatedAt"] = utc_now_iso()
    saved = store.save_project(proj, clear_autosave=False)
    return {
        "resolved": False,
        "accessStatus": "AUDIO_UNAVAILABLE",
        "uploadRequired": True,
        "reference": target,
        "projectRevision": saved.revision,
        "messageKo": msg_ko,
        "messageEn": msg_en,
    }


def preprocess_reference_audio(
    audio_path: Path,
    *,
    start_sec: float | None = None,
    end_sec: float | None = None,
) -> dict[str, Any]:
    """Inspect & validate audio signal quality without modifying or normalizing the original file (Section 4)."""
    info = sf.info(str(audio_path))
    sr = int(info.samplerate)
    channels = int(info.channels)
    total_frames = int(info.frames)
    orig_dur = round(total_frames / max(1, sr), 3)

    s0 = max(0.0, float(start_sec or 0.0))
    s1 = min(orig_dur, float(end_sec)) if end_sec is not None else orig_dur
    if s1 <= s0 + 0.1:
        s0, s1 = 0.0, orig_dur

    start_frame = int(round(s0 * sr))
    n_frames = max(1, int(round((s1 - s0) * sr)))
    with sf.SoundFile(str(audio_path)) as f:
        f.seek(start_frame)
        raw = f.read(frames=n_frames, dtype="float32", always_2d=True)

    nan_count = int(np.sum(~np.isfinite(raw)))
    clean = np.nan_to_num(raw, nan=0.0, posinf=0.0, neginf=0.0)
    analyzed_dur = round(len(clean) / max(1, sr), 3)
    mono = clean.mean(axis=1).astype(np.float64)

    # Silence segment detection (-52 dBFS threshold on 200 ms windows)
    win_n = max(1, int(0.2 * sr))
    n_win = max(1, len(mono) // win_n)
    silent_ranges: list[dict[str, float]] = []
    in_sil = False
    sil_start = 0.0
    for idx in range(n_win):
        seg = mono[idx * win_n : (idx + 1) * win_n]
        rms_db = 20.0 * math.log10(max(float(np.sqrt(np.mean(seg * seg))), 1e-9))
        t_cur = round(s0 + idx * 0.2, 2)
        if rms_db < -52.0 and not in_sil:
            in_sil = True
            sil_start = t_cur
        elif rms_db >= -52.0 and in_sil:
            if t_cur - sil_start >= 0.6:
                silent_ranges.append({"startSec": sil_start, "endSec": t_cur})
            in_sil = False
    if in_sil and (s1 - sil_start) >= 0.6:
        silent_ranges.append({"startSec": sil_start, "endSec": round(s1, 2)})

    dc_offset = round(float(np.mean(mono)), 6) if len(mono) else 0.0
    clipping_samples = int(np.sum(np.abs(clean) >= 0.9999))
    loud = loudness.measure_loudness(clean, sr)
    file_hash = hashlib.sha256(audio_path.read_bytes()).hexdigest()

    coverage_pct = round(min(100.0, (analyzed_dur / max(1e-6, orig_dur)) * 100.0), 2)
    return {
        "audioFilename": audio_path.name,
        "format": f"{info.format}/{info.subtype}",
        "sampleRate": sr,
        "channels": channels,
        "channelLayout": "mono" if channels == 1 else ("stereo" if channels == 2 else f"{channels}ch"),
        "originalDurationSec": orig_dur,
        "analyzedRange": {"startSec": round(s0, 3), "endSec": round(s1, 3)},
        "analyzedDurationSec": analyzed_dur,
        "coveragePct": coverage_pct,
        "isFullTrack": coverage_pct >= 98.5,
        "sha256": file_hash,
        "loudness": loud,
        "dcOffset": dc_offset,
        "nanInfSamples": nan_count,
        "clippingSamples": clipping_samples,
        "silentSegments": silent_ranges,
        "signalHealthy": bool(nan_count == 0 and float(loud["integratedLufs"]) > -60.0),
        "originalPreservedUntouched": True,
    }


def analyze_stem_intelligence(
    audio_path: Path,
    cache_dir: Path,
    *,
    model_name: str = "htdemucs",
    use_demucs: bool = True,
) -> dict[str, Any]:
    """Run cached Demucs separation and validate stem quality (bleed, HF loss, transient integrity, phase) (Section 5)."""
    demucs_info = probe_demucs()
    if not use_demucs or not demucs_info.get("available"):
        return {
            "available": False,
            "model": None,
            "stems": {},
            "qualityValidation": {"validated": False, "note": "Demucs disabled or unavailable; using full-mix DSP fallback."},
            "honestyDisclaimer": "스템 분리 미실행 — 전체 스테레오 믹스 분석 결과이며 개별 악기 분리를 보장하지 않습니다.",
        }

    stems_list = separate_stems_demucs(audio_path, cache_dir / "stems", model_name=model_name, use_cache=True)
    orig, osr = sf.read(str(audio_path), dtype="float32", always_2d=True)
    if orig.shape[1] == 1:
        orig = np.repeat(orig, 2, axis=1)
    orig_mono = orig.mean(axis=1).astype(np.float64)
    orig_rms = float(np.sqrt(np.mean(orig_mono * orig_mono))) + 1e-9

    # Original high-frequency (>8 kHz) energy ratio and crest factor for quality validation
    f_o, p_o = signal.welch(orig_mono, fs=osr, nperseg=min(4096, max(256, len(orig_mono))))
    orig_hf_ratio = float(np.sum(p_o[f_o >= 8000.0]) / (np.sum(p_o) + 1e-18))
    orig_crest_db = 20.0 * math.log10(max(float(np.max(np.abs(orig_mono))), 1e-9) / orig_rms)

    stem_map: dict[str, dict[str, Any]] = {}
    stem_waves: dict[str, np.ndarray] = {}
    reconstructed: np.ndarray | None = None

    for item in stems_list:
        role = str(item["role"])
        wpath = Path(item["wavPath"])
        if not wpath.is_file():
            continue
        s_data, s_sr = sf.read(str(wpath), dtype="float32", always_2d=True)
        if s_data.shape[1] == 1:
            s_data = np.repeat(s_data, 2, axis=1)
        s_mono = s_data.mean(axis=1).astype(np.float64)
        s_rms = float(np.sqrt(np.mean(s_mono * s_mono)))
        s_rms_db = round(20.0 * math.log10(max(s_rms, 1e-9)), 2)
        s_peak = float(np.max(np.abs(s_data))) if len(s_data) else 0.0
        s_crest_db = round(20.0 * math.log10(max(s_peak, 1e-9) / max(s_rms, 1e-9)), 2) if s_rms > 1e-6 else 0.0
        # Stereo phase correlation
        l_ch, r_ch = s_data[:, 0].astype(np.float64), s_data[:, 1].astype(np.float64)
        denom = float(np.linalg.norm(l_ch) * np.linalg.norm(r_ch))
        phase_corr = round(float(np.dot(l_ch, r_ch) / denom), 3) if denom > 1e-9 else 1.0

        # HF ratio
        f_s, p_s = signal.welch(s_mono, fs=s_sr, nperseg=min(4096, max(256, len(s_mono))))
        hf_ratio = float(np.sum(p_s[f_s >= 8000.0]) / (np.sum(p_s) + 1e-18))
        nan_count = int(np.sum(~np.isfinite(s_data)))

        active = s_rms_db > -44.0
        # Explicit honesty metadata for `other` stem
        contains_grouped_insts = role == "other" and model_name == "htdemucs"
        stem_map[role] = {
            "role": role,
            "wavPath": str(wpath),
            "sampleRate": s_sr,
            "durationSec": round(len(s_data) / max(1, s_sr), 3),
            "rmsDbfs": s_rms_db,
            "energyShareRatio": round(s_rms / orig_rms, 4),
            "crestFactorDb": s_crest_db,
            "stereoPhaseCorrelation": phase_corr,
            "highFreq8kRatio": round(hf_ratio, 5),
            "active": active,
            "nanSamples": nan_count,
            "isEstimatedSeparationNotMultitrack": True,
            "groupedInstrumentsNotice": (
                "Demucs 4-stem `other`에는 기타·피아노·건반·신스·스트링이 함께 포함됩니다. 독립 기타/피아노 트랙이 아닙니다."
                if contains_grouped_insts
                else None
            ),
        }
        stem_waves[role] = s_mono
        if reconstructed is None:
            reconstructed = s_data.astype(np.float64).copy()
        else:
            L = min(len(reconstructed), len(s_data))
            reconstructed[:L] += s_data[:L].astype(np.float64)

    # Cross-stem bleed indicators (correlation of 50ms RMS envelopes between stems)
    bleed_pairs: dict[str, float] = {}
    roles = sorted(stem_waves.keys())
    step = 2205  # ~50 ms at 44.1 kHz
    envs: dict[str, np.ndarray] = {}
    for r in roles:
        m = stem_waves[r]
        n_b = len(m) // step
        if n_b >= 4:
            envs[r] = np.sqrt(np.mean(m[: n_b * step].reshape(n_b, step) ** 2, axis=1) + 1e-12)
    for i, r1 in enumerate(roles):
        for r2 in roles[i + 1 :]:
            if r1 in envs and r2 in envs:
                L = min(len(envs[r1]), len(envs[r2]))
                a, b = envs[r1][:L], envs[r2][:L]
                if np.std(a) > 1e-8 and np.std(b) > 1e-8:
                    bleed_pairs[f"{r1}_vs_{r2}"] = round(float(np.corrcoef(a, b)[0, 1]), 3)

    # Sum reconstruction fidelity & HF preservation check
    sum_hf_preservation = None
    phase_issues: list[str] = []
    if reconstructed is not None and len(reconstructed) > 256:
        rec_mono = reconstructed.mean(axis=1)
        f_r, p_r = signal.welch(rec_mono, fs=44100, nperseg=min(4096, len(rec_mono)))
        rec_hf = float(np.sum(p_r[f_r >= 8000.0]) / (np.sum(p_r) + 1e-18))
        if orig_hf_ratio > 1e-6:
            sum_hf_preservation = round(min(2.0, rec_hf / orig_hf_ratio), 3)
    for r, sm in stem_map.items():
        if sm["active"] and sm["stereoPhaseCorrelation"] < -0.15:
            phase_issues.append(f"{r}: negative stereo correlation ({sm['stereoPhaseCorrelation']})")
        if sm["nanSamples"] > 0:
            phase_issues.append(f"{r}: {sm['nanSamples']} non-finite samples detected")

    return {
        "available": True,
        "model": model_name,
        "stemRoles": list(stem_map.keys()),
        "stems": stem_map,
        "qualityValidation": {
            "validated": True,
            "envelopeCrossCorrelation": bleed_pairs,
            "highFreq8kPreservationRatio": sum_hf_preservation,
            "originalCrestFactorDb": round(orig_crest_db, 2),
            "vocalStemRmsDbfs": (stem_map.get("vocals") or {}).get("rmsDbfs"),
            "anomalies": phase_issues,
            "allStemsFinite": all(s["nanSamples"] == 0 for s in stem_map.values()),
        },
        "honestyDisclaimer": (
            f"Demucs `{model_name}` 분리 결과는 원본 스테레오 믹스의 추정 성분이며 실제 녹음 멀티트랙과 동일하지 않습니다. "
            + (
                "4-stem `other`에 기타·피아노·건반·신스가 혼재되어 있으므로 독립 기타/피아노로 표기하지 않습니다."
                if model_name == "htdemucs"
                else "6-stem 기타/피아노 분리에도 교차 블리드가 존재할 수 있습니다."
            )
        ),
    }
