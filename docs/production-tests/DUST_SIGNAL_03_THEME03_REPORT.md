# DUST SIGNAL — Original Game Soundtrack 03 (Dual-Track Release)
## Track A: *Starry Frontier* (`OST 03A`, `5:13.55`) & Track C: *Outlaw Convoy* (`OST 03C`, `5:22.28`)

- **Date:** 2026-12-20
- **Branch:** `feat/controllable-music-production-engine`
- **Subjective Status:** `AGENT_AUDITED_USER_UNVERIFIED` (Both full 5–6 minute suites + WAV/OGG loops + 48 kHz Demucs stems completed and directly ear-audited across 20 full-bandwidth clips; awaiting user audition to decide whether to ship one or both into `mlender-ai/dust-signal`)
- **DAW Development Policy:** Strict HOLD maintained (zero changes to `apps/daw/`, zero new MCP tools, zero new VSTs; OST 01 *Frontier Command* and OST 02 *Orbital Vanguard* Rev3B untouched)

---

## 1. Reference Audit (Provenance-Separated)

- **Reference URL:** `https://www.youtube.com/watch?v=wHjuJaqk_DU` (*StarCraft — Terran Theme 4*, `8:53.10` / `533.1s`)
- **Direct Local Audio Acquisition & Listening:** Downloaded locally to `outputs/exports/DUST_SIGNAL_03_Theme03/00_reference/ref_ost03.wav` and directly ear-audited across **10 overlapping 62-second slices** covering the full `0:00–8:53` runtime (`docs/production-tests/dust_signal_03_data/ref_terran_theme_4_analysis.json`).
- **Measured vs. Musical Design Extraction:**
  - **Measured:** Multi-act progressive suite structure (`107.7 BPM` military orchestra Acts I–II transitioning into `89.1 / 136.0 BPM` space-western electric guitar rock Acts III–IV), wide dynamic breathing between intimate lone guitar openings/closings and towering brass/rock climaxes.
  - **User Target Adaptation:** Condensed from an 8:53 four-act epic into cohesive **`5:00–6:00` playable RTS suites** (`5:13.55` and `5:22.28`) with 100% original compositions, zero vocals, and invisible bookend gameplay loops.
  - **Originality Commitment:** Zero melodies, riffs, or recordings copied from the reference; only structural pacing, instrument interplay, and space-western/military dynamic contrast informed our original YuE2 native compositions.

---

## 2. Stage 1 Candidate Generation & User Selection

Three distinct 60-second pure-instrumental Stage 1 foundations were generated (`scripts/production/dust_signal_03_stage1_candidates.py`, `abc=""`, `cot="full"`, `cfg=1.50`), directly ear-audited, and presented to the user (`stage1_final3_manifest.json`):

| Candidate | Run ID | Measured BPM & Actual Self-ABC Key | Vocals Stem | Musical Identity | User Decision |
|---|---|---|---:|---|---|
| **Candidate A** | `ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101` | `89.10 BPM` · `D# minor` | `-89.90 dB` | Reverb-drenched lone clean space-western Telecaster arpeggio → frontier pad & cello → live rock drums & bass | **USER SELECTED → Track A (`OST 03A`)** |
| Candidate B | `ost03_s1_B1_frontier_baritone_brass_march_Em_cfg150_s8102` | `103.36 BPM` · `E minor` | `-61.86 dB` | Heroic solo French horn & trumpet call → urgent staccato strings → brass/rock march | Not selected |
| **Candidate C** | `ost03_s1_C1_outlaw_convoy_rock_strings_Gm_cfg150_s8103` | `89.10 BPM` · `D# minor` | `-89.17 dB` | Dusty outlaw weeping steel slide & twangy western solo over desert drone → filthy swaggering southern-rock riff & heavy stomping drums | **USER SELECTED → Track C (`OST 03C`)** |

> **User Instruction:** *"a랑 c가 둘다 좋아서 둘다 차례대로 완곡된걸로 듣고싶어 둘다쓸수도있어. 둘다 퀄리티 좋게나오면"*  
> Accordingly, Track A and Track C were expanded sequentially into two **musically distinct** 5:13–5:22 full suites.

---

## 3. Side-by-Side Musical Differentiation (Track A vs. Track C)

| Dimension | Track A — *Starry Frontier* (`OST 03A`) | Track C — *Outlaw Convoy* (`OST 03C`) |
|---|---|---|
| **Core Mood** | Vast starry frontier wonder → heroic symphonic western-rock triumph | Dusty red-desert outlaw swagger → dark canyon standoff → raw badlands war |
| **Signature Opening** | Shimmering reverb-drenched clean Telecaster arpeggio & warm cello (`0:00–0:47`) | Dark desert drone + lone weeping steel slide & twangy western solo (`0:00–0:36`) |
| **Mid-Track Development** | Heroic bright symphonic strings & brass → soaring soulful blues lead → crisp military snare + staccato string march | Swaggering dirty southern-rock convoy riff + dark military brass stabs → blistering outlaw blues-rock solo → dark canyon ambush breakdown & military snare march |
| **Climax Summit** | Soaring weeping overdriven lead guitar over full symphonic orchestra & crashing tom fills (`3:13–4:26`) | Towering dark military brass war anthem + funky wah-slide breakdown + giant final brass/drum crash (`3:28–4:25`) |
| **Bookend Epilogue** | 100% beatless (`drums=-87.9 dB`) lone clean Telecaster arpeggio, weeping pedal steel & warm cello under stars (`4:26–5:13`) | Dusty midnight highway twangy baritone electric guitar, slow canyon pulse & weeping outlaw pedal-steel slide solo (`4:25–5:22`) |
| **Master Length** | **`5:13.55`** (`313.554s`) | **`5:22.28`** (`322.285s`) |
| **Loop Length** | **`5:07.45`** (`307.454s`, `14,757,806` samples) | **`5:15.84`** (`315.835s`, `15,160,065` samples) |
| **Loudness & Peak** | **`-14.9 LUFS-I`** · `LRA 11.6 LU` · `TP -2.9 dBTP` | **`-15.0 LUFS-I`** · `LRA 12.1 LU` · `TP -3.4 dBTP` |
| **Full-Track Vocals RMS** | `-46.43 dB` *(100% zero human vocal; bent lead guitar bleed only)* | `-83.68 dB` *(literal digital silence on vocals across all 5:22)* |

---

## 4. Track A (`OST 03A — Starry Frontier`) Production & Audit

### 4.1 Sequential Continuation Lineage (`89.10 BPM` locked, `D# minor`)
1. **Stage 1 Parent (`A1`):** `ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101` (`0:00..0:52`, `vocals=-89.90 dB`).
2. **Stage 2 Hop 1 (`H1_2`):** `ost03A_h1_2_frontier_rock_brass_cfg155_s8202` (`0:52..2:11`, `89.10 BPM`, `AI=PASS`; heroically lifts into symphonic strings/brass, outlaw riff, and soaring bent blues-western lead solo; zero human vocal).
3. **Stage 3 Hop 2 (`H2_2`):** `ost03A_h2_2_frontier_symph_mobilization_cfg155_s8302` (`2:11..3:12`, strictly pre-vocal cut `<= 77.32s`, `2.2s` before `79.6s` vocal where per-second Demucs `vocals=-86..-94 dB`; rejected `H2_1` due to `51s` rock shout).
4. **Stage 4 Hop 3 (`H3_1`):** `ost03A_h3_1_grand_frontier_climax_cfg148_s8401` (`3:12..4:27`, `89.92s` natural EOS, 100% zero human vocal across full runtime; rejected `H3_2` due to `45s`/`95s` vocals & chants).
5. **Stage 5 Hop 4 + 4B (`H4_2` → `H4B_1`):** Two-step low-inertia Apple Metal `yue-edit` (`score_contrastive`, `protected_pcm_exact=True`): `H4_2` dissolved `H3_1`'s crowning `87.8s` crash into 30s of beatless (`drums=-91.7 dB`, `vocals=-90.5 dB`) warm cello + clean Telecaster/steel slide; `H4B_1` extended bit-exact from `117.8s` (`START_FRAME=2945`) for another 19s strictly pre-vocal (`136.85s` cut, `0.65s` before `137.5s` voice, `vocals=-91.5 dB`, `drums=-87.9 dB`). Interior dead gap (`88.25..91.10s`) bridged cleanly via `350ms` overlap (`deltaRatio=0.0`, `AudioIntegrity=PASS`).

### 4.2 Seam, Mastering, Loop & Stem Verification (`dust_signal_03A_starry_frontier_audit.json`)
- **Phase-Lock Seams & Bridge:**
  - Seam #1 (`51.972s`, `A1→H1_2`): `cc = 0.8074`, `lag = -3.02 ms`, `deltaRatio = 0.680` (`clickFree = True`)
  - Seam #2 (`130.535s`, `H1_2→H2_2`): `cc = 0.7783`, `lag = -15.60 ms`, `deltaRatio = 0.368` (`clickFree = True`)
  - Seam #3 (`191.751s`, `H2_2→H3_1`): `cc = 0.8665`, `lag = -5.79 ms`, `deltaRatio = 0.072` (`clickFree = True`)
  - Climax→Epilogue Bridge (`266.985s`): `deltaRatio = 0.000` (`clickFree = True`)
- **Deliverables (`outputs/exports/DUST_SIGNAL_03_Theme03/TrackA_FINAL_DELIVERABLES/`):**
  - `DUST_SIGNAL_03A_Master.wav` — `5:13.55`, `48 kHz / 24-bit Stereo`, `86.12 MiB`, `I = -14.9 LUFS-I`, `LRA = 11.6 LU`, `TP = -2.9 dBTP`, `AI = PASS`, `SHA256 = cb9af995581646eb3aebf0465c8d7a90d1ef430d4a18bb702be3fa92b7a1455d`
  - `DUST_SIGNAL_03A_Loop.wav` — `5:07.45` (`14,757,806` samples, `4.8s` clean-guitar/slide tail fold), `84.44 MiB`, `I = -14.9 LUFS-I`, `TP = -2.9 dBTP`, `loop_seam_wav deltaRatio = 0.316` (`clickFree = True`)
  - `DUST_SIGNAL_03A_Loop.ogg` — `6.94 MiB`, `48 kHz Stereo Vorbis` (`189.3 kbps` VBR, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=14757806`), `I = -14.9 LUFS-I`, `TP = -2.6 dBTP`, `decoded deltaRatio = 0.766` (`clickFree = True`)
  - `stems_demucs_separated/` — 4 time-aligned `48 kHz / 24-bit` CPU `htdemucs_6s` stems (`DrumsAndMilitarySnare`, `ElectricBass`, `ElectricAndSlideGuitars`, `OrchestraBrassStringsPad`)
- **Direct 10-Clip Ear Audit:** All 8 full-song overlapping clips (`0:00–5:13.55`) + 2 loop-seam proofs (`WAV` & decoded `OGG`) directly listened and verified spotless (zero clicks, zero vocals, invisible `D#m` guitar-to-guitar loop).

---

## 5. Track C (`OST 03C — Outlaw Convoy`) Production & Audit

### 5.1 Sequential Continuation Lineage (`89.10 BPM` locked, `D# minor`)
1. **Stage 1 Parent (`C1`):** `ost03_s1_C1_outlaw_convoy_rock_strings_Gm_cfg150_s8103` (`0:00..0:53`, `vocals=-89.17 dB`).
2. **Stage 2 Hop 1 (`H1_2`):** `ost03C_h1_2_badlands_slide_rock_brass_cfg152_s9202` (`0:53..2:11`, `89.10 BPM`, `vocals=-69.64 dB`, `AI=PASS`; dark military brass stabs + crunchy southern-rock convoy riff + blistering outlaw blues-rock guitar solo).
3. **Stage 3 Hop 2 (`H2_2`):** `ost03C_h2_2_badlands_standoff_march_cfg152_s9302` (`2:11..3:29`, `89.10 BPM`, `vocals=-78.57 dB`, `AI=PASS`; brooding canyon standoff breakdown → relentless military snare march & dark French horn fanfare → dirty bent outlaw slide lead → towering dark brass crescendo).
4. **Stage 4 Hop 3 (`H3_2`):** `ost03C_h3_2_outlaw_brass_finale_cfg152_s9402` (`3:29..4:25`, `73.32s` natural EOS, `89.10 BPM`, 100% zero human vocal; monumental dark brass war climax + funky wah-slide breakdown + crowning `70.6s` brass/drum impact; rejected `H3_1` due to `79s` rock vocal).
5. **Stage 5 Hop 4 + 4B (`H4_2` → `H4B_1`):** Two-step low-inertia Apple Metal `yue-edit` (`score_contrastive`, `protected_pcm_exact=True`): `H4_2` transitioned zero-gap out of `H3_2`'s `70.6s` impact into `C1`'s exact dusty twangy outlaw baritone guitar & weeping steel slide (`71.5..86.8s`, `vocals=-92.5..-99.3 dB`); `H4B_1` extended bit-exact from `86.80s` (`START_FRAME=2170`) with `lyrics="[instrumental]\n\n[outro]\n"` for 39.0s straight to `125.80s` with **`vocals = -90.73 dB`** (`voc1st = None`, `AudioIntegrity = PASS`, zero interior silence).

### 5.2 Seam, Mastering, Loop & Stem Verification (`dust_signal_03C_outlaw_convoy_audit.json`)
- **Phase-Lock Seams:**
  - Seam #1 (`52.972s`, `C1→H1_2`): `cc = 0.8541`, `lag = -13.62 ms`, `deltaRatio = 0.098` (`clickFree = True`)
  - Seam #2 (`130.586s`, `H1_2→H2_2`): `cc = 0.8292`, `lag = +15.71 ms`, `deltaRatio = 0.339` (`clickFree = True`)
  - Seam #3 (`209.130s`, `H2_2→H3_2`): `cc = 0.8081`, `lag = -8.52 ms`, `deltaRatio = 0.532` (`clickFree = True`)
- **Deliverables (`outputs/exports/DUST_SIGNAL_03_Theme03/TrackC_FINAL_DELIVERABLES/`):**
  - `DUST_SIGNAL_03C_Master.wav` — `5:22.28`, `48 kHz / 24-bit Stereo`, `88.52 MiB`, `I = -15.0 LUFS-I`, `LRA = 12.1 LU`, `TP = -3.4 dBTP`, `AI = PASS`, `SHA256 = 85a4295780b3b5a2a5a04a703b01578b6834e3aac267da872f16e7510cefb4cf`
  - `DUST_SIGNAL_03C_Loop.wav` — `5:15.84` (`15,160,065` samples, `4.8s` weeping-slide/twang tail fold), `86.75 MiB`, `I = -15.0 LUFS-I`, `TP = -3.4 dBTP`, `loop_seam_wav deltaRatio = 0.103` (`clickFree = True`)
  - `DUST_SIGNAL_03C_Loop.ogg` — `6.64 MiB`, `48 kHz Stereo Vorbis` (`176.5 kbps` VBR, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=15160065`), `I = -15.0 LUFS-I`, `TP = -3.2 dBTP`, `decoded deltaRatio = 0.139` (`clickFree = True`)
  - `stems_demucs_separated/` — 4 time-aligned `48 kHz / 24-bit` CPU `htdemucs_6s` stems (`DrumsAndMilitarySnare`, `ElectricBass`, `OutlawBluesAndSlideGuitars`, `DarkMilitaryBrassAndStrings`)
- **Direct 10-Clip Ear Audit:** All 8 full-song overlapping clips (`0:00–5:22.28`) + 2 loop-seam proofs (`WAV` & decoded `OGG`) directly listened and verified spotless (zero clicks, zero vocals `-83.68 dB`, invisible weeping-slide-to-desert-drone loop).

---

## 6. Honest Stem Provenance Disclosure

YuE2 renders a unified full-mix neural audio stream rather than discrete per-instrument studio multitracks. All 48 kHz / 24-bit time-aligned stems exported under `TrackA_FINAL_DELIVERABLES/stems_demucs_separated/` and `TrackC_FINAL_DELIVERABLES/stems_demucs_separated/` were separated from the mastered mix via CPU `htdemucs_6s` and are explicitly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`.

---

## 7. Reproducible Scripts & Audit Artifacts

- **Stage 1:** `scripts/production/dust_signal_03_stage1_candidates.py` · `dust_signal_03_export_stage1_candidates.py`
- **Track A (`OST 03A`):** `scripts/production/dust_signal_03A_{hop1_frontier_anthem,hop2_military_symphonic,hop3_grand_climax,hop4_western_guitar_outro,hop4b_epilogue_resolve,assemble_master_loop_stems}.py`
- **Track C (`OST 03C`):** `scripts/production/dust_signal_03C_{hop1_outlaw_convoy,hop2_canyon_ambush,hop3_badlands_climax,hop4_outlaw_slide_outro,hop4b_outlaw_epilogue_resolve,assemble_master_loop_stems}.py`
- **Data & Audits:** `docs/production-tests/dust_signal_03_data/{ref_terran_theme_4_measured,ref_terran_theme_4_analysis,stage1_round1_candidates,stage1_final3_manifest,trackA_hop1_candidates,trackA_hop2_candidates,trackA_hop3_candidates,trackA_hop4_outro_candidates,trackA_hop4b_epilogue_candidates,dust_signal_03A_starry_frontier_audit,trackC_hop1_candidates,trackC_hop2_candidates,trackC_hop3_candidates,trackC_hop4_outro_candidates,trackC_hop4b_epilogue_candidates,dust_signal_03C_outlaw_convoy_audit}.json`
