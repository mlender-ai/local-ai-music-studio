# YuE2-ComfyUI Source Code Audit

- **Repository:** `https://github.com/pytraveler/YuE2-ComfyUI`
- **Audited Commit SHA:** `97fb0cbf49ad8d61b63ef44d05fc01fb67799ffa`
- **Local Audit Checkout:** `/Users/cocteau/.gemini/antigravity/scratch/YuE2-ComfyUI`
- **Audit Scope:** Line-by-line source inspection of `yue2_comfy/`, `example_workflows/11 - Edit a song.json`, `LICENSE`, `NOTICE.md`, `requirements.txt`, and `tests/` (91 test files).

---

## 1. Executive Summary

`YuE2-ComfyUI` is **not** an audio-slicing wrapper. It implements true **YuE2 internal-representation editing** across four deterministic stages (`yue2_comfy/inpaint/core.py`):

1. **AR Context-Conditioned Performance (`perform`)**: Feeds the song's original prompt (`<|endoftext|>...<abc>...</abc><|music_start|>`) plus all original codec tokens prior to `region.start` into the AR KV cache, initializes the repetition-penalty sliding window from the prior tokens (`_remembering`), and generates new semantic tokens (`25 Hz`, vocabulary `[151853, 184621)`).
2. **Bidirectional Continuation Join Scoring (`joins`)**: Because YuE2's AR backbone is strictly causal (left-to-right), it cannot directly condition AR generation on future tokens. Instead, `joins()` prefills `context + new_tokens[:lowest - 1]` once into a `StaticKVCache`, then rewinds the cache (`cache._seen_tokens = start`) for every candidate length `count ∈ [lowest, highest]` (`±50` frames / `±2.0 s`, capped to `length // 3`) and computes the mean log-probability of the **next `75` frames (`3.0 s`) of the original song (`suffix`)** following the candidate replacement. The highest-scoring join length wins.
3. **Windowed NAR Acoustic RePaint (`repaint` + `_solved`)**: Runs YuE2's 32-step midpoint flow-matching ODE over a local acoustic context window (`WINDOW = 1000` frames = `40 s` on each side of non-held frames) while clamping every `held` frame after each half-step (`t - dt/2`) and full-step (`t - dt`) back onto the exact straight flow line `t * eps + (1 - t) * z0` from its **original initial Gaussian noise `eps`** to its **original solved latent `z0`**. Only the new frames and `ops.MARGIN = 12` frames (`0.48 s`) on each side of the edit are free to re-solve.
4. **Local VAE Window Decode & Sample-Exact Splice (`splice` / `laid`)**: Decodes only the changed frames plus decoder receptive halo (`decode_halo_frames = 16`, `hop = 1920` samples/frame at `48 kHz`) and blends `FADE_SAMPLES = 4800` (`0.1 s` raised cosine) strictly inside regions where old and new latents are **identical** (`held == True`). Every sample outside those fade regions is copied **sample-for-sample** from the original waveform.

---

## 2. Node & Module Architecture Audit

| Target Feature | Source File(s) | Verified Implementation Mechanism |
|---|---|---|
| **YuE2 Generate Song** | `yue2_comfy/nodes.py`, `generate.py` | Runs 4-stage pipeline (`abc` → `semantic` → `acoustic` → `vae decode`), returns `AUDIO`, `score_abc`, and stores full `songs.Song` state (prefix, negative, codec, noise runs, float32 latents `[T, 64]`) keyed by PCM16 SHA-256. |
| **YuE2 Plan / Plan Batch / Select Plan** | `yue2_comfy/staged.py` | Splits Stage 1 (ABC Score planning) into a standalone output node returning a serializable plain-dict `plan` (`style`, `lyrics`, `seed`, `settings`, `score`, `ids`). |
| **YuE2 Render Plan** | `yue2_comfy/staged.py` | Consumes a `plan` + optional edited ABC score (guarded by `%yue2-words <hash>` lyric mismatch mark in `edits.py`), runs AR semantic + NAR acoustic stages, outputs `YUE2_LATENTS`. |
| **YuE2 Decode Latents** | `yue2_comfy/staged.py` | Runs Stage 4 Oobleck VAE decode (`standard`, `legacy`, or optional `VAE-RS x3 v1/v2`) on cached latents without re-running AR or NAR. |
| **Score Editor** | `yue2_comfy/notation.py`, `edits.py`, `vendor/yue2_music/abc_tools.py` | Parses YuE2's fixed 8-line header ABC dialect (`V:Vocal` + `V:Ins` + quoted chords `"Gm"`), rewrites **only modified bars** preserving untouched bars character-for-character, validates every write via `abc_tools.parse`, and detects changed bar spans via `changed()` / `taken()`. |
| **Saved Songs** | `yue2_comfy/songs.py` | Persists lossless `.song` zip archives (`FORMAT = 1`) holding style, lyrics, ABC score, prefix/negative token IDs, codec tokens, noise runs `[[seed, offset, count]]`, float32 latents (`256 B/frame`, deflate ~52%), waveform peak strip, and `parent`/`root` lineage. Identifies audio by SHA-256 of 16-bit PCM rounded halves-to-even (`songs.key()`). |
| **YuE2 Edit Track (Template 11)** | `yue2_comfy/edit_track.py`, `inpaint/track.py`, `inpaint/core.py`, `inpaint/ops.py`, `example_workflows/11 - Edit a song.json` | Accepts `audio` (or `song_key` with `use_audio=False` after restart), applies ordered JSON `edits` list sequentially (each edit builds on the previous edit's `Song` state), caches per-edit takes in RAM (`CACHE_BYTES = 1 GiB`), and emits full edited `AUDIO`. |
| **Retake** | `inpaint/core.py:retakes()` | Replaces frames `[start, stop)` via `perform()` → `joins()` → `repaint()` → `splice()`. Supports optional `vary` (temperature override) and `guide` (CFG scale override) per edit. **Important:** Regenerates the **full mix** inside the edited region (all instruments + vocals together), not a single isolated instrument. |
| **Notes Editing** | `inpaint/track.py`, `inpaint/core.py:retakes(score=...)` | Diffs edited ABC score against song score via `notation.changed()`, rebuilds prompt prefix (`_prompts`), and runs `retakes()` ONLY over the bars whose notes/chords changed while keeping prior/posterior frames untouched. |
| **Words Editing** | `inpaint/ops.py:change_words()`, `inpaint/lines.py`, `asr/` | Rewrites selected lyric lines, locates sung time bounds via `Qwen3-ForcedAligner-0.6B`, runs `retakes(lyrics=...)`, and scores word accuracy across takes using `Qwen3-ASR-1.7B`. |
| **Style Editing (`restyle`)** | `inpaint/core.py:restyled()`, `inpaint/track.py` | **Critical finding (`core.py:1620-1623`):** Prompt-only style changes during a retake are ignored by YuE2 because style lives in the acoustic/semantic history the model hears itself singing. Therefore `restyle` generates a **donor song** under the new `style` (keeping the song's score or writing a new melody via `score_on`), aligns its bars, splices donor chunks into the target bars, re-sings 1 bar before each seam (`_seam_sung` constrained to beat-preserving frame counts via `beat.counts_on_beat`), and runs `repaint()` + `laid()`. |
| **Extend (`go_on`)** | `inpaint/core.py:extended()`, `score_on()` | Appends new lyrics (`ops.go_on`), calls `score_on()` to continue the ABC score from `head`, performs AR continuation from `start` with `earliest = length - 50` and `max = length + 250` (allowing natural `<|music_end|>`), then `repaint()` + `splice()`. |
| **Cut / Move** | `inpaint/core.py:cut()`, `moved()`, `_spliced()` | **Cut:** No AR generation (`count = 0`); updates lyrics/score (`ops.cut_words`, `notation.without`) and runs `repaint()` over `±MARGIN` (`±12` frames) at the seam + `splice()`. **Move:** Reorders section pieces, re-sings 1 bar before each non-adjacent seam using beat-jump constrained `counts_on_beat()`, then `repaint()` + `laid()`. |
| **Instrumental Break** | `inpaint/core.py:broke()`, `ops.break_words()` | Inserts `[Interlude]` tag, runs `score_on()` for `bars` instrumental bars, runs zero-removal insertion (`Region(start, start, length, width)`), scores join to returning section, runs `repaint()` + `splice()`, and optionally checks vocal silence via Mel-Band RoFormer (`VOICE_LEFT = -20 dB`). |

---

## 3. Core Technical Mechanisms Verified in Code

### 3.1 Song Identification & State Persistence (`songs.py`)
- Audio files are identified by `SHA-256("yue2 song pcm16 {sr} {ch} {len}\n" + int16_le_bytes)` (matching 16-bit FLAC/WAV lossless round-trip; lossy MP3/Opus fails identification by design).
- A `Song` record stores: `style`, `lyrics`, `seed`, `settings`, `score` (ABC text), `prefix` token IDs, `negative` token IDs, `codec` token stream (`0..32767` at `25 Hz`), `noise` runs (`[[seed, offset, count], ...]`), `latents` (`[frames, 64]` float32 little-endian), `sample_rate`, `channels`, `samples`, `parent`, `root`, and `edit` history.
- **Limitation (`edit_track.py:159-160`):** `YuE2-ComfyUI` explicitly cannot edit recordings it did not generate (`"Editing a recording this pack never sang is a milestone of its own and is not here yet"`).

### 3.2 Musical Bar Alignment (`inpaint/grid.py`, `inpaint/beat.py`)
- Never trusts nominal `BPM` arithmetic alone: YuE2's actual sung tempo routinely drifts `0.65%–2.7%` and instrumental intros can be generated bars shorter/longer than the ABC score (e.g., a rock song sang a 33-bar intro 9 bars short, causing chroma-only alignment to lock 8 bars / 14 s off).
- Multi-stage alignment in `grid.measured()`:
  1. Separates vocals (Mel-Band RoFormer) and correlates vocal RMS envelope (`10 ms` hop, 95th-percentile normalized) against ABC `V:Vocal` binary note activity across `±60 s` to find coarse start offset.
  2. Extracts `12`-bin normalized chroma (`80–2000 Hz`, `10 ms` hop) and builds a synthetic score chroma picture (`Vocal = 1.0`, `Chord = 0.5`).
  3. Runs `PASSES = 4` iterative section-weighted FFT cross-correlations (`±1.0 s` local search) + weighted least-squares outlier-trimmed linear fit (`OUTLIER_SECONDS = 0.25 s`, slope clamped to `STEEPEST = 0.03`) to solve `audio_sec = offset + rate * score_sec`.
  4. Computes phrase-aware `Seam` opening offsets (`seam_at()`, `opening()`) so edits open in vocal rests or `0.08 s` (`2` frames) ahead of pickup phrases rather than slicing mid-word across barlines.
  5. Tracks post-edit piecewise bar times (`grid.lines`) via `after_retake`, `after_cut`, `after_move`, `after_break`, `after_extend`.
  6. `beat.py` measures beat phase jump across seams using an eighth-note onset-envelope comb (`5 ms` hop, `±3%` tempo sweep, `WANDER = 50 ms` steadiness gate) and filters candidate join frame counts (`counts_on_beat`).

### 3.3 Noise Run Tracking & RePaint Continuity (`inpaint/ops.py`, `inpaint/core.py`)
- Initial acoustic noise is drawn on CPU with `torch.Generator(device="cpu").manual_seed(seed)` in shape `[rows, 64]` float32 (`noise_of`). Because PyTorch Box-Muller fills 16 normals at a time and `64` is a multiple of `16`, prefix rows are invariant to total draw length!
- When frames `[start, stop)` are replaced by `count` new frames with `edit_seed`, `ops.edited_noise` splits the original noise runs `[seed, offset, count]` around `[start, stop)` and inserts `[edit_seed, 0, count]`.
- Every untouched frame retains **both** its exact original initial noise `eps` AND its exact original solved latent `z0`, enabling exact RePaint trajectory clamping (`mid = t_mid * eps + (1 - t_mid) * z0`) across unlimited stacked edits!

### 3.4 Scope Distinction (AR vs NAR vs Audio Change)
- **AR Generation Range:** Only `[region.start, region.start + region.longest)` new tokens are generated, conditioned on `[0, region.start)` and join-scored against `[region.stop, region.stop + 75)`.
- **NAR Rendering Range:** `windows_of(held, max_chunk)` expands each non-held span (`[start - 12, start + chosen + 12)`) by `WINDOW = 1000` frames (`40 s`) on each side. Only frames with `held == False` can change; all `held == True` frames end bit-identical to `known`.
- **Final Waveform Change Range:** Only `[changed_start - halo - fade, changed_stop + halo + fade)` (`halo = 16` frames = `0.64 s`, `fade = 4800` samples = `0.10 s`) is written from the newly decoded VAE window. Everything outside is **sample-exact original PCM**.

---

## 4. License & Provenance Audit

| Component | License | Commercial Restriction / Notes |
|---|---|---|
| `pytraveler/YuE2-ComfyUI` own code | **Apache-2.0** | Permissive; retain `LICENSE` + `NOTICE.md` attribution for any adapted logic. |
| Vendored `multimodal-art-projection/YuE` (`src/yue2/`, `abc_tools.py`) | **Apache-2.0** | Permissive code; VAE derives from `stable-audio-tools` (MIT) & BigVGAN `SnakeBeta` (MIT). |
| **YuE2-3B & YuE2-Vae model weights** (`m-a-p/YuE2-3B`, GGUF conversions) | **CC BY-NC 4.0** | **Non-commercial model weights!** Applies to both Python SafeTensors and `yue2.cpp` GGUF weights. |
| SheetSage2 weights (`m-a-p/SheetSage2`) | **CC BY-NC 4.0** | Non-commercial; optional audio-to-ABC transcription. |
| Qwen3-ASR-1.7B / Qwen3-ForcedAligner-0.6B | **Apache-2.0** | Permissive; optional word alignment & sung-word QA (`~5.6 GB`). |
| Mel-Band RoFormer (`KimberleyJSN/melbandroformer`) | **MIT** | Permissive (`0.85 GB`); we already have verified CPU `htdemucs_6s` (MIT) locally. |
| `ServeurpersoCom/yue2.cpp` (`e646d52`) | **MIT** | Permissive native C++/GGML Metal runtime already verified on this host. |

---

## 5. Key Takeaways for Local DAW Integration

1. **Do NOT install full ComfyUI or blindly import `YuE2-ComfyUI` into the DAW.** Its editing intelligence lives cleanly in the pure algorithm (`perform` + `joins` + `RePaint` + `local VAE decode` + `sample-exact splice` + `voice/chroma bar grid`), completely decoupled from ComfyUI node plumbing.
2. **Full-Mix vs Single-Instrument Honesty:** `YuE2-ComfyUI`'s `Retake`, `Notes`, `Words`, `Extend`, and `Restyle` operate on YuE2's unified full-mix semantic/acoustic stream — they **cannot** directly regenerate only an electric guitar while holding vocals/drums untouched inside the model itself. Instrument-only replacement requires combining YuE2 Native Section Editing with stem extraction (`htdemucs_6s`) + compatibility/bleed verification (Phase 06.0 Section 09).
3. **Runtime Porting Target:** Because `YuE2-ComfyUI`'s Python runtime is heavily CUDA-specific and requires 7.26 GB SafeTensors weights incompatible with our existing `YuE2-3B-Q8_0.gguf`, porting the exact 4-stage algorithm natively onto `yue2.cpp` Metal is evaluated next in [`YUE2_RUNTIME_COMPATIBILITY.md`](./YUE2_RUNTIME_COMPATIBILITY.md).
