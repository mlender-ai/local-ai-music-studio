# Phase 05.7 · Persistent production and non-destructive continuation

The production branch is `feat/daw-persistent-production-engine`, based on `feat/daw-deep-music-intelligence` at `96e784e`. Existing MusicDNA, ContinuityState, VersionTree, ProjectMusicalMemory, assets and Take Lanes remain the storage format.

## Production contract

- A canonical revision records the project, parent version, revision, selection, requested instruments and execution method. The background generation manager validates the contract for UI, REST and MCP requests before it queues inference. It checks again before loading the native continuation source. A missing decision, stale revision, unavailable engine or invalid parent blocks execution.
- An extension requires the pinned version's WAV and matching semantic token asset. The gate verifies file hashes, codec values, format, frame count, model family and the WAV-to-token duration. An extension uses the end of the parent as its boundary. Selective inpainting inside an existing mixed audio track remains unsupported.
- Native YuE2 takes the complete token CSV plus absolute source bounds. The rendered WAV begins with the sliced context, so the append point in the generated file is `sourceEnd − sourceStart`. The worker verifies the emitted context and reassembles the complete timeline's token stream before persisting it. Actual requests and splice evidence can be retrieved through the candidate take.
- The append preserves sample rate, layout and sample encoding. It writes a newly named WAV with a bounded overlap and attenuates only generated audio. It compares the protected PCM exactly and rechecks SHA-256 before publishing. The take and its child version are published together. Active and approved versions remain in place until an explicit decision.
- Locked active tracks resist edits to their clips, mixer, FX, routing, automation and asset references. Existing audio cuts can be scoped by project, version and revision. New native full-mix, separated stem and MIDI preview assets carry their actual source type. An unverified session-generation request against a canonical song is blocked before a default MIDI or chord chart can change the project.

## Handoff through existing entry points

1. Read project continuity and the version list. Use the explicit project ID and intended parent version.
2. Inspect the change preview and protection scope. Keep existing tracks locked when they must survive an edit.
3. Call the existing DAW continuation endpoint or its MCP counterpart with the parent version and a short context ending at the original audio boundary.
4. Review the resulting take and evidence. Use explicit approval and the parent track's inactive take lane for a whole-mix candidate. To restore an earlier music version, select it from the version tree. Existing track arrangement and version selection are distinct operations.

The regression fixture uses the existing project ID in an isolated local copy. See the [production continuity report](../production-tests/PHASE_057_PRODUCTION_CONTINUITY_REPORT.md) for observed behavior, limitations and test results.

## Execution terminology

| Operation | Evidence |
| --- | --- |
| Fresh generation | A new whole mix from the model, allowed for an explicit new project or new music request. |
| Source-token continuation | A verified parent context and generated tail, joined to the protected PCM. |
| Semantic replay / reinterpretation | The existing semantic stream is rendered acoustically. A changed decoder seed or conditioning can change the sound. Replay is not evidence of sample identity or independent instrument control. |
| Score-conditioned variation | A new whole-mix candidate using composition data. This requires a deliberate alternate take decision for an existing song. |
| Selective stem generation | An independently generated role must be identified in the output. The current production engine cannot prove this for YuE2's stereo output. |
| Non-destructive audio editing | Only the scoped timeline operation runs. Underlying audio assets and archived versions remain in place. |
