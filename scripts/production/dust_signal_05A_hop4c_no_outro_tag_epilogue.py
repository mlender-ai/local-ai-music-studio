#!/usr/bin/env python3
"""DUST SIGNAL OST 05A ('Ashen Outpost' — Dark Gothic Acoustic Frontier, 6-Minute Suite) — Stage 5C / Hop 4C.

Empirical Root-Cause Discovery from Hop 4 / Hop 4B:
  - Every acoustic-guitar run with `lyrics="[instrumental]\n\n[outro]\n"` triggered YuE2's folk-outro singing prior
    at +18..21s, whereas `H3_1` with `lyrics="[instrumental]\n\n[instrumental]\n"` ran 104s with 0% singing!
  - Meanwhile, `H4B_2[176.48..193.00s]` gave 16.52s of breathtaking zero-vocal, zero-drum weeping solo cello + pure
    dark acoustic guitar release (`192-193s`: drums=-92.0 dB, other=-90.3 dB, vocals=-91.1 dB!).

Surgical Fix (Hop 4 takes 5-6 / max 6 cap):
  1. Anchor BIT-EXACT on `H4B_2` at `START_FRAME = 4825` (`193.00s`, 3 seconds BEFORE the 196s vocal ever begins!).
  2. Replace `[outro]` with strictly `lyrics="[instrumental]\n\n[instrumental]\n"`.
  3. Set `ar_context_limit = 200` (8.0s = pure solo acoustic guitar `185-193s`) and `325` (13.0s = solo cello + solo
     acoustic guitar `180-193s`) with strong `score_contrastive` vocal/drum/bell suppression!
  4. Target `+52s` (`target_length=1300`) bringing Full Soundtrack Master right to `~6:00` (`5:56-6:04`)!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05A_AshenOutpost_6Min"
H3_CDIR = OUT_ROOT / "04_hop3_gothic_climax/ost05A_h3_1_gothic_12string_chamber_climax_ctx320_cfg190_s11301"
H4B_CDIR = OUT_ROOT / "05b_hop4b_pure_acoustic_epilogue/ost05A_h4b_2_pure_12string_epilogue_4p4sctx_cfg200_s11502"
H4C_DIR = OUT_ROOT / "05c_hop4c_ashen_bookend_epilogue"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05A_h4c"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_05_data"
for d in (H4C_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost05A_h4b_2_pure_12string_epilogue_4p4sctx_cfg200_s11502"
PARENT_WAV = H4B_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H4B_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H4B_CDIR / f"{PARENT_STEM}_latents.vae"
H3_REQ = json.loads((H3_CDIR / "ost05A_h3_1_gothic_12string_chamber_climax_ctx320_cfg190_s11301_request.json").read_text(encoding="utf-8"))
H4B_SPEC = json.loads((H4B_CDIR / f"{PARENT_STEM}_spec.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 4825  # 193.00s — 100% pure ringing dark acoustic guitar (d=-92.0, o=-90.3, v=-91.1 dB!), 3s pre-vocal!
STOP_FRAME = TOTAL_PARENT_FRAMES

NOISE_RUNS = H3_REQ["noise_runs"][:-1] + [
    [H3_REQ["noise_runs"][-1][0], H3_REQ["noise_runs"][-1][1], int(H4B_SPEC["start"])],
    [int(H4B_SPEC["noise_seed"]), int(H4B_SPEC["start"]), TOTAL_PARENT_FRAMES],
]

STYLE_BOOKEND_ACOUSTIC = (
    "Pure instrumental solo twelve-string steel acoustic guitar dark gothic game soundtrack, 76 bpm, D# minor, "
    "unhurried desolate abandoned outpost atmosphere, lone raw shimmering twelve-string steel acoustic guitar "
    "playing slow sparse darkly dissonant fingerpicked arpeggios and ringing open-string minor chords "
    "with authentic fret-slide harmonics and wide cavernous hall reverb, "
    "gentle fading warm somber low bowed cello undertone beneath the solitary acoustic guitar, "
    "peaceful tragic dark acoustic resolution tapering gently into silence, strictly instrumental"
)

NEGATIVE_STYLE = (
    "vocals, singing, singer, songwriter, humming, vocalizing, choir, male voice, female voice, lyrics, spoken word, "
    "glockenspiel, music box, celesta, bell, chime, vibraphone, harp, flute, whistle, "
    "drums, kick, snare, tom, hi-hat, cymbal beat, trap beat, percussion, bass drum, rock beat, EDM, pop"
)

NEGATIVE_LYRICS = "[verse]\nHow you seem over again I just wanna feel and come home singing human voice\n"


def run_epilogue(cid: str, ar_ctx: int, cfg_scale: float, lm_seed: int) -> dict:
    cdir = H4C_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = cdir / f"{cid}_full.wav"

    spec = {
        "op": "retake",
        "style": STYLE_BOOKEND_ACOUSTIC,
        "lyrics": "[instrumental]\n\n[instrumental]\n",
        "abc": "",
        "cot": "full",
        "orig_style": H4B_SPEC["style"],
        "orig_lyrics": "[instrumental]\n\n[instrumental]\n",
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(PARENT_TOK),
        "old_latents_path": str(PARENT_LAT),
        "noise_runs": NOISE_RUNS,
        "start": START_FRAME,
        "stop": STOP_FRAME,
        "target_length": 1300,  # 52.0s new epilogue -> full Track 05A ~5:59-6:02!
        "earliest": 1150,       # 46.0s min before <|music_end|>
        "longest": 1425,        # 57.0s max
        "allow_end": True,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "negative_lyrics": NEGATIVE_LYRICS,
        "ar_context_limit": ar_ctx,
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 0.88,
            "top_p": 0.90,
            "top_k": 36,
            "repetition_penalty": 1.04,
            "penalty_window": 128,
        },
        "score_natural": False,
        "decode_window_only": True,
        "out_tokens_path": str(out_tok),
        "out_latents_path": str(out_lat),
        "out_window_wav_path": str(win_wav),
        "out_report_path": str(out_rep),
    }
    spec_p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [
        str(DEFAULT_YUE_EDIT),
        "--model", str(DEFAULT_MODEL_GGUF),
        "--vae", str(DEFAULT_VAE_GGUF),
        "--spec", str(spec_p),
        "--max-seq", "16384",
    ]
    print(
        f"\n=== [{cid}] Running Metal yue-edit No-Outro-Tag Bookend Epilogue "
        f"(ar_ctx={ar_ctx}, cfg={cfg_scale}, seed={lm_seed}, start={START_FRAME}/{TOTAL_PARENT_FRAMES}) ===",
        flush=True,
    )
    t0 = time.perf_counter()
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    wall = round(time.perf_counter() - t0, 2)
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] failed ({res.returncode}):\n{res.stderr[-2000:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    print(
        f"  Done in {wall}s | chosen={yue_rep['chosen_frames']} ({yue_rep['chosen_frames']*0.04:.2f}s) | "
        f"ended_naturally={yue_rep.get('ended_naturally')} | total={yue_rep['total_new_frames']*0.04:.2f}s",
        flush=True,
    )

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
    dur = len(arr) / float(sr)
    peak = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    outro_rms = {}
    for k, (a, b) in enumerate([
        (185.0, 193.0),
        (193.2, 208.0),
        (208.0, 224.0),
        (224.0, max(234.0, dur - 8.0)),
        (max(234.0, dur - 8.0), dur),
    ]):
        if a < dur:
            seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
            outro_rms[f"s{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    outro_wav = cdir / f"{cid}_outro_only.wav"
    sf.write(str(outro_wav), arr_n[int(189.0 * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sep_dir = H4C_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / outro_wav.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(outro_wav)],
        check=True,
    )
    stems_outro = {}
    vocal_first_sec = None
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(4.5 * ssr) :]
        stems_outro[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for rel_s in range(4, int(len(vm) / ssr)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[rel_s * ssr : (rel_s + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = 189 + rel_s
                    break
    outro_wav.unlink(missing_ok=True)

    tmp = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{cid}_180_end.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "180.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)

    return {
        "cid": cid,
        "outWav": str(out_wav),
        "outTokens": str(out_tok),
        "durationSec": round(dur, 3),
        "outroNewSec": round(dur - START_FRAME * 0.04, 3),
        "endedNaturally": bool(yue_rep.get("ended_naturally")),
        "protectionPassed": bool(prot.protected_pcm_exact),
        "audioIntegrity": ai["verdict"],
        "outroRmsTaperDb": outro_rms,
        "outroDemucsStemsDb": stems_outro,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems_outro["vocals"] < -45.0 and vocal_first_sec is None),
        "beatlessClean": bool(stems_outro["drums"] < -42.0),
        "auditionClip": str(aud),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_BOOKEND_ACOUSTIC)
    print(f"Prompt hygiene: {ph} | TOTAL_PARENT_FRAMES={TOTAL_PARENT_FRAMES}", flush=True)
    assert ph["safeForYue2"], ph

    reps = []
    for cid, ar_ctx, cfg, seed in [
        ("ost05A_h4c_1_solo_12string_bookend_8sctx_cfg210_s11601", 200, 2.10, 11601),
        ("ost05A_h4c_2_cello_12string_bookend_13sctx_cfg205_s11602", 325, 2.05, 11602),
    ]:
        r = run_epilogue(cid, ar_ctx, cfg, seed)
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['outroNewSec']}s outro) | "
            f"endedNat={r['endedNaturally']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"taper={r['outroRmsTaperDb']} | stems={r['outroDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']} | beatless={r['beatlessClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05A_hop4c_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
