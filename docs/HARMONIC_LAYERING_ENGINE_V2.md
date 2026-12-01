# Harmonic Layering Engine V2 & Arrangement Intelligence V2

**Date:** 2026-12-01  
**Modules:** `engine/layer_first/context_v2.py`, `conflict.py`, `orchestrator.py`, `arrangement_v2.py`, `performers.py`

---

## 1. `SharedMusicalContextV2` (Section 5.2)

Before any new instrument layer is planned or rendered, `build_shared_musical_context()` inspects every active independent session in the DAW project and constructs a typed musical context with explicit provenance (`user_approved` | `analyzed` | `estimated` | `default`) and confidence scores:

1. **Timing Context:** `bpm`, `tempoMap`, `timeSignature`, `beatGridSec`, `barBoundariesBeats`, and live Drum groove extraction (`kickBeats`, `snareBeats`, `snareOffsetMs`, `swingRatio`).
2. **Harmonic Context:** `key`, `scale`, `chordTimeline`, `chordVoicings`, `bassMovement`, `harmonicTension`, and `borrowedChords`.
3. **Melodic & Space Context:** `signatureMotif` (extracted from leading motif bars), `leadPhrases`, `occupiedRegistersByRole` (`min/p25/median/p75/max` MIDI per active role), and **`availableSpaceWindows`** (exact `>= 0.75`-beat intervals on a 16th-note occupancy grid where Guitar/Lead/Vocal are resting!).
4. **Arrangement Context:** `totalBars`, `sections`, `instrumentActivityMatrix` (per-bar active/density state per role), `energyCurveByBar`, `densityByBar`, `approvedSessionIds`, and `lockedTrackIds`.

---

## 2. 12-Step Independent Layer Generation Pipeline (Section 5.3)

`create_independent_session()` executes deterministically:
1. Validate capability & role eligibility (blocking unsupported isolated vocals or strict unsupported articulations cleanly).
2. Assert target track editability (refusing direct timeline overwrite of `Locked` tracks unless creating an isolated candidate take).
3. Snapshot 9-axis protection fingerprints of every `Approved`/`Locked` track.
4. Build an explicit `EditingContract`.
5. Compute `SharedMusicalContextV2`.
6. Execute role-specific Performance Intelligence (`plan_drum_performance`, `plan_bass_performance`, `plan_guitar_performance`, or space-aware `plan_harmonic_layer_performance`).
7. Honor **Musical Restraint**: if adding an auxiliary harmonic layer (e.g., Keys/Synth) would saturate an already dense mix with zero breathing windows, return `applied=False` (`DO_NOT_ADD_LAYER`) instead of cluttering the arrangement.
8. Run `analyze_harmonic_conflicts()` against existing sessions.
9. Render immutable **Dry Performance Audio** + separate non-destructive **Processed FX Audio** (`48 kHz Stereo 24-bit`).
10. Run `audit_audio_integrity()` (zero clipping, zero unintended silence, glitch/phase/loudness-jump checks).
11. Persist assets, externalized `PerformancePlan` JSON, Take Lane metadata, and render **3-mode level-matched previews** (`Solo`, `In-Context`, `Before`).
12. Re-verify all 9-axis protection fingerprints before committing the new project revision.

---

## 3. Instrument Relationship Rules & Conflict Detection (Sections 5.4–5.5)

| Preceding Layer | Added Layer | Implemented Musical Coupling |
|---|---|---|
| Drums | Bass | Bass locks root attacks directly onto Drum `kickBeats` (`rhythmLockScore = 1.000` in Gate 02) while weaving passing tones, chromatic approaches, muted ghosts, and slides. |
| Drums + Bass | Rhythm / Lead Guitar | 6-string fretboard voicing solver (`<= 4`-fret hand span), downstroke/upstroke picking, intentional stop-time rests, and zero low-end bass clash. |
| Drums + Bass + Guitar | Keys / Synth | Register-separated rootless voice-leading (`targetCenter >= guitar_p75 + 5 semitones`) placed strictly inside Guitar's `availableSpaceWindows` (`registerSeparation = 12.0` semitones, `lowEndOverlap = 0.0` in Gate 05). |

`analyze_harmonic_conflicts()` distinguishes genre-appropriate rock/jazz extensions (`9th`, `11th`, `b7`) and brief passing/chromatic tones (`<= 0.55` beats) from sustained non-chord clashes (`>= 0.75` beats), low-end mud (`< MIDI 48`), register collisions (`< 3` semitones), poor kick-bass lock (`< 0.45`), and over-density (`> 5.5` notes/beat). Every report explicitly states that technical detection assists and never replaces human listening.

---

## 4. Selective Bar Regeneration, Arrangement V2 & Section Extension (Phases 07–08)

- **Selective Bar Regeneration (`regenerate_session_bars`):** Plans and renders ONLY `[start_bar..end_bar]`, splices into both dry & processed audio using 10 ms interior cosine crossfades so all audio outside `[start_bar..end_bar]` remains **bit-exact (`maxDiff = 0.00000000`)**, merges the `PerformancePlan`, and leaves all other tracks 9-axis identical.
- **Arrangement Variations (`build_arrangement_variations`):** Produces 4 musical variations (`Full Ensemble`, `Drums & Bass Pocket`, `Guitar Dropout B1–4 -> B5–8`, `Guitar Rest & Re-Entry Build`) purely from independent sessions and real composed rest/re-entry parts — zero whole-song regeneration and zero destructive slicing.
- **Section Extension (`extend_session_section`):** Appends newly composed Bars 9–16 clips per independent track (`developed_chorus_lift` drums, `developed_extension` bass, `developed_motif_extension` guitar with octave lift & climax bends, space-aware keys) while keeping Bars 1–8 clips and asset SHA-256 hashes **100% untouched**.
