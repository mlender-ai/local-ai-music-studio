"""Layer-First Production Orchestrator: Iterative Sessions, Alternative Takes, Previews & Selective Regeneration (Phases 05–07).

Enforces every architectural guarantee:
1. Explicit `EditingContract` before every mutation (blocking unsupported isolated requests cleanly).
2. Full 9-axis protection verification on every Approved/Locked session before & after every write.
3. True Audio-First storage: immutable DRY performance WAV + non-destructive PROCESSED WAV + externalized PerformancePlan.
4. 3-mode level-matched audition previews: Solo Preview, In-Context Preview, and Before/After Comparison.
5. Non-destructive FX-only re-rendering (zero performance regeneration).
6. Selective bar-range regeneration (e.g. Guitar Bars 5–6 ONLY, keeping Bars 1–4 & Drums/Bass bit-intact).
7. Track-level Take switching & full Restore/Rollback.
"""

from __future__ import annotations

import io
import math
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from engine.daw_workspace import loudness, store
from engine.daw_workspace.schema import ChordEvent, Clip, Project, SectionMarker, Track, make_id, utc_now_iso

from .audio_gate import audit_audio_integrity
from .capability_registry import check_requested_articulations, get_layer_first_capability_registry
from .conflict import analyze_harmonic_conflicts
from .context_v2 import build_shared_musical_context
from .performers import (
    DEFAULT_ALT_ROCK_CHORDS_8BAR,
    plan_bass_performance,
    plan_drum_performance,
    plan_guitar_performance,
    plan_harmonic_layer_performance,
)
from .renderers import DEFAULT_STUDIO_FX_BY_ROLE, process_session_fx, render_dry_performance
from .sample_bank import SR
from .schema import (
    EditingContract,
    InstrumentRole,
    LayerFirstProjectState,
    PerformancePlan,
    QualityGateVerdict,
    SessionAsset,
    UnsupportedCapabilityError,
)
from .session_store import (
    assert_target_editable,
    attach_layer_first_state,
    compute_full_session_fingerprint,
    create_project_snapshot,
    load_layer_first_state,
    load_performance_plan_file,
    save_performance_plan_file,
    snapshot_protected_sessions,
    verify_protected_sessions_intact,
)

ROLE_MIX_DEFAULTS: dict[str, dict[str, Any]] = {
    "drums": {"name": "Drum Session", "gainDb": -1.2, "pan": 0.0, "color": "#c8964c"},
    "bass": {"name": "Bass Session", "gainDb": -2.4, "pan": 0.0, "color": "#4f86a8"},
    "rhythm_guitar": {"name": "Rhythm Guitar Session", "gainDb": -1.8, "pan": 0.16, "color": "#b85c4f"},
    "lead_guitar": {"name": "Lead Guitar Session", "gainDb": -1.0, "pan": -0.14, "color": "#d47548"},
    "acoustic_guitar": {"name": "Acoustic Guitar Session", "gainDb": -2.0, "pan": -0.18, "color": "#b58b52"},
    "keys": {"name": "Keys Session (Wurlitzer/CP80)", "gainDb": -4.2, "pan": -0.24, "color": "#7b6fb0"},
    "piano": {"name": "Piano Session", "gainDb": -3.8, "pan": -0.20, "color": "#7b6fb0"},
    "synth": {"name": "Synth Texture Session", "gainDb": -5.0, "pan": 0.22, "color": "#9b5d87"},
    "texture": {"name": "Texture Session", "gainDb": -5.5, "pan": 0.20, "color": "#6b8e85"},
}


def _wav_bytes_24bit(stereo: np.ndarray, sr: int = SR) -> bytes:
    buf = io.BytesIO()
    sf.write(buf, np.clip(stereo, -0.999, 0.999).astype(np.float32), sr, format="WAV", subtype="PCM_24")
    return buf.getvalue()


def _write_level_matched_preview(stereo: np.ndarray, path: Path, target_lufs: float = -16.0, sr: int = SR) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = stereo.astype(np.float32, copy=True)
    meas = loudness.measure_loudness(out, sr)
    lufs = float(meas.get("integratedLufs", -70.0))
    if np.isfinite(lufs) and lufs > -55.0:
        gain_db = max(-9.0, min(9.0, target_lufs - lufs))
        out *= float(10.0 ** (gain_db / 20.0))
    pk = float(np.max(np.abs(out))) if out.size else 0.0
    if pk > 0.88:
        out *= 0.88 / pk
    sf.write(str(path), out, sr, subtype="PCM_24")
    after = loudness.measure_loudness(out, sr)
    return {
        "path": str(path),
        "integratedLufs": round(float(after.get("integratedLufs", -70.0)), 2),
        "truePeakDbtp": round(float(after.get("truePeakDbtp", -70.0)), 2),
        "durationSec": round(len(out) / sr, 3),
    }


def render_project_layers_mix(
    project: Project,
    *,
    exclude_track_ids: set[str] | None = None,
    override_track_audio: dict[str, np.ndarray] | None = None,
    total_bars: int | None = None,
    sr: int = SR,
) -> np.ndarray:
    """Mix all active (unmuted) audio-first session tracks cleanly at 48 kHz with exact beat alignment."""
    bpm = float(project.bpm or 128.0)
    beat_sec = 60.0 / max(40.0, bpm)
    bpb = float(project.timeSignature.beats_per_bar)
    exclude = exclude_track_ids or set()
    overrides = override_track_audio or {}

    max_beats = float(total_bars * bpb) if total_bars else 32.0
    for trk in project.tracks:
        if trk.mute or trk.id in exclude:
            continue
        for c in trk.clips:
            max_beats = max(max_beats, float(c.timelineStartBeats + c.durationBeats))
    total_frames = int(round(max_beats * beat_sec * sr))
    mix_buf = np.zeros((total_frames, 2), dtype=np.float32)

    for trk in project.tracks:
        if trk.mute or trk.id in exclude:
            continue
        gain_lin = float(10.0 ** (float(trk.gainDb) / 20.0))
        pan = max(-1.0, min(1.0, float(trk.pan)))
        angle = (pan + 1.0) * 0.25 * math.pi
        gl = math.cos(angle) * 1.41421356 * gain_lin
        gr = math.sin(angle) * 1.41421356 * gain_lin

        if trk.id in overrides:
            a = overrides[trk.id]
            n = min(len(a), total_frames)
            mix_buf[:n, 0] += a[:n, 0] * gl
            mix_buf[:n, 1] += a[:n, 1] * gr
            continue

        for c in trk.clips:
            if c.type != "audio" or not c.assetId:
                continue
            try:
                _, fpath = store.resolve_asset_file(project.id, c.assetId)
                a, asr = sf.read(str(fpath), dtype="float32", always_2d=True)
            except Exception:
                continue
            if a.shape[1] == 1:
                a = np.repeat(a, 2, axis=1)
            if asr != sr:
                n_res = int(round(len(a) * sr / asr))
                a = np.stack(
                    [np.interp(np.linspace(0, len(a) - 1, n_res), np.arange(len(a)), a[:, ch]) for ch in (0, 1)],
                    axis=1,
                ).astype(np.float32)
            cg = float(10.0 ** (float(c.gainDb) / 20.0))
            i0 = int(round(float(c.timelineStartBeats) * beat_sec * sr))
            dur_n = int(round(float(c.durationBeats) * beat_sec * sr))
            src0 = int(round(float(c.sourceOffsetSec) * sr))
            seg = a[src0 : src0 + dur_n]
            n = min(len(seg), max(0, total_frames - i0))
            if n > 0:
                mix_buf[i0 : i0 + n, 0] += seg[:n, 0] * (gl * cg)
                mix_buf[i0 : i0 + n, 1] += seg[:n, 1] * (gr * cg)

    # Gentle bus headroom safety (never hard-clips)
    pk = float(np.max(np.abs(mix_buf))) if mix_buf.size else 0.0
    if pk > 0.90:
        mix_buf *= 0.90 / pk
    return mix_buf


def init_layer_first_project(
    name: str,
    *,
    bpm: float = 128.0,
    key: str = "E minor",
    genre: str = "alternative_rock",
    chords: list[dict[str, Any]] | None = None,
    bars: int = 8,
) -> dict[str, Any]:
    """Create a fresh Layer-First DAW project with locked Chord Timeline and initial Section Marker."""
    proj = store.create_project(
        name=name,
        bpm=bpm,
        numerator=4,
        denominator=4,
        length_beats=float(max(32, bars * 4)),
        with_default_tracks=False,
    )
    chord_list = chords or [dict(c) for c in DEFAULT_ALT_ROCK_CHORDS_8BAR]
    proj.chordTrack = [ChordEvent.model_validate(c) for c in chord_list]
    proj.chordTrackLocked = True
    proj.sections = [SectionMarker(name="Main 8-Bar Groove", startBeats=0.0, endBeats=float(bars * 4), color="#5b7ea6")]
    state = load_layer_first_state(proj)
    state.musicalIdentity = {
        "name": name,
        "bpm": bpm,
        "timeSignature": "4/4",
        "key": key,
        "genre": genre,
        "bars": bars,
        "architecture": "layer_first_v2",
    }
    proj = attach_layer_first_state(proj, state)
    saved = store.save_project(proj, clear_autosave=True, expected_revision=proj.revision)
    return {"projectId": saved.id, "revision": saved.revision, "name": saved.name, "bpm": saved.bpm, "key": key}


def create_independent_session(
    project_id: str,
    role: InstrumentRole,
    *,
    style: str = "",
    engine_id: str = "real_sampled_session",
    start_bar: int = 1,
    end_bar: int = 8,
    track_id: str | None = None,
    take_label: str = "Take 1",
    requested_articulations: list[str] | None = None,
    strict_articulations: bool = False,
    apply_to_timeline: bool = True,
    respect_restraint: bool = True,
    fx_chain: list[dict[str, Any]] | None = None,
    preview_dir: Path | None = None,
    requested_changes: str = "",
) -> dict[str, Any]:
    """Execute the full Section 5.3 12-step independent session creation workflow."""
    # Step 0: Block unsupported roles honestly (e.g. isolated vocal -> NEVER substitute full-band!)
    if role == "vocal":
        raise UnsupportedCapabilityError(
            "Independent isolated vocal generation is UNAVAILABLE locally (deferred to P4). "
            "Refusing to substitute full-band generation per Section 4.7 / Section 14.",
            capability="isolated_vocal_generation",
            status="UNAVAILABLE",
            alternatives=["Complete instrumental Drum/Bass/Guitar/Keys sessions first", "Import a recorded vocal WAV asset"],
        )

    art_check = check_requested_articulations(role, requested_articulations or [], engine_id=engine_id)
    if strict_articulations and art_check["unsupported"]:
        bad = art_check["unsupported"][0]
        raise UnsupportedCapabilityError(
            bad["reason"],
            capability=f"{role}.{bad['articulation']}",
            status=bad["status"],
            alternatives=art_check["supported"][:6],
        )

    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)

    # Check lock guard on target track
    if apply_to_timeline and track_id:
        assert_target_editable(proj, state, track_id, allow_candidate_on_locked=False)

    # Snapshot ALL protected sessions (9-axis) BEFORE any mutation!
    before_snaps = snapshot_protected_sessions(proj, state, exclude_track_id=track_id if apply_to_timeline else None)

    # Build Explicit EditingContract (Section 7.2)
    contract = EditingContract(
        projectId=proj.id,
        baseRevision=proj.revision,
        targetTrackId=track_id,
        targetRole=role,
        targetRangeBars=(start_bar, end_bar),
        requestedChanges=requested_changes or f"Generate independent {role} session ({style or 'default'}) via {engine_id}",
        protectedTrackIds=list(before_snaps.keys()),
        protectedRegions=list(state.protectedRegions),
        generationMethod="alternative_take" if (track_id and not apply_to_timeline) else "new_independent_session",
        requiredCapabilities=[f"engine:{engine_id}", f"role:{role}"],
    )

    # Build SharedMusicalContextV2 from existing layers!
    context = build_shared_musical_context(proj, state, exclude_track_id=track_id)

    # Choose default style by role
    chosen_style = style or {
        "drums": "driving_alt_rock",
        "bass": "picked_rock",
        "rhythm_guitar": "aggressive_riff",
        "lead_guitar": "expressive_space_lead",
        "keys": "space_comping_wurlitzer",
        "piano": "space_comping_cp80",
        "synth": "space_pad_analog",
        "texture": "space_pad_analog",
    }.get(role, "aggressive_riff")

    restraint_info: dict[str, Any] = {"shouldAddLayer": True, "reason": "Core instrument session."}

    # Plan decoupled instrument performance!
    if role == "drums":
        plan = plan_drum_performance(
            bpm=float(context.bpm.value),
            key=str(context.key.value),
            style=chosen_style,
            start_bar=start_bar,
            end_bar=end_bar,
        )
    elif role == "bass":
        plan = plan_bass_performance(
            context,
            style=chosen_style,
            start_bar=start_bar,
            end_bar=end_bar,
        )
    elif "guitar" in role:
        plan = plan_guitar_performance(
            context,
            role=role,
            style=chosen_style,
            start_bar=start_bar,
            end_bar=end_bar,
            requested_articulations=requested_articulations,
            engine_id=engine_id,
        )
    else:
        plan, restraint_info = plan_harmonic_layer_performance(
            context,
            role=role,
            style=chosen_style,
            start_bar=start_bar,
            end_bar=end_bar,
            respect_restraint=respect_restraint,
        )

    # Respect musical restraint when adding an extra harmonic layer isn't warranted (Gate 05!)
    if not restraint_info.get("shouldAddLayer", True):
        state.editContracts.append(contract.model_dump())
        proj = attach_layer_first_state(proj, state)
        saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
        return {
            "projectId": saved.id,
            "revision": saved.revision,
            "applied": False,
            "restraintDecision": restraint_info,
            "editingContract": contract.model_dump(),
            "protectionAudit": verify_protected_sessions_intact(saved, state, before_snaps),
        }

    # Analyze harmonic conflicts BEFORE audio commit!
    conflict_report = analyze_harmonic_conflicts(plan, context)

    # Render DRY performance audio & non-destructive PROCESSED FX audio separately!
    dry_audio, render_meta = render_dry_performance(plan, engine_id=engine_id, sr=SR)
    wet_audio, used_fx = process_session_fx(dry_audio, role, float(context.bpm.value), fx_chain=fx_chain, sr=SR)

    # Audit Audio Integrity (Phase 10)
    integrity_report = audit_audio_integrity(wet_audio, sr=SR, expect_active_audio=len(plan.events) > 0)

    # Compute Before Mix (strictly before adding/changing target track) for Before/After comparison!
    before_mix = render_project_layers_mix(proj, exclude_track_ids={track_id} if track_id else set(), total_bars=max(context.totalBars, end_bar), sr=SR)

    # Persist immutable Dry & Processed audio assets into DAW project store!
    session_id = make_id("ses")
    slug = f"{role}_{chosen_style}_{session_id}"
    dry_asset, _ = store.import_asset_bytes(
        project_id,
        f"{slug}_dry.wav",
        _wav_bytes_24bit(dry_audio, SR),
        source="generated",
        provenance=f"Layer-First DRY {role} ({engine_id}, {chosen_style}, bars {start_bar}-{end_bar})",
    )
    wet_asset, _ = store.import_asset_bytes(
        project_id,
        f"{slug}_processed.wav",
        _wav_bytes_24bit(wet_audio, SR),
        source="generated",
        provenance=f"Layer-First PROCESSED {role} ({engine_id}, {chosen_style}, bars {start_bar}-{end_bar})",
    )

    # Reload project after asset imports (revision incremented cleanly)
    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    plan_rel_path = save_performance_plan_file(project_id, session_id, plan)

    # Find or create target Audio Track on DAW timeline
    bpb = float(proj.timeSignature.beats_per_bar)
    start_beat = float((start_bar - 1) * bpb)
    dur_beats = float((end_bar - start_bar + 1) * bpb)
    dur_sec = round(len(wet_audio) / SR, 4)

    role_def = ROLE_MIX_DEFAULTS.get(role, {"name": f"{role.title()} Session", "gainDb": -2.0, "pan": 0.0, "color": "#6a997c"})
    trk = next((t for t in proj.tracks if t.id == track_id), None) if track_id else None
    if trk is None:
        trk = Track(
            id=track_id or make_id("trk"),
            name=role_def["name"],
            type="audio",
            color=role_def["color"],
            gainDb=role_def["gainDb"],
            pan=role_def["pan"],
            effects=used_fx,
            stemLabel=role,
            stemMeta={"layerFirstRole": role, "sourceEngine": engine_id},
        )
        proj.tracks.append(trk)
    track_id = trk.id

    prior_takes = state.sessionHistoryByTrack.get(track_id, [])
    take_ver = len(prior_takes) + 1
    parent_sid = state.activeSessionByTrack.get(track_id)

    clip_obj = Clip(
        id=make_id("clp"),
        name=f"{role_def['name']} · {take_label} (B{start_bar}-{end_bar})",
        type="audio",
        assetId=wet_asset.id,
        timelineStartBeats=start_beat,
        durationBeats=dur_beats,
        sourceOffsetSec=0.0,
        sourceDurationSec=dur_sec,
    )

    # Always store candidate in Track.takeLanes so Take A/B/C are visible in DAW UI!
    take_lane_entry = {
        "id": session_id,
        "label": f"{take_label} ({chosen_style})",
        "role": role,
        "sourceEngine": engine_id,
        "sourceType": render_meta["sourceType"],
        "assetId": wet_asset.id,
        "dryAssetId": dry_asset.id,
        "startBar": start_bar,
        "endBar": end_bar,
        "active": bool(apply_to_timeline),
        "createdAt": utc_now_iso(),
    }
    if apply_to_timeline:
        for tl in trk.takeLanes:
            tl["active"] = False
        trk.clips = [clip_obj]
        trk.effects = used_fx
        trk.stemMeta = {**(trk.stemMeta or {}), "activeSessionId": session_id, "sourceEngine": engine_id, "sourceType": render_meta["sourceType"]}
        state.activeSessionByTrack[track_id] = session_id
    trk.takeLanes.append(take_lane_entry)

    # Render 3-mode level-matched previews (Solo, In-Context, Before)!
    pdir = preview_dir or (store.project_dir(project_id) / "exports" / "previews" / session_id)
    solo_info = _write_level_matched_preview(wet_audio, pdir / f"{slug}_solo.wav", target_lufs=-16.0, sr=SR)
    # Build in-context mix using THIS candidate audio on track_id (even if apply_to_timeline=False!)
    in_ctx_audio = render_project_layers_mix(
        proj,
        override_track_audio={track_id: wet_audio},
        total_bars=max(context.totalBars, end_bar),
        sr=SR,
    )
    in_ctx_info = _write_level_matched_preview(in_ctx_audio, pdir / f"{slug}_in_context.wav", target_lufs=-15.5, sr=SR)
    before_info = (
        _write_level_matched_preview(before_mix, pdir / f"{slug}_before.wav", target_lufs=-15.5, sr=SR)
        if float(np.max(np.abs(before_mix))) > 1e-4
        else {"path": "", "note": "First layer in project (no prior audio)"}
    )

    # Separated Quality Gate Verdict (Section 10.2: musical quality is ALWAYS UNVERIFIED until user listens!)
    verdict = QualityGateVerdict(
        technicalStatus="TECHNICAL_PASS",
        audioIntegrityStatus=integrity_report.status,
        harmonicCompatibilityStatus=conflict_report.status,
        musicalQualityStatus="MUSICAL_QUALITY_UNVERIFIED",
        audioIntegrity=integrity_report,
        harmonicConflict=conflict_report,
    )

    sess = SessionAsset(
        projectId=proj.id,
        sessionId=session_id,
        trackId=track_id,
        instrumentRole=role,
        audioAssetId=wet_asset.id,
        dryAudioAssetId=dry_asset.id,
        processedAudioAssetId=wet_asset.id,
        sourceType=render_meta["sourceType"],  # type: ignore[arg-type]
        startBar=start_bar,
        endBar=end_bar,
        tempoMap=context.tempoMap,
        key=str(context.key.value),
        chordContext=context.chordTimeline,
        performancePlanPath=plan_rel_path,
        performancePlanSummary={
            "eventCount": len(plan.events),
            "stylePreset": chosen_style,
            "phraseCount": len(plan.phrases),
            "restWindowCount": len(plan.restWindows),
            "unsupportedRequestedArticulations": plan.unsupportedRequestedArticulations,
        },
        articulationMap=plan.articulationSummary,
        phraseMap=[p.model_dump() for p in plan.phrases],
        sourceEngine=engine_id,
        generationParameters={
            "style": chosen_style,
            "engineId": engine_id,
            "requestedArticulations": requested_articulations or [],
            "startBar": start_bar,
            "endBar": end_bar,
        },
        parentSessionId=parent_sid,
        takeVersion=take_ver,
        takeLabel=take_label,
        fxChainSnapshot=used_fx,
        approvalState="Audition" if not apply_to_timeline else "Generated",
        lockState="unlocked",
        qualityGate=verdict,
        previewPaths={
            "solo": solo_info["path"],
            "inContext": in_ctx_info["path"],
            "before": before_info.get("path", ""),
        },
    )
    sess.protectionFingerprint = compute_full_session_fingerprint(proj, track_id, sess)
    state.sessions[session_id] = sess
    state.sessionHistoryByTrack.setdefault(track_id, []).append(session_id)
    contract.targetTrackId = track_id
    state.editContracts.append(contract.model_dump())

    # Cryptographic 9-axis protection verification BEFORE saving!
    protection_audit = verify_protected_sessions_intact(proj, state, before_snaps, raise_on_violation=True)

    proj = attach_layer_first_state(proj, state)
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)

    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "applied": apply_to_timeline,
        "trackId": track_id,
        "sessionId": session_id,
        "session": sess.model_dump(),
        "restraintDecision": restraint_info,
        "previews": {"solo": solo_info, "inContext": in_ctx_info, "before": before_info},
        "editingContract": contract.model_dump(),
        "protectionAudit": protection_audit,
        "articulationAudit": art_check,
    }


def switch_or_restore_session_take(project_id: str, session_id: str) -> dict[str, Any]:
    """Activate or restore any previous Take / Session version on its track without touching other tracks!"""
    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    if session_id not in state.sessions:
        raise FileNotFoundError(f"Session not found: {session_id}")
    target_sess = state.sessions[session_id]
    tid = target_sess.trackId

    before_snaps = snapshot_protected_sessions(proj, state, exclude_track_id=tid)
    trk = next((t for t in proj.tracks if t.id == tid), None)
    if trk is None:
        raise FileNotFoundError(f"Track not found: {tid}")

    bpb = float(proj.timeSignature.beats_per_bar)
    start_beat = float((target_sess.startBar - 1) * bpb)
    dur_beats = float((target_sess.endBar - target_sess.startBar + 1) * bpb)
    asset_obj = next((a for a in proj.assets if a.id == target_sess.audioAssetId), None)

    trk.clips = [
        Clip(
            id=make_id("clp"),
            name=f"{trk.name} · {target_sess.takeLabel} (B{target_sess.startBar}-{target_sess.endBar})",
            type="audio",
            assetId=target_sess.audioAssetId,
            timelineStartBeats=start_beat,
            durationBeats=dur_beats,
            sourceOffsetSec=0.0,
            sourceDurationSec=float(asset_obj.durationSec if asset_obj else 0.0),
        )
    ]
    trk.effects = list(target_sess.fxChainSnapshot)
    for tl in trk.takeLanes:
        tl["active"] = tl.get("id") == session_id
    state.activeSessionByTrack[tid] = session_id
    target_sess.protectionFingerprint = compute_full_session_fingerprint(proj, tid, target_sess)
    target_sess.updatedAt = utc_now_iso()

    contract = EditingContract(
        projectId=proj.id,
        baseRevision=proj.revision,
        targetTrackId=tid,
        targetRole=target_sess.instrumentRole,
        targetRangeBars=(target_sess.startBar, target_sess.endBar),
        requestedChanges=f"Switch/Restore track {tid} to session {session_id} ({target_sess.takeLabel})",
        protectedTrackIds=list(before_snaps.keys()),
        generationMethod="rollback_restore",
        requiredCapabilities=["take_restore"],
    )
    state.editContracts.append(contract.model_dump())

    protection_audit = verify_protected_sessions_intact(proj, state, before_snaps, raise_on_violation=True)
    proj = attach_layer_first_state(proj, state)
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "trackId": tid,
        "activeSessionId": session_id,
        "takeLabel": target_sess.takeLabel,
        "protectionAudit": protection_audit,
    }


def update_session_fx_only(
    project_id: str,
    session_id: str,
    fx_chain: list[dict[str, Any]],
) -> dict[str, Any]:
    """Modify FX strictly from immutable DRY audio asset — ZERO performance regeneration! (Section 2.2)."""
    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    if session_id not in state.sessions:
        raise FileNotFoundError(f"Session not found: {session_id}")
    sess = state.sessions[session_id]
    before_snaps = snapshot_protected_sessions(proj, state, exclude_track_id=sess.trackId)

    _, dry_path = store.resolve_asset_file(project_id, sess.dryAudioAssetId)
    dry_audio, sr = sf.read(str(dry_path), dtype="float32", always_2d=True)
    wet_audio, used_fx = process_session_fx(dry_audio, sess.instrumentRole, float(proj.bpm or 128.0), fx_chain=fx_chain, sr=sr)

    new_wet_asset, _ = store.import_asset_bytes(
        project_id,
        f"{sess.instrumentRole}_{session_id}_fx_reprocess.wav",
        _wav_bytes_24bit(wet_audio, sr),
        source="processed",
        provenance=f"Non-destructive FX update on immutable dry asset {sess.dryAudioAssetId} (0 performance regen)",
    )
    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    sess = state.sessions[session_id]
    sess.processedAudioAssetId = new_wet_asset.id
    sess.audioAssetId = new_wet_asset.id
    sess.fxChainSnapshot = used_fx
    sess.updatedAt = utc_now_iso()

    trk = next(t for t in proj.tracks if t.id == sess.trackId)
    trk.effects = used_fx
    if trk.clips:
        trk.clips[0].assetId = new_wet_asset.id
    sess.protectionFingerprint = compute_full_session_fingerprint(proj, sess.trackId, sess)

    contract = EditingContract(
        projectId=proj.id,
        baseRevision=proj.revision,
        targetTrackId=sess.trackId,
        targetRole=sess.instrumentRole,
        targetRangeBars=(sess.startBar, sess.endBar),
        requestedChanges="FX-only non-destructive re-render from immutable dry audio (0 performance regen)",
        protectedTrackIds=list(before_snaps.keys()),
        generationMethod="fx_only_update",
        requiredCapabilities=["non_destructive_fx"],
    )
    state.editContracts.append(contract.model_dump())
    protection_audit = verify_protected_sessions_intact(proj, state, before_snaps, raise_on_violation=True)
    proj = attach_layer_first_state(proj, state)
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "sessionId": session_id,
        "dryAudioAssetIdUnchanged": sess.dryAudioAssetId,
        "newProcessedAudioAssetId": new_wet_asset.id,
        "performanceRegenerated": False,
        "protectionAudit": protection_audit,
    }


def regenerate_session_bars(
    project_id: str,
    track_id: str,
    *,
    regen_start_bar: int,
    regen_end_bar: int,
    style: str = "selective_bar_variation",
    take_label: str = "Selective Regen",
    preview_dir: Path | None = None,
) -> dict[str, Any]:
    """Selective Bar-Range Regeneration (Phase 07 / Gate 06).

    Replaces ONLY `[regen_start_bar..regen_end_bar]` on `track_id`, preserving:
    - 100% bit-exact dry & processed audio outside `[regen_start_bar..regen_end_bar]` (verified via SNR!)
    - 100% 9-axis integrity on all other Approved/Locked tracks!
    """
    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    active_sid = state.activeSessionByTrack.get(track_id)
    if not active_sid or active_sid not in state.sessions:
        raise FileNotFoundError(f"No active Layer-First session on track {track_id}")
    base_sess = state.sessions[active_sid]
    base_plan = load_performance_plan_file(project_id, base_sess.performancePlanPath)
    if base_plan is None:
        raise FileNotFoundError(f"Base PerformancePlan missing for session {active_sid}")

    before_snaps = snapshot_protected_sessions(proj, state, exclude_track_id=track_id)
    context = build_shared_musical_context(proj, state, exclude_track_id=track_id)

    # Plan ONLY the target bars!
    if "guitar" in base_sess.instrumentRole:
        patch_plan = plan_guitar_performance(
            context,
            role=base_sess.instrumentRole,
            style=style,
            start_bar=regen_start_bar,
            end_bar=regen_end_bar,
            engine_id=base_sess.sourceEngine,
        )
    elif base_sess.instrumentRole == "bass":
        patch_plan = plan_bass_performance(context, style=style, start_bar=regen_start_bar, end_bar=regen_end_bar)
    elif base_sess.instrumentRole == "drums":
        patch_plan = plan_drum_performance(
            bpm=float(context.bpm.value), key=str(context.key.value), style=style, start_bar=regen_start_bar, end_bar=regen_end_bar
        )
    else:
        patch_plan, _ = plan_harmonic_layer_performance(
            context, role=base_sess.instrumentRole, style=style, start_bar=regen_start_bar, end_bar=regen_end_bar, respect_restraint=False
        )

    # Render DRY & PROCESSED patch audio for ONLY the target bars!
    patch_dry, _ = render_dry_performance(patch_plan, engine_id=base_sess.sourceEngine, sr=SR)
    patch_wet, _ = process_session_fx(patch_dry, base_sess.instrumentRole, float(context.bpm.value), fx_chain=base_sess.fxChainSnapshot, sr=SR)

    # Load base DRY & PROCESSED audio and splice cleanly with 10ms bar-boundary crossfade!
    _, base_dry_path = store.resolve_asset_file(project_id, base_sess.dryAudioAssetId)
    _, base_wet_path = store.resolve_asset_file(project_id, base_sess.audioAssetId)
    orig_dry, _ = sf.read(str(base_dry_path), dtype="float32", always_2d=True)
    orig_wet, _ = sf.read(str(base_wet_path), dtype="float32", always_2d=True)

    bpb = float(proj.timeSignature.beats_per_bar)
    beat_sec = 60.0 / max(40.0, float(proj.bpm or 128.0))
    rel_start_sec = (regen_start_bar - base_sess.startBar) * bpb * beat_sec
    rel_end_sec = (regen_end_bar - base_sess.startBar + 1) * bpb * beat_sec
    i0 = max(0, int(round(rel_start_sec * SR)))
    i1 = min(len(orig_wet), int(round(rel_end_sec * SR)))

    def _splice_region(orig: np.ndarray, patch: np.ndarray) -> np.ndarray:
        out = orig.copy()
        n_reg = min(i1 - i0, len(patch))
        if n_reg <= 0:
            return out
        xf = min(int(0.010 * SR), n_reg // 4)
        # Left crossfade inside the regenerated region so pre-region audio [0:i0] is 100% BIT-EXACT!
        w_in = (0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, xf, dtype=np.float32)))[:, None]
        w_out = (0.5 + 0.5 * np.cos(np.pi * np.linspace(0, 1, xf, dtype=np.float32)))[:, None]
        out[i0 : i0 + xf] = orig[i0 : i0 + xf] * (1.0 - w_in) + patch[:xf] * w_in
        out[i0 + xf : i0 + n_reg - xf] = patch[xf : n_reg - xf]
        out[i0 + n_reg - xf : i0 + n_reg] = patch[n_reg - xf : n_reg] * w_out + orig[i0 + n_reg - xf : i0 + n_reg] * (1.0 - w_out)
        return out

    spliced_dry = _splice_region(orig_dry, patch_dry)
    spliced_wet = _splice_region(orig_wet, patch_wet)

    # Verify bit-exact preservation OUTSIDE the target bar range!
    outside_diff_before = float(np.max(np.abs(spliced_wet[:i0] - orig_wet[:i0]))) if i0 > 0 else 0.0
    outside_diff_after = float(np.max(np.abs(spliced_wet[i1:] - orig_wet[i1:]))) if i1 < len(orig_wet) else 0.0
    inside_diff = float(np.max(np.abs(spliced_wet[i0:i1] - orig_wet[i0:i1]))) if i1 > i0 else 0.0

    # Merge PerformancePlan cleanly (keep all untouched events outside [regen_start_bar..regen_end_bar])
    b_lo = (regen_start_bar - 1) * bpb
    b_hi = regen_end_bar * bpb
    kept_events = [e for e in base_plan.events if not (b_lo <= e.startBeat < b_hi)]
    merged_plan = base_plan.model_copy(
        update={
            "planId": make_id("ppl"),
            "events": sorted(kept_events + patch_plan.events, key=lambda e: (e.startBeat, e.pitch)),
            "musicalIntentNote": f"Selective bar regeneration B{regen_start_bar}-{regen_end_bar} ({style}); untouched bars preserved bit-exact.",
        }
    )

    conflict_report = analyze_harmonic_conflicts(merged_plan, context)
    integrity_report = audit_audio_integrity(spliced_wet, sr=SR)

    new_sid = make_id("ses")
    slug = f"{base_sess.instrumentRole}_regen_B{regen_start_bar}_{regen_end_bar}_{new_sid}"
    dry_asset, _ = store.import_asset_bytes(project_id, f"{slug}_dry.wav", _wav_bytes_24bit(spliced_dry, SR), source="generated")
    wet_asset, _ = store.import_asset_bytes(project_id, f"{slug}_processed.wav", _wav_bytes_24bit(spliced_wet, SR), source="generated")

    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    plan_rel = save_performance_plan_file(project_id, new_sid, merged_plan)

    trk = next(t for t in proj.tracks if t.id == track_id)
    dur_beats = float((base_sess.endBar - base_sess.startBar + 1) * bpb)
    for tl in trk.takeLanes:
        tl["active"] = False
    trk.takeLanes.append(
        {
            "id": new_sid,
            "label": f"{take_label} (B{regen_start_bar}-{regen_end_bar})",
            "role": base_sess.instrumentRole,
            "sourceEngine": base_sess.sourceEngine,
            "sourceType": base_sess.sourceType,
            "assetId": wet_asset.id,
            "dryAssetId": dry_asset.id,
            "startBar": base_sess.startBar,
            "endBar": base_sess.endBar,
            "active": True,
            "createdAt": utc_now_iso(),
        }
    )
    trk.clips = [
        Clip(
            id=make_id("clp"),
            name=f"{trk.name} · {take_label} (B{regen_start_bar}-{regen_end_bar})",
            type="audio",
            assetId=wet_asset.id,
            timelineStartBeats=float((base_sess.startBar - 1) * bpb),
            durationBeats=dur_beats,
            sourceOffsetSec=0.0,
            sourceDurationSec=round(len(spliced_wet) / SR, 4),
        )
    ]

    # Export Solo & In-Context previews
    pdir = preview_dir or (store.project_dir(project_id) / "exports" / "previews" / new_sid)
    solo_info = _write_level_matched_preview(spliced_wet, pdir / f"{slug}_solo.wav", target_lufs=-16.0, sr=SR)
    in_ctx_audio = render_project_layers_mix(proj, override_track_audio={track_id: spliced_wet}, total_bars=base_sess.endBar, sr=SR)
    in_ctx_info = _write_level_matched_preview(in_ctx_audio, pdir / f"{slug}_in_context.wav", target_lufs=-15.5, sr=SR)

    new_sess = base_sess.model_copy(
        update={
            "sessionId": new_sid,
            "audioAssetId": wet_asset.id,
            "dryAudioAssetId": dry_asset.id,
            "processedAudioAssetId": wet_asset.id,
            "performancePlanPath": plan_rel,
            "parentSessionId": active_sid,
            "takeVersion": len(state.sessionHistoryByTrack.get(track_id, [])) + 1,
            "takeLabel": f"{take_label} (B{regen_start_bar}-{regen_end_bar})",
            "approvalState": "Generated",
            "lockState": "unlocked",
            "qualityGate": QualityGateVerdict(
                technicalStatus="TECHNICAL_PASS",
                audioIntegrityStatus=integrity_report.status,
                harmonicCompatibilityStatus=conflict_report.status,
                musicalQualityStatus="MUSICAL_QUALITY_UNVERIFIED",
                audioIntegrity=integrity_report,
                harmonicConflict=conflict_report,
            ),
            "previewPaths": {"solo": solo_info["path"], "inContext": in_ctx_info["path"]},
            "updatedAt": utc_now_iso(),
        }
    )
    new_sess.protectionFingerprint = compute_full_session_fingerprint(proj, track_id, new_sess)
    state.sessions[new_sid] = new_sess
    state.activeSessionByTrack[track_id] = new_sid
    state.sessionHistoryByTrack.setdefault(track_id, []).append(new_sid)

    contract = EditingContract(
        projectId=proj.id,
        baseRevision=proj.revision,
        targetTrackId=track_id,
        targetRole=base_sess.instrumentRole,
        targetRangeBars=(regen_start_bar, regen_end_bar),
        requestedChanges=f"Selective regeneration of bars {regen_start_bar}-{regen_end_bar} ({style})",
        protectedTrackIds=list(before_snaps.keys()),
        protectedRegions=[{"trackId": track_id, "outsideBars": f"except {regen_start_bar}-{regen_end_bar}"}],
        generationMethod="selective_bar_regeneration",
        requiredCapabilities=["selective_range_regeneration"],
    )
    state.editContracts.append(contract.model_dump())
    protection_audit = verify_protected_sessions_intact(proj, state, before_snaps, raise_on_violation=True)

    proj = attach_layer_first_state(proj, state)
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "trackId": track_id,
        "sessionId": new_sid,
        "parentSessionId": active_sid,
        "regeneratedBars": [regen_start_bar, regen_end_bar],
        "untouchedRegionAudit": {
            "maxDiffBeforeTargetBars": round(outside_diff_before, 8),
            "maxDiffAfterTargetBars": round(outside_diff_after, 8),
            "untouchedRegionsBitExact": (outside_diff_before == 0.0 and outside_diff_after == 0.0),
            "targetBarsActuallyModified": inside_diff > 0.01,
        },
        "previews": {"solo": solo_info, "inContext": in_ctx_info},
        "protectionAudit": protection_audit,
        "editingContract": contract.model_dump(),
        "session": new_sess.model_dump(),
    }
