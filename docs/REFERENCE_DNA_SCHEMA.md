# REFERENCE_DNA_SCHEMA.md

**Schema Version:** `1` (`engine/intelligence/schema.py`)  
**Last Updated:** 2026-11-30

## 1. Ingestion & Access Lifecycle (`IngestionState`)

Every registered reference carries an explicit `accessStatus` state and never skips directly to analysis without actual audio signal:

| State | Meaning |
|---|---|
| `LINK_REGISTERED` | External URL stored safely; metadata probe unavailable or skipped. |
| `METADATA_AVAILABLE` | Public metadata (title/author) fetched; **no audio signal yet** (analysis blocked). |
| `AUDIO_AVAILABLE` | Real, readable audio file verified locally on disk. |
| `AUDIO_UNAVAILABLE` | External audio could not be obtained via permitted unauthenticated paths; user prompted to upload WAV/MP3. |
| `ANALYSIS_RUNNING` | Sequential Deep Music Intelligence pipeline actively running. |
| `ANALYSIS_COMPLETED` | Complete `ReferenceDNA` persisted and cached. |
| `ANALYSIS_PARTIAL` | Optional sub-stage (e.g. stems or Basic Pitch) degraded or disabled; completed blocks marked honestly. |
| `ANALYSIS_FAILED` | Pipeline error recorded transparently without fabricating fallback DNA. |

## 2. Evidence & Confidence Model (`EvidenceRecord`)

Every major musical feature emits structured provenance:

- `status`: `MEASURED | MODEL_ESTIMATED | AI_INTERPRETED | USER_CONFIRMED | UNCERTAIN | UNSUPPORTED`
- `feature`: dotted feature identifier (e.g. `rhythm.tempo_and_beats`, `harmony.chords`, `embeddings.panns`)
- `model`: engine/algorithm identifier (e.g. `librosa.beat_track`, `viterbi_19quality_chord_tracker`, `panns_mobilenetv1_1024d`)
- `confidence`: numeric `0.0..1.0`
- `alternatives`: top competing candidates (e.g. half/double BPM, alternate meters, secondary keys, top-3 chords)
- `limitations`: explicit statement of uncertainty or acoustic limitation

## 3. Top-Level `ReferenceDNA` Structure

Persisted on `Project.references[i]["referenceDna"]` and exported to `analysis/reference_dna.json`:

```json
{
  "schemaVersion": 1,
  "referenceId": "ref_...",
  "createdAt": "ISO-8601 UTC",
  "source": {
    "type": "local_audio_file | youtube | youtube_music | direct_audio_url | project_audio | take | stem",
    "url": null,
    "provider": "authorized-local-reference",
    "title": "08_Musical_Bridge",
    "durationSec": 34.0,
    "audioRelativePath": "assets/references/...",
    "audioHash": "sha256...",
    "accessStatus": "ANALYSIS_COMPLETED"
  },
  "coverage": {
    "originalDurationSec": 34.0,
    "analyzedRanges": [{ "startSec": 0.0, "endSec": 34.0 }],
    "analyzedDurationSec": 34.0,
    "coveragePct": 100.0,
    "isFullTrack": true
  },
  "preprocessing": { "sampleRate": 48000, "channels": 2, "loudness": {}, "nanInfSamples": 0, "clippingSamples": 0, "signalHealthy": true },
  "stems": { "model": "htdemucs", "available": true, "stems": {}, "groupedOtherNotice": "..." },
  "identity": { "genreCandidates": [], "styleDescriptors": [], "mood": [], "musicalCharacter": "..." },
  "rhythm": { "globalBpm": 86.13, "tempoMap": [], "beatGridSec": [], "downbeatGridSec": [], "timeSignature": "4/4", "timeSignatureCandidates": [], "swingRatio": 0.517, "grooveFeel": "straight_driving" },
  "harmony": { "key": "D minor", "keyCandidates": [], "chordTimeline": [], "harmonicCharacter": {} },
  "melody": { "notes": [], "phrases": [], "motifs": [], "callAndResponse": [] },
  "performance": { "drums": {}, "guitar": {}, "piano": {}, "bass": {} },
  "instrumentation": [],
  "arrangement": { "sections": [], "transitions": [], "energyArc": {} },
  "sound": { "masterSoundProfile": {}, "mixProfile": {}, "spatialProfile": {}, "instrumentProfiles": [] },
  "vocalProfile": null,
  "relationships": [ "...10 musical relationship pair records..." ],
  "embeddingAssets": [ { "id": "emb_...", "relativePath": "assets/embeddings/...", "globalDim": 1024, "sectionEmbeddingCount": 3 } ],
  "evidence": [ "...EvidenceRecord list..." ],
  "analysisProvenance": [],
  "generationMappings": [ "...15 ReferenceMappingItem records..." ],
  "understandingReport": { "compactSummaryKo": "...", "sections12": {}, "semanticQA": {} }
}
```

## 4. 15 Reference Features & 4 Influence States

`REFERENCE_FEATURE_KEYS`:
`tempo`, `time_signature`, `chord_progression`, `harmonic_character`, `drum_groove`, `bass_movement`, `guitar_performance`, `piano_performance`, `melody_character`, `instrumentation`, `arrangement`, `energy_curve`, `sound_design`, `spatial_character`, `vocal_character`.

Influence states (`FeatureInfluenceState`):
- `LOCKED` — strict adherence requested (honestly downgraded to `UNSUPPORTED` if target engine cannot guarantee note-exact lock — **never silently converted to `REFERENCE`**).
- `REFERENCE` — strong conditioning via prompt, ABC score, or DAW FX.
- `FREE` — intentionally excluded from reference conditioning.
- `UNSUPPORTED` — engine cannot enforce the requested lock level; explicit Korean/English warning emitted.

## 5. Reference-to-Generation Provenance (`ReferenceMappingItem`)

Tracks every one of the 15 features through lifecycle stages:
`ANALYZED` → `MAPPED_TO_BRIEF` → `COMPILED_TO_YUE2` → `GENERATED` → `OBSERVED_IN_OUTPUT` (or `NOT_APPLIED` / `UNSUPPORTED`), ensuring transparent auditability from reference analysis to generated audio.
