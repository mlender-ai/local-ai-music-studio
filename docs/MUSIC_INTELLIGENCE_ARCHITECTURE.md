# MUSIC_INTELLIGENCE_ARCHITECTURE.md

**Phase:** 05.5–05.6 · Deep Music Intelligence & Reference-Conditioned Production  
**Package:** `engine/intelligence/`  
**Last Updated:** 2026-11-30

## 1. Purpose & Design Philosophy

Phase 05.5–05.6 transforms the AI-Native DAW from a basic audio metadata / keyword prompter into an **evidence-grounded AI Music Producer** capable of analyzing real musical signals and compiling structured musical insight into YuE2 Native Audio and DAW Studio FX workflows.

Core engineering invariants:
1. **Signal First, Zero Fabrication:** Never claim acoustic analysis from a YouTube title, artist name, or metadata alone. Every claim is classified by `EvidenceStatus` (`MEASURED | MODEL_ESTIMATED | AI_INTERPRETED | USER_CONFIRMED | UNCERTAIN | UNSUPPORTED`).
2. **Respect Platform Boundaries:** URL ingestion handles metadata safely and resolves permitted local audio, DAW assets, takes, or authorized direct URLs. When audio cannot be legally/directly accessed, the state cleanly settles at `AUDIO_UNAVAILABLE` and prompts the user to upload a WAV/MP3.
3. **Apple Silicon Sequential Execution:** All heavy stages (`Demucs htdemucs`, `Basic Pitch ONNX`, `PANNs MobileNetV1`, `librosa` DSP) run sequentially with SHA-256 disk caching (`cache/deep_intelligence/`) to stay comfortably within Apple Silicon unified memory (16–24 GiB).
4. **Honest Stem Disclaimers:** Demucs `htdemucs` groups guitars, piano, keys, synths, and strings inside the `other` stem. Guitar and piano analysis explicitly record `sourceStem` and never disguise grouped `other` stem estimates as isolated instrument recordings.
5. **YuE2 First & Continuity-Preserving:** Reference-conditioned generation compiles `ReferenceDNA` into an evidence-grounded Style Prompt + validated resting-voice YuE2 ABC (with a fresh original chord-tone motif in Style/Structure modes, never copying verbatim melody) and bridges directly into Phase 05.4 `MusicDNA` & `MusicalVersionTree`.

## 2. Layered Pipeline Architecture

```mermaid
flowchart TD
    A["Reference Input (YouTube URL / Direct URL / WAV / MP3 / FLAC / M4A / Take)"] --> B["Ingestion & Access Lifecycle (ingestion.py)"]
    B -->|"AUDIO_AVAILABLE"| C["Preprocessing & Signal Health (BS.1770-4, SHA-256, Range Slice)"]
    C --> D["Stem Intelligence (Demucs htdemucs / optional 6s + Bleed & Phase QA)"]
    D --> E1["Deep Rhythm, Tempo Map, Multi-Meter & Full-Length Drums (rhythm_harmony.py)"]
    D --> E2["19-Quality Sub-Bar Harmony & Harmonic Character (rhythm_harmony.py + chord_tracker.py)"]
    D --> E3["Melody, Timestamped Motifs & Guitar / Piano / Bass Intelligence (melody_performance.py)"]
    D --> E4["Genre-Agnostic Arrangement, Transitions, Sound/FX/Mix & Vocal Foundation (arrangement_sound.py)"]
    D --> E5["Neural Embeddings (PANNs MobileNetV1 1024-d + 24-d Spectral/Chroma -> assets/embeddings/*.npz)"]
    E1 & E2 & E3 & E4 & E5 --> F["10 Musical Relationships & ReferenceDNA Assembler (semantic_dna.py)"]
    F --> G["Audio-to-Composition Compiler -> YuE2 Style Prompt + Resting-Voice ABC (compiler_similarity.py)"]
    G --> H["YuE2 Metal Native Audio & Phase 05.4 MusicDNA Lineage (service.py + daw_jobs.py)"]
    H --> I["6-Axis Similarity Engine & Style Drift Detector (compiler_similarity.py)"]
    I -->|"Sound-only gap"| J["Non-Destructive DAW Studio FX Preview (0 YuE2 Regeneration)"]
    I -->|"Musical gap + User confirm"| K["Phase 05.4 Continuity Revision Plan (PromptDiff Guard)"]
```

## 3. Module Breakdown (`engine/intelligence/`)

| Module | Responsibilities |
|---|---|
| `schema.py` | Pydantic models for `ReferenceDNA`, 8-state `IngestionState`, 6-state `EvidenceStatus`, `EvidenceRecord`, 15 `REFERENCE_FEATURE_KEYS`, `FeatureInfluenceState`, `SimilarityMode`, `MappingLifecycleStage`, and `ReferenceMappingItem`. |
| `registry.py` | Dynamic host audit (`get_model_capability_registry()`) covering 14 P0–P4 models with honest status (`VERIFIED`, `READY`, `NOT_INSTALLED`, `RESEARCH_CANDIDATE`, `BLOCKED`), licenses, and Apple Silicon/CUDA compatibility. |
| `ingestion.py` | URL classification (`youtube`, `youtube_music`, `direct_audio_url`), SSRF guard, duplicate detection, 8-state lifecycle, `preprocess_reference_audio()`, and `analyze_stem_intelligence()` with cross-stem bleed, HF >8 kHz preservation, crest, and stereo phase validation. |
| `rhythm_harmony.py` | HPSS percussive beat tracking, 4-beat sliding Tempo Map, stability/rubato flag, multi-meter autocorrelation scoring (`4/4, 3/4, 6/8, 5/4, 7/8`), full-length 11-class drum performance with snare layback/push-pull ms and kick–bass lock, and 19-quality Viterbi chord timeline + Harmonic Character (modal/functional, borrowed chords, chromatic movement, pedal tone, tension, modulation). |
| `melody_performance.py` | Basic Pitch ONNX (with `pyin` fallback) topline/polyphonic extraction, rest-bounded phrasing, timestamped self-similarity motif/hook detection, call-and-response pairs, and Guitar / Piano / Bass intelligence with honest stem provenance. |
| `arrangement_sound.py` | Genre-agnostic chroma+MFCC+RMS novelty + downbeat snapping + SSM clustering (`Section A/B/C` vs Intro/Breakdown/Bridge/Climax/Outro with separate boundary/label confidence), transition shifts, master & per-stem BS.1770-4 sound/spatial/FX profiling (with non-reverse-engineering disclaimer), and Phase 05.5+ Vocal Analysis Foundation (`pyin` F0, range, vibrato 4.5–7.5 Hz, voicing ratio, breathiness proxy). |
| `semantic_dna.py` | Real 1024-dim PANNs MobileNetV1 global & per-section embeddings persisted externally as `.npz` in `assets/embeddings/`, 10 musical relationship pairs, 12-section + Q&A `understandingReport`, 15-feature honest influence validator, multi-reference conflict detector, and SHA-256 cached `analyze_reference_deep()` orchestrator (supporting full track & timestamp range slices without mutating original audio). |
| `compiler_similarity.py` | Evidence-driven YuE2 Style Prompt & validated resting-voice ABC compiler (fresh chord-tone motif in Style/Structure modes), `ReferenceDNA -> MusicDNA` continuity bridge, 6-axis Reference Similarity Engine (`rhythm`, `harmony`, `melodyAndOriginality`, `arrangement`, `sound`, `semantic`), Style Drift detection, and `plan_analysis_driven_refinement()` (strictly `autoLoopBlocked=True`). |
| `service.py` | Unified orchestration facade guaranteeing 100% parity across FastAPI REST endpoints (`app/daw_server.py`), 19 new MCP tools (`engine/daw_workspace/mcp_tools.py` → `app/mcp_server.py`, **136 total MCP tools**), and conversational routing (`engine/daw_workspace/proposals.py`). |

## 4. Storage Layout & Performance Safety

- Original reference files live immutably under `outputs/daw/projects/<pid>/assets/references/`.
- Extracted temporary slices and deep analysis JSON caches live under `cache/deep_intelligence/` keyed by `sha256 + range + model flags`.
- High-dimensional embeddings (PANNs 1024-d global + per-section vectors, 24-d spectral/chroma vectors) are written externally as compressed `.npz` under `assets/embeddings/` so `project.json` remains compact and fast to reload.
- Minimal UI extension in `apps/daw/src/reference/ReferenceAnalysisPanel.tsx` renders the `accessStatus` badge, `Deep DNA` trigger, compact `Reference DNA` summary strip, clickable section-range timeline, and 6-Axis Similarity Matrix without altering overall DAW layout.
