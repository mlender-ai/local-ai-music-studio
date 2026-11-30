# Phase 05.7 · Production continuity verification

## Repository and prior production audit

GitHub `main` and `develop/ai-native-daw` both resolved to `a5085de`. The active local DAW checkout and its remote `feat/daw-deep-music-intelligence` resolved to `96e784e`. The stacked branches for arrangement, YuE2, sessions, the performance lab and continuity resolved to `8b6ce80`, `a124b21`, `2999bdf`, `6695c4a` and `64e839b`. The older Codex DAW, Session Engine and native recovery branches resolved to `2fe5a96`, `989d7d6` and `a498f36`. A separate worktree preserved the recent local DAW checkout's untracked production note and the older Codex checkout's audio exports.

The existing Cut The Cord project is `proj_6d5623f584`. Its approved source in this test is asset `ast_17c73f9ed7`, the exact 60.238667-second `04_Just_RefDNA_v2_VocalRock_Verse1.wav`. Its SHA-256 is `d40d4f591b639d4dc7f2fa086c5f669532aa869f360050da36bb47b37a2e8dd8`.

| Historical deliverable | Evidence and observed failure |
| --- | --- |
| Full Insane Guitar Solo / Drum Fills | The external export includes the recovered source tokens, two native requests, ABC, raw WAV and worker logs. The continuation used YuE2 Q8/F32 with 1,380 source frames to 55.2s, seed 19959, 32 steps, CFG 2.2 and temperature 0.84. The native model emitted a single stereo mix and stopped at 151.24s. The master's first 55.16s differ from the source by roughly −0.47 dB, excluding quantization noise. |
| Pro Arrangement Refined Master | Two more native requests, ABC, raw takes, Demucs logs, a section-comparison report and four processed stems are present. Take 2 used seed 19963, 32 steps, CFG 2.15 and temperature 0.84. The native render reached the 165s cap. The delivered 155.6s file contains additional processing and its first 55.16s differ from the source by roughly −0.81 dB. The evidence shows stem separation and section-level processing. Some HF, width and level decisions can be inferred from the report, but exact plugin parameters and the originating edit script were not recovered. The four-source model's `other` track cannot establish an isolated guitar performance. |

Both masters are recorded as assets imported into the DAW project. Their requests and export files show native generation and external assembly. The project has no corresponding registered parent version/take lineage for either export. The precise agent/session invocation and Git commit for those two historical runs could not be recovered. The later Codex A/B used a separate older checkout and was also rejected on listening. In-engine inspection confirmed two additional defects: a failed native preflight could proceed without `source_tokens`, and peak management could attenuate the whole spliced waveform. These are proven defects, separate from the user's report of performance and vocal degradation.

## Real production regression

The existing project ID and referenced assets were cloned locally into the Phase 05.7 worktree. V1 uses the approved original and its recovered 1,506-frame token stream. The original project and files remain in place. The test called the shared continuation gateway with source range 47.04–60.24s, using local YuE2-3B Q8_0/F32 VAE on Metal. The model rendered one 22s output with 330 context frames and 220 new frames. The persisted active and approved versions are both V1. V2 is an unapproved candidate with its own WAV, assembled full-timeline tokens, plan, request JSON and lineage.

| Check | Observed result |
| --- | --- |
| WAV protection | First 2,889,536 frames (60.198667s) are sample-exact. The 40ms join is explicitly outside that range. SHA-256 was checked before and after. |
| Absolute vs relative time | Parent start 47.04s, token end 60.24s, raw render append point 13.2s. |
| Output | 69.037333s stereo at 48 kHz, 8.798667s generated addition. Peak −2.27 dBFS, zero clipped samples at the splice check. |
| Reopen and rollback | A separate process reopened the same project ID, selected V2 and restored V1. In a disposable copy it rejected V2 while retaining its file, the original and identical tracks/assets. |
| Existing audio edit | A scoped four-bar structural edit preserves a locked track and the two clips outside the edited range in the automated fixture. |
| Unsupported instrument generation | A real request for independent guitar from the production project was blocked before mutation. There is no successful generated guitar take for this test. |
| UI | At 1440×900 and 1280×800 the isolated DAW displayed the V1 original and V2 continuation. Browser console reported no errors during the check. |

The audio result is a technical regression fixture. User listening, consistent vocalist identity and musical compatibility remain unverified.

## Capability boundaries

The local tree contains the Turbo checkpoint. ACE-Step's special Extract/Lego/Complete tasks are documented for Base, and local Base inference was not run. The optional YuE2 audio tokenizer executable and its MERT/realaudio weights were not found in the active runtime. WAV-only input without recoverable tokens therefore cannot use native continuation here. The Splice Sounds licensing FAQ describes licenses for acquired samples. No catalog access, downloads or API integration were used for this work. [ACE-Step model matrix](https://github.com/ace-step/ACE-Step-1.5#-model-zoo) · [Splice Sounds licensing FAQ](https://support.splice.com/en/articles/8652642-splice-sounds-licensing-faq)

Phase 05.7 verifies persistence, reloading, candidate isolation, exact source protection and safe blocking. Independent neural performance, harmonic layering validation with new audio, vocalist identity transfer, full arrangement snapshot rollback, and five consecutive successful musical edits remain open. A blocked operation is not counted as a successful edit.

## Completed test run

- Final backend suite: 127 passed, 1 skipped, 5 failed. The five failing test IDs match the same baseline run on `96e784e` (115 passed, 1 skipped, 5 failed). Four fail on the existing undefined `ALLOWED_YUE2_SECTIONS` reference in reference transcription. One expects the older Demucs screening method label. The 12 new Phase 05.7 regressions passed.
- Frontend: 14 passed and the production build completed. Vite reported the existing large-bundle advisory.
- Full-file signal scan of the real V2 fixture found zero clipped tail samples, zero contiguous duplicate non-silent blocks at the configured 250ms window, and zero interior quiet intervals at its 1s threshold. This scan and the project reload check cannot establish musical identity or approve the result.
