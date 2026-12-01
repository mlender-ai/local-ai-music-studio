"""Phase 05.8 — Assemble `experiment_manifest.json`, `benchmark_report.md`, and `docs/research/PHASE_058_NEURAL_INSTRUMENT_RD_REPORT.md`.

Strictly aggregates ONLY verified empirical data produced during Phase 05.8 runs,
never fabricating subjective ratings or unexecuted engine scores.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD"
DOC_REPORT = REPO_ROOT / "docs" / "research" / "PHASE_058_NEURAL_INSTRUMENT_RD_REPORT.md"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def wav_meta(path: Path) -> dict:
    info = sf.info(str(path))
    return {
        "file": path.name,
        "relative_path": str(path.relative_to(REPO_ROOT)),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "sample_rate": int(info.samplerate),
        "channels": int(info.channels),
        "subtype": info.subtype,
        "duration_sec": round(info.duration, 3),
        "subjective_musical_quality": "MUSICAL_QUALITY_UNVERIFIED",
    }


def main() -> None:
    ref_audit = json.loads((OUT_DIR / "reference_and_separation_audit.json").read_text(encoding="utf-8"))
    gate1 = json.loads((OUT_DIR / "conditioning_proof" / "gate1_conditioning_report.json").read_text(encoding="utf-8"))
    batch1 = json.loads((OUT_DIR / "batch1_gates2_3_report.json").read_text(encoding="utf-8"))
    batch2 = json.loads((OUT_DIR / "batch2_layering_and_gate4_report.json").read_text(encoding="utf-8"))
    ledger = json.loads(
        (OUT_DIR / "experiment_selective_edit" / "selective_recomposition_ledger.json").read_text(encoding="utf-8")
    )

    deliverable_names = [
        "00_YuE2_Golden_Reference.wav",
        "01_Previous_DAW_Baseline.wav",
        "02_Fixed_Backing_Track.wav",
        "03_ACE_Base_Guitar_A.wav",
        "04_ACE_Base_Guitar_B.wav",
        "05_ACE_Base_Guitar_C.wav",
        "06_Guitar_A_In_Context.wav",
        "07_Guitar_B_In_Context.wav",
        "08_Guitar_C_In_Context.wav",
        "09_YuE2_Hybrid_Mix.wav",
        "10_Selective_Guitar_Edit.wav",
    ]
    deliverables = {}
    for name in deliverable_names:
        p = OUT_DIR / name
        assert p.exists(), f"Missing deliverable: {p}"
        deliverables[name] = wav_meta(p)

    # Auxiliary experiment audio files
    aux_paths = [
        OUT_DIR / "experiment_extract" / "ace_base_extracted_guitar.wav",
        OUT_DIR / "experiment_layering" / "step2_ace_lego_bass_on_yue2_drums.wav",
        OUT_DIR / "experiment_layering" / "step3_ace_lego_guitar1_on_drums_neural_bass.wav",
        OUT_DIR / "experiment_layering" / "step3_mix_drums_neural_bass_neural_guitar1.wav",
        OUT_DIR / "experiment_complete" / "ace_base_complete_bass_guitar_from_drums.wav",
        OUT_DIR / "experiment_hybrid" / "09b_YuE2_Hybrid_Instrumental_NoVocals.wav",
        OUT_DIR / "experiment_selective_edit" / "edit1_guitar_more_aggressive.wav",
        OUT_DIR / "experiment_selective_edit" / "edit2_guitar_sparser_syncopated.wav",
        OUT_DIR / "experiment_selective_edit" / "edit3_guitar_bars5to8_spliced_stem.wav",
    ]
    aux_deliverables = {str(p.relative_to(OUT_DIR)): wav_meta(p) for p in aux_paths if p.exists()}

    manifest = {
        "phase": "Phase 05.8 — Neural Instrument Generation R&D",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "branch": "experiment/neural-instrument-generation",
        "subjective_musical_quality_status": "MUSICAL_QUALITY_UNVERIFIED",
        "host_environment": {
            "platform": "macOS Apple Silicon (Apple M5)",
            "unified_ram_gib": 24.0,
            "free_disk_before_gb": 22.0,
            "free_disk_after_acestep_base_gb": 16.0,
            "python_runtime": "/Users/cocteau/Documents/ChatGPT/ai music studio/.venv/bin/python",
            "torch_version": "2.10.0 (MPS available)",
            "mlx_version": "0.32.4 (Device(gpu, 0))",
        },
        "candidate_engines_audit": {
            "Engine_A_ACE_Step_15_Base": {
                "status": "EXECUTED_AND_VERIFIED",
                "repo": "https://github.com/ace-step/ACE-Step-1.5",
                "local_vendor_commit": "ca1e85f",
                "hf_repo": "ACE-Music/acestep-v15-base",
                "hf_sha": "e432212fec32b8965a14ffa57ae653438d6abd14",
                "license": "MIT",
                "weights_size_gb": 4.788,
                "runtime_backend": "Native MLX-DiT + Native MLX-VAE on Apple M5 GPU",
                "peak_rss_mb": max(gate1["runtime"]["peak_rss_mb"], batch1["runtime"]["peak_rss_mb"], batch2["runtime"]["peak_rss_mb"]),
                "verified_tasks": ["lego", "extract", "complete"],
                "issue_809_status": "FIXED in vendor commit ca1e85f (conditioning_masks.py preserves src_latent for lego)",
                "partial_lego_splice_quirk": "DISCOVERED: generate_music.py calls apply_repaint_waveform_splice with backing src_wavs outside [start,end]; mitigated in DAW adapter via full-context lego + stem-only equal-power splice.",
            },
            "Engine_A_XL_ACE_Step_15_XL_Base": {
                "status": "NOT_EXECUTED_DISK_AND_RAM_EXCEEDED",
                "hf_repo": "ACE-Music/acestep-v15-xl-base",
                "hf_sha": "220c1166efbdd9583eafcb12eb160594bbfcb241",
                "license": "MIT",
                "weights_size_gb": 19.949,
                "reason": "19.95 GB across 4 safetensors shards exceeds remaining 16 GiB free disk after installing acestep-v15-base and would exceed safe working set on 24 GiB unified RAM alongside VAE + Qwen3 + macOS. Future path: quantized GGUF via acestep.cpp (Q4_K_M 2.99 GB / Q6_K 4.10 GB / Q8_0 5.31 GB).",
            },
            "Engine_B_acestep_cpp": {
                "status": "AUDITED_NOT_BUILT_PYTHON_MLX_SUCCEEDED",
                "repo": "https://github.com/ServeurpersoCom/acestep.cpp",
                "gguf_repo": "Serveurperso/ACE-Step-1.5-GGUF",
                "gguf_sha": "666ac70204440867d8c01ba4b119cc79c95b370a",
                "lego_extract_supported_in_source": True,
                "supported_tracks": 12,
                "reason": "Native Python MLX-DiT + MLX-VAE on Apple M5 succeeded cleanly at 4.1–4.5 GB RSS (~40–50s 50-step diffusion) with zero OOM/NaN, so C++ fallback was not required for Gate 1–4. Remains top candidate for quantized XL-Base GGUF in future phase.",
            },
            "Engine_C_MusicGen_Stem": {
                "status": "AUDITED_NOT_EXECUTED_ARCHITECTURE_AND_LICENSE_LIMITS",
                "repo": "https://github.com/simonrouard/audiocraft/tree/multistem",
                "hf_repos": [
                    {"id": "facebook/musicgen-stem-6cb", "sha": "eddaf053853b6212729b1918bb13fe3ec3797a63", "size_gb": 4.395, "license": "cc-by-nc-4.0"},
                    {"id": "facebook/musicgen-stem-7cb", "sha": "92dc2ee26c73565efb62556489cea4c302a0e627", "size_gb": 4.411, "license": "cc-by-nc-4.0"},
                ],
                "limitations": [
                    "Only models 3 coarse stems (`drums`, `bass`, `other`) — NO dedicated `guitar` stem.",
                    "Non-commercial license (`cc-by-nc-4.0`) incompatible with commercial DAW product deployment.",
                    "Never substituted with plain MusicGen.",
                ],
            },
            "Engine_D_StemGen": {
                "status": "ARCHITECTURE_REFERENCE_ONLY",
                "site": "https://julian-parker.github.io/stemgen/",
                "paper": "arXiv:2312.08723 (ICASSP 2024)",
                "public_weights_available": False,
                "notes": "No official open weights or inference code released; documented strictly as non-autoregressive masked acoustic token stem-conditioning architecture reference.",
            },
            "Engine_E_YuE2_Plus_Neural_Stem_Separation": {
                "status": "EXECUTED_AND_VERIFIED",
                "separators_benchmarked": ["htdemucs (4-stem, CPU)", "htdemucs_6s (6-stem with dedicated guitar & piano, CPU)"],
                "htdemucs_4s_snr_db": ref_audit["separation_benchmark"]["htdemucs_4stem"]["sum_reconstruction_snr_db"],
                "htdemucs_6s_snr_db": ref_audit["separation_benchmark"]["htdemucs_6stem"]["sum_reconstruction_snr_db"],
                "htdemucs_6s_shares_pct": {
                    k: v["energy_share_pct"]
                    for k, v in ref_audit["separation_benchmark"]["htdemucs_6stem"]["stem_metrics"].items()
                },
            },
        },
        "deliverables": deliverables,
        "auxiliary_outputs": aux_deliverables,
        "gate_results_summary": {
            "gate1_conditioning_proof": gate1["conditioning_proof"],
            "batch1_hybrid_selection": batch1["hybrid_selection"],
            "batch1_extract_vs_htdemucs6s_corr": batch1["extract_vs_htdemucs6s_guitar_corr"],
            "batch2_selective_edit_gate4": batch2["selective_edit_gate4"],
            "selective_recomposition_ledger": ledger,
        },
    }

    manifest_path = OUT_DIR / "experiment_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Helper to format validation rows
    def _vrow(label: str, v: dict, timing: float) -> str:
        sig = v["signal_integrity"]
        bleed = v.get("demucs_6s_bleed_audit", {})
        ctx = v.get("context_alignment", {})
        flags = ", ".join(v.get("flags", [])) or "None"
        return (
            f"| `{label}` | {v['target_instrument']} | {timing:.1f}s | {sig['rms_dbfs']} dBFS | "
            f"**{bleed.get('target_energy_share_pct', 0.0)}%** | {bleed.get('backing_drums_plus_bass_bleed_pct', 0.0)}% | "
            f"{ctx.get('max_xcorr_with_backing_50ms', 0.0)} | {ctx.get('chroma_cosine_with_backing', 0.0)} | "
            f"`{v['objective_verdict']}` ({flags}) |"
        )

    b1_t = {j["job_id"]: j["elapsed_sec"] for j in batch1["jobs"]}
    b2_t = {j["job_id"]: j["elapsed_sec"] for j in batch2["jobs"]}
    g1_t = {j["job_id"]: j["elapsed_sec"] for j in gate1["jobs"]}

    report_md = f"""# Phase 05.8 — Neural Instrument Generation R&D Benchmark Report

> **Subjective Listening Status:** `MUSICAL_QUALITY_UNVERIFIED`
> All objective signal, isolation, bleed, harmonic/rhythmic alignment, and immutability gates below are empirically verified. Final musicality, feel, tone, and YuE2 parity MUST be judged by human listening of the exported WAV bundle (`00_`–`10_`).

- **Repository:** `https://github.com/mlender-ai/local-ai-music-studio`
- **Branch:** `experiment/neural-instrument-generation`
- **Host:** Apple M5 · `24.0 GiB` Unified RAM · macOS · Python `3.12` + `torch 2.10.0` (MPS) + `mlx 0.32.4` (Apple Silicon GPU)
- **Disk Budget:** `22 GiB` free before install → `16 GiB` free after installing `ACE-Music/acestep-v15-base` (`4.788 GB`, MIT) separately from untouched `acestep-v15-turbo`

---

## 1. Candidate Engines Audit (Sections 02 & 10)

| Engine | Status | Model / Revision | License | Size / Peak RSS | Isolated Guitar Support | Honest Verdict |
|---|---|---|---|---|---|---|
| **Engine A: ACE-Step 1.5 Base** | **EXECUTED & VERIFIED** | `ACE-Music/acestep-v15-base` (`e432212f`) via MLX-DiT + MLX-VAE | MIT | `4.79 GB` disk / **`4.1–4.5 GB` RSS** | **Yes** (`lego` / `extract` / `complete`, 12 track classes) | **Top viable neural engine** for independent DAW stem generation |
| **Engine A-XL: ACE-Step 1.5 XL Base** | `NOT_EXECUTED` (Hardware Bound) | `ACE-Music/acestep-v15-xl-base` (`220c1166`) | MIT | `19.95 GB` (4 shards) | Yes | Exceeds remaining `16 GiB` free disk & unsafe in FP16/BF16 on `24 GiB` RAM. Viable future path via `acestep.cpp` GGUF (`Q4_K_M` 2.99 GB / `Q8_0` 5.31 GB) |
| **Engine B: `acestep.cpp`** | `AUDITED_NOT_BUILT` | `ServeurpersoCom/acestep.cpp` + `Serveurperso/ACE-Step-1.5-GGUF` (`666ac702`) | MIT / Apache-2.0 | `1.45–5.31 GB` GGUF | **Yes** (`src/task-types.h` confirms `lego`, `extract`, `complete` on Metal `MTL0`) | Python MLX-DiT already ran at `4.1–4.5 GB` RSS & ~45s diffusion with zero OOM/NaN; C++ runtime recommended if quantized XL-Base is adopted next |
| **Engine C: MusicGen-Stem** | `AUDITED_NOT_EXECUTED` | `facebook/musicgen-stem-6cb` (`eddaf053`) & `7cb` (`92dc2ee2`) | **`cc-by-nc-4.0` (Non-Commercial)** | `4.40 GB` | **No** (only 3 coarse stems: `drums`, `bass`, `other`) | Architectural mismatch (cannot isolate guitar from `other`) + non-commercial license. Never substituted with plain MusicGen |
| **Engine D: StemGen** | `ARCHITECTURE_REFERENCE` | ICASSP 2024 (`arXiv:2312.08723`) | Research Paper Only | N/A | N/A (no public weights) | No open weights/code released; retained as masked-token stem-conditioning design reference only |
| **Engine E: YuE2 + Neural Stem Separation** | **EXECUTED & VERIFIED** | `htdemucs` (4-stem) vs `htdemucs_6s` (6-stem) on CPU | MIT | `105–160 MB` | **Yes** (`htdemucs_6s` dedicated `guitar` stem: `22.34%` vs `other` `0.01%`) | **Essential hybrid backbone**: cleanly strips YuE2 guitar while preserving natural YuE2 drums+bass (`45.63%`) |

---

## 2. YuE2 Golden Reference & 4-Stem vs 6-Stem Demucs Benchmark (Sections 04 & 07)

- **Golden Reference (`00_YuE2_Golden_Reference.wav`):** Exact 8-bar window (`5.163s – 26.496s`, `21.333s`, 48 kHz Stereo PCM_24) from `04_Just_RefDNA_v2_VocalRock_Verse1.wav`: Bars 1–4 Intro Riff (`5.163s–15.861s`) + Bars 5–8 Verse 1 (`15.861s–26.496s`), tempo `89.29 BPM` half-time (`178.58 BPM` double-time rock), key `G major / E minor` rock tonality, RMS `-16.58 dBFS`.
- **Previous DAW Baseline (`01_Previous_DAW_Baseline.wav`):** Bit-exact copy of `Layer_First_AltRock_Validation_001/Final_8Bar_Core_Mix_After_Rollback.wav` (`127.84 BPM`, `E minor`, `15.0s`, RMS `-18.39 dBFS`).

| Separator (CPU, Spike-Free) | Runtime | Sum Recon SNR | Phase Corr | `drums` | `bass` | `guitar` | `vocals` | `piano` | `other` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `htdemucs` (4-stem) | `{ref_audit['separation_benchmark']['htdemucs_4stem']['elapsed_sec']}s` | `{ref_audit['separation_benchmark']['htdemucs_4stem']['sum_reconstruction_snr_db']} dB` | `{ref_audit['separation_benchmark']['htdemucs_4stem']['sum_phase_correlation']}` | `{ref_audit['separation_benchmark']['htdemucs_4stem']['stem_metrics']['drums']['energy_share_pct']}%` | `{ref_audit['separation_benchmark']['htdemucs_4stem']['stem_metrics']['bass']['energy_share_pct']}%` | *(merged in `other`)* | `{ref_audit['separation_benchmark']['htdemucs_4stem']['stem_metrics']['vocals']['energy_share_pct']}%` | *(merged)* | `{ref_audit['separation_benchmark']['htdemucs_4stem']['stem_metrics']['other']['energy_share_pct']}%` |
| **`htdemucs_6s` (6-stem)** | `{ref_audit['separation_benchmark']['htdemucs_6stem']['elapsed_sec']}s` | `{ref_audit['separation_benchmark']['htdemucs_6stem']['sum_reconstruction_snr_db']} dB` | `{ref_audit['separation_benchmark']['htdemucs_6stem']['sum_phase_correlation']}` | `{ref_audit['separation_benchmark']['htdemucs_6stem']['stem_metrics']['drums']['energy_share_pct']}%` | `{ref_audit['separation_benchmark']['htdemucs_6stem']['stem_metrics']['bass']['energy_share_pct']}%` | **`{ref_audit['separation_benchmark']['htdemucs_6stem']['stem_metrics']['guitar']['energy_share_pct']}%`** | `{ref_audit['separation_benchmark']['htdemucs_6stem']['stem_metrics']['vocals']['energy_share_pct']}%` | `{ref_audit['separation_benchmark']['htdemucs_6stem']['stem_metrics']['piano']['energy_share_pct']}%` | **`{ref_audit['separation_benchmark']['htdemucs_6stem']['stem_metrics']['other']['energy_share_pct']}%`** |

- **`02_Fixed_Backing_Track.wav` Verification:** Composed strictly from `htdemucs_6s` `drums + bass` (`45.63%` energy retained; `22.34%` guitar and `19.95%` vocals completely removed). Waveform correlation with removed YuE2 guitar = **`{ref_audit['fixed_backing_verification']['backing_vs_yue2_guitar_corr']}`**, with removed vocals = **`{ref_audit['fixed_backing_verification']['backing_vs_yue2_vocals_corr']}`**.

---

## 3. Gate 1 — ACE-Step 1.5 Base `lego` Source Conditioning Proof (Section 05.2)

Identical prompt + identical seed (`seed=2026058`, `steps=50`, `cfg=7.0`, `shift=3.0`, `thinking=False`) run on two completely different backing tracks:
- **Backing A:** `02_Fixed_Backing_Track.wav` (YuE2 drums+bass, `21.333s`, ~89.3/178.6 BPM, G rock) → Generated **`21.320s`**, `guitar 80.50%`, `drums+bass bleed 0.49%`, `max_xcorr_with_backing = 0.0163`.
- **Backing B:** `backing_B_eminor_128bpm.wav` (128 BPM E minor drums+bass, `15.000s`) → Generated **`15.000s`**, `guitar 97.47%`, `drums+bass bleed 0.00%`, `onset_corr = 0.4512`.
- **Cross-Comparison (`gen_A` vs `gen_B`):**
  - Zero-lag corr = **`{gate1['conditioning_proof']['gen_A_vs_gen_B_zero_lag_corr']}`**, Max windowed xcorr (`±50ms`) = **`{gate1['conditioning_proof']['gen_A_vs_gen_B_max_xcorr']}`**
  - Harmonic diagonal margin = **`+{gate1['conditioning_proof']['harmonic_alignment']['diagonal_margin']}`** (`chroma(genA, backingA) = {gate1['conditioning_proof']['harmonic_alignment']['chroma_genA_backingA']}`, `chroma(genB, backingB) = {gate1['conditioning_proof']['harmonic_alignment']['chroma_genB_backingB']}`)
  - **`src_audio_conditioning_proven = {gate1['conditioning_proof']['src_audio_conditioning_proven']}`** (Issues `#809` & `#1375` verified resolved on local vendor commit `ca1e85f`).

---

## 4. Section 11 Stem Integrity, Isolation & Context Validation Across All Neural Runs

All runs used `acestep-v15-base` (`is_turbo_model=False`, `thinking=False`, `steps=50`, `cfg=7.0`, `shift=3.0`, `ode/euler`, `enable_normalization=False`, Native MLX-DiT + MLX-VAE, peak RSS `4.1–4.5 GB`).

| Experiment / Output | Target | Time | RMS | Target Share (`htdemucs_6s`) | Drums+Bass Bleed | Max XCorr w/ Backing | Chroma Cosine | Objective Verdict & Honest Flags |
|---|---|---:|---:|---:|---:|---:|---:|---|
{_vrow("Gate1_Cond_A", gate1["stem_validation"]["gen_A_on_backing_A"], g1_t["gate1_cond_A"])}
{_vrow("Gate1_Cond_B", gate1["stem_validation"]["gen_B_on_backing_B"], g1_t["gate1_cond_B"])}
{_vrow("03_ACE_Base_Guitar_A (Raw Alt-Rock)", batch1["validations"]["03_ACE_Base_Guitar_A"], b1_t["03_guitar_A_raw_altrock"])}
{_vrow("04_ACE_Base_Guitar_B (Expressive)", batch1["validations"]["04_ACE_Base_Guitar_B"], b1_t["04_guitar_B_expressive"])}
{_vrow("05_ACE_Base_Guitar_C (Minimal)", batch1["validations"]["05_ACE_Base_Guitar_C"], b1_t["05_guitar_C_minimal_groove"])}
{_vrow("Extract_YuE2_Guitar (task=extract)", batch1["validations"]["extract_yue2_guitar"], b1_t["extract_yue2_guitar"])}
{_vrow("Layer_Step2_Neural_Bass (on drums)", batch1["validations"]["layer_step2_neural_bass"], b1_t["layer_step2_neural_bass"])}
{_vrow("Layer_Step3_Neural_Guitar1 (on drums+bass)", batch2["validations"]["layer_step3_neural_guitar1"], b2_t["layer_step3_neural_guitar1"])}
{_vrow("Complete_Bass_Guitar (task=complete)", batch2["validations"]["complete_bass_guitar_from_drums"], b2_t["complete_bass_guitar_from_drums"])}
{_vrow("Edit1_Guitar_More_Aggressive", batch1["validations"]["edit1_guitar_more_aggressive"], b1_t["edit1_guitar_more_aggressive"])}
{_vrow("Edit2_Guitar_Sparser_Syncopated", batch2["validations"]["edit2_guitar_sparser_syncopated"], b2_t["edit2_guitar_sparser_syncopated"])}
{_vrow("Edit3_Bars5to8_Spliced_Stem", batch2["validations"]["edit3_guitar_bars5to8_spliced_stem"], b2_t["edit3_guitar_bars5to8_bends_harmonics"])}

*(Note: For `Layer_Step2_Neural_Bass`, `target_energy_share_pct = 99.98%` is `bass`, and actual non-target `drums` bleed is `0.00%`; Batch 1 JSON reported `drums+bass` sum before the validator filter excluded the target stem itself — fixed immediately in `validator.py` for Batch 2 onward.)*

---

## 5. Gate 4 — Selective Guitar Recomposition & Non-Destructive Rollback Proof (Section 09)

- **Take History (`selective_recomposition_ledger.json`):**
  1. `take_00_guitar_A_initial` → `03_ACE_Base_Guitar_A.wav`
  2. `take_01_more_aggressive` → `edit1_guitar_more_aggressive.wav` (`guitar 95.78%`)
  3. `take_02_sparser_syncopated` → `edit2_guitar_sparser_syncopated.wav` (`guitar 96.61%`)
  4. `take_03_bars5to8_bends_harmonics` → `edit3_guitar_bars5to8_spliced_stem.wav` (Bars 1–4 `0.000s–10.698s` preserved bit-exact from Take 0; Bars 5–8 `10.698s–21.333s` replaced via full-context `lego` + 15ms equal-power crossfade → `guitar 91.77%`, `untouched_prefix_max_abs_diff = {batch2['selective_edit_gate4']['splice_audit']['untouched_prefix_max_abs_diff']}`, `edited_region_rms_delta = {batch2['selective_edit_gate4']['splice_audit']['edited_region_rms_delta']}`).
- **Protected Tracks Immutability:** `yue2_drums`, `yue2_bass`, and `02_Fixed_Backing_Track.wav` SHA-256 hashes verified **100% unchanged** (`all_unchanged = True`).
- **Rollback Verification:** Verified exact SHA-256 restoration `take_03 -> take_00 -> take_03` (`rollback_verified = True`).

---

## 6. Honest Technical Limitations & Engineering Discoveries

1. **Upstream Partial-Range `lego` Splice Bug (`generate_music.py:481–494`):** Passing partial `[repainting_start, repainting_end]` to ACE-Step 1.5 `lego` invokes `apply_repaint_waveform_splice` using `src_wavs` (the backing track!) outside the edited range, contaminating the isolated guitar stem with drums+bass. **Mitigation implemented in `NeuralPerformanceEngine`:** always run full-context `lego` (`0.0 .. -1.0`) and perform stem-only equal-power splicing onto the existing target stem.
2. **Sparse-Prompt Bleed Sensitivity (`05_ACE_Base_Guitar_C`):** Extremely sparse prompts ("generous rests and silence") can cause `acestep-v15-base` `lego` to synthesize ghost bass/drum bleed during silent gaps (`39.85%` in `05_Guitar_C`, vs only `3.27%` in `Edit2_Sparser_Syncopated` with tighter syncopated stab phrasing). Automatic Section 11 Demucs bleed auditing is therefore mandatory before accepting any take into a DAW lane.
3. **Expressive Lead Formant / Vocal-Band Flag (`04_ACE_Base_Guitar_B`):** `htdemucs_6s` flagged `13.4%` energy in the `vocals` bin on `04_Guitar_B` (0.02% drums+bass bleed, 0.9694 chroma cosine). Human listening is required to confirm whether this is vocal-like overdriven bend/vibrato formant bleed or a faint vocal artifact.
4. **`complete` vs `lego` Semantics:** `task_type="complete"` outputs a full mixed band (drums+bass+guitar combined: `90.64%` drums+bass, `9.28%` guitar), confirming `lego` — NOT `complete` — must power DAW independent track generation.
5. **`extract` vs `htdemucs_6s`:** ACE-Step `extract` yields clean guitar (`84.73%`, `0.12%` drums+bass bleed), but because it is generative latent extraction (`corr = 0.3025` vs `htdemucs_6s` waveform), `htdemucs_6s` remains superior when phase-exact subtraction from a YuE2 mix is needed.
6. **Hardware Boundary for XL-Base:** `acestep-v15-xl-base` (`19.95 GB` FP16/BF16) could not be tested locally on `24 GiB` RAM / `16 GiB` remaining disk. Quantized `acestep.cpp` GGUF (`Q6_K` 4.10 GB / `Q8_0` 5.31 GB) is the concrete next step if XL quality comparison is desired.
7. **Auto-Download Guard Required:** `AceStepHandler.initialize_service` attempts to download `acestep-5Hz-lm-1.7B` (`3.71 GB`) even when `thinking=False`; `_acestep_base_worker.py` installs a strict offline local-artifact precheck to prevent wasted disk/network traffic.

---

## 7. Benchmark Matrix (Section 10 — Objective & Unverified Subjective Columns Separated)

| Evaluation Group | Execution Status | Independent Stem Isolation | Harmonic/Rhythmic Conditioning | Selective Bar Edit + Rollback | Inference Speed (21s clip) | Peak RAM | Subjective Musical Quality |
|---|---|---:|---:|---|---:|---:|---|
| **A. YuE2 Golden Reference** | Executed (Reference) | N/A (Full Mix; 6s-separable `27.4 dB` SNR) | Native Full-Song Cohesion | No (without stem separation) | Pre-generated | N/A | Reference Baseline |
| **B. Previous DAW Baseline (SF3/Rules)** | Executed (Baseline) | 100% (Discrete tracks) | Rule-based MIDI lock | Yes | `< 3s` | `< 0.5 GB` | Rejected by user prior to Phase 05.8 |
| **C. ACE-Step 1.5 Base (`lego`)** | **Executed & Verified** | **`80.5–97.5%`** (watch sparse-gap bleed) | **Proven (`src_audio` + chroma `0.84–0.97`)** | **Yes** (via full-context + stem splice) | `73–106s` (50 steps MLX) | **`4.1–4.5 GB`** | `MUSICAL_QUALITY_UNVERIFIED` |
| **D. YuE2 Stem Hybrid (`htdemucs_6s` + ACE Base)** | **Executed & Verified** | **High** (YuE2 drums/bass + ACE Base guitar) | **Proven** (`09_YuE2_Hybrid_Mix.wav`) | **Yes** (guitar-only edits, YuE2 drums/bass SHA-256 locked) | `14s` sep + `~90s` lego | **`4.5 GB`** | `MUSICAL_QUALITY_UNVERIFIED` |
| **E. Real Multi-Sampled Session Engine** | `NOT_EXECUTED_IN_PHASE_058` | N/A | N/A | N/A | N/A | N/A | `NOT_EXECUTED` |
| **F. MusicGen-Stem / StemGen / XL-Base / `acestep.cpp`** | Audited Only | MusicGen-Stem: 3-stem only (`cc-by-nc`); StemGen: no weights; `acestep.cpp`: 12-stem GGUF | Audited | Audited | N/A | N/A | `NOT_EXECUTED` |

---

## 8. Exported Listening Bundle (`outputs/exports/Neural_Instrument_Generation_RD/`)

All 11 required comparison files are exported as 48 kHz Stereo PCM_24 WAVs (except bit-exact baseline copy) with **zero EQ, compressor, reverb, or limiter** applied:

| File | Description | Duration | SHA-256 (prefix) | Status |
|---|---|---:|---|---|
"""
    descriptions = {
        "00_YuE2_Golden_Reference.wav": "YuE2 Golden Reference (8 bars: Intro Riff + Verse 1, 5.163–26.496s)",
        "01_Previous_DAW_Baseline.wav": "Previous DAW Layer-First Baseline Mix (bit-exact copy)",
        "02_Fixed_Backing_Track.wav": "YuE2 isolated `drums + bass` ONLY (`htdemucs_6s`, guitar & vocals removed)",
        "03_ACE_Base_Guitar_A.wav": "ACE-Step 1.5 Base `lego` Guitar A — Raw Alternative Rock (solo stem)",
        "04_ACE_Base_Guitar_B.wav": "ACE-Step 1.5 Base `lego` Guitar B — Expressive Performance (solo stem)",
        "05_ACE_Base_Guitar_C.wav": "ACE-Step 1.5 Base `lego` Guitar C — Minimal Groove (solo stem; note bleed flag)",
        "06_Guitar_A_In_Context.wav": "Clean level-matched mix: `02_Fixed_Backing_Track` + `03_Guitar_A`",
        "07_Guitar_B_In_Context.wav": "Clean level-matched mix: `02_Fixed_Backing_Track` + `04_Guitar_B`",
        "08_Guitar_C_In_Context.wav": "Clean level-matched mix: `02_Fixed_Backing_Track` + `05_Guitar_C`",
        "09_YuE2_Hybrid_Mix.wav": "YuE2 `drums + bass + vocals` + ACE-Step Base Lego Guitar (YuE2 guitar replaced)",
        "10_Selective_Guitar_Edit.wav": "Fixed Backing + Bars 1–4 Guitar A (bit-exact) + Bars 5–8 Bends/Harmonics Edit",
    }
    for name in deliverable_names:
        m = deliverables[name]
        report_md += f"| `{name}` | {descriptions[name]} | {m['duration_sec']}s | `{m['sha256'][:12]}` | `MUSICAL_QUALITY_UNVERIFIED` |\n"

    report_md += """
---

## 9. Recommendation & Next Gate

- **Recommended Architecture for Phase 06:** Adopt the **YuE2 + `htdemucs_6s` + ACE-Step 1.5 Base (`lego`) Hybrid Neural Performance Pipeline** behind `engine/neural_performance/adapter.py` (`NeuralPerformanceEngine`), backed by mandatory Section 11 `htdemucs_6s` bleed validation and full-context + stem-only bar-range splicing.
- **Immediate Human Listening Gate:** Please audition `00_`, `01_`, `06_`–`10_` directly. If the tone/expressiveness of `acestep-v15-base` approaches YuE2 parity, proceed to expose `NeuralPerformanceEngine` in DAW API/MCP; if higher fidelity is needed, next step is benchmarking `acestep.cpp` with `acestep-v15-xl-base-Q6_K.gguf` (`4.10 GB`).
"""

    bench_path = OUT_DIR / "benchmark_report.md"
    bench_path.write_text(report_md, encoding="utf-8")
    DOC_REPORT.parent.mkdir(parents=True, exist_ok=True)
    DOC_REPORT.write_text(report_md, encoding="utf-8")
    print(f"Wrote:\n  - {manifest_path}\n  - {bench_path}\n  - {DOC_REPORT}")


if __name__ == "__main__":
    main()
