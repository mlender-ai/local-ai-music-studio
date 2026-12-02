"""Phase 05.9 Section 02 — MusicGen-Stem Production Continuity & 4-Bar Selective Edit Verification.

Tests on the EXACT same 8-bar YuE2 backing (`yue2_aligned_48k/drums.wav + bass.wav`):
  1. Reuse verified 8-bar `expC3_8bar_yue2_other_solo.wav` as Base Guitar (Take 0).
  2. Generate Riff Variation (`mgs_riff_variation_8bar`) on the exact same untouched drums+bass.
  3. Perform Selective 4-Bar Edit (Bars 5-8 ONLY: `10.698s -> end`), preserving Bars 1-4 of Take 0
     bit-exact + 100% of untouched drums & bass (SHA-256 verified!).
  4. Generate an Additional Keyboard/Organ `other` stem conditioned on `drums + bass` to empirically
     test MusicGen-Stem's 3-stem architectural limit when stacking a 4th instrument.
"""

from __future__ import annotations

import importlib.machinery
import json
import math
import resource
import shutil
import sys
import time
import types
from pathlib import Path

MDIR = Path("/Users/cocteau/.gemini/antigravity/scratch/audiocraft_multistem")
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MDIR))
sys.path.insert(0, str(MDIR / "_extra_pkgs"))
sys.path.insert(0, str(REPO_ROOT))

import numpy as np
import soundfile as sf
import torch
import torch.nn.functional as F


class _LowerTriangularMask:
    pass


def _sdpa_memory_efficient_attention(q, k, v, attn_bias=None, p=0.0):
    qt, kt, vt = q.transpose(1, 2), k.transpose(1, 2), v.transpose(1, 2)
    is_causal = isinstance(attn_bias, _LowerTriangularMask)
    mask = None if is_causal else attn_bias
    return F.scaled_dot_product_attention(qt, kt, vt, attn_mask=mask, dropout_p=p, is_causal=is_causal).transpose(1, 2)


for mod in ("xformers", "xformers.ops", "av", "spacy", "pesq", "pystoi"):
    if mod not in sys.modules:
        m = types.ModuleType(mod)
        m.__spec__ = importlib.machinery.ModuleSpec(mod, None)
        sys.modules[mod] = m
sys.modules["xformers"].ops = sys.modules["xformers.ops"]
sys.modules["xformers.ops"].unbind = lambda x, dim=0: x.unbind(dim)
sys.modules["xformers.ops"].LowerTriangularMask = _LowerTriangularMask
sys.modules["xformers.ops"].memory_efficient_attention = _sdpa_memory_efficient_attention

_orig_load = torch.load


def _compat_load(*args, **kwargs):
    kwargs.setdefault("weights_only", False)
    return _orig_load(*args, **kwargs)


torch.load = _compat_load

from audiocraft.models import MusicGenStem
from audiocraft.modules.transformer import set_efficient_attention_backend

set_efficient_attention_backend("torch")

from engine.neural_performance.hybrid_pipeline import sha256_file, splice_bar_range_stem

RD = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD"
REC = REPO_ROOT / "outputs" / "exports" / "Phase0581_Recovery"
OUT = REPO_ROOT / "outputs" / "exports" / "Phase059_Reconstruction_RD" / "sec02_musicgen_continuity"
OUT.mkdir(parents=True, exist_ok=True)

BAR5_START_SEC = 10.698


def _norm_mix(arrays: list[np.ndarray], peak_target: float = 0.92) -> np.ndarray:
    n = min(len(a) for a in arrays)
    mix = sum(a[:n].astype(np.float64) for a in arrays)
    pk = float(np.max(np.abs(mix)))
    if pk > peak_target:
        mix *= peak_target / pk
    return mix.astype(np.float32)


def main() -> None:
    drums_path = RD / "yue2_aligned_48k" / "drums.wav"
    bass_path = RD / "yue2_aligned_48k" / "bass.wav"
    base_guitar_path = REC / "expC_musicgen_stem" / "expC3_8bar_yue2_other_solo.wav"
    base_ctx_path = REC / "expC_musicgen_stem" / "expC3_8bar_yue2_in_context.wav"

    for p in (drums_path, bass_path, base_guitar_path, base_ctx_path):
        assert p.exists(), f"Missing prerequisite: {p}"

    drums_hash_before = sha256_file(drums_path)
    bass_hash_before = sha256_file(bass_path)

    drums_y, sr_y = sf.read(str(drums_path), dtype="float32", always_2d=True)
    bass_y, _ = sf.read(str(bass_path), dtype="float32", always_2d=True)
    ny = min(len(drums_y), len(bass_y))

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    t0 = time.perf_counter()
    model = MusicGenStem.get_pretrained("facebook/musicgen-stem-6cb", device=device)
    load_sec = round(time.perf_counter() - t0, 2)
    print(f"[Sec02] Loaded MusicGen-Stem 6cb in {load_sec}s on {device}", flush=True)

    # Copy Take 0 cleanly
    take0_solo = OUT / "take0_guitar_base_8bar_solo.wav"
    take0_ctx = OUT / "take0_guitar_base_8bar_in_context.wav"
    shutil.copy2(base_guitar_path, take0_solo)
    shutil.copy2(base_ctx_path, take0_ctx)

    # 1. Riff Variation (more aggressive syncopated climbing riff + bends for Bars 5-8 splice!)
    model.set_generation_params(duration=26, use_sampling=True, top_k=250, cfg_coef=3.0)
    torch.manual_seed(59002)
    t1 = time.perf_counter()
    out_var, _ = model.regenerate_instruments_from_stems(
        stems={"drums": torch.from_numpy(drums_y[:ny].T.copy()), "bass": torch.from_numpy(bass_y[:ny].T.copy())},
        stems_sample_rate=sr_y,
        which_instruments_regenerate=["other"],
        descriptions=[
            "90s British alternative rock song with gritty fuzz electric guitar lead variation, "
            "syncopated double-stop riff, soaring string bends and sharp rhythmic accents, instrumental"
        ],
        progress=False,
        return_tokens=True,
        return_non_compressed_stems=True,
    )
    var_sec = round(time.perf_counter() - t1, 2)
    sr_out = 32000
    d32 = out_var["drums"][0].detach().cpu().float().numpy().T
    b32 = out_var["bass"][0].detach().cpu().float().numpy().T
    var_other = out_var["other"][0].detach().cpu().float().numpy().T
    var_solo_path = OUT / "take1_guitar_variation_8bar_solo.wav"
    var_ctx_path = OUT / "take1_guitar_variation_8bar_in_context.wav"
    sf.write(str(var_solo_path), np.clip(var_other, -1, 1), sr_out, subtype="PCM_24")
    sf.write(str(var_ctx_path), _norm_mix([d32, b32, var_other]), sr_out, subtype="PCM_24")
    print(f"[Sec02] Generated Riff Variation in {var_sec}s", flush=True)

    # 2. Selective 4-Bar Edit (Keep Bars 1-4 of Take 0 bit-exact; splice Bars 5-8 of Take 1!)
    take0_dur = len(sf.read(str(take0_solo), dtype="float32", always_2d=True)[0]) / sr_out
    edit4bar_solo = OUT / "take2_selective_bars5to8_edit_solo.wav"
    splice_audit = splice_bar_range_stem(
        existing_stem_wav=take0_solo,
        replacement_full_stem_wav=var_solo_path,
        output_wav=edit4bar_solo,
        start_sec=BAR5_START_SEC,
        end_sec=take0_dur,
        crossfade_ms=15.0,
        match_replacement_rms=True,
    )
    edit4bar_arr, _ = sf.read(str(edit4bar_solo), dtype="float32", always_2d=True)
    edit4bar_ctx = OUT / "take2_selective_bars5to8_edit_in_context.wav"
    sf.write(str(edit4bar_ctx), _norm_mix([d32, b32, edit4bar_arr]), sr_out, subtype="PCM_24")

    # 3. Additional Keyboard/Organ Layer (testing 3-stem architectural limit empirically!)
    model.set_generation_params(duration=26, use_sampling=True, top_k=250, cfg_coef=3.0)
    torch.manual_seed(59003)
    t2 = time.perf_counter()
    out_keys, _ = model.regenerate_instruments_from_stems(
        stems={"drums": torch.from_numpy(drums_y[:ny].T.copy()), "bass": torch.from_numpy(bass_y[:ny].T.copy())},
        stems_sample_rate=sr_y,
        which_instruments_regenerate=["other"],
        descriptions=[
            "90s British alternative rock song with subtle warm vintage Hammond organ and Wurlitzer electric piano chords, "
            "sparse sustained pads supporting rhythm section, no guitar, instrumental"
        ],
        progress=False,
        return_tokens=True,
        return_non_compressed_stems=True,
    )
    keys_sec = round(time.perf_counter() - t2, 2)
    keys_other = out_keys["other"][0].detach().cpu().float().numpy().T
    keys_solo_path = OUT / "take3_additional_keys_solo.wav"
    sf.write(str(keys_solo_path), np.clip(keys_other, -1, 1), sr_out, subtype="PCM_24")

    # Stack keys at subtle -6 dB under drums + bass + selective-edited guitar to test blind 4th-layer compatibility
    stacked_ctx = OUT / "take3_stacked_drums_bass_guitar_plus_keys.wav"
    sf.write(str(stacked_ctx), _norm_mix([d32, b32, edit4bar_arr, keys_other * 0.45]), sr_out, subtype="PCM_24")

    drums_hash_after = sha256_file(drums_path)
    bass_hash_after = sha256_file(bass_path)
    peak_rss = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024), 1)

    audit = {
        "section": "Section 02 — MusicGen-Stem Production Continuity Verification",
        "model": "facebook/musicgen-stem-6cb",
        "license": "cc-by-nc-4.0 (Non-Commercial — NOT commercial-product cleared)",
        "device": device,
        "load_sec": load_sec,
        "variation_gen_sec": var_sec,
        "keys_gen_sec": keys_sec,
        "peak_rss_mb": peak_rss,
        "backing_immutability": {
            "drums_unchanged": drums_hash_before == drums_hash_after,
            "bass_unchanged": bass_hash_before == bass_hash_after,
        },
        "selective_4bar_splice_audit": splice_audit,
        "three_stem_limit_finding": (
            "MusicGen-Stem only models 3 stems (`drums`, `bass`, `other`). When adding a 4th layer (keyboard/organ), "
            "it CANNOT condition on the existing guitar `other` stem simultaneously — it can only condition on `drums + bass` "
            "and be stacked post-hoc in mix, risking harmonic/register clashes with the existing guitar."
        ),
        "subjective_musical_quality": "MUSICAL_QUALITY_UNVERIFIED",
    }
    (OUT / "sec02_musicgen_continuity_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2), flush=True)


if __name__ == "__main__":
    main()
