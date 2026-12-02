# YuE2 Native Editing Architecture (Phase 06.0)

> **Generate once. Edit precisely. Develop continuously. Preserve musical identity.**

This document specifies the architecture of `engine/yue2_studio/`, which evolves YuE2 from a one-shot WAV generator into a **native selective music editing engine** integrated with the AI-Native DAW's Version Tree, Take Lanes, Timeline Selection, and Cross-Agent persistence.

---

## 1. End-to-End Native Editing Dataflow

```mermaid
flowchart TD
    A["SongAsset (Immutable Root Master WAV + ABC Score + Semantic Tokens + Acoustic Latents + Noise Runs)"] --> B["Musical Bar Alignment Engine (bar_alignment.py)"]
    B -->|"Multi-cue: Vocals RMS + 12-bin Chroma + Beat Tracker + ABC Timeline"| C["ResolvedEditRegion (Bar Range -> Phrase-Aware Frames + Confidence Gate)"]
    C -->|"Safe (conf >= 0.45) or Explicit Override"| D["yue-edit Metal Runtime (Apple M5 MTL0)"]

    subgraph D["4-Stage Native Internal-Representation Edit (yue-edit.cpp)"]
        D1["Stage 1: AR Perform (Prefix + Prior Tokens + Prior Penalty History)"]
        D2["Stage 2: AR Bidirectional Join Scoring (KV Rewind + 75-frame Suffix Log-Prob)"]
        D3["Stage 3: NAR Windowed RePaint Flow Matching (Held Frames Clamped on eps -> z0)"]
        D4["Stage 4: Local Haloed VAE Decode (Raw Unnormalized Float32 WAV)"]
        D1 --> D2 --> D3 --> D4
    end

    D4 --> E["Original Audio Protection & Splice (protection.py)"]
    E -->|"0.10s Raised Cosine Inside Identical Held-Latent Zone"| F["Sample-Exact Verification (Disk Round-Trip np.array_equal + SHA-256)"]
    F --> G["New Child SongAsset + SelectiveEditAsset (YuE2StudioStore)"]
    G -->|"Full-Mix Retake"| H["DAW Timeline / Take Lane / Version Tree"]
    G -->|"Optional Stem Replacement (Gate 06)"| I["CPU htdemucs_6s Stem Extraction + Bleed/Harmony/Rhythm Gate -> Lossless Backing + Target Stem Splice"]
```

---

## 2. Internal Asset Architecture (`engine/yue2_studio/assets.py`)

YuE2 songs are never managed as bare stereo WAV files. Every version is an immutable `SongAsset` paired with `SelectiveEditAsset` records persisted in `studio_manifest.json` via atomic writes:

### 2.1 `SongAsset` (Immutable Version Node)
- **Identity & Lineage:** `song_id`, `root_song_id`, `parent_version_id`, `version_number`, `generation_lineage[]`, `edit_history[]`.
- **Immutable Audio Integrity:** `original_master_path` + `original_master_sha256` (never modified), `master_wav_path` + `master_wav_sha256`.
- **Internal YuE2 State:** `abc_score_path` (`.abc`), `semantic_tokens_path` (25 Hz CSV), `acoustic_latents_path` (`[T_lat, 64]` float32 `.vae`), `noise_runs` (`[[seed, offset, count], ...]`).
- **Conditioning & Alignment:** `lyrics`, `style_prompt`, `cot`, `lm_seed`, `noise_seed`, `steps`, `cfg_scale`, `model_version`, `sampling_config`, `bar_alignment_map`, `section_map`, `stems`.
- **Governance:** `approval_state` defaults to `MUSICAL_QUALITY_UNVERIFIED` until explicit user listening approval.

### 2.2 `SelectiveEditAsset` (Per-Edit Take & Audit Record)
- **Honest Scope Label (`edit_scope_label`):** Explicitly distinguishes:
  - `full_mix_section_retake` (all instruments + vocals inside target bars may change together)
  - `score_conditioned_section_edit` (ABC notes/chords/rests altered in target bars)
  - `full_mix_native_retake_plus_htdemucs_6s_stem_extraction` (stem-extracted instrument replacement — explicitly NOT independent single-instrument neural generation)
  - `short_continuation_after_1min` (native continuation from end context)
- **Three-Way Scope Separation (`EditScopeReport` · Section 7.4):**
  1. **AR Generation Scope:** `ar_context_frames`, `ar_generated_frames`, `ar_chosen_frames`
  2. **NAR Acoustic Rendering Scope:** `nar_windows_frames`, `changed_latent_range_frames` (edit + `±12` frame seam margin), `held_latent_frames`
  3. **Final Audio Change Scope:** `decode_window_frames`, `audio_modified_range_sec`, `protected_prefix_sec`, `protected_suffix_start_sec`
- **Cross-Agent Persistence (`YuE2StudioStore.open` · Gate 08):** Any new agent or process with zero chat history can open `project_dir`, inspect the entire version tree, verify SHA-256 integrity across all versions, restore any previous take, and stack new selective edits onto any ancestor.

---

## 3. Multi-Cue Musical Bar Alignment Engine (`engine/yue2_studio/bar_alignment.py`)

Never relies on nominal ABC BPM division:
1. **ABC Score Timeline Parser:** Extracts `Q:`, `M:`, `L:`, `K:`, sections, vocal note onset/duration ticks, and chord progression.
2. **Vocal Phrase Anchor:** When separated vocals (`htdemucs_6s`) are available, correlates 10 ms vocal RMS loudness (95th-percentile normalized) against ABC `V:Vocal` binary activity over `±30 s` to defeat instrumental intro length drift.
3. **4-Pass Section-Weighted Chroma Fit:** Computes 12-bin normalized STFT chroma (`80–2000 Hz`, 10 ms hop) and fits `audio_sec = offset + rate * score_sec` via iterative outlier-trimmed weighted least squares (matching `YuE2-ComfyUI/inpaint/grid.py`).
4. **Beat Tracking & Half/Double-Time Disambiguation:** Compares `librosa.beat.beat_track` against score BPM (`0.5x`, `1.0x`, `2.0x`), extrapolating beat grids to `[0, duration]`.
5. **Phrase-Aware Seam Placement & Confidence Gate:** Computes `alignment_confidence ∈ [0, 1]` from vocal correlation, chroma cosine similarity, beat downbeat agreement, and section fit residual. Blocks automatic edits when `confidence < 0.45` unless explicitly overridden, and snaps boundaries slightly before crossing vocal pickups (`0.08 s`) so words are not clipped mid-syllable.
6. **Piecewise Post-Edit Tracking (`after_retake`):** Shifts downstream bar timestamps accurately whenever a retake changes duration by `±Δ` frames.

---

## 4. Native Metal Editing Engine (`engine/yue2_studio/native/yue-edit.cpp`)

Built atop `ServeurpersoCom/yue2.cpp` (`e646d52`) in an isolated directory (leaving `.runtime/v4/yue2cpp` untouched) with three surgical header extensions (`yue2cpp_headers.patch`):

1. **`qw3lm_forward_span` (`src/qwen3-lm.h`):** Evaluates `lm_head` over a slice `[keep_offset, keep_offset + keep_count)` of the chunk instead of only the final token, enabling KV-cache rewind join scoring (`score_joins`) over the 75-frame (`3.0 s`) original suffix in milliseconds.
2. **`prior_history` (`src/generate.h`):** Seeds the AR repetition-penalty sliding window from the `penalty_window` original codec tokens preceding `region.start` (matching `YuE2-ComfyUI:_remembering`).
3. **`nar_solve_repaint` (`src/nar.h`):** Midpoint flow-matching ODE solver clamping every `held[f] == 1` frame onto `t * eps[f] + (1 - t) * z0[f]` after every half-step and full-step, guaranteeing bit-identical held latents on output.
4. **Local Haloed VAE Decode (`tools/yue-edit.cpp`):** Decodes only `[win_first - 16, win_end + 16)` in raw unnormalized `WAV_F32` (zero global percentile normalization, exact `1920 * T_lat - 64` alignment).

---

## 5. Original Audio Protection (`engine/yue2_studio/protection.py`)

- **Immutable Original:** SHA-256 checked before AND after every write.
- **Zero Global DSP:** No global gain scaling, no resampling, no lossy re-encoding, no cumulative mastering.
- **Held-Zone Crossfade:** Raised-cosine crossfades (`4800` samples = `0.10 s`) are placed strictly outside `changed_frames ± 16` where old and new latents are identical (empirically achieving **`1.000000` Pearson correlation** between original and decoded overlap audio!).
- **Disk Round-Trip Assertion:** Every splice writes to a staged temp file in the parent's exact WAV subtype (`FLOAT`, `PCM_24`, or `PCM_16`), reads back from disk, and asserts `np.array_equal` across **both** the protected prefix and protected suffix before atomic rename.
- **Anomaly Scanner:** Automatically checks for non-finite values, seam click jumps, clipping, interior `>= 1.0 s` dead silence, and `250 ms` stuck duplicate blocks.

---

## 6. YuE2 Stem-Based DAW Editing (`Section 09`) vs Session Composition Research (`Section 10`)

### 6.1 Verified Capability: Full-Mix Native Retake + Stem Extraction (`replace_instrument_stem`)
1. Separate parent master into 6 stems (`vocals`, `drums`, `bass`, `guitar`, `piano`, `other`) via CPU `htdemucs_6s` and audit 6-stem sum reconstruction SNR & phase.
2. Run `yue-edit` on the target bars with **`search_width = 0`** (locking the replacement to the exact bar frame count of the untouched backing — **zero time-stretching**!).
3. Separate the candidate take via CPU `htdemucs_6s` and extract ONLY the target instrument stem (e.g. `guitar`).
4. Run the **Bleed & Compatibility Gate**: check vocal/drum bleed envelope correlation, chroma harmonic compatibility against untouched original backing, rhythmic onset compatibility against untouched original drums, and waveform novelty ratio.
5. Apply lossless differential splicing:
   $$M_{\text{out}}(t) = M_{\text{orig}}(t) + w(t)\cdot\bigl(G_{\text{new}}(t) - G_{\text{orig}}(t)\bigr)$$
   where $w(t) = 0$ outside `[target_start - fade, target_stop + fade]` (guaranteeing **bit-exact original mix outside the target bars**) and $w(t) = 1$ inside target bars (preserving lossless `M_orig - G_orig` vocals/drums/bass without Demucs sum loss).

### 6.2 Explicit Boundary & Future Research (`Section 10` — Session Composition Research)
- **Honest Distinction:** YuE2's public `YuE2-3B` checkpoint encodes the **entire band + vocals inside a single entangled 25 Hz semantic token stream** (`[0..32767]`) and a single 64-channel stereo acoustic latent space. It does **not** have factorized per-instrument semantic tokens or native stem-conditioned audio-inpainting layers.
- Therefore:
  - **Supported Today:** Full-Mix Section Retake, ABC Score Editing (melody + chords + rests), Performance/Density Retake, Short Continuation, and **Full-Mix Retake + `htdemucs_6s` Stem-Extracted Replacement** (when bleed/harmony gates pass).
  - **Deferred to Future Model Training / LoRA R&D:** True isolated single-instrument neural generation (drums-only → bass-conditioned-on-drums → guitar-conditioned-on-drums+bass), stem-conditioned cross-attention, instrument-specific LoRA fine-tuning, and audio-tokenized multi-track latent masking. These are explicitly marked **unsupported / future R&D** in runtime capability probes and DAW Edit Contracts rather than faked.
