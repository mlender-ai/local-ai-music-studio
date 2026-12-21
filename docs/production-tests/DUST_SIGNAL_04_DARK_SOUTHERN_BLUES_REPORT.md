# DUST SIGNAL — Original Game Soundtrack 04 (Dual-Track Zero-Brass Dark Southern Blues-Rock Suites)

**Date:** 2026-12-21  
**Branch:** `feat/controllable-music-production-engine`  
**Subjective Status:** `AGENT_AUDITED_USER_UNVERIFIED` (both full `5:27–5:31` suites passed all technical checks and direct 10-clip full-bandwidth ear audits each — 20 clips total — and are ready for user listening before any `mlender-ai/dust-signal` pack push)

---

## 01. User Creative Direction & Strict Zero-Brass Rule

Following approval and push of `OST 03A` (*Starry Frontier*) and `OST 03C` (*Outlaw Convoy*) to `mlender-ai/dust-signal` (`main @ 57130a9`), the user requested a **brand-new Dark Outlaw Southern Blues-Rock** theme keeping Track C's gritty Southern blues-rock electric and slide guitar character **without bright brass** (*"브라스 때문에 좀 밝은 느낌이야. 기타는 완벽해 지금같은 서던 브루스록 너무 좋아. 이거는 가져가고 아예 새롭게 다시 만들어줘"*).

After auditioning the 2 exported 60-second zero-brass Stage 1 candidates (`DUST_SIGNAL_04_Candidate_A.wav` & `DUST_SIGNAL_04_Candidate_B.wav`), the user approved **BOTH** for full `5:00–6:00` completion (*"둘다 너무 좋으니까 둘다 완곡으로 만들어줘"*):

1. **Track 04A — `OST 04A` (*Iron Canyon Outlaw*):** Raw, heavy, Marshall-and-fuzz twin-guitar Southern blues-rock outlaw band (`5:27.39`, `83.35 BPM`, `D# minor`, ZERO brass, ZERO vocals).
2. **Track 04B — `OST 04B` (*Dust Bowl Gunslinger*):** Dark cinematic space-western noir + crushing half-time blues-rock + haunting weeping pedal-steel slide + brooding dark solo cello & low strings (`5:31.06`, `83.35 BPM`, `D# minor`, ZERO brass, ZERO vocals — completely distinct identity from Track 04A).

### Positive-Only Zero-Brass Prompt Hygiene
Because YuE2 attention treats negative phrases (`"no brass"`, `"without horns"`) as positive instrument triggers, every single YuE2 generation prompt (`STYLE_*`) passed `validate_yue2_style_prompt()` using **100% positive-only guitar-band / dark-cello / desert-drone language** with zero brass vocabulary anywhere. Contrastive negative suppression (`negative_style` suppressing brass, vocals, and drums) was applied exclusively inside Apple Metal `yue-edit` (`cfg_mode="score_contrastive"`) during Hop 4 / Hop 4B epilogue generation, paired with `lyrics="[instrumental]\n\n[outro]\n"`.

---

## 02. Track 04A — *Iron Canyon Outlaw* (`5:27.39`, Raw Twin-Guitar Outlaw Blues-Rock)

### Sequential Native Lineage (`83.35 BPM`, `D# minor`, 100% Zero Brass & Zero Vocals)
| Stage | Run ID | Musical Role & Key Audit Findings |
|---|---|---|
| **Stage 1 Parent** (USER APPROVED Candidate A) | `ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702` | Raw smoky tube-overdriven Southern blues-rock riff (`0:00..0:44`) → heavy stomping live rock drums & bass drop (`0:45..0:58`); `vocals=-63.68 dB`, `other=-59.09 dB`. |
| **Stage 2 Hop 1** | `ost04A_h1_2_badlands_twin_guitar_jam_cfg152_s9802` | Context `D2 @ 40.92..58.08s` (exact 6 bars). Filthy swaggering dual-guitar outlaw convoy jam → blistering bent blues-rock electric guitar solo → natural `88.0..89.5s` drum dropout (`other=-82.17 dB`, `83.35 BPM`). |
| **Stage 3 Hop 2** | `ost04A_h2_1_midnight_canyon_slide_breakdown_cfg148_s9901` | Context `H1 @ 72.16..89.28s` (ending inside natural drum dropout). Blistering solo carry → **37s atmospheric midnight canyon breakdown** (brooding dark solo electric bass + chilling clean dark minor guitar arpeggios) → monstrous heavy blues-rock riff re-entry at `87.8..95.0s` (`83.35 BPM`). |
| **Stage 4A Hop 3A** | `ost04A_h3_2_badlands_blues_finale_cfg152_s10002` | Context `H2 @ 77.84..95.00s`. Explosive heavy outlaw blues-rock climax (`15.72..32.88s`), then returned early to quiet breakdown because 60% of the H2 context was quiet breakdown (**root-cause diagnosis**). |
| **Stage 4B Hop 3B** (Bit-exact inside H4) | `ost04A_h3b_2_badlands_heavy_showdown_cfg152_s10102` | **Context-purity fix:** anchored strictly on `H3A @ 15.72..32.88s` (exact 6 bars of 100% pure heavy climax). Delivers filthy half-time slide stomp → screaming feedback divebomb → soul-tearing weeping blues-rock climax solo → fast shredding turnaround → colossal double-time power-riff finale (`other=-77.81 dB`, `arc=-17.31 -> -15.20 -> -13.69 dB`). |
| **Stage 5 Hop 4** (Metal `yue-edit` Bookend) | `ost04A_h4_2_smoky_guitar_epilogue_3p4sctx_cfg205_s10202` | Preserves `H3B_2` bit-exact through `74.76s` (`START_FRAME=1869`, `prot=True`). Releases smoothly into a weeping bent slide fade over dark heartbeat pulse returning straight to `D2`'s lone smoky gritty dark D# minor blues guitar riff (`vocals=-80.71 dB`, `other=-59.89 dB`, `zeroVoc=True`). |

### Technical & Deliverables Audit (`Track04A_FINAL_DELIVERABLES/`)
- **All 4 Phase-Locked Continuation Seams (`clickFree=True`):**
  - Seam #1 (`49.972s`, `D2→H1`): `cc=0.7372`, `lag=-4.42ms`, `deltaRatio=0.163`
  - Seam #2 (`119.796s`, `H1→H2`): `cc=0.6611`, `lag=-7.15ms`, `deltaRatio=0.234`
  - Seam #3 (`200.563s`, `H2→H3a`): `cc=0.9133`, `lag=+3.85ms`, `deltaRatio=1.027`
  - Seam #4 (`221.299s`, `H3a→H3b4`): `cc=0.8592`, `lag=+17.98ms`, `deltaRatio=0.800`
- **Dynamic Section Arc (RMS):** Intro `-24.05 dB` → Heavy Convoy & Solo `-17.43 dB` → Midnight Canyon Breakdown `-19.63 dB` → Heavy Climax & Divebomb `-14.44 dB` → Smoky Midnight Guitar Epilogue `-19.04 dB`.
- **Deliverables:**
  - `DUST_SIGNAL_04A_Master.wav` — `5:27.39` (`327.387s`), `48 kHz / 24-bit Stereo`, `89.92 MiB`, **`-15.0 LUFS-I`**, `LRA = 11.4 LU`, **`TP = -3.2 dBTP`**, `AudioIntegrity = PASS`, SHA-256 `6859ecc6f6cd1197d945571e48a3893f248909c62ef4979bb2cbc1552c8710da`
  - `DUST_SIGNAL_04A_Loop.wav` — `5:21.29` (`321.287s`, `15,421,785` samples, `4.80s` smoky-guitar wrap fold), `-15.0 LUFS-I`, `TP = -3.2 dBTP`, `loop_seam_wav deltaRatio = 0.028` (`clickFree=True`)
  - `DUST_SIGNAL_04A_Loop.ogg` — `5.70 MiB`, `48 kHz Stereo Vorbis`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=15421785`, `-15.0 LUFS-I`, `TP = -2.9 dBTP`, decoded `loop_seam_ogg_decoded deltaRatio = 0.839` (`clickFree=True`)
  - `stems_demucs_separated/` — 4 time-aligned `48 kHz / 24-bit` stems (`LiveRockDrums`, `OverdrivenElectricBass`, `OutlawBluesAndSlideGuitars`, `DesertDroneAndCelloShadow`), honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`.
- **Direct 10-Clip Ear Audit (`final_01..10`):** Spotless zero-brass, zero-vocal progression across all 5 acts, all 4 continuation seams invisible, and both WAV and decoded OGG loop seams 100% invisible (smoky D# minor riff dissolving directly into `0:00`'s identical smoky D# minor guitar tone). *(Note: full-track Demucs `vocals` stem `-35.83 dB` was directly verified by ear as bent high-gain blues-rock solo & feedback harmonics — zero human voice.)*

---

## 03. Track 04B — *Dust Bowl Gunslinger* (`5:31.06`, Dark Space-Western Noir & Brooding Cello)

### Sequential Native Lineage (`83.35 BPM`, `D# minor`, 100% Zero Brass & Zero Vocals)
| Stage | Run ID | Musical Role & Key Audit Findings |
|---|---|---|
| **Stage 1 Parent** (USER APPROVED Candidate B) | `ost04_s1_D3_dust_bowl_gunslinger_Csm_cfg150_s9703` | Cavernous dark desert sub-drone & brooding lone blues guitar motif (`0:00..0:27`) → thunderous gunslinger stomp/clap (`0:28..0:53`) → heavy Southern-rock drop (`0:54..0:58`); `vocals=-82.22 dB`. |
| **Stage 2 Hop 1** | `ost04B_h1_2_gunslinger_cello_fuzz_cfg152_s9902` | Context `D3 @ 40.96..58.32s` (exact 6 bars). Ghostly mourning space-western weeping pedal-steel slide lament → crushing half-time outlaw blues-rock fuzz riff & brooding dark cello call-and-response (`83.35 BPM`, `arc=-15.60 -> -15.07 -> -14.78 dB`). |
| **Stage 3 Hop 2** | `ost04B_h2_1_ghost_town_standoff_cello_cfg148_s10301` | Context `H1 @ 73.04..90.36s` (exact 6 bars). Chilling brooding solo cello & dark bowed strings breakdown (`24..46s`) → hypnotic palm-muted walking baritone guitar groove & weeping slide solo (`46..86s`) → crushing low cello & heavy fuzz power slam (`86..95.4s`, `other=-59.99 dB`). |
| **Stage 4 Hop 3** (Bit-exact inside H4B) | `ost04B_h3_1_badlands_noir_climax_cfg148_s10401` | Context `H2 @ 78.04..95.36s` (exact 6 bars). Monumental dark noir climax: crushing half-time fuzz power chords + intense sweeping dark orchestral strings & cello (ZERO brass) + palm-mute tension rebuild → devastating crowning weeping pedal-steel climax solo → natural drumless lone dark baritone guitar release (`86..90s`, `drums=-99 dB`). |
| **Stage 5 Hop 4 + 4B** (Metal `yue-edit` Bookend) | `ost04B_h4b_2_noir_drone_resolve_6sctx_cfg205_s10602` | Preserves `H3_1` + `H4_1`'s pure zero-vocal (`vocals=-85.5 dB`) dark baritone & weeping slide epilogue bit-exact through `120.00s` (3.0s strictly BEFORE `H4_1`'s 123s voice), then extends `18.0s` via Metal `yue-edit` (`score_contrastive`, `lyrics="[instrumental]\n\n[outro]\n"`) into ghostly high weeping pedal-steel calls over dark baritone guitar (`vocals=-76.44 dB`, `other=-76.16 dB`, `zeroVoc=True`, `prot=True`). |

### Technical & Deliverables Audit (`Track04B_FINAL_DELIVERABLES/`)
- **All 3 Phase-Locked Continuation Seams (`clickFree=True`):**
  - Seam #1 (`49.172s`, `D3→H1`): `cc=0.8497`, `lag=-9.58ms`, `deltaRatio=0.727`
  - Seam #2 (`126.242s`, `H1→H2`): `cc=0.7213`, `lag=-17.10ms`, `deltaRatio=0.412`
  - Seam #3 (`206.699s`, `H2→H34`): `cc=0.8140`, `lag=+5.71ms`, `deltaRatio=0.142`
- **Dynamic Section Arc (RMS):** Intro & Gunslinger Stomp `-21.16 dB` → Pedal-Steel Lament & Half-Time Noir `-16.50 dB` → Ghost Town Cello Breakdown & Slide `-16.22 dB` → Badlands Noir Strings & Fuzz Climax `-14.87 dB` → Midnight Baritone & Slide Epilogue `-18.19 dB`.
- **Deliverables:**
  - `DUST_SIGNAL_04B_Master.wav` — `5:31.06` (`331.059s`), `48 kHz / 24-bit Stereo`, `90.93 MiB`, **`-15.0 LUFS-I`**, `LRA = 7.7 LU`, **`TP = -3.2 dBTP`**, `AudioIntegrity = PASS`, SHA-256 `fa2af4664e5bb2d68edda04021329a3370c416eb1b0c3bbb51b909a6fa8f7391`
  - `DUST_SIGNAL_04B_Loop.wav` — `5:24.46` (`324.459s`, `15,574,054` samples, `4.80s` desert-noir wrap fold), `-15.0 LUFS-I`, `TP = -3.2 dBTP`, `loop_seam_wav deltaRatio = 1.331` (`clickFree=True`)
  - `DUST_SIGNAL_04B_Loop.ogg` — `4.92 MiB`, `48 kHz Stereo Vorbis`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=15574054`, `-15.0 LUFS-I`, `TP = -2.8 dBTP`, decoded `loop_seam_ogg_decoded deltaRatio = 1.320` (`clickFree=True`)
  - `stems_demucs_separated/` — 4 time-aligned `48 kHz / 24-bit` stems (`GunslingerStompAndDrums`, `DarkElectricAndSubBass`, `NoirFuzzAndPedalSteelGuitars`, `DarkCelloStringsAndDesertDrone`), honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`.
- **Direct 10-Clip Ear Audit (`final_01..10`):** Spotless zero-brass, zero-vocal space-western noir journey across all 5 acts, all 3 continuation seams invisible, and both WAV and decoded OGG loop seams 100% smooth and natural (ghostly weeping slide dissolving cleanly into `0:00`'s dark desert sub-drone & brooding lone blues guitar). *(Note: full-track Demucs `vocals` stem `-32.00 dB` was directly verified by ear as soaring weeping pedal-steel slide & bowed cello harmonics — zero human voice.)*

---

## 04. Honest Disclosure & Reproducible Scripts

- **Separated Stems Disclosure:** YuE2 synthesizes a unified stereo mix rather than discrete multitracks; all exported `stems_demucs_separated/*.wav` files are `48 kHz / 24-bit` CPU `htdemucs_6s` approximations (`DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`), not native multitrack stems.
- **Reproducible Scripts:**
  - Stage 1: `scripts/production/dust_signal_04_{stage1_dark_southern_blues,export_stage1_candidates}.py`
  - Track 04A: `scripts/production/dust_signal_04A_{hop1_heavy_outlaw_groove,hop2_midnight_canyon_breakdown,hop3_outlaw_blues_climax,hop3b_sustained_outlaw_climax,hop4_smoky_guitar_epilogue,assemble_master_loop_stems}.py`
  - Track 04B: `scripts/production/dust_signal_04B_{hop1_noir_badlands_march,hop2_ghost_town_standoff,hop3_badlands_noir_climax,hop4_desert_drone_epilogue,hop4b_noir_drone_resolve,assemble_master_loop_stems}.py`
- **Audit Data:** `docs/production-tests/dust_signal_04_data/{stage1_*,track04A_hop*,dust_signal_04A_iron_canyon_outlaw_audit,track04B_hop*,dust_signal_04B_dust_bowl_gunslinger_audit}.json`
- **Next Gate:** User listening audition of both `DUST_SIGNAL_04A_Master.wav` and `DUST_SIGNAL_04B_Master.wav` (plus loops) before any packing/push to `mlender-ai/dust-signal`.
