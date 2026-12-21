# DUST SIGNAL — Original Game Soundtrack 05A: *Ashen Outpost* (6-Minute Dark Gothic Acoustic Suite)

**Date:** 2026-12-21  
**Branch:** `feat/controllable-music-production-engine`  
**Status:** `AGENT_AUDITED_USER_UNVERIFIED` (10 full-bandwidth clips covering `0:00–5:59` + WAV & decoded OGG loop seams directly ear-audited `PASS`; awaiting user listening approval before any game-repo push)

---

## 1. Reference Analysis & Creative Adaptation (*Diablo 1 — Tristram Village*)

- **Reference Track:** *Diablo 1 - Tristram Village music HD* (`https://www.youtube.com/watch?v=AnMR6SOBa9k`, `288.891s` / `4:48.9`), directly downloaded, measured (`dust_signal_05_data/ref_tristram_measured.json`), and 100% ear-audited across 6 overlapping slices (`dust_signal_05_data/ref_tristram_analysis.json`).
- **Measured Principles Adopted (100% Original Composition — ZERO Melody/Chord/Audio Copy):**
  - Acoustic 12-string / steel-string fingerpicked guitar as primary lead (`ref guitar = -19.85 dB` → our `Ashen Outpost guitar = -20.54 dB`).
  - Drumless / ultra-sparse organic atmosphere (`ref drums = -53.55 dB` → our `Ashen Outpost drums = -39.87 dB`, zero modern rock/EDM drum kit).
  - Unhurried half-time breathing pulse (`~76 BPM`, raw double-time `152.0 BPM`, **`0.000 BPM` drift across all 5 acts**).
  - Dark chromatic/modal open-string tension (`D# minor`) with organic escalation via solo cello, plucked mandolin tremolo, breathy wooden flute, desert slide cries, and gothic chamber swells, resolving back to lone dark acoustic guitar.

---

## 2. Stage 1 Selection & 5-Act 6-Minute Sequential Lineage

The user loved all three 60-second Stage 1 candidates (`Candidate A: Ashen Outpost`, `Candidate B: Rusted Relic`, `Candidate C: Cinder Elegy`) and selected **Candidate A (`ost05_s1_E4_tristram_soul_12string_Am_cfg150_s11004`)** first for a **6-minute full-track expansion**.

Because Hop 2 → Hop 3 → Hop 4B → Hop 4C were all executed as **sample-exact native Apple Metal `yue-edit` continuations (`protected_pcm_exact = True`)**, the entire 6-minute track contains **ONLY 2 phase-locked overlap crossfades** (`49.167s` and `124.001s`):

| Act | Song Window | Source Run ID | Role & Musical Highlights | Direct Ear-Audit |
|---|---|---|---|---|
| **Act I** | `0:00 – 0:49` | `ost05_s1_E4_tristram_soul_12string_Am_cfg150_s11004` | User-selected pure raw shimmering 12-string/steel acoustic fingerpicking (`D# minor`, `76.0 BPM`, real fret-slide harmonics, `drums=-67.5 dB`, `vocals=-75.9 dB`) | PASS |
| **Act II** | `0:49 – 2:04` | `ost05A_h1_2_layered_12string_void_cfg152_s11102` | Phase-locked `Seam #1` (`49.167s`, `cc=0.8741`, `deltaRatio=0.478`) → achingly sorrowful bowed solo cello entering over E4's dark shimmering 12-string arpeggios (`drums=-77.6 dB`, 0% vocals) | PASS |
| **Act III** | `2:04 – 3:08` | `ost05A_h2_1_woodwind_mandolin_tremolo_cfg155_s11201` (`0..75.80s` bit-exact) | Phase-locked `Seam #2` (`124.001s`, `cc=0.8974`, `deltaRatio=0.688`) → crystalline rapid plucked mandolin/acoustic tremolo (`~2:15–2:40`) → mournful breathy solo wooden flute lament (`~2:41–3:08`, cut strictly pre-77s strings/pre-102s vocal) | PASS |
| **Act IV** | `3:08 – 4:49` | `ost05A_h3_1_gothic_12string_chamber_climax_ctx320_cfg190_s11301` (`75.80..176.48s` bit-exact) | Native Metal `yue-edit` `score_contrastive` join (`188.293s`, `deltaRatio=0.298`) → rapid woodwind/plucked frenzy → virtuosic 12-string/mandolin tremolo → ghostly weeping desert slide → soaring dark chamber horn/woodwind climax (`0% vocals`, `0% rock/EDM drums`, `0.000 BPM` drift) | PASS |
| **Act V** | `4:49 – 5:59` | `ost05A_h4b_2` (`176.48..193.00s` bit-exact) → `ost05A_h4c_2_cello_12string_bookend_13sctx_cfg205_s11602` (`193.00..245.00s`) | Native Metal `yue-edit` joins (`288.974s` `0.321`, `305.494s` `0.240`) → dual weeping solo cello & acoustic guitar release → lone shimmering dark `D# minor` acoustic guitar return mirroring `0:00` → one final solo cello farewell → lone acoustic guitar fading cleanly into desert silence (`drums=-38.8 dB`, `piano=-83.6 dB`, 0% vocals) | PASS |

---

## 3. Rejected Takes & Root-Cause Fixes (Phase 08 Failure Discipline)

- **`H1_1`:** Kept clean E4 tone, but solo guitar inertia looped `~85s` before cello entered (`1:40`) → selected `H1_2` where solo cello enters organically at `~1:02`.
- **`H2_2`:** Leaked male folk singing at `0:58` → rejected; kept `H2_1[0..75.80s]` strictly before `77s` strings / `102s` vocal.
- **`H3_2`:** Shifted into an upbeat trap beat at `2:45` → rejected immediately; `H3_1` won decisively.
- **`H4_1`, `H4_2`, `H4B_1`, `H4B_2 (>195s)`, `H4C_1`:**
  - `H4_1` & `H4_2` anchored at `178.88s` included the `177.2s` high whistle slide, triggering singing (`H4_1`) and a glockenspiel/music-box loop (`H4_2`).
  - `H4B_1` & `H4B_2` proved empirically that `lyrics="[instrumental]\n\n[outro]\n"` on an acoustic guitar track triggers YuE2's folk-outro singing prior at `+18..21s`, while `H4B_2[176.48..193.00s]` gave 16.5s of spotless cello+guitar release (`192–193s`: `drums=-92.0 dB`, `vocals=-91.1 dB`).
  - Moving anchor to `193.00s` (`START_FRAME=4825`) and removing `[outro]` (`lyrics="[instrumental]\n\n[instrumental]\n"`) with `ar_context_limit=325` produced `H4C_2` (100% zero vocals, zero bells, zero drums, lone acoustic bookend mirroring `0:00`).
- **Decoded OGG Loop Boundary Fix:** Initial OGG export flagged `deltaRatio = 8.185` on Vorbis MDCT frame wrap; snapping loop cut to the quietest inter-pluck trough (`352.452s`) plus symmetric `18ms` edge cosine micro-taper dropped decoded OGG loop seam `deltaRatio` from `8.185` to **`0.204`** (`WAV = 0.196`).

---

## 4. Final Deliverables (`outputs/exports/DUST_SIGNAL_05_Theme05/Track05A_FINAL_DELIVERABLES/`)

| Artifact | Format & Specs | Loudness / Peak | Integrity & Seam Audit | SHA-256 (prefix) |
|---|---|---|---|---|
| `DUST_SIGNAL_05A_Ashen_Outpost_Master.wav` | `48 kHz / 24-bit Stereo WAV`, **`5:58.99`** (`358.992s`, `98.60 MiB`) | **`-15.0 LUFS-I`**, `LRA 8.7 LU`, **`-3.1 dBTP`** | `AudioIntegrity = PASS`; all 5 seams/joins `0.240–0.688` `clickFree=True` | `9da9c55afcd0...` |
| `DUST_SIGNAL_05A_Ashen_Outpost_Loop.wav` | `48 kHz / 24-bit Stereo WAV`, **`5:52.05`** (`16,898,499` samples, `96.69 MiB`, `4.80s` tail fold) | **`-15.0 LUFS-I`**, `LRA 8.6 LU`, **`-2.6 dBTP`** | `loop_seam_wav deltaRatio = 0.196` (`clickFree=True`) | `8865ac555684...` |
| `DUST_SIGNAL_05A_Ashen_Outpost_Loop.ogg` | `48 kHz Stereo OGG Vorbis` (`5.64 MiB`, `134.3 kbps` VBR, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=16898499`) | **`-15.0 LUFS-I`**, `LRA 8.6 LU`, **`-2.7 dBTP`** | `loop_seam_ogg_decoded deltaRatio = 0.204` (`clickFree=True`) | `7d35b8baa875...` |
| `stems_demucs_separated/` (4 stems) | `48 kHz / 24-bit Stereo WAV` (`98.60 MiB` each): `12StringAndPluckedGuitars`, `LowBassAndDesertDrone`, `CelloFluteAndChamberStrings`, `SubtleOrganicPercussionResidual` | Raw Demucs 6-stem RMS: `guitar -20.54`, `bass -25.70`, `other -25.83`, `vocals(cello/flute) -25.54`, `drums -39.87`, `piano -45.23 dB` | Honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK` | — |

- **10-Clip Direct Ear-Audit (`dust_signal_05A_final/final_01..10_*.mp3`):** All 8 full-song overlapping slices (`0:00–5:59`) plus WAV and decoded OGG 16-second loop boundary proofs directly listened to and verified **100% PASS** (0% human vocals, zero modern drum kit, zero audible seam/loop clicks).
