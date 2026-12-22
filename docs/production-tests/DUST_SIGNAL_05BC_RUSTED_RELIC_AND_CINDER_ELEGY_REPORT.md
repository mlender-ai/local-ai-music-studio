# DUST SIGNAL — Original Game Soundtrack 05B & 05C Production Report

**Tracks:**
- **OST 05B — *Rusted Relic*** (`5:51.34`, `71.78 BPM`, `A minor`) — Dark Acoustic Frontier & Weeping Desert Slide Noir Suite
- **OST 05C — *Cinder Elegy*** (`5:54.80`, `76.00 BPM`, `E minor`) — Dark Chamber-Gothic Bowed Solo Cello & Acoustic Frontier Elegy

**Date:** `2026-12-22`  
**Branch:** `feat/controllable-music-production-engine`  
**Subjective Approval Status:** **`AGENT_AUDITED_USER_UNVERIFIED`** (100% direct ear-audited across 10 full-bandwidth clips per track by agent; awaiting user listening approval before any upload/pack into `mlender-ai/dust-signal`).

---

## 01. Executive Summary & Three-Way Identity Separation (OST 05A vs 05B vs 05C)

Following user approval of all three *Diablo 1 — Tristram Village*-inspired Stage 1 dark acoustic candidates (`stage1_final3_manifest.json`) and completion of **OST 05A (*Ashen Outpost*, `5:58.99`, pushed at `ccc030e`)**, the user requested expanding the two remaining candidates into full ~6-minute game OST suites (`"나머지 후보 노래도 작곡해봐"`).

Both suites were constructed with **ZERO overlap crossfade seams** (`overlapCrossfadeSeams = 0` — every single act transition is a 100% sample-exact native Apple Metal `yue-edit` `score_contrastive` continuation with `protected_pcm_exact = True`!), **0.000 BPM drift**, **0% human vocals** verified by direct ear-audit across all acts, unified **`-15.0 LUFS-I` / `TP <= -1.5 dBTP` / `48 kHz 24-bit Stereo`** mastering, click-free WAV & Vorbis OGG Gameplay Loops (`initial_padding = 0`, `LOOPSTART/LOOPLENGTH`), and 4 honestly labeled CPU `htdemucs_6s` 48 kHz separated stems.

| Track | Key / Pulse | Master Length | Loop Length | Musical Identity | Native Joins (`yue-edit`) | Loop Seam (WAV / Decoded OGG) |
|---|---|---|---|---|---|---|
| **05A — *Ashen Outpost*** *(prior)* | `D# minor` / `76.00 BPM` | `5:58.99` | `5:52.05` | Drumless gothic 12-string, cello, mandolin tremolo, breathy wooden flute & desert slide | 2 phase-locked + 3 native | `0.196` / `0.204` |
| **05B — *Rusted Relic*** | `A minor` / `71.78 BPM` | `5:51.34` | `5:45.79` | Stark acoustic → ghost slide → half-time desert noir groove → bare acoustic canyon breakdowns → soaring *Gilmour*-style weeping lead solo → natural EOS ringing `Am` chord | **4 native (`0` overlap seams)** (`3.453, 1.649, 0.043, 0.947`) | **`0.032` / `0.030`** |
| **05C — *Cinder Elegy*** | `E minor` / `76.00 BPM` | `5:54.80` | `5:45.80` | Lone cavernous cello & desert wind → sanctuary cello/guitar duet → crystalline solo classical/steel acoustic nocturne → deep string swell → tragic symphonic violin+cello climax → lone cello & cathedral tail | **4 native (`0` overlap seams)** (`0.528, 0.787, 0.751, 0.118`) | **`0.237` / `0.236`** |

---

## 02. Track 05B — *Rusted Relic* (`5:51.34`, `71.78 BPM`, `A minor`)

### 2.1 Five-Act Native Continuation Lineage (Zero Overlap Seams)

Anchored bit-exact on user-liked Stage 1 Candidate B (`ost05_s1_E5_rusted_relic_acoustic_tremolo_Dm_cfg150_s11005`, `71.78 BPM`, `A minor`, `vocals=-71.15 dB`):

1. **Act I (`0:00–0:58.56`, `ost05_s1_E5` bit-exact, `RMS = -25.38 dB`):** Stark solitary `A minor` fingerpicked acoustic guitar (`0:00–0:20`) → ghostly weeping desert slide (`0:20–0:36`) → hypnotic muted dark acoustic ostinato (`0:37–0:58.56`).
2. **Act II (`0:58.56–2:27.52`, Hop 1 Winner `ost05B_h1_2_noir_acoustic_pulse_ctx280_cfg200_s12102`, `START_FRAME=1464`, `vocals=-84.06 dB`, `RMS = -17.00 dB`):** Weeping blues-noir desert slide over dark acoustic ostinato → massive half-time noir frontier drums (`1:40`) → searing overdriven desert slide climax (`2:06–2:28`).
3. **Act III (`2:27.52–3:49.60`, Hop 2 Winner `ost05B_h2_1_midnight_canyon_acoustic_ctx160_cfg205_s12201`, `START_FRAME=3688`, `vocals=-76.82 dB`, `RMS = -15.45 dB`):** Blues-noir slide resolution → **two breathtaking drumless bare solo `A minor` acoustic guitar canyon breakdowns** (`2:57`, `3:23`) → deep yearning bent desert guitar lead rebuilding into Act IV.
4. **Act IV (`3:49.60–5:11.96`, Hop 3B Winner `ost05B_h3b_1_soaring_lead_climax_ctx340_cfg205_s12311`, `START_FRAME=5740`, `vocals=-62.69 dB`, `RMS = -14.56 dB`):** Continuous soaring smoky *David Gilmour / Space-Western Noir* weeping lead guitar climax over prowling dark bass and half-time nocturnal groove.
5. **Act V (`5:11.96–5:51.34`, Hop 4 Winner `ost05B_h4_1_rusted_solo_acoustic_3p6sctx_cfg215_s12401`, `START_FRAME=7799`, `vocals=-86.19 dB`, `endedNat=True`, `RMS = -17.30 dB`):** Bittersweet twilight slide farewell → drums & bass drop completely away at `5:44`, leaving **one solitary ringing `A minor` acoustic guitar chord** decaying naturally (`<|music_end|>`) into dark desert silence (mirroring `E5 @ 0:00`).

### 2.2 Honest Failure Diagnosis & Policy 07 Engineering Fixes (Track 05B)

- **Hop 3 Round 1 Vocal & Rap Intrusion (`B_H3_1 @ 252s` Spanish singing; `B_H3_2 @ 261s` rap — REJECTED):**
  - *Root Cause:* Anchoring at `START_FRAME = 5964` (`238.56s`) sat inside `B_H2_1`'s bare sparse solo-guitar verse pocket (`232–239s`), leaving an empty melodic foreground slot that triggered YuE2's singing/rap prior.
  - *Fix (`dust_signal_05B_hop3b_active_lead_climax.py`):* Shifted `START_FRAME` `8.96s` earlier to `5740` (`229.60s`) inside active weeping lead guitar (`ar_ctx=340`) and reinforced `NEGATIVE_STYLE` (`rap, rapper, hip hop, Spanish vocals`). Result: `B_H3B_1` achieved `vocals = -62.69 dB`, `zeroVoc = True`, continuous soaring Gilmour-style lead climax.
- **Hop 4 Raw `AI=FAIL` Trailing Dead Silence (FIXED):**
  - `B_H4_1` ended naturally via `<|music_end|>` leaving 8s of trailing silence (`5:50–5:57.4`). Trimming cleanly `0.80s` past the final `-56 dBFS` acoustic chord ring-out (`5:50.14`) + silky `2.0s` noise-floor taper + `1.2s` clean tail passed `AudioIntegrity = PASS` cleanly (`5:51.34`).

### 2.3 Track 05B Verified Deliverables & Checksums

Directory: `outputs/exports/DUST_SIGNAL_05_Theme05/Track05B_FINAL_DELIVERABLES/` (audit JSON: `docs/production-tests/dust_signal_05_data/dust_signal_05B_rusted_relic_audit.json`)

- **Master WAV:** `DUST_SIGNAL_05B_Rusted_Relic_Master.wav` — `5:51.34` (`351.339s`), `48 kHz / 24-bit Stereo`, `96.50 MiB`, **`I = -15.0 LUFS-I`**, `LRA = 11.2 LU`, **`TP = -3.2 dBTP`**, `AI = PASS`, full-track Demucs `vocals = -63.23 dB`.
  - SHA256: `fa92851c2dbca660c9c3b4b2463b885e58ddd4f1cfbf7e25e997ec979126c268`
- **Gameplay Loop WAV:** `DUST_SIGNAL_05B_Rusted_Relic_Loop.wav` — `5:45.79` (`16,597,856` samples), `94.97 MiB`, `I = -15.0 LUFS-I`, `TP = -3.2 dBTP`, `3.80s` trough-snapped tail fold + `18ms` symmetric edge cosine taper, **`loop_seam_wav deltaRatio = 0.032` (`clickFree = True`)**.
  - SHA256: `640dfca751665f03af53d58ca0a228a39d44ebc7ced8149b5bf679fdbd21d094`
- **Gameplay Loop OGG:** `DUST_SIGNAL_05B_Rusted_Relic_Loop.ogg` — `6.07 MiB`, `48 kHz Stereo Vorbis` `147.2 kbps`, `initialPadding = 0`, `LOOPSTART=0`, `LOOPLENGTH=16597856`, `I = -15.0 LUFS-I`, `TP = -3.0 dBTP`, **`loop_seam_ogg_decoded deltaRatio = 0.030` (`clickFree = True`)**.
  - SHA256: `09d84275395def19cd70bfd052674f81e6e6a6436cc4e1f12b2ba00466371729`
- **Honestly Labeled 48 kHz Separated Stems (`stems_demucs_separated/`, `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`):**
  - `DUST_SIGNAL_05B_Stem_AcousticAndDesertSlideGuitars_DemucsSeparated.wav` (`-24.06 dB`)
  - `DUST_SIGNAL_05B_Stem_DeepNoirBass_DemucsSeparated.wav` (`-18.42 dB`)
  - `DUST_SIGNAL_05B_Stem_HalfTimeNoirDrums_DemucsSeparated.wav` (`-27.53 dB`)
  - `DUST_SIGNAL_05B_Stem_DarkStringsAndDesertAtmosphere_DemucsSeparated.wav` (`-31.01 dB`)
- **Direct 10-Clip Ear Audit (`dust_signal_05B_final/final_01..10.mp3`):** **10/10 PASS** — verified every act transition, both bare acoustic canyon breakdowns, Gilmour-style soaring climax solo, natural EOS final ringing `Am` chord, and both WAV & decoded OGG loop wraps (`0` clicks, `0` vocals, `0` harshness).

---

## 03. Track 05C — *Cinder Elegy* (`5:54.80`, `76.00 BPM`, `E minor`)

### 3.1 Five-Act Native Continuation Lineage (Zero Overlap Seams)

Anchored bit-exact on user-liked Stage 1 Candidate C (`ost05_s1_E1_ashen_outpost_12string_Am_cfg150_s11001`, `76.00 BPM`, `E minor`, `59.999s`):

1. **Act I (`0:00–0:57.76`, `ost05_s1_E1` bit-exact, `RMS = -19.34 dB`):** Lone cavernous desert wind & deep weeping solo bowed cello lament (`0:00–0:38`) → warm intimate `E minor` fingerpicked acoustic guitar enters (`0:38–0:57.76`) forming a haunting dark chamber duet.
2. **Act II (`0:57.76–2:19.92`, Hop 1 Winner `ost05C_h1_2_sanctuary_elegy_ctx280_cfg205_s13102`, `START_FRAME=1444`, `drums=-71.21 dB`, `RMS = -16.96 dB`):** Haunting dark sanctuary solo bowed cello & warm fingerpicked `E minor` acoustic guitar elegy → deep mournful low-register cello B-section variation → soaring upper-register weeping cello reprise (100% drumless, 0% human vocals).
3. **Act III (`2:19.92–3:38.84`, Hop 2B Winner `ost05C_h2b_2_twilight_chamber_duet_ctx320_cfg220_s13212`, `START_FRAME=3498`, `drums=-70.76 dB`, `RMS = -17.10 dB`):** Heartbreaking high weeping cello lament → strips delicately into a **sparkling crystalline solo classical/steel-string `E minor` fingerpicked acoustic guitar nocturne** (`2:54–3:21`) → deep breathing bowed cello & contrabass orchestral swells surge back beneath the guitar (`3:21–3:39`), building straight into Act IV.
4. **Act IV (`3:38.84–5:05.60`, Hop 3 Winner `ost05C_h3_2_soaring_gothic_strings_ctx300_cfg220_s13302`, `START_FRAME=5471`, `vocals=-68.94 dB`, `RMS = -16.67 dB`):** Monumental heartbreaking weeping violin + cello symphonic chamber climax → heroic dual acoustic guitar counter-melody lifted by a subtle warm organic low heartbeat pulse (`drums=-25.32 dB`, zero rock/trap drum kit) → grand tragic symphonic reprise → strips gracefully down to delicate solo `E minor` fingerpicked acoustic guitar (`5:01–5:05.60`).
5. **Act V (`5:05.60–5:54.80`, Hop 4 Winner `ost05C_h4_1_lone_cello_dust_epilogue_ctx200_cfg215_s13401`, `START_FRAME=7640`, `drums=-85.37 dB`, `vocals=-81.08 dB`, `RMS = -18.02 dB`):** Tender weeping solo bowed cello & `E minor` acoustic guitar eulogy → deep cavernous low contrabass pedal drone mirroring `E1 @ 0:00` → peaceful bittersweet solo cello farewell dissolving naturally into a warm `2.6s` dark cathedral hall reverb tail.

### 3.2 Honest Failure Diagnosis & Policy 07 Engineering Fixes (Track 05C)

- **Hop 1 Candidate `C_H1_1` Trill Loop (REJECTED via Direct Ear Audit):** Clean join and zero vocals, but cello entered a 36-second 2-note oscillating trill loop (`81–117s`). Rejected in favor of `C_H1_2` (soaring evolving sanctuary elegy, zero loop traps, `drums = -71.21 dB`).
- **Hop 2 Round 1 Silence Dropout & Vocal Drift (`C_H2_1` `AI=FAIL` silence breaks & synth shift; `C_H2_2` flamenco beat + male vocals *"all the way home"* at `224s` — BOTH REJECTED):**
  - *Root Cause:* Anchoring at `START_FRAME = 3655` (`146.20s`, descending cadence `-19 dB`) + prompting a sparse drop to solo guitar created an empty melodic slot that invited silence cuts (`C_H2_1`) or pop/vocal priors (`C_H2_2`).
  - *Fix (`dust_signal_05C_hop2b_chamber_nocturne.py`):* Moved `START_FRAME` earlier to `3498` (`139.92s`, exact 26-bar beat inside active weeping cello + guitar, `ar_ctx = 320`, `cfg = 2.20`, reinforced `NEGATIVE_STYLE_H2B`). Result: `C_H2B_2` delivered `BPM = 76.00`, `drums = -70.76 dB`, `AI = PASS`, 0% human vocals, and the suite's signature crystalline solo acoustic nocturne → deep string swell arc.
- **Hop 4 Candidate `C_H4_2` Male Humming (REJECTED via Direct Ear Audit):** Caught faint male humming (`0:13`, `0:27`, `0:40`) despite low Demucs scores; selected `C_H4_1` (`drums = -85.37 dB`, `vocals = -81.08 dB`, pure solo cello & acoustic guitar eulogy).
- **Demucs Bowed Cello Formant Disclosure:** On pure solo bowed cello tracks, CPU `htdemucs_6s` routes expressive solo cello harmonics across both `other` (`-24.60 dB`) and `vocals` (`-25.13 dB`) bins in Acts I–III (dropping to `-68.94 dB` in Act IV & `-81.08 dB` in Act V). Direct ear audit verified **0% human singing across all 5 acts**, and the exported `SoloCelloAndChamberStrings_DemucsSeparated.wav` stem cleanly recombines `other + vocals + piano` so the 4-stem set preserves 100% of the solo cello energy.

### 3.3 Track 05C Verified Deliverables & Checksums

Directory: `outputs/exports/DUST_SIGNAL_05_Theme05/Track05C_FINAL_DELIVERABLES/` (audit JSON: `docs/production-tests/dust_signal_05_data/dust_signal_05C_cinder_elegy_audit.json`)

- **Master WAV:** `DUST_SIGNAL_05C_Cinder_Elegy_Master.wav` — `5:54.80` (`354.799s`), `48 kHz / 24-bit Stereo`, `97.45 MiB`, **`I = -15.0 LUFS-I`**, `LRA = 7.2 LU`, **`TP = -3.1 dBTP`**, `AI = PASS`.
  - SHA256: `6201ee4da071d4da4af031d71dd7bb66edb203f59fdcdebb8379a7b22dd5b56e`
- **Gameplay Loop WAV:** `DUST_SIGNAL_05C_Cinder_Elegy_Loop.wav` — `5:45.80` (`16,598,336` samples), `94.98 MiB`, `I = -14.9 LUFS-I`, `TP = -3.4 dBTP`, `4.40s` trough-snapped solo cello tail fold + `18ms` symmetric edge cosine taper, **`loop_seam_wav deltaRatio = 0.237` (`clickFree = True`)**.
  - SHA256: `1c6e62b5179bc8a9e14f6f878bc9933a71c6ae833f3297fefce5aa09a7186ba2`
- **Gameplay Loop OGG:** `DUST_SIGNAL_05C_Cinder_Elegy_Loop.ogg` — `5.89 MiB`, `48 kHz Stereo Vorbis` `143.0 kbps`, `initialPadding = 0`, `LOOPSTART=0`, `LOOPLENGTH=16598336`, `I = -14.9 LUFS-I`, `TP = -3.4 dBTP`, **`loop_seam_ogg_decoded deltaRatio = 0.236` (`clickFree = True`)**.
  - SHA256: `ce39bfc1b40a4f3f8067a724dc27bb6771f3a5d4afbe40e68252a502ead5d133`
- **Honestly Labeled 48 kHz Separated Stems (`stems_demucs_separated/`, `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`):**
  - `DUST_SIGNAL_05C_Stem_AcousticAndTwelveStringGuitars_DemucsSeparated.wav` (`-21.93 dB`)
  - `DUST_SIGNAL_05C_Stem_SoloCelloAndChamberStrings_DemucsSeparated.wav` (`-21.55 dB`, `other + vocals + piano` solo-cello-complete sum)
  - `DUST_SIGNAL_05C_Stem_DeepContrabassAndLowCello_DemucsSeparated.wav` (`-25.48 dB`)
  - `DUST_SIGNAL_05C_Stem_ClimaxHeartbeatPercussion_DemucsSeparated.wav` (`-34.37 dB`)
- **Direct 10-Clip Ear Audit (`dust_signal_05C_final/final_01..10.mp3`):** **10/10 PASS** — verified all 4 native joins (`<= 0.787`), crystalline solo acoustic nocturne, deep string swell, soaring violin+cello climax, cathedral reverb tail decay, and completely seamless solo-cello-to-solo-cello WAV & decoded OGG loop wraps (`0` clicks, `0` human vocals, `0` harshness).

---

## 04. Reproducible Scripts & Audit Artifacts

- **Track 05B Scripts:** `scripts/production/dust_signal_05B_{hop1_desert_slide_groove,hop2_canyon_breakdown,hop3_desert_climax,hop3b_active_lead_climax,hop4_rusted_epilogue,assemble_master_loop_stems}.py`
- **Track 05C Scripts:** `scripts/production/dust_signal_05C_{hop1_chamber_duet,hop2_acoustic_reflection,hop2b_chamber_nocturne,hop3_tragic_chamber_climax,hop4_cinder_cello_epilogue,assemble_master_loop_stems}.py`
- **Audit JSONs:** `docs/production-tests/dust_signal_05_data/{track05B_*,dust_signal_05B_rusted_relic_audit,track05C_*,dust_signal_05C_cinder_elegy_audit}.json`
- **Game Repo Status (`mlender-ai/dust-signal`):** Untouched (`main @ 250b3a7`, Tracks 01–06) pending user listening & approval of OST 05A / 05B / 05C.
