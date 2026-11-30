# REFERENCE_GENERATION_POLICY.md

**Effective Policy:** Phase 05.5–05.6 Reference-Conditioned Production & Anti-Copy Policy  
**Last Updated:** 2026-11-30

## 1. Core Principles

1. **YuE2 First, Zero Silent Fallback:** Reference-conditioned music generation defaults to `yue2-native` (YuE2 Metal). If a user requests a feature lock that YuE2 cannot enforce note-for-note, the system **never** silently substitutes MIDI/FluidSynth SoundFonts and **never** silently downgrades `LOCKED` to `REFERENCE`.
2. **Evidence-Grounded Compilation (No Generic Artist+Genre Prompts):** Compiled YuE2 requests must synthesize actual measured and model-estimated attributes from `ReferenceDNA` — BPM, meter, key, chord progression, harmonic character/tension, detected guitar/piano/bass/drum playing styles, arrangement arc, and tonal/spatial character.
3. **Originality & Anti-Copy Protection:**
   - Default modes (`style_reference`, `structure_reference`, `groove_harmony_reference`, `reinterpretation`) **never** copy the reference track's transcribed melody verbatim into YuE2 ABC. Instead, `_build_inspired_original_abc()` generates a fresh chord-tone guide motif aligned to the reference's meter, key, harmonic tension, and section layout.
   - `authorized_reconstruction` is strictly opt-in for user-owned or authorized reference audio.
   - The 6-Axis Similarity Engine always evaluates `melodyAndOriginality` (`exactFileCopy`, `windowedChromaOverlap`, `originalityVerdict`) to flag unintended near-duplication.
4. **Resting-Voice Instrumental Hygiene:** Instrumental ABC scores compiled from `ReferenceDNA` MUST pass `check_resting_voice()` (`V:Vocal` strictly rests, allowed instrumental section markers `% intro`, `% instrumental`, `% interlude`, `% outro` only — never `% verse`/`% chorus`/`% bridge`) and omit unwanted instruments completely rather than writing negative instrument tokens (`"no violin"`).

## 2. Five Similarity Modes

| Mode | Goal | Melody Policy | Primary Conditioned Features |
|---|---|---|---|
| `style_reference` (default) | Capture genre/mood, harmonic color, groove feel, and production tone in a fresh original piece | **Fresh original motif only** | `tempo`, `harmonic_character`, `chord_progression`, `instrumentation`, `sound_design`, `spatial_character` |
| `structure_reference` | Mirror section arc, transition energy, and macro pacing with new musical material | **Fresh original motif only** | `arrangement`, `energy_curve`, `tempo`, `time_signature` |
| `groove_harmony_reference` | Align closely to BPM, meter, chord progression, and rhythmic pocket | **Fresh original motif only** | `tempo`, `time_signature`, `chord_progression`, `harmonic_character`, `drum_groove`, `bass_movement` |
| `reinterpretation` | Preserve harmonic backbone or mood while shifting ensemble/arrangement feel | **Fresh original motif only** | `chord_progression`, `harmonic_character`, `arrangement` |
| `authorized_reconstruction` | Editable MIDI/stem study or authorized reconstruction of user-owned material | Transcribed melody permitted with authorization | All available transcribed elements |

## 3. Honest 15-Feature Lock Matrix for `yue2-native`

- **Supports `LOCKED` (via official ABC score / request metadata):** `tempo`, `time_signature`, `chord_progression`, `arrangement`.
- **Supports `REFERENCE` only (requesting `LOCKED` returns `UNSUPPORTED` with explicit warning):** `harmonic_character`, `drum_groove`, `bass_movement`, `guitar_performance`, `piano_performance`, `melody_character`, `instrumentation`, `energy_curve`, `sound_design`, `spatial_character`, `vocal_character`.
- **Non-Destructive Studio FX Boundary:** When similarity comparison shows sound/spatial gaps only (e.g., spectral brightness or room tail delta) while musical performance is strong, recommend or apply DAW Studio FX (`parametric_eq`, `reverb`, `chorus`) with **zero YuE2 regeneration**.

## 4. Six-Axis Evaluation & Anti-Fabrication Policy

- Generated audio is evaluated independently across **6 axes**: `rhythm`, `harmony`, `melodyAndOriginality`, `arrangement`, `sound`, and `semantic` (real PANNs 1024-d neural embedding cosine + 24-d spectral/chroma cosine + AudioSet tag cosine).
- **No fabricated single overall percentage** (e.g. "95% similar") is ever emitted.
- **No infinite automatic regeneration loops:** `plan_analysis_driven_refinement()` always enforces `autoLoopBlocked: true` and returns a reviewable Phase 05.4 Continuity revision plan.
- **Subjective Authority:** Both `userListeningStatus` and **Gate 11 (Unseen User YouTube Reference)** remain **`UNVERIFIED`** until the user listens directly and provides real-world feedback.
