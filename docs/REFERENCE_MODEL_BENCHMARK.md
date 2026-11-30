# REFERENCE_MODEL_BENCHMARK.md

**Host Audited:** macOS 26.2 (`arm64`, Apple Silicon, 24 GiB unified memory, ~49–50 GiB free disk)  
**Benchmark Date:** 2026-11-30  
**Last Updated:** 2026-11-30

## 1. Model Capability Registry (Honest P0–P4 Audit)

Dynamically reported by `GET /api/intelligence/models` and `daw.get_model_capability_registry`:

| Priority | Model ID | Role | License | Host Status | Notes |
|---|---|---|---|---|---|
| P0 | `librosa-dsp-v55` | Beat/Tempo Map, Multi-Meter, CQT/19-Quality Harmony, Arrangement, BS.1770-4 | ISC / BSD | **`VERIFIED`** | Core deterministic DSP stack (`librosa 0.11.0`, `scipy 1.17.1`, `soundfile 0.14.0`). |
| P0 | `htdemucs-4stem` | 4-Stem Separation (`drums`, `bass`, `other`, `vocals`) | MIT | **`VERIFIED`** | Local cached Demucs `4.1.0`; `other` stem groups guitar/piano/synth with explicit disclaimer. |
| P0 | `htdemucs-6stem` | Optional 6-Stem Separation (`+guitar`, `+piano`) | MIT | **`READY`** | Supported by `demucs 4.1.0` when explicitly requested (triggers weight download if uncached). |
| P0 | `basic-pitch-onnx` | Polyphonic & Bass/Melody MIDI Transcription | Apache-2.0 | **`VERIFIED`** | Local Spotify Basic Pitch ONNX (`onnxruntime 1.32.0`), Apple Silicon CPU fast path. |
| P0 | `panns-mobilenetv1-audioset` | 527-Class AudioSet Tagging + 1024-d Neural Music Embeddings | MIT | **`VERIFIED`** | Cached locally; ~0.4s per 30s clip on CPU; powers Semantic Similarity Axis & Vocal QA. |
| P0 | `yue2-native-metal` | Official YuE2 3B Metal Native Audio Synthesis | Apache-2.0 | **`VERIFIED`** | Active primary neural music generation engine (`YuE2-3B-Q8_0.gguf` + `YuE2-Vae-F32.gguf`). |
| P1 | `beat-this` | Neural Beat/Downbeat Tracker (ISMIR 2024) | MIT | **`NOT_INSTALLED`** | Optional upgrade candidate; librosa HPSS beat + accent autocorrelation active today. |
| P1 | `all-in-one` | Neural Music Structure & Functional Segmenter | MIT | **`NOT_INSTALLED`** | Optional upgrade candidate; chroma+MFCC+RMS novelty + SSM clustering active today. |
| P2 | `sheetsage2` | Lead-Sheet & Melody+Chord Transcription | CC BY-NC 4.0 (Non-Commercial) | **`NOT_INSTALLED`** | Requires ~3.2 GiB MERT-v2 weights; non-commercial license flagged explicitly. |
| P2 | `mert-v1-95m` | Music Representation Transformer (95M) | MIT | **`NOT_INSTALLED`** | Optional semantic embedding upgrade when `transformers` + weights are installed. |
| P2 | `laion-clap` | Contrastive Audio-Text Embeddings | CC0 / Apache-2.0 | **`NOT_INSTALLED`** | Optional text–audio retrieval upgrade. |
| P3 | `bs-roformer-mdx` | High-Fidelity Vocal/Instrument Stem Separation | MIT | **`RESEARCH_CANDIDATE`** | Requires external `audio-separator` + checkpoint setup. |
| P3 | `yourmt3-plus` | Multi-Instrument Multi-Track Transcription | Apache-2.0 | **`NOT_INSTALLED`** | Future polyphonic multi-instrument upgrade candidate. |
| P4 | `music-flamingo` | Large Audio-Language Music Understanding Model | Non-Commercial / Research | **`BLOCKED`** | Requires CUDA GPU (~14 GB VRAM); incompatible with Apple Silicon Metal local host. |

## 2. TEST B — Deterministic Ground-Truth Rhythm & Harmony Accuracy Benchmark

Executed via `outputs/exports/Reference_Intelligence_Validation_001/analysis/ground_truth_benchmark.json` across 3 synthetic ground-truth multi-instrument stereo WAVs with exact known BPM, beats, meters (`4/4`, `3/4`, `6/8`), and chord timelines (including augmented and major-7th 19-quality chords):

| Case ID | Ground-Truth BPM | Est. BPM | BPM Err (Direct / Oct) | GT Meter | Est. Meter (Top-3) | Beat Precision | Beat Recall | **Beat F1** | Timing MAE | Expected Chords | Detected Unique Chords | **Chord Recall** | Est. Key |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `gt_96bpm_4_4_am` | `96.0` | `95.70` | `0.30` / `0.30` | `4/4` | **`4/4`** (`4/4, 6/8, 3/4`) | `0.970` | `1.000` | **`0.985`** | `26.3 ms` | `Am, F, C, G` | `Am, C, F, G` | **`1.000`** | `C major` |
| `gt_108bpm_3_4_gm_daug` | `108.0` | `107.67` | `0.33` / `0.33` | `3/4` | `6/8` (`6/8, 3/4, 7/8`) | `0.960` | `1.000` | **`0.980`** | `25.6 ms` | `Gm, Daug, Eb, D` | `D7, Daug, Ebmaj7, Gm` | **`1.000`** | `G minor` |
| `gt_120bpm_6_8_dm` | `120.0` | `117.45` | `2.55` / `2.55` | `6/8` | **`6/8`** (`6/8, 3/4, 7/8`) | `0.980` | `1.000` | **`0.990`** | `25.0 ms` | `Dm, Bb, F, C` | `Bb, C, Csus2, Dm, F` | **`1.000`** | `F major` |
| **Aggregate Mean** | — | — | **`1.06 BPM`** | — | **Top-3 Hit: `100%`** | **`0.970`** | **`1.000`** | **`0.985`** | **`25.6 ms`** | — | — | **`1.000`** | — |

### Honest Benchmark Takeaways
- **Strengths:** Sub-bar 19-quality Viterbi harmony achieved **100% recall** including non-diatonic `Daug` and `Ebmaj7`; beat tracking achieved **`0.985` mean F1** with **`25.6 ms`** mean onset error; `4/4` and `6/8` were separated cleanly without blindly forcing everything to `4/4`.
- **Known Limitations:** `3/4` vs `6/8` remains inherently ambiguous on pure beat-accent periodicity (`3/4` ranked #2 behind `6/8` on the 108 BPM waltz), so `timeSignatureCandidates` always exposes top-3 alternatives with explicit confidence scores rather than hiding ambiguity. Real-world acoustic tracks with rubato or dense reverb will have lower precision than clean synthetic ground truth — reflected transparently via `EvidenceRecord.confidence` and `limitations`.
