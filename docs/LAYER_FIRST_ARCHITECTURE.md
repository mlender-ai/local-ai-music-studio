# AI-Native DAW — Layer-First Architecture

**Date:** 2026-12-01  
**Branch:** `feat/daw-layer-first-production-engine`  
**Package:** `engine/layer_first/` (integrated with `engine/daw_workspace/`, `engine/fx/`, `engine/instruments/`, `app/daw_server.py`, `app/mcp_server.py`, `apps/daw/`)

---

## 1. Strategic Architectural Pivot

Previous phases (`05.1`–`05.6`) proved that integrated full-song neural generators (such as YuE2) can produce compelling stereo sketches, but cannot serve as the core architecture of an iterative DAW:

- Editing a single instrument regenerates or drifts the entire stereo mix.
- Multiple instruments remain fused inside one stereo file (Demucs 4-stem groups guitar, piano, keys, and synth into `other`).
- Prompt-based continuation after an instrumental riff tail can drop vocals entirely (`-78.5 dB` observed in Cut The Cord Take 1 & Take 2).
- Post-hoc audio slicing or volume automation cannot replace genuine composition and arrangement.

**Layer-First Architecture** permanently inverts control:

> **The DAW owns independent Audio-First instrument sessions, shared musical context, harmonic layering, arrangement structure, and non-destructive state. Any neural or sample-based generator acts strictly as a pluggable adapter inside this architecture — never as the owner of the song.**

---

## 2. Five Core Engines

| # | Engine | Primary Modules | Responsibility |
|---|---|---|---|
| 1 | **Music Intelligence Engine** | `engine/layer_first/context_v2.py`, `conflict.py`, `engine/intelligence/` | Builds `SharedMusicalContextV2` (Timing/Groove, Chord Timeline with provenance, Occupied Registers, Breathing Space Windows, Activity Matrix) and detects harmonic/register/density conflicts. |
| 2 | **Independent Performance Engine** | `engine/layer_first/performers.py`, `sample_bank.py`, `renderers.py`, `capability_registry.py` | Decouples instrument-specific `PerformancePlan` (Drums, Bass, 6-string Guitar, Space-Aware Keys/Synth) from pluggable audio renderers (`real_sampled_session`, `hybrid_pro_synth`, `sf3_soundfont_baseline`, future `acestep_v15_base_lego`). |
| 3 | **Harmonic Layering Engine V2** | `engine/layer_first/orchestrator.py`, `conflict.py` | Runs the 12-step Section 5.3 pipeline: load context → find breathing space → plan performance → verify harmonic conflicts → render dry + processed audio → produce Solo / In-Context / Before previews → verify 9-axis protection. |
| 4 | **Arrangement Engine V2** | `engine/layer_first/arrangement_v2.py` | Composes independent-session arrangement variations (Full Ensemble, Drums+Bass Pocket, Guitar Dropout, Guitar Re-Entry) and non-destructive 8→16 bar motif extensions while locking Bars 1–8 bit-exact. |
| 5 | **Non-Destructive DAW Engine** | `engine/layer_first/schema.py`, `session_store.py`, `audio_gate.py`, `engine/daw_workspace/` | Persists immutable Dry & Processed WAV assets, externalized `PerformancePlan` JSONs, 9-axis protection fingerprints, `EditingContract` logs, snapshots/rollbacks, and zero-chat Cross-Agent Persistence (`recover_cross_agent_project`). |

---

## 3. Audio-First `SessionAsset` & 9-Axis Protection

Every track session is persisted as a `SessionAsset` (`engine/layer_first/schema.py`) linking:

- **Identity & Scope:** `projectId`, `sessionId`, `trackId`, `instrumentRole`, `startBar`, `endBar`, `parentSessionId`, `takeVersion`, `takeLabel`.
- **Strict Dry / FX Separation:** `dryAudioAssetId` (immutable raw performance WAV) and `processedAudioAssetId` (FX-rendered WAV). Calling `update_session_fx_only()` re-renders FX directly from `dryAudioAssetId` with **zero performance regeneration**.
- **Musical Provenance:** `sourceType`, `sourceEngine`, `tempoMap`, `key`, `chordContext`, externalized `performancePlanPath` (`assets/sessions/{sessionId}.plan.json`), `articulationMap`, `phraseMap`, `generationParameters`.
- **Lifecycle & Protection:** `approvalState` (`Draft | Generated | Audition | Approved | Locked | Rejected | Archived`), `lockState` (`unlocked | clip_locked | track_locked`), and `protectionFingerprint`.

`compute_full_session_fingerprint()` hashes all **9 Section 2.4 protection axes**:
1. Original & processed audio asset SHA-256
2. Clip timeline start positions (`timelineStartBeats`)
3. Clip lengths (`durationBeats`)
4. Beat/bar alignment & offset (`sourceOffsetSec`, `sourceDurationSec`, `loop`, `loopLengthBeats`)
5. Track Gain & Pan (`gainDb`, `pan`)
6. Complete FX chain parameters & bypass states (`effects`)
7. Automation lanes (`automationLanes`)
8. Bus routing & Sends (`outputBusId`, `sends`)
9. Clip fade/gain/reverse settings

Any unauthorized write to a `Locked` track raises `SessionProtectionViolationError` (HTTP `409 Conflict`).

---

## 4. Explicit `EditingContract` & Separated Quality Verdicts

Every AI mutation constructs an `EditingContract` (`targetTrackId`, `targetRole`, `targetRangeBars`, `protectedTrackIds`, `protectedRegions`, `generationMethod`, `requiredCapabilities`) before execution. Unsupported requests (such as isolated vocal generation or strict unsupported guitar articulations) raise `UnsupportedCapabilityError` (HTTP `422`) and NEVER fall back to whole-song regeneration.

Quality verdicts strictly separate technical checks from human musical judgment:
- `technicalStatus`: `TECHNICAL_PASS | TECHNICAL_FAIL`
- `audioIntegrityStatus`: `AUDIO_INTEGRITY_PASS | AUDIO_INTEGRITY_FAIL` (clipping, silence, discontinuities, phase correlation, SR, loudness jumps)
- `harmonicCompatibilityStatus`: `HARMONIC_COMPATIBILITY_PASS | WARNING | FAIL`
- `musicalQualityStatus`: Always initialized to **`MUSICAL_QUALITY_UNVERIFIED`** until explicit user listening approval (`USER_APPROVED` / `USER_REJECTED`).

---

## 5. Cross-Agent Persistence & REST / MCP Parity

All Layer-First state persists inside `project.musicMemory["layerFirst"]` + immutable project asset files. A brand-new Antigravity, Claude Code, or Codex session opens the project via `GET /api/projects/{id}/layer-first/state` or MCP `daw.layer_first_recover_state(project_id)` and immediately recovers all approved, locked, and candidate sessions, user feedback, edit contracts, and rollback snapshots.

**12 REST Endpoints** (`/api/layer-first/...`) and **12 Matching MCP Tools** (`daw.layer_first_*`, **148 total MCP tools**) plus a compact `Layers` tab in `apps/daw/src/producer/LayerFirstPanel.tsx` expose the full workflow inside the existing DAW UI.

---

## 6. Failed Technologies & Do-Not-Repeat Record (Section 13.2)

| Attempted Approach | Empirical Failure Mode | Architectural Rule |
|---|---|---|
| YuE2 prompt-engineered solo drums / solo guitar (`Phase 05.2 Gate 0`) | 76.7% `other` bleed in solo drums; 60.9% vocal-band + 7.9% drum bleed in solo guitar. | Permanently marked `UNSUPPORTED` for isolated layers. Do NOT repeat prompt tweaks. |
| Bare GM SoundFont SF3 (`MuseScore_General.sf3`) as final guitar/bass (`Phase 05.2`) | Rejected on user listening (flat plastic guitar centroid `1810 Hz`, low bass crest `13.28 dB`, zero real palm-mute/chuck nuance). | Demoted strictly to `sf3_soundfont_baseline` for A/B benchmarking; replaced by Real Multi-Sampled CC0/CC-BY Session Engine + real multi-stage Tube Amp/Cab IR. |
| YuE2 `source_tokens` sparse-ABC arrangement continuation after 15s instrumental tail (`Cut The Cord Take 1 & 2`) | AR locked onto instrumental loop (`VOCALS = -78.5 dB` for 105s, never emitted `<end>`). | Never rely on unified stereo continuation for track-level arrangement changes. |
| ACE-Step 1.5 Turbo for stem extraction / Lego layering | `acestep/constants.py` restricts `TASK_TYPES_TURBO` to `text2music/repaint/cover`; `extract/lego/complete` require `acestep-v15-base` (not installed locally). | Marked `UNSUPPORTED` on Turbo; `acestep_v15_base_lego` tracked as `UNAVAILABLE / RESEARCH_CANDIDATE` until Base weights + package are installed. |
| Faking guitar `pinch_harmonics` via pitch-shifting plain notes | Violates authentic instrument performance policy (Section 4.4). | Explicitly marked `UNSUPPORTED` in Capability Registry; strictly blocked when mandated. |
