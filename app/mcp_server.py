"""STDIO transport for the verified local engine, without importing model code."""

from mcp.server.fastmcp import FastMCP
from engine import jobs, service, store
from engine.daw_workspace import mcp_tools as daw_mcp
from engine.schema import Generate, Effect

server = FastMCP("Local AI Music Studio")
READ = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}
WRITE = {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False}


@server.tool(name="music.generate", annotations=WRITE)
def generate(
    prompt: str,
    duration: float = 30,
    seed: int = 42,
    instrumental: bool | None = None,
    lyrics: str = "",
    request_key: str | None = None,
) -> dict:
    """Generate real music offline with ACE-Step. Returns a job ID immediately.

    Duration 15–30s, one model job at a time. Poll music.get_status until
    succeeded/failed. A stable request_key deduplicates retries.
    """
    return jobs.submit(
        Generate(
            prompt=prompt,
            duration=duration,
            seed=seed,
            instrumental=instrumental,
            lyrics=lyrics,
        ),
        request_key,
    )


@server.tool(name="music.apply_effect", annotations=WRITE)
def apply_effect(version_id: str, effect: Effect) -> dict:
    """Apply one validated effect to a stored WAV; preserve its original.

    For boosts that exceed full scale, use music.render with a final limiter.
    """
    return service.render(version_id, [effect.model_dump()])


@server.tool(name="music.render", annotations=WRITE)
def render(version_id: str, effects: list[Effect]) -> dict:
    """Render an ordered, validated chain into a new immutable WAV version."""
    return service.render(version_id, [effect.model_dump() for effect in effects])


@server.tool(name="music.compare", annotations=READ)
def compare(original_id: str, modified_id: str) -> dict:
    """Compare sample rate, stereo channels, frames, peaks, clipping and waveform difference."""
    return service.compare_versions(original_id, modified_id)


@server.tool(name="music.get_status", annotations=READ)
def get_status(job_id: str | None = None) -> dict:
    """Get job progress/error/result. Omit job_id for a compact job list."""
    if job_id:
        return jobs.status(job_id)
    state = jobs.status()
    return dict(
        max_concurrent_generations=1,
        jobs=[
            dict(
                id=j["id"],
                state=j["state"],
                error=j["error"],
                version_id=j["result"]["id"] if j["result"] else None,
            )
            for j in state["jobs"]
        ],
    )


@server.tool(name="music.export", annotations=WRITE)
def export(version_id: str, filename: str | None = None) -> dict:
    """Copy a stored version to outputs/exports as WAV; never overwrite or escape the output root."""
    return service.export(version_id, filename)


@server.tool(name="music.produce", annotations=WRITE)
def produce(version_id: str, instruction: str) -> dict:
    """Apply a Korean/English production instruction and return its plan and A/B comparison.

    Supports heavier bass, dreamy reverb, compression and saturation. Melody,
    arrangement, instrument replacement and stem edits return an explicit
    requires_regeneration response, without pretending to change them with EQ.
    """
    return service.produce(version_id, instruction)


@server.tool(name="music.list_versions", annotations=READ)
def list_versions() -> dict:
    """List stored audio versions, parent links, paths, prompts and effect history."""
    return store.list_versions()


@server.tool(name="music.restore", annotations=WRITE)
def restore(version_id: str) -> dict:
    """Select a previous version as current while preserving all other versions."""
    return store.restore(version_id)


# --- AI-Native DAW Phase 02 Agent Bridge MCP Tools ---

@server.tool(name="daw.list_projects", annotations=READ)
def daw_list_projects() -> dict:
    """List local AI-Native DAW projects with revision, BPM, track count, and update time."""
    return daw_mcp.list_projects()


@server.tool(name="daw.get_active_project", annotations=READ)
def daw_get_active_project(session_id: str | None = None) -> dict:
    """Get the currently active DAW project and browser session state."""
    return daw_mcp.get_active_project(session_id)


@server.tool(name="daw.get_project", annotations=READ)
def daw_get_project(project_id: str | None = None) -> dict:
    """Read the full versioned project JSON for a DAW project."""
    return daw_mcp.get_project(project_id)


@server.tool(name="daw.get_selection", annotations=READ)
def daw_get_selection(session_id: str | None = None) -> dict:
    """Read the live Selection Context (track, clips, bar/time range, BPM, revision, active Blueprint)."""
    return daw_mcp.get_selection(session_id)


@server.tool(name="daw.get_tracks", annotations=READ)
def daw_get_tracks(project_id: str | None = None) -> dict:
    """List all tracks in a DAW project with gain, pan, mute, solo, and clip counts."""
    return daw_mcp.get_tracks(project_id)


@server.tool(name="daw.get_clips", annotations=READ)
def daw_get_clips(project_id: str | None = None, track_id: str | None = None) -> dict:
    """List clips in a DAW project, optionally filtered to one track."""
    return daw_mcp.get_clips(project_id, track_id)


@server.tool(name="daw.get_sections", annotations=READ)
def daw_get_sections(project_id: str | None = None) -> dict:
    """List timeline section markers in a DAW project."""
    return daw_mcp.get_sections(project_id)


@server.tool(name="daw.get_midi_notes", annotations=READ)
def daw_get_midi_notes(clip_id: str, project_id: str | None = None) -> dict:
    """Read all MIDI note events (pitch, velocity, startBeat, durationBeats) in a MIDI clip."""
    return daw_mcp.get_midi_notes(clip_id, project_id)


@server.tool(name="daw.get_reference_analysis", annotations=READ)
def daw_get_reference_analysis(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Read real acoustic analysis results for a project's Reference track."""
    return daw_mcp.get_reference_analysis(reference_id, project_id)


@server.tool(name="daw.get_reference_blueprint", annotations=READ)
def daw_get_reference_blueprint(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Read the structured ReferenceBlueprint and user-selected musical influences."""
    return daw_mcp.get_reference_blueprint(reference_id, project_id)


@server.tool(name="daw.get_capabilities", annotations=READ)
def daw_get_capabilities() -> dict:
    """Inspect supported vs unsupported DAW commands so agents never fabricate unsupported edits."""
    return daw_mcp.get_capabilities()


@server.tool(name="daw.add_track", annotations=WRITE)
def daw_add_track(name: str, track_type: str = "audio", project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Add an audio, stem, or midi track (defaults to safe staged proposal; pass stage_only=False only when authorized)."""
    return daw_mcp.add_track(name, track_type, project_id, expected_revision, stage_only)


@server.tool(name="daw.move_clip", annotations=WRITE)
def daw_move_clip(clip_id: str, timeline_start_beats: float, target_track_id: str | None = None, project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Move a clip to a new beat position (defaults to safe staged proposal)."""
    return daw_mcp.move_clip(clip_id, timeline_start_beats, target_track_id, project_id, expected_revision, stage_only)


@server.tool(name="daw.split_clip", annotations=WRITE)
def daw_split_clip(clip_id: str, split_beat: float, project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Split an audio or MIDI clip non-destructively (defaults to safe staged proposal)."""
    return daw_mcp.split_clip(clip_id, split_beat, project_id, expected_revision, stage_only)


@server.tool(name="daw.duplicate_clip", annotations=WRITE)
def daw_duplicate_clip(clip_id: str, timeline_start_beats: float | None = None, project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Duplicate a clip (defaults to safe staged proposal)."""
    return daw_mcp.duplicate_clip(clip_id, timeline_start_beats, project_id, expected_revision, stage_only)


@server.tool(name="daw.set_track_gain", annotations=WRITE)
def daw_set_track_gain(track_id: str, gain_db: float, project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Set a track's mixer gain in dB (defaults to safe staged proposal)."""
    return daw_mcp.set_track_gain(track_id, gain_db, project_id, expected_revision, stage_only)


@server.tool(name="daw.set_track_pan", annotations=WRITE)
def daw_set_track_pan(track_id: str, pan: float, project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Set a track's stereo pan (defaults to safe staged proposal)."""
    return daw_mcp.set_track_pan(track_id, pan, project_id, expected_revision, stage_only)


@server.tool(name="daw.set_track_mute", annotations=WRITE)
def daw_set_track_mute(track_id: str, mute: bool, project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Mute or unmute a DAW track (defaults to safe staged proposal)."""
    return daw_mcp.set_track_mute(track_id, mute, project_id, expected_revision, stage_only)


@server.tool(name="daw.edit_midi_notes", annotations=WRITE)
def daw_edit_midi_notes(clip_id: str, operations: list[dict], project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Edit MIDI notes (defaults to safe staged proposal)."""
    return daw_mcp.edit_midi_notes(clip_id, operations, project_id, expected_revision, stage_only)


@server.tool(name="daw.add_section", annotations=WRITE)
def daw_add_section(name: str, start_beats: float, end_beats: float, color: str = "#4a5968", project_id: str | None = None, expected_revision: int | None = None, stage_only: bool = True) -> dict:
    """Add a named section marker (defaults to safe staged proposal)."""
    return daw_mcp.add_section(name, start_beats, end_beats, color, project_id, expected_revision, stage_only)


@server.tool(name="daw.preview_changes", annotations=WRITE)
def daw_preview_changes(summary: str, operations: list[dict], project_id: str | None = None, base_revision: int | None = None) -> dict:
    """Stage revision-checked edits as a pending ChangeProposal for user preview & approval in the DAW UI."""
    return daw_mcp.preview_changes(summary, operations, project_id, base_revision)


@server.tool(name="daw.apply_changes", annotations=WRITE)
def daw_apply_changes(proposal_id: str, project_id: str | None = None) -> dict:
    """Apply a staged pending ChangeProposal atomically (recording Undo snapshot & bumping revision)."""
    return daw_mcp.apply_changes(proposal_id, project_id)


@server.tool(name="daw.reject_changes", annotations=WRITE)
def daw_reject_changes(proposal_id: str, project_id: str | None = None) -> dict:
    """Reject a pending ChangeProposal without modifying the project."""
    return daw_mcp.reject_changes(proposal_id, project_id)


@server.tool(name="daw.undo", annotations=WRITE)
def daw_undo(project_id: str | None = None) -> dict:
    """Undo the last applied agent/server project mutation."""
    return daw_mcp.undo(project_id)


@server.tool(name="daw.redo", annotations=WRITE)
def daw_redo(project_id: str | None = None) -> dict:
    """Redo the last undone agent/server project mutation."""
    return daw_mcp.redo(project_id)


@server.tool(name="daw.analyze_reference", annotations=WRITE)
def daw_analyze_reference(reference_id: str | None = None, project_id: str | None = None, sync: bool = True) -> dict:
    """Run real acoustic analysis on a Reference track and generate its ReferenceBlueprint."""
    return daw_mcp.analyze_reference(reference_id, project_id, sync)


@server.tool(name="daw.get_analysis_status", annotations=READ)
def daw_get_analysis_status(job_id: str) -> dict:
    """Poll progress/status of an async Reference analysis job."""
    return daw_mcp.get_analysis_status(job_id)


@server.tool(name="daw.compare_audio", annotations=READ)
def daw_compare_audio(reference_id: str, target_kind: str = "project_mix", target_id: str | None = None, project_id: str | None = None) -> dict:
    """Compare a Reference against the current project mix or an audio asset using normalized acoustic metrics."""
    return daw_mcp.compare_audio(reference_id, target_kind, target_id, project_id)


# --- AI-Native DAW Phase 03 Composition Engine MCP Tools ---

@server.tool(name="daw.create_composition_plan", annotations=WRITE)
def daw_create_composition_plan(
    instruction: str,
    mode: str | None = None,
    target_instrument: str | None = None,
    reference_ids: list[str] | None = None,
    selected_influences: list[str] | None = None,
    feature_locks: dict[str, str] | None = None,
    reference_mode: str = "reference_compose",
    use_project_chord_track: bool = False,
    project_id: str | None = None,
    provider_id: str | None = None,
) -> dict:
    """Design a structured CompositionPlan (Identity, Motif, Harmony, Roles, Sections, Reference Binding & Feature Locks) before generating audio/MIDI."""
    return daw_mcp.create_composition_plan(
        instruction,
        mode,
        target_instrument,
        reference_ids,
        selected_influences,
        project_id,
        provider_id,
        feature_locks=feature_locks,
        reference_mode=reference_mode,
        use_project_chord_track=use_project_chord_track,
    )


@server.tool(name="daw.get_composition_plan", annotations=READ)
def daw_get_composition_plan(plan_id: str | None = None, project_id: str | None = None) -> dict:
    """Read a stored CompositionPlan (defaults to the latest plan in the active project)."""
    return daw_mcp.get_composition_plan(plan_id, project_id)


@server.tool(name="daw.generate_music", annotations=WRITE)
def daw_generate_music(
    instruction: str | None = None,
    plan_id: str | None = None,
    reference_ids: list[str] | None = None,
    selected_influences: list[str] | None = None,
    feature_locks: dict[str, str] | None = None,
    reference_mode: str = "reference_compose",
    use_project_chord_track: bool = False,
    engine_choice: str = "auto",
    seed: int | None = None,
    sync: bool = True,
    project_id: str | None = None,
) -> dict:
    """Mode A: Generate a full multi-section arrangement Take with BS.1770-4 loudness, Reference Feature Verification & level-matched preview."""
    return daw_mcp.generate_music(
        instruction,
        plan_id,
        reference_ids,
        selected_influences,
        engine_choice,
        seed,
        sync,
        project_id,
        feature_locks=feature_locks,
        reference_mode=reference_mode,
        use_project_chord_track=use_project_chord_track,
    )


@server.tool(name="daw.generate_instrument", annotations=WRITE)
def daw_generate_instrument(
    instruction: str,
    target_instrument: str = "synth_hook",
    reference_ids: list[str] | None = None,
    seed: int | None = None,
    sync: bool = True,
    project_id: str | None = None,
) -> dict:
    """Mode B: Generate an editable instrument session (MIDI + rendered studio stem WAV)."""
    return daw_mcp.generate_instrument(instruction, target_instrument, reference_ids, seed, sync, project_id)


@server.tool(name="daw.generate_loop", annotations=WRITE)
def daw_generate_loop(
    instruction: str,
    target_instrument: str = "drums",
    reference_ids: list[str] | None = None,
    seed: int | None = None,
    sync: bool = True,
    project_id: str | None = None,
) -> dict:
    """Mode C: Generate a tempo-locked musical loop (drums/bass/keys/guitar/synth_hook) with variation."""
    return daw_mcp.generate_loop(instruction, target_instrument, reference_ids, seed, sync, project_id)


@server.tool(name="daw.generate_midi", annotations=WRITE)
def daw_generate_midi(
    instruction: str,
    target_instrument: str = "synth_hook",
    reference_ids: list[str] | None = None,
    seed: int | None = None,
    sync: bool = True,
    project_id: str | None = None,
) -> dict:
    """Mode C: Generate editable motif-based MIDI notes locked to project key/chords without touching other tracks."""
    return daw_mcp.generate_midi(instruction, target_instrument, reference_ids, seed, sync, project_id)


@server.tool(name="daw.separate_stems", annotations=WRITE)
def daw_separate_stems(asset_id: str, model_name: str = "htdemucs", sync: bool = False, project_id: str | None = None) -> dict:
    """Separate an audio asset into Drums/Bass/Other/Vocals via Demucs (honestly reports unavailable if Demucs is not installed)."""
    return daw_mcp.separate_stems(asset_id, model_name, sync, project_id)


@server.tool(name="daw.list_generation_jobs", annotations=READ)
def daw_list_generation_jobs(project_id: str | None = None) -> dict:
    """List background music generation jobs and their stages/logs."""
    return daw_mcp.list_generation_jobs(project_id)


@server.tool(name="daw.get_generation_status", annotations=READ)
def daw_get_generation_status(job_id: str) -> dict:
    """Poll real-time stage, progress, and logs for a background generation job."""
    return daw_mcp.get_generation_status(job_id)


@server.tool(name="daw.cancel_generation", annotations=WRITE)
def daw_cancel_generation(job_id: str) -> dict:
    """Cancel a queued or running background generation job."""
    return daw_mcp.cancel_generation(job_id)


@server.tool(name="daw.get_generation_result", annotations=READ)
def daw_get_generation_result(take_id: str, project_id: str | None = None) -> dict:
    """Fetch full Take metadata, artifacts, QualityReport, Planned vs Detected sections & provenance."""
    return daw_mcp.get_generation_result(take_id, project_id)


@server.tool(name="daw.preview_generation", annotations=READ)
def daw_preview_generation(take_id: str, project_id: str | None = None) -> dict:
    """Return level-matched (-16 LUFS) preview audio metadata and QualityReport for a Take."""
    return daw_mcp.preview_generation(take_id, project_id)


@server.tool(name="daw.stage_generation_import", annotations=WRITE)
def daw_stage_generation_import(
    take_id: str,
    apply_mode: str = "new_tracks",
    target_track_id: str | None = None,
    start_beats: float | None = None,
    project_id: str | None = None,
    expected_revision: int | None = None,
) -> dict:
    """Transactionally apply a Take into the DAW timeline (`new_tracks`, `selected_range`, `new_project`, `keep_take`) with 1-click Undo."""
    return daw_mcp.stage_generation_import(take_id, apply_mode, target_track_id, start_beats, project_id, expected_revision)


@server.tool(name="daw.list_takes", annotations=READ)
def daw_list_takes(project_id: str | None = None) -> dict:
    """List all generated Takes stored in a project."""
    return daw_mcp.list_takes(project_id)


@server.tool(name="daw.select_take", annotations=WRITE)
def daw_select_take(
    take_id: str,
    action: str = "apply",
    apply_mode: str = "new_tracks",
    target_track_id: str | None = None,
    project_id: str | None = None,
) -> dict:
    """Apply, keep, or reject a generated Take (`action`: apply | keep | reject)."""
    return daw_mcp.select_take(take_id, action, apply_mode, target_track_id, project_id)


@server.tool(name="daw.list_providers", annotations=READ)
def daw_list_providers() -> dict:
    """Inspect honestly detected local/CLI/MCP/API AI Producer providers and active selection."""
    return daw_mcp.list_providers()


@server.tool(name="daw.list_instruments", annotations=READ)
def daw_list_instruments() -> dict:
    """List built-in multi-timbre studio instruments and local music generation engines."""
    return daw_mcp.list_instruments()


@server.tool(name="daw.get_runtime_status", annotations=READ)
def daw_get_runtime_status() -> dict:
    """Inspect Shared Runtime Registry 6-state status across YuE2, ACE-Step, Demucs, Vocal QA models, and Editable MIDI."""
    return daw_mcp.get_runtime_status()


# --- AI-Native DAW Phase 04 Selective Arrangement, Variation & Take Comping MCP Tools ---

@server.tool(name="daw.create_arrangement_edit_plan", annotations=READ)
def daw_create_arrangement_edit_plan(
    instruction: str,
    intensity: str | None = None,
    target_track_id: str | None = None,
    start_beats: float | None = None,
    end_beats: float | None = None,
    project_id: str | None = None,
    provider_id: str | None = None,
) -> dict:
    """Inspect real MIDI/clip context and build a scope-bounded ArrangementEditPlan (with preserved tracks & bars)."""
    return daw_mcp.create_arrangement_edit_plan(
        instruction, intensity, target_track_id, start_beats, end_beats, project_id, provider_id
    )


@server.tool(name="daw.generate_variation", annotations=WRITE)
def daw_generate_variation(
    instruction: str | None = None,
    plan: dict | None = None,
    intensity: str | None = None,
    target_track_id: str | None = None,
    start_beats: float | None = None,
    end_beats: float | None = None,
    seed: int = 42,
    project_id: str | None = None,
) -> dict:
    """Generate a non-destructive selective musical Variation Take (with Solo, In-Context & Original A/B previews) or structural edit."""
    return daw_mcp.generate_variation(
        instruction, plan, intensity, target_track_id, start_beats, end_beats, seed, project_id
    )


@server.tool(name="daw.promote_take_lane", annotations=WRITE)
def daw_promote_take_lane(
    track_id: str,
    lane_id: str,
    start_beats: float | None = None,
    end_beats: float | None = None,
    project_id: str | None = None,
) -> dict:
    """Promote an entire Take Lane or a selective bar sub-range (comping) onto the Track main lane with automatic Original backup."""
    return daw_mcp.promote_take_lane(track_id, lane_id, start_beats, end_beats, project_id)


@server.tool(name="daw.restore_original_take_lane", annotations=WRITE)
def daw_restore_original_take_lane(
    track_id: str,
    lane_id: str | None = None,
    project_id: str | None = None,
) -> dict:
    """Restore a Track's Original Backup Take Lane onto the main timeline with 1-click Undo."""
    return daw_mcp.restore_original_take_lane(track_id, lane_id, project_id)


@server.tool(name="daw.reverse_audio_clip", annotations=WRITE)
def daw_reverse_audio_clip(
    clip_id: str,
    project_id: str | None = None,
    expected_revision: int | None = None,
) -> dict:
    """Non-destructively reverse an audio clip by creating a new immutable reversed WAV asset while preserving the original."""
    return daw_mcp.reverse_audio_clip(clip_id, project_id, expected_revision)


@server.tool(name="daw.get_music_memory", annotations=READ)
def daw_get_music_memory(project_id: str | None = None) -> dict:
    """Read compact Project Music Memory (genre, key, chords, instrument roles, liked/rejected takes, recent conversation turns)."""
    return daw_mcp.get_music_memory(project_id)


# --- AI-Native DAW Phase 03.2 Advanced Reference Intelligence MCP Tools ---

@server.tool(name="daw.transcribe_reference", annotations=WRITE)
def daw_transcribe_reference(
    reference_id: str | None = None,
    use_demucs: bool = True,
    demucs_model: str = "htdemucs",
    sync: bool = True,
    project_id: str | None = None,
) -> dict:
    """Run precision transcription on a Reference (Demucs 4-stem separation + Basic Pitch ONNX + Drum groove + Sub-bar Chords + Blueprint v2)."""
    return daw_mcp.transcribe_reference(reference_id, use_demucs, demucs_model, sync, project_id)


@server.tool(name="daw.get_chord_track", annotations=READ)
def daw_get_chord_track(project_id: str | None = None) -> dict:
    """Read the project's editable Timeline Chord Track (sub-bar chord symbols, inversions, confidence & lock state)."""
    return daw_mcp.get_chord_track(project_id)


@server.tool(name="daw.set_chord_track", annotations=WRITE)
def daw_set_chord_track(
    chords: list[dict],
    locked: bool | None = None,
    project_id: str | None = None,
    expected_revision: int | None = None,
    stage_only: bool = False,
) -> dict:
    """Replace or lock the project's Timeline Chord Track (recorded with 1-click Undo snapshot)."""
    return daw_mcp.set_chord_track(chords, locked, project_id, expected_revision, stage_only)


@server.tool(name="daw.update_reference_locks", annotations=WRITE)
def daw_update_reference_locks(
    reference_id: str | None = None,
    feature_locks: dict[str, str] | None = None,
    chord_corrections: list[dict] | None = None,
    section_renames: dict[str, str] | None = None,
    project_id: str | None = None,
) -> dict:
    """Update a Reference's 10-feature lock matrix (free/reference/locked) and direct user chord/section corrections."""
    return daw_mcp.update_reference_locks(reference_id, feature_locks, chord_corrections, section_renames, project_id)


@server.tool(name="daw.import_reference_transcription", annotations=WRITE)
def daw_import_reference_transcription(
    reference_id: str | None = None,
    import_chords: bool = True,
    import_drums_midi: bool = False,
    import_bass_midi: bool = False,
    import_melody_midi: bool = False,
    import_stems: bool = False,
    import_sections: bool = False,
    project_id: str | None = None,
) -> dict:
    """Selectively import transcribed Reference Chord Track, Drum/Bass/Melody MIDI, Stems, or Sections into the DAW project."""
    return daw_mcp.import_reference_transcription(
        reference_id,
        import_chords,
        import_drums_midi,
        import_bass_midi,
        import_melody_midi,
        import_stems,
        import_sections,
        project_id,
    )


@server.tool(name="daw.reconstruct_from_reference", annotations=WRITE)
def daw_reconstruct_from_reference(
    reference_id: str | None = None,
    import_stems: bool = False,
    use_quantized_drums: bool = True,
    project_id: str | None = None,
) -> dict:
    """Mode A Reconstruct: rebuild an analyzed Reference as editable MIDI tracks, Chord Track, Arrangement Markers & optional Demucs Stems (1-click Undoable)."""
    return daw_mcp.reconstruct_from_reference(reference_id, import_stems, use_quantized_drums, project_id)


@server.tool(name="daw.get_reference_abc_score", annotations=READ)
def daw_get_reference_abc_score(
    reference_id: str | None = None,
    mode: str = "reference_compose",
    project_id: str | None = None,
) -> dict:
    """Build or read a YuE2-compliant instrumental ABC score (passing check_resting_voice) derived from a transcribed Reference."""
    return daw_mcp.get_reference_abc_score(reference_id, mode, project_id)


# --- AI-Native DAW Phase 05 Professional Instruments, FX, Routing, Automation & Sound Design MCP Tools ---

@server.tool(name="daw.list_pro_instruments", annotations=READ)
def daw_list_pro_instruments() -> dict:
    """List Instrument Registry v2 (FluidSynth SF3 multi-sampled instruments, Pro Analog/FM Synths, Sampler, Drum Rack & preview voices)."""
    return daw_mcp.list_pro_instruments()


@server.tool(name="daw.scan_host_plugins", annotations=READ)
def daw_scan_host_plugins(probe_external: bool = True) -> dict:
    """Scan macOS CoreAudio AUs and user-installed AU/VST3/CLAP plugins safely in an isolated subprocess."""
    return daw_mcp.scan_host_plugins(probe_external)


@server.tool(name="daw.list_fx_catalog", annotations=READ)
def daw_list_fx_catalog() -> dict:
    """List all 18 real DSP FX processors (Parametric EQ, Compressor, External Sidechain, Convolution Reverb, Delay, Tube Amp + Cab IR, etc.)."""
    return daw_mcp.list_fx_catalog()


@server.tool(name="daw.assign_instrument_preset", annotations=WRITE)
def daw_assign_instrument_preset(
    track_id: str,
    instrument_ref: str,
    preset: str | None = None,
    parameters: dict | None = None,
    project_id: str | None = None,
    expected_revision: int | None = None,
    stage_only: bool = False,
    allow_preview: bool = False,
) -> dict:
    """Assign a professional virtual instrument, preset & parameters to a MIDI track without altering its MIDI notes (blocks PREVIEW tier unless allow_preview=True)."""
    return daw_mcp.assign_instrument_preset(track_id, instrument_ref, preset, parameters, project_id, expected_revision, stage_only, allow_preview)


@server.tool(name="daw.add_track_fx", annotations=WRITE)
def daw_add_track_fx(
    track_id: str,
    fx_type: str,
    preset: str | None = None,
    parameters: dict | None = None,
    sidechain_track_id: str | None = None,
    wet_dry: float | None = None,
    project_id: str | None = None,
    expected_revision: int | None = None,
    stage_only: bool = False,
) -> dict:
    """Insert a real Pedalboard/Convolution/Sidechain/Amp FX processor into a track's Device Rack."""
    return daw_mcp.add_track_fx(track_id, fx_type, preset, parameters, sidechain_track_id, wet_dry, project_id, expected_revision, stage_only)


@server.tool(name="daw.update_track_fx", annotations=WRITE)
def daw_update_track_fx(
    track_id: str,
    fx_id: str,
    parameters: dict | None = None,
    bypass: bool | None = None,
    wet_dry: float | None = None,
    sidechain_track_id: str | None = None,
    project_id: str | None = None,
    expected_revision: int | None = None,
    stage_only: bool = False,
) -> dict:
    """Update parameters, bypass, wet/dry, or external sidechain source of an existing track FX slot."""
    return daw_mcp.update_track_fx(track_id, fx_id, parameters, bypass, wet_dry, sidechain_track_id, project_id, expected_revision, stage_only)


@server.tool(name="daw.add_bus", annotations=WRITE)
def daw_add_bus(
    name: str,
    kind: str = "return",
    project_id: str | None = None,
    expected_revision: int | None = None,
    stage_only: bool = False,
) -> dict:
    """Create a shared Return or Group Bus (e.g. Room Reverb, Hall Reverb, Delay Bus, Drum Bus)."""
    return daw_mcp.add_bus(name, kind, project_id, expected_revision, stage_only)


@server.tool(name="daw.set_track_send", annotations=WRITE)
def daw_set_track_send(
    track_id: str,
    bus_id: str,
    level_db: float = -10.0,
    pre_fader: bool = False,
    project_id: str | None = None,
    expected_revision: int | None = None,
    stage_only: bool = False,
) -> dict:
    """Configure a track's Pre-Fader or Post-Fader Send level into a Return/Group Bus."""
    return daw_mcp.set_track_send(track_id, bus_id, level_db, pre_fader, project_id, expected_revision, stage_only)


@server.tool(name="daw.upsert_automation_lane", annotations=WRITE)
def daw_upsert_automation_lane(
    track_id: str,
    target_type: str,
    parameter_id: str,
    points: list[dict],
    target_id: str | None = None,
    project_id: str | None = None,
    expected_revision: int | None = None,
    stage_only: bool = False,
) -> dict:
    """Create or update a time-varying Automation Lane (volume, pan, filter cutoffHz, delay wetDry, send levelDb)."""
    return daw_mcp.upsert_automation_lane(track_id, target_type, parameter_id, points, target_id, project_id, expected_revision, stage_only)


@server.tool(name="daw.freeze_track", annotations=WRITE)
def daw_freeze_track(track_id: str, project_id: str | None = None) -> dict:
    """Freeze a track's Pro Instrument + Insert FX + Automation into a deterministic 48 kHz Stereo studio WAV cache."""
    return daw_mcp.freeze_track_audio(track_id, project_id)


@server.tool(name="daw.unfreeze_track", annotations=WRITE)
def daw_unfreeze_track(track_id: str, project_id: str | None = None) -> dict:
    """Unfreeze a track so MIDI, instruments, and FX can be edited freely."""
    return daw_mcp.unfreeze_track_audio(track_id, project_id)


@server.tool(name="daw.diagnose_track_audio", annotations=READ)
def daw_diagnose_track_audio(track_id: str, project_id: str | None = None) -> dict:
    """Measure real track frequency balance, low-mid mud ratio, spectral centroid, loudness & stereo width before sound design."""
    return daw_mcp.diagnose_track_audio(track_id, project_id)


@server.tool(name="daw.create_hybrid_native_layer", annotations=WRITE)
def daw_create_hybrid_native_layer(
    golden_reference_id: str = "v72-magnetic-afterhours",
    layer_roles: list[str] | None = None,
    bars: int = 8,
    project_id: str | None = None,
) -> dict:
    """Hybrid Production Mode: keep original Native Audio untouched (Section 15) and layer editable MIDI tracks cleanly on top."""
    return daw_mcp.create_hybrid_native_layer(golden_reference_id, layer_roles, bars, project_id)


# --- AI-Native DAW Phase 05.1 Permanent Production Policy, Taste Profile & Studio Preview MCP Tools ---

@server.tool(name="daw.get_production_policy", annotations=READ)
def daw_get_production_policy() -> dict:
    """Read the Permanent Music Production Policy (YuE2 First, No Silent MIDI Fallback, Instrument Quality Tiers, and runtime readiness)."""
    return daw_mcp.get_production_policy()


@server.tool(name="daw.get_taste_profile", annotations=READ)
def daw_get_taste_profile(project_id: str | None = None) -> dict:
    """Read the persistent User Music Taste & Feedback Profile (global preferences + optional project overrides)."""
    return daw_mcp.get_taste_profile(project_id)


@server.tool(name="daw.update_taste_profile", annotations=WRITE)
def daw_update_taste_profile(
    global_patch: dict | None = None,
    project_id: str | None = None,
    project_patch: dict | None = None,
) -> dict:
    """Update persistent User Music Taste preferences cleanly (global or project-scoped)."""
    return daw_mcp.update_taste_profile(global_patch, project_id, project_patch)


@server.tool(name="daw.reset_taste_profile", annotations=WRITE)
def daw_reset_taste_profile(project_id: str | None = None) -> dict:
    """Reset project-level taste override (when project_id is provided) or global taste profile to defaults."""
    return daw_mcp.reset_taste_profile(project_id)


@server.tool(name="daw.resolve_production_instrument", annotations=READ)
def daw_resolve_production_instrument(
    role: str,
    genre: str = "rnb_neosoul",
    instruction: str = "",
    allow_preview: bool = False,
) -> dict:
    """Resolve the highest-tier available production instrument for a role, blocking PREVIEW voices by policy."""
    return daw_mcp.resolve_production_instrument(role, genre, instruction, allow_preview)


@server.tool(name="daw.get_studio_preview_status", annotations=READ)
def daw_get_studio_preview_status(project_id: str | None = None) -> dict:
    """Inspect explicit playback parity status (Original Audio, Realtime Preview, Studio Preview, Rendering, Outdated Preview, Failed)."""
    return daw_mcp.get_studio_preview_status(project_id)


@server.tool(name="daw.render_studio_preview", annotations=WRITE)
def daw_render_studio_preview(
    project_id: str | None = None,
    filename_export_copy: str | None = None,
) -> dict:
    """Render a revision-tracked 48 kHz Studio Preview WAV matching Studio Export 1:1 so users can audition FX & instruments accurately before export."""
    return daw_mcp.render_studio_preview(project_id, filename_export_copy)


# --- AI-Native DAW Phase 05.2 AI Session & Loop Production MCP Tools (Section 38) ---

@server.tool(name="daw.get_session_context", annotations=READ)
def daw_get_session_context(
    project_id: str | None = None,
    start_beats: float = 0.0,
    end_beats: float | None = None,
    focus_instrument: str | None = None,
) -> dict:
    """Read compact shared musical SessionContext (BPM, Key, Chord Timeline, Drum Kick/Snare Pocket, Occupied Registers, Protected Layers)."""
    return daw_mcp.get_session_context(project_id, start_beats, end_beats, focus_instrument)


@server.tool(name="daw.get_instrument_capabilities", annotations=READ)
def daw_get_instrument_capabilities() -> dict:
    """Inspect honest empirical YuE2 solo capability matrix, Generation Strategies A-E, and Instrument Performance Vocabulary."""
    return daw_mcp.get_instrument_capabilities()


@server.tool(name="daw.generate_layer", annotations=WRITE)
def daw_generate_layer(
    target_instrument: str,
    performance_type: str | None = None,
    instruction: str = "",
    start_beats: float = 0.0,
    bars: int = 8,
    preferred_strategy: str = "auto",
    as_alternative_take: bool = False,
    target_track_id: str | None = None,
    reference_id: str | None = None,
    seed: int = 42,
    project_id: str | None = None,
) -> dict:
    """Generate a single isolated, context-aware instrument layer (drums/bass/keys/guitar/percussion/synth) while cryptographically protecting Approved/Locked layers."""
    return daw_mcp.generate_layer(
        target_instrument,
        performance_type,
        instruction,
        start_beats,
        bars,
        preferred_strategy,
        as_alternative_take,
        target_track_id,
        reference_id,
        seed,
        project_id,
    )


@server.tool(name="daw.generate_solo", annotations=WRITE)
def daw_generate_solo(
    instrument: str = "guitar",
    instruction: str = "",
    start_beats: float = 0.0,
    bars: int = 8,
    seed: int = 77,
    project_id: str | None = None,
) -> dict:
    """Generate an expressive Guitar, Piano, or Synth Solo with phrase arc, rests, and pitch-bends without touching existing layers."""
    return daw_mcp.generate_solo(instrument, instruction, start_beats, bars, seed, project_id)


@server.tool(name="daw.generate_bridge", annotations=WRITE)
def daw_generate_bridge(
    start_beats: float | None = None,
    bars: int = 4,
    include_transition: bool = True,
    seed: int = 520,
    project_id: str | None = None,
) -> dict:
    """Generate a contrasting reharmonized Bridge section and musical transition while preserving all Main Groove layers untouched."""
    return daw_mcp.generate_bridge(start_beats, bars, include_transition, seed, project_id)


@server.tool(name="daw.generate_transition", annotations=WRITE)
def daw_generate_transition(
    boundary_beat: float = 32.0,
    seed: int = 530,
    project_id: str | None = None,
) -> dict:
    """Create a 2-beat musical transition (drum turnaround fill + chromatic bass pickup) into a section boundary."""
    return daw_mcp.generate_transition(boundary_beat, seed, project_id)


@server.tool(name="daw.switch_layer_take", annotations=WRITE)
def daw_switch_layer_take(track_id: str, lane_id: str, project_id: str | None = None) -> dict:
    """Switch active Take Lane on a track (e.g. Guitar Take A Funk <-> Take B Clean) non-destructively without double-playing."""
    return daw_mcp.switch_layer_take(track_id, lane_id, project_id)


@server.tool(name="daw.validate_layer", annotations=READ)
def daw_validate_layer(track_id: str, project_id: str | None = None) -> dict:
    """Run 5-Part Musical Quality Gate (Engine, Performance, Layer/Harmony/Loop, Sound, User Listening UNVERIFIED) on a track."""
    return daw_mcp.validate_layer(track_id, project_id)


@server.tool(name="daw.align_loop", annotations=WRITE)
def daw_align_loop(track_id: str, target_bars: int = 8, project_id: str | None = None) -> dict:
    """Extract a click-free bar-boundary aligned loop WAV for a track while preserving original files untouched."""
    return daw_mcp.align_loop(track_id, target_bars, project_id)


@server.tool(name="daw.preview_layer", annotations=READ)
def daw_preview_layer(track_id: str, mode: str = "in_context", project_id: str | None = None) -> dict:
    """Resolve or render level-matched (-16 LUFS) layer preview WAV in solo, in_context, or before_mix mode."""
    return daw_mcp.preview_layer(track_id, mode, project_id)


@server.tool(name="daw.lock_layer", annotations=WRITE)
def daw_lock_layer(track_id: str, note: str = "", project_id: str | None = None) -> dict:
    """Lock a satisfied layer so subsequent layer generations cannot overwrite or alter it."""
    return daw_mcp.lock_layer(track_id, note, project_id)


@server.tool(name="daw.approve_layer", annotations=WRITE)
def daw_approve_layer(track_id: str, note: str = "", project_id: str | None = None) -> dict:
    """Approve and protect a layer in the active session."""
    return daw_mcp.approve_layer(track_id, note, project_id)


@server.tool(name="daw.reject_layer", annotations=WRITE)
def daw_reject_layer(track_id: str, note: str = "", project_id: str | None = None) -> dict:
    """Mark a candidate layer as Rejected."""
    return daw_mcp.reject_layer(track_id, note, project_id)


@server.tool(name="daw.save_session_asset", annotations=WRITE)
def daw_save_session_asset(
    name: str,
    category: str,
    instrument: str,
    performance_type: str,
    bpm: float = 90.0,
    key: str = "D minor",
    bars: int = 8,
    audio_path: str | None = None,
    tags: list[str] | None = None,
    project_id: str | None = None,
    track_id: str | None = None,
) -> dict:
    """Save a verified musical loop, riff, comping, solo, or bridge asset into the persistent Studio Session Library."""
    return daw_mcp.save_session_asset_tool(
        name, category, instrument, performance_type, bpm, key, bars, audio_path, tags, project_id, track_id
    )


@server.tool(name="daw.search_session_assets", annotations=READ)
def daw_search_session_assets(
    query: str | None = None,
    category: str | None = None,
    instrument: str | None = None,
    key: str | None = None,
) -> dict:
    """Search reusable Studio Session Library assets & Performance Recipes by category, instrument, key, or keyword."""
    return daw_mcp.search_session_assets_tool(query, category, instrument, key)


@server.tool(name="daw.submit_performance_feedback", annotations=WRITE)
def daw_submit_performance_feedback(
    asset_id: str,
    rating: str,
    comment: str = "",
    detail_tags: list[str] | None = None,
    project_id: str | None = None,
) -> dict:
    """Submit user performance rating (good|average|poor|unused) & tags on a Session Library asset, synced into Taste Profile."""
    return daw_mcp.submit_performance_feedback_tool(asset_id, rating, comment, detail_tags, project_id)


# --- AI-Native DAW Phase 05.4 Music Continuity & Iterative Production MCP Tools ---


@server.tool(name="daw.get_music_dna", annotations=READ)
def daw_get_music_dna(project_id: str | None = None) -> dict:
    """Read the project's persistent Music DNA (Planned/Observed/Approved identity, structure, vocal profile, capabilities)."""
    return daw_mcp.get_music_dna(project_id)


@server.tool(name="daw.get_active_music_version", annotations=READ)
def daw_get_active_music_version(project_id: str | None = None) -> dict:
    """Get active, root, last-generated, and last-approved Musical Version pointers and active PromptVersion."""
    return daw_mcp.get_active_music_version(project_id)


@server.tool(name="daw.list_music_versions", annotations=READ)
def daw_list_music_versions(project_id: str | None = None) -> dict:
    """List the full parent-child Musical Version Tree (V1 -> V2 -> V3 / branches) and asset counts."""
    return daw_mcp.list_music_versions(project_id)


@server.tool(name="daw.get_prompt_history", annotations=READ)
def daw_get_prompt_history(project_id: str | None = None) -> dict:
    """List the immutable Prompt Version chain linking original requests, structured diffs, and effective prompts."""
    return daw_mcp.get_prompt_history(project_id)


@server.tool(name="daw.get_prompt_diff", annotations=READ)
def daw_get_prompt_diff(prompt_version_id: str | None = None, project_id: str | None = None) -> dict:
    """Inspect structured Prompt Diff changes, preserved fields, and blocked drift fields for a prompt version."""
    return daw_mcp.get_prompt_diff(prompt_version_id, project_id)


@server.tool(name="daw.create_music_revision_plan", annotations=WRITE)
def daw_create_music_revision_plan(
    instruction: str,
    parent_version_id: str | None = None,
    allow_explicit_reinterpretation: bool = False,
    project_id: str | None = None,
) -> dict:
    """Classify edit intent, compute structured Prompt Diff & Change Preview, and block unsupported selective edits honestly."""
    return daw_mcp.create_music_revision_plan_tool(instruction, parent_version_id, allow_explicit_reinterpretation, project_id)


@server.tool(name="daw.generate_music_revision", annotations=WRITE)
def daw_generate_music_revision(
    instruction: str,
    parent_version_id: str | None = None,
    allow_explicit_reinterpretation: bool = False,
    seed: int | None = None,
    sync: bool = False,
    project_id: str | None = None,
) -> dict:
    """Execute a DNA-preserving musical revision (never silently resetting genre or replacing unsupported edits with MIDI)."""
    return daw_mcp.generate_music_revision_tool(instruction, parent_version_id, allow_explicit_reinterpretation, seed, sync, project_id)


@server.tool(name="daw.continue_music", annotations=WRITE)
def daw_continue_music(
    instruction: str = "지금 음악에서 자연스럽게 이어지는 짧은 브릿지를 만들어줘.",
    parent_version_id: str | None = None,
    extend_bars: int = 8,
    source_start_sec: float = 0.0,
    source_end_sec: float | None = None,
    seed: int | None = None,
    sync: bool = False,
    project_id: str | None = None,
) -> dict:
    """Extend an existing take via verified YuE2 source_tokens continuation while protecting original WAV verbatim."""
    return daw_mcp.continue_music_tool(instruction, parent_version_id, extend_bars, source_start_sec, source_end_sec, seed, sync, project_id)


@server.tool(name="daw.validate_music_continuity", annotations=READ)
def daw_validate_music_continuity(
    version_id: str | None = None,
    parent_version_id: str | None = None,
    run_panns: bool = False,
    project_id: str | None = None,
) -> dict:
    """Evaluate Music Continuity Quality Gates A-F (Intent, Prompt, Structure, Audio, Protected Assets, Subjective=UNVERIFIED)."""
    return daw_mcp.validate_music_continuity_tool(version_id, parent_version_id, run_panns, project_id)


@server.tool(name="daw.compare_music_versions", annotations=READ)
def daw_compare_music_versions(
    version_a_id: str,
    version_b_id: str,
    run_panns: bool = False,
    project_id: str | None = None,
) -> dict:
    """Compare two musical versions (DNA diff, audio continuity metrics, and level-matched A/B playback URLs)."""
    return daw_mcp.compare_music_versions_tool(version_a_id, version_b_id, run_panns, project_id)


@server.tool(name="daw.select_music_version", annotations=WRITE)
def daw_select_music_version(
    version_id: str,
    approve: bool = False,
    project_id: str | None = None,
) -> dict:
    """Set the active Musical Version (and optionally mark user listening approval) without deleting other versions."""
    return daw_mcp.select_music_version_tool(version_id, approve, project_id)


@server.tool(name="daw.branch_music_version", annotations=WRITE)
def daw_branch_music_version(
    base_version_id: str,
    instruction: str = "",
    branch_label: str | None = None,
    project_id: str | None = None,
) -> dict:
    """Create a new branch starting from an earlier Musical Version (preserving all sibling/child versions untouched)."""
    return daw_mcp.branch_music_version_tool(base_version_id, instruction, branch_label, project_id)


@server.tool(name="daw.restore_music_version", annotations=WRITE)
def daw_restore_music_version(
    version_id: str,
    restore_fx: bool = True,
    project_id: str | None = None,
) -> dict:
    """Revert/restore active Music DNA, Prompt Version, Take/Token references & FX snapshot to an earlier version while protecting all others."""
    return daw_mcp.restore_music_version_tool(version_id, restore_fx, project_id)


# --- AI-Native DAW Phase 05.5-05.6 Deep Music Intelligence & Reference Production MCP Tools ---


@server.tool(name="daw.get_model_capability_registry", annotations=READ)
def daw_get_model_capability_registry() -> dict:
    """List verified, ready, not-installed, and blocked Music Intelligence models with honest Apple Silicon status and licenses."""
    return daw_mcp.get_model_capability_registry_tool()


@server.tool(name="daw.register_reference_url", annotations=WRITE)
def daw_register_reference_url(url: str, project_id: str | None = None) -> dict:
    """Register a YouTube / YouTube Music / Direct Audio reference URL with explicit IngestionState & duplicate check (never fakes audio analysis)."""
    return daw_mcp.register_reference_url_v2_tool(url, project_id)


@server.tool(name="daw.resolve_reference_audio", annotations=WRITE)
def daw_resolve_reference_audio(
    reference_id: str | None = None,
    local_audio_path: str | None = None,
    project_audio_asset_id: str | None = None,
    take_id: str | None = None,
    authorization_note: str | None = None,
    allow_direct_url_fetch: bool = True,
    project_id: str | None = None,
) -> dict:
    """Resolve permitted analyzable audio (local file, DAW asset, Take, or direct URL) without ever bypassing DRM or authentication."""
    return daw_mcp.resolve_reference_audio_tool(
        reference_id,
        local_audio_path,
        project_audio_asset_id,
        take_id,
        authorization_note,
        allow_direct_url_fetch,
        project_id,
    )


@server.tool(name="daw.analyze_reference_music", annotations=WRITE)
def daw_analyze_reference_music(
    reference_id: str | None = None,
    use_demucs: bool = True,
    demucs_model: str = "htdemucs",
    use_basic_pitch: bool = True,
    force_recompute: bool = False,
    project_id: str | None = None,
) -> dict:
    """Run full sequential Deep Music Intelligence analysis (stems, rhythm/multi-meter, 19-quality harmony, melody/motifs, instruments, arrangement, sound/FX, vocal foundation, PANNs 1024-d embeddings -> ReferenceDNA)."""
    return daw_mcp.analyze_reference_music_tool(
        reference_id, use_demucs, demucs_model, use_basic_pitch, force_recompute, project_id
    )


@server.tool(name="daw.analyze_reference_range", annotations=WRITE)
def daw_analyze_reference_range(
    start_sec: float,
    end_sec: float,
    reference_id: str | None = None,
    use_demucs: bool = True,
    demucs_model: str = "htdemucs",
    use_basic_pitch: bool = True,
    force_recompute: bool = False,
    project_id: str | None = None,
) -> dict:
    """Run range-bounded Deep Music Intelligence analysis on a specific timestamp window [start_sec, end_sec] without mutating the original reference audio."""
    return daw_mcp.analyze_reference_range_tool(
        start_sec, end_sec, reference_id, use_demucs, demucs_model, use_basic_pitch, force_recompute, project_id
    )


@server.tool(name="daw.get_reference_dna", annotations=READ)
def daw_get_reference_dna(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Read the persisted ReferenceDNA (identity, rhythm, harmony, melody, performance, arrangement, sound, vocal, relationships, understanding report)."""
    return daw_mcp.get_reference_dna_tool(reference_id, project_id)


@server.tool(name="daw.get_reference_evidence", annotations=READ)
def daw_get_reference_evidence(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Inspect Evidence & Confidence records (MEASURED / MODEL_ESTIMATED / AI_INTERPRETED / UNCERTAIN / UNSUPPORTED) for a ReferenceDNA."""
    return daw_mcp.get_reference_evidence_tool(reference_id, project_id)


@server.tool(name="daw.get_reference_stems", annotations=READ)
def daw_get_reference_stems(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Inspect Demucs stem separation quality metrics (bleed, HF preservation, crest, stereo phase) and honest grouped-'other' disclaimers."""
    return daw_mcp.get_reference_stems_tool(reference_id, project_id)


@server.tool(name="daw.get_rhythm_profile", annotations=READ)
def daw_get_rhythm_profile(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Read deep rhythm analysis (tempo map, stability/rubato, multi-meter candidates 4/4..7/8, swing, full-length drum performance & snare layback)."""
    return daw_mcp.get_rhythm_profile_tool(reference_id, project_id)


@server.tool(name="daw.get_harmonic_profile", annotations=READ)
def daw_get_harmonic_profile(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Read deep harmony analysis (multi-key/modal candidates, 19-quality sub-bar chord timeline, borrowed chords, tension, modulation)."""
    return daw_mcp.get_harmonic_profile_tool(reference_id, project_id)


@server.tool(name="daw.get_melody_profile", annotations=READ)
def daw_get_melody_profile(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Read melody, timestamped self-similarity motifs/hooks, call-and-response pairs, and guitar/piano/bass performance intelligence."""
    return daw_mcp.get_melody_profile_tool(reference_id, project_id)


@server.tool(name="daw.get_arrangement_profile", annotations=READ)
def daw_get_arrangement_profile(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Read genre-agnostic section boundaries, energy arc, bridge & transition shift profiles, and stem entry/exit map."""
    return daw_mcp.get_arrangement_profile_tool(reference_id, project_id)


@server.tool(name="daw.get_sound_profile", annotations=READ)
def daw_get_sound_profile(reference_id: str | None = None, project_id: str | None = None) -> dict:
    """Read master & per-stem spectral/spatial/FX/mix profiles (BS.1770-4, reverb/delay candidates) plus vocal analysis foundation."""
    return daw_mcp.get_sound_profile_tool(reference_id, project_id)


@server.tool(name="daw.compare_references", annotations=READ)
def daw_compare_references(
    reference_ids: list[str] | None = None,
    feature_source_map: dict[str, str] | None = None,
    project_id: str | None = None,
) -> dict:
    """Compare multiple analyzed references and detect BPM, meter, key, timbre, and over-constraint conflicts."""
    return daw_mcp.compare_references_tool(reference_ids, feature_source_map, project_id)


@server.tool(name="daw.create_reference_production_plan", annotations=WRITE)
def daw_create_reference_production_plan(
    reference_id: str | None = None,
    instruction: str = "이 레퍼런스의 음악적 특징을 반영해 새로운 음악을 만들어줘.",
    similarity_mode: str = "style_reference",
    feature_influences: dict[str, str] | None = None,
    duration_sec: float = 30.0,
    seed: int = 2026,
    instrumental_only: bool = True,
    secondary_reference_ids: list[str] | None = None,
    feature_source_map: dict[str, str] | None = None,
    project_id: str | None = None,
) -> dict:
    """Design a Reference-Conditioned Production Plan with 15-feature honest influence validation, YuE2 compilation, and MusicDNA continuity seed."""
    return daw_mcp.create_reference_production_plan_tool(
        reference_id,
        instruction,
        similarity_mode,
        feature_influences,
        duration_sec,
        seed,
        instrumental_only,
        secondary_reference_ids,
        feature_source_map,
        project_id,
    )


@server.tool(name="daw.compile_reference_to_yue2", annotations=READ)
def daw_compile_reference_to_yue2(
    reference_id: str | None = None,
    instruction: str = "이 레퍼런스의 음악적 특징을 반영해 새로운 음악을 만들어줘.",
    similarity_mode: str = "style_reference",
    feature_influences: dict[str, str] | None = None,
    duration_sec: float = 30.0,
    seed: int = 2026,
    instrumental_only: bool = True,
    project_id: str | None = None,
) -> dict:
    """Compile ReferenceDNA into an evidence-driven YuE2 Style Prompt, validated resting-voice ABC (fresh original motif), and mapping provenance."""
    return daw_mcp.compile_reference_to_yue2_tool(
        reference_id, instruction, similarity_mode, feature_influences, duration_sec, seed, instrumental_only, project_id
    )


@server.tool(name="daw.generate_reference_conditioned_music", annotations=WRITE)
def daw_generate_reference_conditioned_music(
    reference_id: str | None = None,
    instruction: str = "이 레퍼런스의 음악적 특징을 반영해 새로운 음악을 만들어줘.",
    similarity_mode: str = "style_reference",
    feature_influences: dict[str, str] | None = None,
    duration_sec: float = 30.0,
    seed: int = 2026,
    instrumental_only: bool = True,
    sync: bool = False,
    project_id: str | None = None,
) -> dict:
    """Generate real YuE2 Native Audio conditioned on ReferenceDNA + validated ABC while seeding Phase 05.4 Continuity lineage."""
    return daw_mcp.generate_reference_conditioned_music_tool(
        reference_id, instruction, similarity_mode, feature_influences, duration_sec, seed, instrumental_only, sync, project_id
    )


@server.tool(name="daw.compare_generated_audio_to_reference", annotations=READ)
def daw_compare_generated_audio_to_reference(
    reference_id: str | None = None,
    target_kind: str = "take",
    target_id: str | None = None,
    similarity_mode: str = "style_reference",
    feature_influences: dict[str, str] | None = None,
    project_id: str | None = None,
) -> dict:
    """Run 6-axis Reference Similarity Engine (Rhythm, Harmony, Melody/Anti-Copy, Arrangement, Sound, PANNs 1024-d Semantic Embeddings) & Style Drift check."""
    return daw_mcp.compare_generated_audio_to_reference_tool(
        reference_id, target_kind, target_id, similarity_mode, feature_influences, project_id
    )


@server.tool(name="daw.refine_reference_conditioned_music", annotations=WRITE)
def daw_refine_reference_conditioned_music(
    reference_id: str | None = None,
    user_feedback: str = "",
    target_kind: str = "take",
    target_id: str | None = None,
    similarity_mode: str = "style_reference",
    execute: bool = False,
    seed: int | None = None,
    sync: bool = False,
    project_id: str | None = None,
) -> dict:
    """Bridge detected reference-vs-output gaps and user feedback into a Phase 05.4 Continuity revision plan (no auto infinite loop)."""
    return daw_mcp.refine_reference_conditioned_music_tool(
        reference_id, user_feedback, target_kind, target_id, similarity_mode, execute, seed, sync, project_id
    )


from engine import layer_first as _lf
from engine.daw_workspace import store as daw_store


@server.tool(name="daw.layer_first_capabilities", annotations=READ)
def daw_layer_first_capabilities() -> dict:
    """Inspect honest Layer-First engine & articulation Capability Registry (VERIFIED / PARTIALLY_SUPPORTED / UNSUPPORTED / UNAVAILABLE)."""
    return _lf.get_layer_first_capability_registry()


@server.tool(name="daw.layer_first_init_project", annotations=WRITE)
def daw_layer_first_init_project(
    name: str,
    bpm: float = 128.0,
    key: str = "E minor",
    genre: str = "alternative_rock",
    bars: int = 8,
    chords: list[dict] | None = None,
) -> dict:
    """Create a Layer-First DAW project with locked Chord Timeline and Audio-First session persistence."""
    return _lf.init_layer_first_project(name, bpm=bpm, key=key, genre=genre, chords=chords, bars=bars)


@server.tool(name="daw.layer_first_recover_state", annotations=READ)
def daw_layer_first_recover_state(project_id: str) -> dict:
    """Cross-agent persistence recovery: reload approved/candidate/locked independent sessions, feedback, snapshots & context with zero chat history."""
    return _lf.recover_cross_agent_project(project_id)


@server.tool(name="daw.layer_first_context", annotations=READ)
def daw_layer_first_context(project_id: str) -> dict:
    """Compute SharedMusicalContextV2 (Timing/Groove, Harmony, Occupied Registers, Breathing Space Windows, Activity Matrix)."""
    proj = daw_store.load_project(project_id)
    state = _lf.load_layer_first_state(proj)
    return _lf.build_shared_musical_context(proj, state).model_dump()


@server.tool(name="daw.layer_first_create_session", annotations=WRITE)
def daw_layer_first_create_session(
    project_id: str,
    role: str,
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
    requested_changes: str = "",
) -> dict:
    """Generate an independent instrument session (or candidate take) with 9-axis protection, conflict detection, and Solo/In-Context/Before previews."""
    return _lf.create_independent_session(
        project_id,
        role,  # type: ignore[arg-type]
        style=style,
        engine_id=engine_id,
        start_bar=start_bar,
        end_bar=end_bar,
        track_id=track_id,
        take_label=take_label,
        requested_articulations=requested_articulations,
        strict_articulations=strict_articulations,
        apply_to_timeline=apply_to_timeline,
        respect_restraint=respect_restraint,
        requested_changes=requested_changes,
    )


@server.tool(name="daw.layer_first_set_approval", annotations=WRITE)
def daw_layer_first_set_approval(
    project_id: str,
    session_id: str,
    approval_state: str | None = None,
    lock_state: str | None = None,
    musical_quality_status: str | None = None,
    feedback_note: str = "",
) -> dict:
    """Update session Approval/Lock state (`Approved`, `Locked`, `Rejected`, etc.) and record human listening feedback."""
    return _lf.set_session_approval_and_lock(
        project_id,
        session_id,
        approval_state=approval_state,  # type: ignore[arg-type]
        lock_state=lock_state,  # type: ignore[arg-type]
        musical_quality_status=musical_quality_status,
        feedback_note=feedback_note,
    )


@server.tool(name="daw.layer_first_switch_take", annotations=WRITE)
def daw_layer_first_switch_take(project_id: str, session_id: str) -> dict:
    """Switch or restore any previous session Take on its track without touching any other track."""
    return _lf.switch_or_restore_session_take(project_id, session_id)


@server.tool(name="daw.layer_first_update_fx", annotations=WRITE)
def daw_layer_first_update_fx(project_id: str, session_id: str, fx_chain: list[dict]) -> dict:
    """Re-render session FX non-destructively from immutable DRY audio asset (zero performance regeneration)."""
    return _lf.update_session_fx_only(project_id, session_id, fx_chain)


@server.tool(name="daw.layer_first_regenerate_bars", annotations=WRITE)
def daw_layer_first_regenerate_bars(
    project_id: str,
    track_id: str,
    start_bar: int,
    end_bar: int,
    style: str = "selective_bar_variation",
    take_label: str = "Selective Regen",
) -> dict:
    """Selectively regenerate ONLY `[start_bar..end_bar]` on `track_id`, preserving untouched bars and other tracks bit-exact."""
    return _lf.regenerate_session_bars(
        project_id, track_id, regen_start_bar=start_bar, regen_end_bar=end_bar, style=style, take_label=take_label
    )


@server.tool(name="daw.layer_first_arrangement_variations", annotations=WRITE)
def daw_layer_first_arrangement_variations(project_id: str) -> dict:
    """Render 4 independent-session arrangement variations (Full Ensemble, Drums+Bass, Guitar Dropout, Guitar Re-Entry) with 0 full-song regen."""
    return _lf.build_arrangement_variations(project_id)


@server.tool(name="daw.layer_first_extend_section", annotations=WRITE)
def daw_layer_first_extend_section(
    project_id: str,
    from_end_bar: int = 8,
    to_end_bar: int = 16,
    section_name: str = "Developed Section B (Bars 9-16)",
) -> dict:
    """Extend an 8-bar project to 16 bars with independent motif development while protecting Bars 1-8 bit-exact."""
    return _lf.extend_session_section(project_id, from_end_bar=from_end_bar, to_end_bar=to_end_bar, section_name=section_name)


@server.tool(name="daw.layer_first_rollback_snapshot", annotations=WRITE)
def daw_layer_first_rollback_snapshot(project_id: str, snapshot_id: str) -> dict:
    """Non-destructively rollback project tracks, sections, chords, and active sessions to a saved snapshot."""
    return _lf.rollback_project_to_snapshot(project_id, snapshot_id)


# ---------------------------------------------------------------------------
# Phase 06.0: YuE2 Native Studio & Selective Music Editing MCP Tools
# ---------------------------------------------------------------------------
from engine import yue2_studio as _y2s


@server.tool(name="daw.yue2_studio_capabilities", annotations=READ)
def daw_yue2_studio_capabilities() -> dict:
    """Inspect YuE2 Native Metal editing runtime capabilities and explicit supported/unsupported actions."""
    return _y2s.probe_studio_runtime()


@server.tool(name="daw.yue2_studio_state", annotations=READ)
def daw_yue2_studio_state(studio_dir: str) -> dict:
    """Cross-agent reopen of a YuE2 Native Studio project directory with version tree, edit assets, and SHA-256 integrity audit."""
    studio = _y2s.YuE2StudioStore.open(studio_dir)
    return {
        "projectId": studio.project_id,
        "rootSongId": studio.root_song_id,
        "activeSongId": studio.active_song_id,
        "integrity": studio.verify_integrity(),
        "songs": [s.to_dict() for s in studio.list_songs()],
        "edits": [e.to_dict() for e in studio.list_edits()],
    }


@server.tool(name="daw.yue2_studio_parse_contract", annotations=READ)
def daw_yue2_studio_parse_contract(prompt: str, project_id: str, parent_song_id: str) -> dict:
    """Convert natural-language producer request into an explicit validated YuE2 EditContract."""
    return _y2s.parse_edit_contract(prompt, project_id=project_id, parent_song_id=parent_song_id).to_dict()


@server.tool(name="daw.yue2_studio_retake_section", annotations=WRITE)
def daw_yue2_studio_retake_section(
    studio_dir: str,
    start_bar: int,
    end_bar: int,
    parent_song_id: str | None = None,
    lm_seed: int = 700001,
    style_override: str | None = None,
    abc_override: str | None = None,
    take_version: str = "MCP_Take",
    set_active: bool = False,
) -> dict:
    """Execute true YuE2 Native Section Editing (AR perform + join + NAR RePaint + sample-exact original PCM splice)."""
    studio = _y2s.YuE2StudioStore.open(studio_dir)
    engine = _y2s.YuE2EditingEngine(studio)
    song, edit, prot = engine.retake_section(
        parent_song_id,
        start_bar=start_bar,
        end_bar=end_bar,
        lm_seed=lm_seed,
        style_override=style_override,
        abc_override=abc_override,
        take_version=take_version,
        set_active=set_active,
    )
    return {"song": song.to_dict(), "edit": edit.to_dict(), "protection": prot.to_dict()}


@server.tool(name="daw.yue2_studio_replace_stem", annotations=WRITE)
def daw_yue2_studio_replace_stem(
    studio_dir: str,
    start_bar: int,
    end_bar: int,
    target_stem: str = "guitar",
    parent_song_id: str | None = None,
    lm_seed: int = 701101,
    style_override: str | None = None,
    abc_override: str | None = None,
    take_version: str = "MCP_StemTake",
) -> dict:
    """Replace target instrument bars via YuE2 Native Section Editing + CPU htdemucs_6s extraction + compatibility gate."""
    studio = _y2s.YuE2StudioStore.open(studio_dir)
    engine = _y2s.YuE2EditingEngine(studio)
    return engine.replace_instrument_stem(
        parent_song_id,
        target_stem=target_stem,
        start_bar=start_bar,
        end_bar=end_bar,
        lm_seed=lm_seed,
        style_override=style_override,
        abc_override=abc_override,
        take_version=take_version,
    )


@server.tool(name="daw.yue2_studio_restore_version", annotations=WRITE)
def daw_yue2_studio_restore_version(studio_dir: str, song_id: str) -> dict:
    """Non-destructively switch or restore any prior YuE2 SongAsset version while verifying immutable original master hash."""
    studio = _y2s.YuE2StudioStore.open(studio_dir)
    restored = studio.set_active_song(song_id)
    return {"activeSong": restored.to_dict(), "integrity": studio.verify_integrity()}


@server.tool(name="daw.yue2_studio_compile_edit", annotations=READ)
def daw_yue2_studio_compile_edit(
    studio_dir: str,
    prompt: str,
    start_bar: int,
    end_bar: int,
    parent_song_id: str | None = None,
    preset: str | None = None,
    chords_override: list[str] | None = None,
    melody_shift_semitones: int | None = None,
    ins_mode_override: str | None = None,
) -> dict:
    """Compile a natural-language Korean/English edit instruction into explicit ABC bar diffs, style cues, and CFG levers (dry-run)."""
    studio = _y2s.YuE2StudioStore.open(studio_dir)
    engine = _y2s.YuE2EditingEngine(studio)
    plan = engine.compile_expressive_plan(
        parent_song_id,
        prompt=prompt,
        start_bar=start_bar,
        end_bar=end_bar,
        preset=preset,
        chords_override=chords_override,
        melody_shift_semitones=melody_shift_semitones,
        ins_mode_override=ins_mode_override,
    )
    return plan.to_dict()


@server.tool(name="daw.yue2_studio_expressive_edit", annotations=WRITE)
def daw_yue2_studio_expressive_edit(
    studio_dir: str,
    prompt: str,
    start_bar: int,
    end_bar: int,
    parent_song_id: str | None = None,
    preset: str | None = None,
    chords_override: list[str] | None = None,
    melody_shift_semitones: int | None = None,
    ins_mode_override: str | None = None,
    lm_seed: int = 750101,
    take_version: str | None = None,
    set_active: bool = False,
) -> dict:
    """Compile natural-language edit into ABC score + style + CFG levers and execute YuE2 native Metal edit with audibility delta verification."""
    studio = _y2s.YuE2StudioStore.open(studio_dir)
    engine = _y2s.YuE2EditingEngine(studio)
    song, edit, prot, plan = engine.expressive_edit(
        parent_song_id,
        prompt=prompt,
        start_bar=start_bar,
        end_bar=end_bar,
        preset=preset,
        chords_override=chords_override,
        melody_shift_semitones=melody_shift_semitones,
        ins_mode_override=ins_mode_override,
        lm_seed=lm_seed,
        take_version=take_version,
        set_active=set_active,
    )
    return {
        "song": song.to_dict(),
        "edit": edit.to_dict(),
        "protection": prot.to_dict(),
        "plan": plan.to_dict(),
        "editDelta": edit.metrics.get("editDelta"),
    }


def main():
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
