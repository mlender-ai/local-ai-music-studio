#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' Rev2 — Zone 1 Surgical Intro Upgrade.

User Feedback Addressed:
  1. "사막드론 + 솔로첼로가 더 길었으면좋겠어 (40초대까지 서사를 이어가는 느낌)"
  2. "그리고 팜뮤트 보다는 클린 기타 아르페지오 2:33에 나오는 느낌이 더 좋거든 팜뮤트대신에 아르페지오 느낌으로 교체해주면 좋겠어."

Surgical Strategy (Phase 08 Upgraded Apple Metal `yue-edit`):
  - Preserves `ds01_s1_D` `0:00..13.00s` (beloved desert analog drone + solo cello) BIT-EXACT.
  - Preserves `ds01_s1_D` `47.36..74.00s` (iconic Marshall overdriven main riff + live drums + Iron Battalion launch) BIT-EXACT.
  - Re-performs ONLY `13.00..47.36s` (frames `325..1184`, replacing the 16-bar palm-mute pulse) with extended haunting solo cello
    narrative + desert analog drone + shimmering atmospheric clean electric guitar arpeggios (2:33 Desert Silence aesthetic),
    using bidirectional KV-rewind join scoring + windowed NAR RePaint + sample-exact halo splice!
  - Tests 3 candidates:
      I1: score_contrastive (cfg=1.70, seed=9101) — explicitly suppresses orig palm-mute ABC & palm-mute style
      I2: score_contrastive (cfg=1.95, seed=9102) — stronger contrastive steering away from palm-mute
      I3: score_guided      (cfg=1.65, seed=9103) — pure positive score guidance control
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import scan_audio_integrity, validate_yue2_style_prompt
from engine.yue2_studio.assets import sha256_file
from engine.yue2_studio.editing_engine import (
    DEFAULT_MODEL_GGUF,
    DEFAULT_VAE_GGUF,
    DEFAULT_YUE_EDIT,
)
from engine.yue2_studio.protection import (
    DEFAULT_FADE_SAMPLES,
    DEFAULT_VAE_HALO_FRAMES,
    splice_window_preserving_original,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_01_Frontier_Command"
S1_DIR = OUT_ROOT / "01_stage1_foundation"
Z1_DIR = OUT_ROOT / "07_rev2_zone1_intro_edit"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_rev2_z1"
)
Z1_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

PARENT_WAV = S1_DIR / "ds01_s1_D_symphprog_self_cfg150_s8201.wav"
PARENT_TOK = S1_DIR / "ds01_s1_D_symphprog_self_cfg150_s8201_tokens.csv"
PARENT_LAT = S1_DIR / "ds01_s1_D_symphprog_self_cfg150_s8201_latents.vae"
PARENT_ABC = S1_DIR / "ds01_s1_D_symphprog_self_cfg150_s8201_score.abc"
PARENT_REQ = json.loads((S1_DIR / "ds01_s1_D_symphprog_self_cfg150_s8201_request.json").read_text(encoding="utf-8"))

START_FRAME = 325   # 13.00s — right as opening solo cello finishes phrase 2, BEFORE palm-mute enters at 13.2s
STOP_FRAME = 1184   # 47.36s — exact beat BEFORE heavy Marshall riff slams in at 47.45s
ALLOWED_COUNTS = [748, 801, 854, 859, 908]  # 14..17 bars at 112.35 BPM -> intro lands cleanly in 43-49s!

STYLE_NEW = (
    "pure instrumental cinematic progressive rock and symphonic sci-fi military game soundtrack, "
    "112 bpm, D minor, spacious atmospheric 4/4 narrative introduction, "
    "continuing the haunting expressive solo cello melody and deep vast dark desert analog synthesizer drone "
    "for an unhurried cinematic 45-second storytelling arc, "
    "gradually weaving in wide shimmering crystalline clean electric guitar arpeggios with lush warm stereo reverb "
    "and delicate acoustic space, deeply emotional mournful solo cello phrases soaring over flowing open clean electric guitar arpeggios "
    "and subtle warm low string swells building quiet desert frontier tension, "
    "swelling dramatically in the final two bars with resonant orchestral cello and live acoustic tom pickup "
    "right into the explosive heavy Marshall overdriven electric guitar main riff, "
    "clear wide dynamic studio mix, pure instrumental"
)

NEGATIVE_STYLE = (
    "palm-muted guitar chug, palm mute, muted rhythmic bass pulse, staccato ticking rhythm, "
    "dry muted 16th-note chugging, heavy metal distortion during intro, vocals, singing, human voice"
)


def build_arpeggio_cello_abc(orig_abc: str) -> str:
    """Replace ONLY Bars 8..22 (palm-mute D,3D,3D,2 lines 17..37) with lyrical solo cello + flowing clean D-minor guitar arpeggios."""
    lines = orig_abc.splitlines()
    # Keep header + Bars 1..6 (`lines[:16]`) intact, replace Bars 7..22 (`lines[16:37]`), keep Bar 23+ (`lines[37:]`) intact!
    # Verify exact anchor lines
    assert lines[16].startswith("Z|z4B2B2B2G2A4-"), f"Unexpected line 17: {lines[16]}"
    assert lines[36].startswith("D,D,D,D,D,D,D,D,_E,E,E,E,F,F,F,F,|D,2D,D,2D,2D,z2D,2_E2D2"), f"Unexpected line 37: {lines[36]}"

    replacement_mid = [
        # Bar 5-8: keep opening solo cello phrase 2 -> long sustained cello narrative note (NO palm-mute!)
        "Z|z4B2B2B2G2A4-|A12G2F2|E8D8|",
        'V: Vocal',
        '"Dm"z16|"Bb"z16|"C"z16|"Dm"z16|',
        'V: Ins',
        # Bars 9-12 (~17-26s): Expressive solo cello storytelling over wide desert drone + first sparse clean guitar arpeggio
        "d8-d4c2B2|A6F2B4d4|c8G4E4|F8A8|",
        'V: Vocal',
        '"Dm"z16|"Bb"z16|"Gm"z16|"A7"z16|',
        'V: Ins',
        # Bars 13-16 (~26-34s): Shimmering flowing clean electric guitar arpeggio (2:33 Desert Silence feel) + soaring cello
        "D2A2d2f2e2d2A2F2|B,2F2B2d2c2B2F2D2|G,2D2G2B2A2G2D2B,2|A,2E2A2^c2e8|",
        'V: Vocal',
        '"Dm"z16|"C"z16|"Bb"z16|"Gm"z16|',
        'V: Ins',
        # Bars 17-20 (~34-43s): Flowing clean guitar arpeggios weaving with high-register solo cello narrative climax
        "D2A2d2f2a4f2d2|C2G2c2e2g4e2c2|B,2F2B2d2f4d2B2|G,2D2G2B2d4B2G2|",
        'V: Vocal',
        '"Bb"z16|"A7"z16|"Dm"z16|"Dm"z16|',
        'V: Ins',
        # Bars 21-22 (~43-47.4s): Clean arpeggio + rising cello swell into exact original Bar 23 Marshall riff drop!
        "B,2F2B2d2f2d2B2F2|A,2E2A2^c2e4A4|D,2D,D,2D,2D,z2D,2_E2D2|D,2D,D,2D,2D,z2D,2_E2C2|",
    ]
    # Note: line 36 had 4 bars: [palm-mute, riff1, riff2, riff3]. We already put riff1 & riff2 at end of replacement_mid,
    # and line 37 is `"Dm"z16...` so let's keep exact bar alignment with lines[37:]!
    # Actually let's check line 36's 4 bars: bar1=palm-mute, bar2=riff1, bar3=riff2, bar4=riff3.
    # Replace bar1 with A7 arpeggio swell and keep bar2, bar3, bar4 untouched!
    replacement_mid[-1] = (
        "A,2E2A2^c2e4A4|D,2D,D,2D,2D,z2D,2_E2D2|D,2D,D,2D,2D,z2D,2_E2C2|D,2D,D,2D,2D,z2D,2_E2D2|"
    )
    return "\n".join(lines[:16] + replacement_mid + lines[37:]) + "\n"


def run_candidate(
    cid: str,
    *,
    cfg_mode: str,
    cfg_scale: float,
    lm_seed: int,
    orig_abc: str,
    new_abc: str,
) -> dict:
    cdir = Z1_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = cdir / f"{cid}_full.wav"

    spec = {
        "op": "retake",
        "style": STYLE_NEW,
        "lyrics": PARENT_REQ["lyrics"],
        "abc": new_abc,
        "cot": "full",
        "orig_style": PARENT_REQ["style"],
        "orig_lyrics": PARENT_REQ["lyrics"],
        "orig_abc": orig_abc,
        "orig_cot": "full",
        "old_tokens_path": str(PARENT_TOK),
        "old_latents_path": str(PARENT_LAT),
        "noise_runs": [[int(PARENT_REQ["seed"]), 0, 1850]],
        "start": START_FRAME,
        "stop": STOP_FRAME,
        "allowed_counts": ALLOWED_COUNTS,
        "join_frames": 75,
        "join_step": 1,
        "allow_end": False,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": cfg_mode,
        "ar_context_limit": START_FRAME,  # ONLY pure 0:00..13.0s cello+drone prefix! Zero palm-mute inertia!
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 1.0,
            "top_p": 0.95,
            "top_k": 50,
            "repetition_penalty": 1.05,
            "penalty_window": 128,
        },
        "score_natural": True,
        "decode_window_only": True,
        "out_tokens_path": str(out_tok),
        "out_latents_path": str(out_lat),
        "out_window_wav_path": str(win_wav),
        "out_report_path": str(out_rep),
    }
    if cfg_mode == "score_contrastive":
        spec["negative_style"] = NEGATIVE_STYLE
        spec["negative_abc"] = orig_abc

    spec_p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [
        str(DEFAULT_YUE_EDIT),
        "--model", str(DEFAULT_MODEL_GGUF),
        "--vae", str(DEFAULT_VAE_GGUF),
        "--spec", str(spec_p),
        "--max-seq", "16384",
    ]
    print(f"\n=== [{cid}] Running Metal yue-edit ({cfg_mode}, cfg={cfg_scale}, seed={lm_seed}) ===", flush=True)
    t0 = time.perf_counter()
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    wall = round(time.perf_counter() - t0, 2)
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] yue-edit failed ({res.returncode}):\n{res.stderr[-2000:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    print(f"  Done in {wall}s | chosen_frames={yue_rep['chosen_frames']} ({yue_rep['chosen_frames']*0.04:.2f}s) | total_new_frames={yue_rep['total_new_frames']} ({yue_rep['total_new_frames']*0.04:.2f}s)", flush=True)

    # Sample-exact splice preserving 0:00..13.0s AND 47.4..74.0s BIT-EXACT!
    prot = splice_window_preserving_original(
        str(PARENT_WAV),
        str(win_wav),
        str(out_wav),
        decode_low_frame=int(yue_rep["decode_low_frame"]),
        total_new_frames=int(yue_rep["total_new_frames"]),
        changed_start_frame=int(yue_rep["changed_start_frame"]),
        changed_stop_frame=int(yue_rep["changed_stop_frame"]),
        region_start_frame=START_FRAME,
        region_stop_frame=STOP_FRAME,
        chosen_frames=int(yue_rep["chosen_frames"]),
        vae_halo_frames=int(yue_rep.get("vae_halo_frames", DEFAULT_VAE_HALO_FRAMES)),
        fade_samples=DEFAULT_FADE_SAMPLES,
        expected_original_sha256=sha256_file(PARENT_WAV),
        match_legacy_window_gain=False,
    )

    arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
    peak = float(np.max(np.abs(arr)))
    arr_norm = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    ai = scan_audio_integrity(arr_norm, sr)

    new_drop_sec = (START_FRAME + int(yue_rep["chosen_frames"])) * 0.04

    # CPU Demucs audit of the edited intro region (`13.0s..new_drop_sec`)
    sep_dir = Z1_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / out_wav.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(out_wav)],
            check=True,
        )
    stems_edit = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        s_arr, s_sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = s_arr[int(13.2 * s_sr) : int((new_drop_sec - 0.5) * s_sr)]
        stems_edit[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    # Export audition MP3 (`0:00..new_drop_sec+16s` so we hear opening cello -> edit -> Marshall riff drop!)
    tmp_norm = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp_norm), arr_norm.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud_mp3 = AUD_DIR / f"{cid}_0m00_to_riff.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.0", "-t", f"{new_drop_sec + 16.0:.2f}",
         "-i", str(tmp_norm), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
        check=True,
    )
    tmp_norm.unlink(missing_ok=True)

    return {
        "candidateId": cid,
        "cfgMode": cfg_mode,
        "cfgScale": cfg_scale,
        "lmSeed": lm_seed,
        "wallSec": wall,
        "chosenFrames": int(yue_rep["chosen_frames"]),
        "newDropSec": round(new_drop_sec, 3),
        "totalNewSec": round(len(arr) / float(sr), 3),
        "protectedPrefixExact": bool(prot.protected_prefix_exact),
        "protectedSuffixExact": bool(prot.protected_suffix_exact),
        "audioIntegrity": ai["verdict"],
        "editedIntroStemsDb": stems_edit,
        "wavPath": str(out_wav),
        "auditionMp3": str(aud_mp3),
        "yueEditReport": yue_rep,
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_NEW)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], f"Prompt hygiene failed: {ph}"

    orig_abc = PARENT_ABC.read_text(encoding="utf-8")
    new_abc = build_arpeggio_cello_abc(orig_abc)
    (Z1_DIR / "new_intro_cello_arpeggio.abc").write_text(new_abc, encoding="utf-8")

    results = []
    for cid, mode, cfg, seed in [
        ("z1_I1_contrastive_cfg170_s9101", "score_contrastive", 1.70, 9101),
        ("z1_I2_contrastive_cfg195_s9102", "score_contrastive", 1.95, 9102),
        ("z1_I3_guided_cfg165_s9103", "score_guided", 1.65, 9103),
    ]:
        r = run_candidate(cid, cfg_mode=mode, cfg_scale=cfg, lm_seed=seed, orig_abc=orig_abc, new_abc=new_abc)
        results.append(r)
        print(
            f"  SUMMARY [{cid}]: drop={r['newDropSec']}s | prefExact={r['protectedPrefixExact']} | "
            f"sufExact={r['protectedSuffixExact']} | AI={r['audioIntegrity']} | stems={r['editedIntroStemsDb']}",
            flush=True,
        )

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/rev2_zone1_intro_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
