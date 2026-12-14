# Phase 08 Section 03 — YuE2 Internal Control Audit & C++/Metal Engine Upgrades

- **Audited Source Trees:**
  - `yue2.cpp` / `yue2cpp_edit` (`src/prompt.h`, `src/generate.h`, `src/sampling.h`, `src/pipeline.h`, `src/nar.h`, `src/qwen3-lm.h`, `tools/yue-edit.cpp`)
  - `YuE2-ComfyUI @ 97fb0cbf` (`docs/research/YUE2_COMFYUI_CODE_AUDIT.md`)
- **Compiled Metal Binary:** `/Users/cocteau/.gemini/antigravity/scratch/yue2cpp_edit/build/yue-edit` (mirrored in `engine/yue2_studio/native/yue-edit.cpp`)
- **Machine-Readable Audit:** `docs/production-tests/phase080_data/yue2_control_audit.json`

---

## 1. Critical Source-Level Limitations Found in Stock `yue2.cpp`

1. **CFG Cancels ABC Score Edits (`src/prompt.h:113`):**
   `yue2_build_negative_ids()` copies the **exact same `abc_ids`** into the unconditional stream (`uncond + cfg * (cond - uncond)`). Raising `cfg_scale > 1.0` amplifies only `style + lyrics` while mathematically cancelling out ABC note/chord differences!
2. **Full-Prefix AR Context Inertia (`tools/yue-edit.cpp:782`):**
   Feeding every prior semantic frame `[0..start)` (up to `3,000+` frames) into AR prefill locks the model into prior instrumentation density, suppressing requested solos, breaks, or energy shifts even when style/ABC changes.
3. **Unconstrained Join Search Breaks Beat Phase (`tools/yue-edit.cpp:468`):**
   `score_joins()` evaluates every contiguous frame count in `[target - width .. target + width]`, allowing off-beat shifts (`±1..±19` frames) that break bar alignment when rejoining the suffix.
4. **Entangled Single-Stream Codec (`YUE2_CODEC_SIZE = 32768 @ 25 Hz`):**
   Vocals and all instruments share one discrete semantic stream and one 64-d stereo latent space. True isolated single-instrument neural generation and frame-exact single-voice pitch/phoneme control are **structurally `UNSUPPORTED`** inside `YuE2-3B` itself.

---

## 2. Real C++/Metal Inference Upgrades Implemented in `yue-edit.cpp`

Compiled cleanly with zero warnings on Apple Silicon Metal (`cmake --build ... --target yue-edit`) and integrated into `engine/yue2_studio/editing_engine.py`:

| Upgrade | JSON Field | Internal Mechanism |
|---|---|---|
| **Score-Guided & Score-Contrastive CFG** | `cfg_mode`: `"standard"` \| `"score_guided"` \| `"score_contrastive"`, plus `negative_abc` / `negative_style` / `negative_lyrics` | `"score_guided"` drops `abc_ids` from the unconditional branch so CFG amplifies ABC + style + lyrics. `"score_contrastive"` places `orig_abc`/`negative_abc` in the unconditional branch so `uncond + cfg*(cond - uncond)` actively steers AR logits **away** from old notes/chords and **toward** the edited ABC score. |
| **AR Inertia-Breaking Sliding Context** | `ar_context_limit` (`int` frames, `0` = full) | Slices ONLY the AR prefill window to `[start - ar_context_limit .. start)` while keeping 100% of original `[0..start)` tokens, `noise_runs`, and held latents intact for NAR RePaint & sample-exact audio protection. |
| **Beat-Aligned Join Filtering** | `allowed_counts` (`list[int]`) | Restricts bidirectional KV-rewind suffix log-prob scoring (`score_joins`) strictly to beat/half-bar/bar-aligned frame counts computed from the project's measured `BeatMap`, plus logs full `join_scores_by_count` telemetry. |

---

## 3. Honest 9-Parameter Control Classification Matrix

> **Honesty Rule:** Probabilistic steering is NEVER labeled `EXACT`.

| Control Parameter | Stock `yue2.cpp` | Upgraded `yue-edit` (Metal) | Full Phase 08 Engine (`MusicControl` + `VocalControl`) | Honest Technical Boundary |
|---|---|---|---|---|
| 1. Specific Melody | `STOCHASTIC` | `CONDITIONAL` | **`EXACT`** (existing vocals) / `CONDITIONAL` (new YuE2 gen) | `score_contrastive` CFG improves YuE2 ABC adherence (still probabilistic); `VocalControlEngine` edits existing vocal F0 contours deterministically. |
| 2. Note Duration | `STOCHASTIC` | `CONDITIONAL` | **`EXACT`** (existing vocals) / `CONDITIONAL` (new YuE2 gen) | `allowed_counts` locks beat-aligned phrase totals; `VocalControlEngine` vowel-weighted elastic clockmap controls syllable/note duration to the sample. |
| 3. Chord Progression | `CONDITIONAL` | `CONDITIONAL` | `CONDITIONAL` | `cot="full"` + `score_guided` CFG improves compliance; always post-verified by bar-level `harmonic_context` audit. |
| 4. Rhythm & Meter | `CONDITIONAL` | `CONDITIONAL` | **`EXACT`** (edit phase & grid) | `allowed_counts` prevents off-beat join shifts; `CoordinateMapper` + `Signalsmith Stretch` (`±1%` guard) lock timing. |
| 5. Lyric Placement | `STOCHASTIC` | `CONDITIONAL` | `CONDITIONAL` (new gen) / **`EXACT`** (existing vocal shift) | YuE2 has no frame-to-phoneme attention; existing sung onsets/offsets are shifted deterministically via `VocalControlEngine`. |
| 6. Instrument Entry / Exit | `STOCHASTIC` | `CONDITIONAL` | `CONDITIONAL` | `ar_context_limit` breaks arrangement inertia; true isolated single-instrument neural generation remains `UNSUPPORTED` inside YuE2. |
| 7. Vocal Entry / Exit | `STOCHASTIC` | `CONDITIONAL` | **`EXACT`** (existing vocals) | Exact gating, breath insertion, and onset/offset editing via `VocalControlEngine` + `MusicControlEngine`. |
| 8. Section Energy | `STOCHASTIC` | `CONDITIONAL` | `CONDITIONAL` | `ar_context_limit` + `score_guided` CFG steer dynamic lift; relative stem/mix shaping is deterministic. |
| 9. Vocal Timbre Continuity | `CONDITIONAL` | `CONDITIONAL` | `CONDITIONAL` | Untouched regions are `EXACT` (sample-exact splice); new retakes & decoupled timbre swaps (formant / CPU SVC) are gated by MFCC cosine (`>=0.88`) & SNR checks. |
