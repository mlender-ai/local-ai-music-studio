"""Audio-First Session Store, 9-Axis Protection Guard, Snapshots & Cross-Agent Persistence (Phase 02, 07, 09).

Protects EVERY axis required by Section 2.4:
1. Original audio asset SHA-256 (dry + active)
2. Clip timeline start positions
3. Clip durations / performance length
4. Beat / bar alignment (loop, loopLengthBeats, sourceOffsetSec, sourceDurationSec)
5. Track Gain / Pan
6. FX Chain (full slot parameters & bypass states)
7. Automation Lanes
8. Bus Routing (`outputBusId`) & Sends
9. Warp / Stretch / Reversed / Fade clip config

Persists all Layer-First state cleanly inside `project.musicMemory["layerFirst"]` plus
externalized `assets/sessions/{sessionId}.plan.json` so ANY agent (Antigravity, Claude Code,
Codex) opening the project recovers full musical state with zero prior chat history.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from engine.daw_workspace import store
from engine.daw_workspace.schema import ChordEvent, Project, SectionMarker, Track, make_id, utc_now_iso

from .schema import (
    PROTECTED_APPROVAL_STATES,
    ApprovalState,
    EditingContract,
    LayerFirstProjectState,
    LockState,
    PerformancePlan,
    ProjectSnapshot,
    SessionAsset,
    SessionProtectionViolationError,
)


def _sessions_dir(project_id: str) -> Path:
    d = store.project_dir(project_id) / "assets" / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_performance_plan_file(project_id: str, session_id: str, plan: PerformancePlan) -> str:
    """Persist full PerformancePlan externally so project.json remains compact and clean."""
    sdir = _sessions_dir(project_id)
    rel = f"assets/sessions/{session_id}.plan.json"
    abs_path = store.project_dir(project_id) / rel
    abs_path.write_text(json.dumps(plan.model_dump(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return rel


def load_performance_plan_file(project_id: str, rel_path: str | None) -> PerformancePlan | None:
    if not rel_path:
        return None
    p = (store.project_dir(project_id) / rel_path).resolve()
    if not p.is_file():
        return None
    return PerformancePlan.model_validate_json(p.read_text(encoding="utf-8"))


def load_layer_first_state(project: Project) -> LayerFirstProjectState:
    raw = (project.musicMemory or {}).get("layerFirst")
    if isinstance(raw, dict) and raw.get("projectId"):
        return LayerFirstProjectState.model_validate(raw)
    return LayerFirstProjectState(
        projectId=project.id,
        musicalIdentity={
            "name": project.name,
            "bpm": project.bpm,
            "timeSignature": f"{project.timeSignature.numerator}/{project.timeSignature.denominator}",
            "key": "E minor",
            "genre": "alternative_rock",
        },
    )


def attach_layer_first_state(project: Project, state: LayerFirstProjectState) -> Project:
    state.updatedAt = utc_now_iso()
    mem = dict(project.musicMemory or {})
    mem["layerFirst"] = state.model_dump()
    project.musicMemory = mem
    return project


def compute_full_session_fingerprint(
    project: Project,
    track_id: str,
    session_asset: SessionAsset | None = None,
) -> str:
    """Compute a deterministic SHA-256 fingerprint covering all 9 Section 2.4 protection axes."""
    trk = next((t for t in project.tracks if t.id == track_id), None)
    if trk is None:
        return "missing_track"
    asset_map = {a.id: {"sha256": a.sha256, "sr": a.sampleRate, "dur": a.durationSec} for a in project.assets}
    payload = {
        "trackId": trk.id,
        "type": trk.type,
        "gainDb": round(float(trk.gainDb), 4),
        "pan": round(float(trk.pan), 4),
        "outputBusId": trk.outputBusId,
        "effects": trk.effects,
        "sends": trk.sends,
        "automationLanes": trk.automationLanes,
        "instrumentRef": trk.instrumentRef,
        "instrumentConfig": trk.instrumentConfig,
        "dryAudioAsset": asset_map.get(session_asset.dryAudioAssetId, {}) if session_asset else {},
        "processedAudioAsset": asset_map.get(session_asset.processedAudioAssetId or "", {}) if session_asset else {},
        "clips": [
            {
                "id": c.id,
                "type": c.type,
                "assetId": c.assetId,
                "assetInfo": asset_map.get(c.assetId or "", {}),
                "timelineStartBeats": round(float(c.timelineStartBeats), 6),
                "durationBeats": round(float(c.durationBeats), 6),
                "sourceOffsetSec": round(float(c.sourceOffsetSec), 6),
                "sourceDurationSec": round(float(c.sourceDurationSec), 6),
                "loop": bool(c.loop),
                "loopLengthSec": c.loopLengthSec,
                "loopLengthBeats": c.loopLengthBeats,
                "gainDb": round(float(c.gainDb), 4),
                "fadeInBeats": round(float(c.fadeInBeats), 6),
                "fadeOutBeats": round(float(c.fadeOutBeats), 6),
                "reversed": bool(c.reversed),
                "notesCount": len(c.notes),
            }
            for c in trk.clips
        ],
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:24]


def snapshot_protected_sessions(
    project: Project,
    state: LayerFirstProjectState,
    *,
    exclude_track_id: str | None = None,
    extra_protected_track_ids: list[str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Capture 9-axis protection fingerprints for all Approved/Locked/track_locked sessions before an edit."""
    protected: dict[str, dict[str, Any]] = {}
    extra = set(extra_protected_track_ids or [])
    for trk in project.tracks:
        if trk.id == exclude_track_id:
            continue
        active_sid = state.activeSessionByTrack.get(trk.id)
        sess = state.sessions.get(active_sid) if active_sid else None
        is_prot = (
            trk.id in extra
            or (sess is not None and (sess.approvalState in PROTECTED_APPROVAL_STATES or sess.lockState != "unlocked"))
        )
        if is_prot:
            protected[trk.id] = {
                "trackId": trk.id,
                "trackName": trk.name,
                "sessionId": active_sid,
                "approvalState": sess.approvalState if sess else "Protected",
                "lockState": sess.lockState if sess else "track_locked",
                "fingerprint": compute_full_session_fingerprint(project, trk.id, sess),
            }
    return protected


def verify_protected_sessions_intact(
    project: Project,
    state: LayerFirstProjectState,
    before_snaps: dict[str, dict[str, Any]],
    *,
    raise_on_violation: bool = True,
) -> dict[str, Any]:
    """Verify every protected track's 9-axis fingerprint is byte-identical after an operation."""
    violations: list[dict[str, Any]] = []
    verified: list[str] = []
    for tid, snap in before_snaps.items():
        sid = snap.get("sessionId")
        sess = state.sessions.get(sid) if sid else None
        after_fp = compute_full_session_fingerprint(project, tid, sess)
        if after_fp != snap["fingerprint"]:
            violations.append(
                {
                    "trackId": tid,
                    "trackName": snap["trackName"],
                    "sessionId": sid,
                    "expectedFingerprint": snap["fingerprint"],
                    "actualFingerprint": after_fp,
                }
            )
        else:
            verified.append(tid)
    report = {
        "allProtectedIntact": len(violations) == 0,
        "verifiedProtectedTrackIds": verified,
        "violations": violations,
    }
    if violations and raise_on_violation:
        raise SessionProtectionViolationError(
            f"Protected session integrity violation on {len(violations)} track(s): {[v['trackName'] for v in violations]}",
            violations=violations,
        )
    return report


def assert_target_editable(
    project: Project,
    state: LayerFirstProjectState,
    track_id: str | None,
    *,
    allow_candidate_on_locked: bool = False,
) -> None:
    """Block direct timeline overwrite of Locked/Approved tracks unless creating an isolated candidate take."""
    if not track_id:
        return
    active_sid = state.activeSessionByTrack.get(track_id)
    if not active_sid or active_sid not in state.sessions:
        return
    sess = state.sessions[active_sid]
    if sess.lockState == "track_locked" or sess.approvalState == "Locked":
        if not allow_candidate_on_locked:
            raise SessionProtectionViolationError(
                f"Track '{track_id}' (session {active_sid}) is Locked; unlock explicitly or create a non-destructive candidate take.",
                violations=[{"trackId": track_id, "sessionId": active_sid, "lockState": sess.lockState}],
            )


def set_session_approval_and_lock(
    project_id: str,
    session_id: str,
    *,
    approval_state: ApprovalState | None = None,
    lock_state: LockState | None = None,
    musical_quality_status: str | None = None,
    feedback_note: str = "",
) -> dict[str, Any]:
    """Update a session's approval/lock state, recompute its 9-axis protection fingerprint, and persist."""
    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    if session_id not in state.sessions:
        raise FileNotFoundError(f"Session not found: {session_id}")
    sess = state.sessions[session_id]
    if approval_state is not None:
        sess.approvalState = approval_state
        if approval_state == "Locked" and lock_state is None:
            sess.lockState = "track_locked"
        elif approval_state == "Approved" and sess.lockState == "unlocked" and lock_state is None:
            sess.lockState = "clip_locked"
    if lock_state is not None:
        sess.lockState = lock_state
    if musical_quality_status in ("MUSICAL_QUALITY_UNVERIFIED", "USER_APPROVED", "USER_REJECTED"):
        sess.qualityGate.musicalQualityStatus = musical_quality_status  # type: ignore[assignment]
        sess.qualityGate.updatedAt = utc_now_iso()
    if feedback_note:
        sess.qualityGate.userFeedbackNote = feedback_note
        state.userFeedback.append(
            {
                "id": make_id("fbk"),
                "sessionId": session_id,
                "trackId": sess.trackId,
                "role": sess.instrumentRole,
                "note": feedback_note,
                "approvalState": sess.approvalState,
                "createdAt": utc_now_iso(),
            }
        )
    sess.protectionFingerprint = compute_full_session_fingerprint(proj, sess.trackId, sess)
    sess.updatedAt = utc_now_iso()
    state.sessions[session_id] = sess
    proj = attach_layer_first_state(proj, state)
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "session": sess.model_dump(),
    }


def create_project_snapshot(project: Project, state: LayerFirstProjectState, label: str) -> ProjectSnapshot:
    snap = ProjectSnapshot(
        label=label,
        projectRevision=project.revision,
        tracksSnapshot=[t.model_dump() for t in project.tracks],
        sectionsSnapshot=[s.model_dump() for s in project.sections],
        chordTrackSnapshot=[c.model_dump() for c in project.chordTrack],
        sessionsSnapshot={sid: s.model_dump() for sid, s in state.sessions.items()},
        activeSessionByTrack=dict(state.activeSessionByTrack),
    )
    state.snapshots.append(snap)
    return snap


def rollback_project_to_snapshot(project_id: str, snapshot_id: str) -> dict[str, Any]:
    """Non-destructively restore tracks, sections, chords, and active session bindings to a saved snapshot."""
    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    snap = next((s for s in state.snapshots if s.snapshotId == snapshot_id), None)
    if snap is None:
        raise FileNotFoundError(f"Snapshot not found: {snapshot_id}")

    # Save a safety pre-rollback snapshot so rollback itself is 100% undoable!
    create_project_snapshot(proj, state, label=f"Auto-backup before rollback to {snap.label}")

    proj.tracks = [Track.model_validate(t) for t in deepcopy(snap.tracksSnapshot)]
    proj.sections = [SectionMarker.model_validate(s) for s in deepcopy(snap.sectionsSnapshot)]
    proj.chordTrack = [ChordEvent.model_validate(c) for c in deepcopy(snap.chordTrackSnapshot)]

    # Restore session states from snapshot while preserving newer archived sessions for history auditability
    for sid, sdict in snap.sessionsSnapshot.items():
        state.sessions[sid] = SessionAsset.model_validate(deepcopy(sdict))
    state.activeSessionByTrack = dict(snap.activeSessionByTrack)

    contract = EditingContract(
        projectId=proj.id,
        baseRevision=proj.revision,
        targetRole="drums",
        targetRangeBars=(1, 16),
        requestedChanges=f"Rollback project to snapshot '{snap.label}' ({snapshot_id})",
        generationMethod="rollback_restore",
        requiredCapabilities=["snapshot_rollback"],
    )
    state.editContracts.append(contract.model_dump())
    proj = attach_layer_first_state(proj, state)
    saved = store.save_project(proj, clear_autosave=True, expected_revision=proj.revision)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "restoredSnapshotId": snapshot_id,
        "restoredLabel": snap.label,
        "activeSessionByTrack": state.activeSessionByTrack,
        "trackCount": len(saved.tracks),
    }


def recover_cross_agent_project(project_id: str) -> dict[str, Any]:
    """Recover full musical state for a brand-new agent session with zero prior chat context (Section 9.3)."""
    proj = store.load_project(project_id)
    state = load_layer_first_state(proj)
    approved = []
    candidates = []
    locked = []
    for sid, sess in state.sessions.items():
        is_active = state.activeSessionByTrack.get(sess.trackId) == sid
        item = {
            "sessionId": sid,
            "trackId": sess.trackId,
            "instrumentRole": sess.instrumentRole,
            "takeLabel": sess.takeLabel,
            "takeVersion": sess.takeVersion,
            "sourceEngine": sess.sourceEngine,
            "sourceType": sess.sourceType,
            "bars": [sess.startBar, sess.endBar],
            "approvalState": sess.approvalState,
            "lockState": sess.lockState,
            "isActiveOnTimeline": is_active,
            "audioAssetId": sess.audioAssetId,
            "dryAudioAssetId": sess.dryAudioAssetId,
            "protectionFingerprint": sess.protectionFingerprint,
            "liveFingerprint": compute_full_session_fingerprint(proj, sess.trackId, sess),
            "qualityGate": sess.qualityGate.model_dump(),
        }
        if sess.lockState != "unlocked" or sess.approvalState == "Locked":
            locked.append(item)
        if sess.approvalState in PROTECTED_APPROVAL_STATES:
            approved.append(item)
        else:
            candidates.append(item)
    return {
        "projectId": proj.id,
        "projectName": proj.name,
        "revision": proj.revision,
        "bpm": proj.bpm,
        "timeSignature": f"{proj.timeSignature.numerator}/{proj.timeSignature.denominator}",
        "musicalIdentity": state.musicalIdentity,
        "chordTrack": [c.model_dump() for c in proj.chordTrack],
        "sections": [s.model_dump() for s in proj.sections],
        "approvedSessions": approved,
        "candidateSessions": candidates,
        "lockedSessions": locked,
        "protectedRegions": state.protectedRegions,
        "userFeedback": state.userFeedback,
        "recentEditContracts": state.editContracts[-12:],
        "snapshots": [
            {"snapshotId": s.snapshotId, "label": s.label, "revision": s.projectRevision, "createdAt": s.createdAt}
            for s in state.snapshots
        ],
        "crossAgentReady": True,
    }
