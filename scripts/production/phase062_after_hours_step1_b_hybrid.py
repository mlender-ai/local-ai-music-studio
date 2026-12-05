"""Phase 06.2 — AFTER HOURS · STEP 01 Round 3 (B2 Session × B1 Chords × B3 Groove + Spacious 3D Studio Reverb).

User feedback after Round 2:
  "세션은 b2 코드진행은 b1 그루브느낌은 b3로 섞어서 다시만들어봐
   좀 여유롭게 세션이 진행했으면좋겠어 그리고 드럼같은것도 리버브를 약간준다던가 공간감이 다 없어 셋다"

Exact musical fusion:
  - Session / Palette (B2): Lush Fender Rhodes Mk1 w/ stereo tremolo, dreamy Oberheim OB-Xa warm pads,
    Solina vintage strings, silky swooning analog synth lead, sparse clean funk guitar chord echoes.
  - Chord Progression (B1, Fm / Ab major, 16 bars @ 97 BPM -> ~39.6s for unhurried phrasing):
      Bars  1-4 : Dbmaj7 | Cm7 | Bbm7 | Eb7
      Bars  5-8 : Dbmaj7 | C7  | Fm7  | Bb7
      Bars  9-12: Bbm7   | Eb7 | Abmaj7 | C7
      Bars 13-16: Dbmaj7 | Cm7 | Bbm7 | Eb7
  - Groove Feel (B3): Sticky, laid-back, head-nodding 97 BPM swung French Boogie-Funk pocket,
    gliding resonant Minimoog bassline, behind-the-beat snare/clap on 2 & 4, ghost rimshots, swung hats.
  - Unhurried Pacing & 3D Spatial Depth:
      1. Spacious ABC notation with long sustained notes and generous breathing rests (z4).
      2. Native YuE2 prompt explicitly requests lush Lexicon 224 / EMT 140 plate reverb on snare/claps/hats,
         wide stereo tape delay trails on Rhodes & clean guitar echoes, billowing stereo pads, centered sub kick/bass
         (ZERO "dry" descriptors!).
      3. Also provides a clean, non-destructive true-stereo stem-aware spatial plate reverb polish pass
         (high-passed >220 Hz on drums + subtle stereo plate/hall on keys/guitar/other; zero reverb on sub bass)
         saved as a separate derived copy so we can audition BOTH raw native and spatial-finished mixes honestly!
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.daw_workspace import store as daw_store
from engine.daw_workspace.schema import Clip, Track, make_id
from engine.generation.adapters.yue2_adapter import (
    check_resting_voice,
    run_panns_audio_tags,
    screen_vocal_leakage,
)
from engine.intelligence.mir_eval_validator import evaluate_beats, evaluate_chords
from engine.intelligence.rhythm_harmony import (
    analyze_deep_harmony,
    analyze_deep_rhythm,
    analyze_drum_performance,
)
from engine.yue2_studio import (
    ApprovalState,
    YuE2EditingEngine,
    YuE2StudioStore,
    sha256_file,
)
from engine.yue2_studio.editing_engine import (
    DEFAULT_MODEL_GGUF,
    DEFAULT_VAE_GGUF,
    DEFAULT_YUE_SYNTH,
    probe_studio_runtime,
)

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STUDIO_DIR = OUT_DIR / "studio_project"
WORK_DIR = OUT_DIR / "work" / "step01_b_hybrid"

TARGET_BPM = 97
DURATION_SEC = 40.0  # 16 bars @ 97 BPM = 39.588s — generous breathing space!

ABC_HYBRID_SPACIOUS = f"""X:1
T:
M:4/4
L:1/16
Q:1/4={TARGET_BPM}
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Fm
% intro
V: Vocal
"Dbmaj7"z16|"Cm7"z16|"Bbm7"z16|"Eb7"z16|
V: Ins
z4e6c2 z4|z4d6B2 z4|z4c6A2 z4|z4B6G2 z4|
% instrumental
V: Vocal
"Dbmaj7"z16|"C7"z16|"Fm7"z16|"Bb7"z16|
V: Ins
e4z2c2 A4z4|=e4z2c2 G4z4|c4z2A2 F4z2G2|d4z2B2 F4z4|
% interlude
V: Vocal
"Bbm7"z16|"Eb7"z16|"Abmaj7"z16|"C7"z16|
V: Ins
z2f4e2 c4z4|z2e4d2 B4z4|z2c4e2 g4e2c2|z4=e4 d2c2B4|
% instrumental
V: Vocal
"Dbmaj7"z16|"Cm7"z16|"Bbm7"z16|"Eb7"z16|
V: Ins
e4c4 z4A4|d4B4 z4G4|c4A4 z4F4|B4G4 z4E4|
"""

BASE_STYLE = (
    "Unhurried, spacious, dreamy, sticky 97 BPM late-night 1980s French Boogie-Funk and Deep Analog Soulful House "
    "studio recording in F minor / Ab major, 4/4, mixed on a warm vintage Parisian analog console with expansive "
    "three-dimensional stereo depth and lush studio room acoustics. "
    "Instrumentation: lush glistening Fender Rhodes Mk1 with warm stereo tremolo and subtle tape delay trails, "
    "billowing dreamy Oberheim OB-Xa brass-pad swells and wide vintage Solina string ensemble pads enveloping the "
    "background, silky swooning vintage analog synth lead floating effortlessly with generous breathing space between "
    "phrases, and sparse clean muted funk electric guitar chord echoes drifting wide in lush plate reverb. "
    "Harmony: rich, slow-blooming Dbmaj9, Cm9, Bbm9, Eb13, C7alt, Fm9, Bb13, Abmaj9 jazz-boogie voicings. "
    "Groove: heavy, sticky, laid-back swung boogie-funk pocket — squelchy rubbery gliding Minimoog analog synth bass "
    "with smooth portamento slides and resonant filter bounce locked solidly in center front, paired with a warm punchy "
    "LinnDrum and Oberheim DMX drum groove where the snare, handclap on 2 and 4, ghost rimshots and swung hi-hats "
    "bloom inside a warm medium-hall EMT 140 plate and Lexicon 224 studio reverb tail. "
    "Relaxed, unhurried pacing with plenty of space and air between notes — never rushed, never flat or cramped. "
    "Strictly instrumental only, analog synthesizers, electric piano, bass, guitar and drums only, "
    "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
)

CANDIDATES: list[dict[str, Any]] = [
    {
        "key": "H1",
        "filename": "01e_Core_Groove_Hybrid1_B2xB1xB3_97bpm.wav",
        "title": "AFTER HOURS — Hybrid 1 (B2 Session × B1 Fm Chords × B3 Groove · 97 BPM)",
        "seed": 629701,
        "abc": ABC_HYBRID_SPACIOUS,
        "style": BASE_STYLE,
    },
    {
        "key": "H2",
        "filename": "01f_Core_Groove_Hybrid2_B2xB1xB3_97bpm.wav",
        "title": "AFTER HOURS — Hybrid 2 (B2 Session × B1 Fm Chords × B3 Groove · 97 BPM)",
        "seed": 629719,
        "abc": ABC_HYBRID_SPACIOUS,
        "style": (
            BASE_STYLE
            + " Extra-spacious late-night reverb atmosphere, unhurried Rhodes intro unfolding slowly into a deep velvety "
            "swung boogie pocket with warm gated plate reverb on snare and claps."
        ),
    },
    {
        "key": "H3",
        "filename": "01g_Core_Groove_Hybrid3_B2xB1xB3_97bpm.wav",
        "title": "AFTER HOURS — Hybrid 3 (B2 Session × B1 Fm Chords × B3 Groove · 97 BPM)",
        "seed": 629743,
        "abc": ABC_HYBRID_SPACIOUS,
        "style": (
            BASE_STYLE
            + " Silky wide stereo Oberheim and Solina shimmer, laid-back sticky gliding Moog bass and roomy vintage "
            "studio percussion with lush analog plate reverb depth."
        ),
    },
]

_TOKEN_LEN_RE = re.compile(r"(?:\^{1,2}|_{1,2}|=)?[A-Ga-gZz][,']*(\d+)?(?:/(\d+))?")


def verify_abc_score(abc_text: str, expected_ticks_per_bar: int = 16, expected_bars: int = 16) -> dict[str, Any]:
    ok_rest, issues = check_resting_voice(abc_text)
    if not ok_rest:
        raise ValueError(f"ABC failed check_resting_voice: {issues}")
    cur_voice = None
    counts = {"Vocal": [], "Ins": []}
    chords: list[str] = []
    for raw in abc_text.splitlines():
        s = raw.strip()
        if not s or s.startswith("%") or s.startswith(("X:", "T:", "M:", "L:", "Q:", "K:")):
            continue
        if s.startswith("V:"):
            if "Vocal" in s:
                cur_voice = "Vocal"
            elif "Ins" in s:
                cur_voice = "Ins"
            continue
        if "|" in s and cur_voice in counts:
            bars = [b.strip() for b in s.split("|") if b.strip()]
            for bar in bars:
                if cur_voice == "Vocal":
                    found = re.findall(r'"([^"]+)"', bar)
                    chords.append(found[0] if found else "N")
                clean = re.sub(r'"[^"]*"', "", bar)
                ticks = 0.0
                for m in _TOKEN_LEN_RE.finditer(clean):
                    num = int(m.group(1)) if m.group(1) else 1
                    den = int(m.group(2)) if m.group(2) else 1
                    ticks += num / den
                if abs(ticks - expected_ticks_per_bar) > 1e-6:
                    raise ValueError(
                        f"Bar tick mismatch in V:{cur_voice}: got {ticks}, expected {expected_ticks_per_bar} in '{bar}'"
                    )
                counts[cur_voice].append(ticks)
    if len(counts["Vocal"]) != expected_bars or len(counts["Ins"]) != expected_bars:
        raise ValueError(f"Expected {expected_bars} bars, got Vocal={len(counts['Vocal'])}, Ins={len(counts['Ins'])}")
    return {"validInstrumentalYuE2": True, "bars": expected_bars, "chords": chords}


def synthesize_vintage_plate_ir(sr: int, rt60_sec: float = 1.45, predelay_ms: float = 18.0, seed: int = 140) -> np.ndarray:
    """Generate a smooth, lush, decorrelated true-stereo EMT-140 / Lexicon-style velvet plate IR."""
    rng = np.random.default_rng(seed)
    n_len = int(round((rt60_sec * 1.15 + predelay_ms / 1000.0) * sr))
    pre_n = int(round(predelay_ms * sr / 1000.0))
    t = np.arange(max(1, n_len - pre_n), dtype=np.float64) / float(sr)

    # Smooth exponential decay with gentle early reflection bloom
    decay = np.exp(-6.907755 * t / rt60_sec)
    # Soft 6 ms attack ramp on tail so transients aren't smeared with metallic comb click
    attack = np.minimum(1.0, t / 0.008)
    env = decay * attack

    ir = np.zeros((n_len, 2), dtype=np.float64)
    for ch in range(2):
        noise = rng.standard_normal(len(t)) * env
        # Warm vintage analog plate EQ: HPF 220 Hz, warm LPF 5.2 kHz (rolls off digital fizz!)
        sos_hp = signal.butter(2, 220.0, btype="highpass", fs=sr, output="sos")
        sos_lp = signal.butter(2, 5200.0, btype="lowpass", fs=sr, output="sos")
        shaped = signal.sosfilt(sos_lp, signal.sosfilt(sos_hp, noise))
        # Add subtle early studio room reflections (22..65 ms)
        early_delays_ms = [22.0, 31.5, 44.0, 58.0] if ch == 0 else [25.0, 36.0, 49.5, 63.0]
        early_gains = [0.22, 0.16, 0.12, 0.08]
        ir[pre_n:, ch] = shaped
        for d_ms, g in zip(early_delays_ms, early_gains):
            idx = int(round(d_ms * sr / 1000.0))
            if idx < n_len:
                ir[idx, ch] += g * (1.0 if ch == 0 else -1.0) * 0.04
    # Normalize IR energy cleanly
    rms_norm = np.sqrt(np.mean(ir ** 2)) * np.sqrt(n_len) + 1e-12
    ir = ir / rms_norm
    return ir


def apply_stem_aware_studio_space(
    orig_wav: Path,
    stems: dict[str, str],
    out_wav: Path,
    *,
    drum_wet_db: float = -13.5,
    melodic_wet_db: float = -14.0,
) -> dict[str, Any]:
    """Add genuine 3D vintage analog studio plate/room space using separated stems (never touches sub bass/kick <220 Hz!).

    Strictly additive on top of the exact original mix (preserves 100% of original YuE2 audio clarity & phase;
    adds ONLY clean high-passed stereo plate reverb send from drums + stereo hall/plate send from keys/guitar/other).
    """
    orig, sr = sf.read(str(orig_wav), dtype="float64", always_2d=True)
    n = len(orig)

    # 1. Drum plate send (EMT-140 style: high-passed > 240 Hz so kick sub stays 100% tight & punchy, snare/clap/hats bloom!)
    drums_p = Path(stems["drums"])
    drums, d_sr = sf.read(str(drums_p), dtype="float64", always_2d=True)
    if len(drums) != n:
        drums = drums[:n] if len(drums) > n else np.pad(drums, ((0, n - len(drums)), (0, 0)))
    sos_d_hp = signal.butter(3, 240.0, btype="highpass", fs=sr, output="sos")
    drums_mid_hi = signal.sosfilt(sos_d_hp, drums, axis=0)
    ir_drum = synthesize_vintage_plate_ir(sr, rt60_sec=1.35, predelay_ms=20.0, seed=140)
    drum_wet = np.stack(
        [signal.fftconvolve(drums_mid_hi[:, ch], ir_drum[:, ch], mode="full")[:n] for ch in range(2)],
        axis=1,
    )
    # Cross-feed subtle L->R / R->L for true stereo room width
    drum_wet_wide = np.stack(
        [0.82 * drum_wet[:, 0] + 0.18 * drum_wet[:, 1], 0.82 * drum_wet[:, 1] + 0.18 * drum_wet[:, 0]],
        axis=1,
    )

    # 2. Melodic keys/guitar/other lush Lexicon hall send (high-passed > 260 Hz, warm 1.85s velvet tail)
    melodic = np.zeros_like(orig)
    for k in ("piano", "guitar", "other"):
        p = Path(stems[k])
        if p.is_file():
            arr, _ = sf.read(str(p), dtype="float64", always_2d=True)
            if len(arr) != n:
                arr = arr[:n] if len(arr) > n else np.pad(arr, ((0, n - len(arr)), (0, 0)))
            melodic += arr
    sos_m_hp = signal.butter(2, 260.0, btype="highpass", fs=sr, output="sos")
    melodic_hi = signal.sosfilt(sos_m_hp, melodic, axis=0)
    ir_hall = synthesize_vintage_plate_ir(sr, rt60_sec=1.85, predelay_ms=28.0, seed=224)
    mel_wet = np.stack(
        [signal.fftconvolve(melodic_hi[:, ch], ir_hall[:, ch], mode="full")[:n] for ch in range(2)],
        axis=1,
    )

    g_drum = 10.0 ** (drum_wet_db / 20.0)
    g_mel = 10.0 ** (melodic_wet_db / 20.0)
    mixed = orig + g_drum * drum_wet_wide + g_mel * mel_wet

    # Gentle headroom guard to -1.0 dBFS (never clips!)
    peak = float(np.max(np.abs(mixed)))
    if peak > 0.89125:
        mixed = mixed * (0.89125 / peak)

    sf.write(str(out_wav), mixed.astype(np.float32), sr, format="WAV", subtype="FLOAT")

    # Compute stereo width delta (side/mid energy ratio) to prove spatial depth objectively
    def _side_mid_ratio(x: np.ndarray) -> float:
        m = 0.5 * (x[:, 0] + x[:, 1])
        s = 0.5 * (x[:, 0] - x[:, 1])
        return round(float(np.sqrt(np.mean(s ** 2)) / (np.sqrt(np.mean(m ** 2)) + 1e-12)), 4)

    return {
        "outWav": str(out_wav),
        "drumWetDb": drum_wet_db,
        "melodicWetDb": melodic_wet_db,
        "sideMidRatioBefore": _side_mid_ratio(orig),
        "sideMidRatioAfter": _side_mid_ratio(mixed),
        "peakDbfs": round(20.0 * math.log10(max(float(np.max(np.abs(mixed))), 1e-9)), 2),
        "rmsDbfs": round(20.0 * math.log10(max(float(np.sqrt(np.mean(mixed ** 2))), 1e-9)), 2),
    }


def run_yue_synth(
    *,
    style: str,
    abc: str,
    seed: int,
    out_dir: Path,
    stem_name: str,
    duration_sec: float = DURATION_SEC,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    req_path = out_dir / f"{stem_name}_request.json"
    wav_path = out_dir / f"{stem_name}_raw.wav"
    abc_path = out_dir / f"{stem_name}.abc"
    tok_path = out_dir / f"{stem_name}_semantic_tokens.csv"
    lat_path = out_dir / f"{stem_name}_acoustic_latents.vae"

    request_payload = {
        "style": style,
        "lyrics": "",
        "abc": abc,
        "cot": "full",
        "duration": float(duration_sec),
        "lm_seed": int(seed),
        "seed": int(seed),
        "steps": 32,
        "cfg_scale": 1.0,
        "semantic_sampling": {"temperature": 1.0},
        "output_format": "wav32",
    }
    req_path.write_text(json.dumps(request_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if wav_path.is_file() and abc_path.is_file() and tok_path.is_file() and lat_path.is_file():
        elapsed = 0.0
    else:
        cmd = [
            str(DEFAULT_YUE_SYNTH),
            "--model",
            str(DEFAULT_MODEL_GGUF),
            "--vae",
            str(DEFAULT_VAE_GGUF),
            "--request",
            str(req_path),
            "--out",
            str(wav_path),
            "--score",
            str(abc_path),
            "--tokens",
            str(tok_path),
            "--latent",
            str(lat_path),
            "--duration",
            str(duration_sec),
            "--lm-seed",
            str(seed),
            "--seed",
            str(seed),
            "--steps",
            "32",
        ]
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        elapsed = round(time.perf_counter() - t0, 2)
        if proc.returncode != 0 or not wav_path.is_file():
            raise RuntimeError(f"yue-synth failed (rc={proc.returncode}, {elapsed}s):\n{proc.stderr[-1200:]}")

    info = sf.info(str(wav_path))
    data, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    peak = float(np.max(np.abs(data)))
    rms = float(np.sqrt(np.mean(data ** 2)))
    return {
        "requestPath": str(req_path),
        "rawWavPath": str(wav_path),
        "abcPath": str(abc_path),
        "tokensPath": str(tok_path),
        "latentsPath": str(lat_path),
        "elapsedSec": elapsed,
        "sampleRate": int(sr),
        "channels": int(info.channels),
        "durationSec": round(float(info.duration), 4),
        "peakDbfs": round(20.0 * math.log10(max(peak, 1e-9)), 2),
        "rmsDbfs": round(20.0 * math.log10(max(rms, 1e-9)), 2),
        "seed": int(seed),
        "latentsFrames": lat_path.stat().st_size // (64 * 4) if lat_path.is_file() else 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 06.2 Round 3 — B2×B1×B3 Spacious 97 BPM Hybrid")
    parser.add_argument("--only", nargs="*", choices=["H1", "H2", "H3"])
    args = parser.parse_args()

    runtime = probe_studio_runtime()
    if not runtime["ready"]:
        raise RuntimeError("YuE2 runtime not ready")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)

    selected = [c for c in CANDIDATES if not args.only or c["key"] in args.only]
    results: list[dict[str, Any]] = []

    for cand in selected:
        key = cand["key"]
        print(f"\n================ ROUND 3 HYBRID · {key} ({cand['filename']}) ================", flush=True)
        abc_meta = verify_abc_score(cand["abc"], expected_ticks_per_bar=16, expected_bars=16)
        print(f"[ABC OK] {abc_meta['bars']} bars @ {TARGET_BPM} BPM, chords={abc_meta['chords'][:8]}...", flush=True)

        cand_work = WORK_DIR / f"cand_{key}"
        synth_meta = run_yue_synth(
            style=cand["style"],
            abc=cand["abc"],
            seed=cand["seed"],
            out_dir=cand_work,
            stem_name=f"hybrid_{key}",
            duration_sec=DURATION_SEC,
        )
        print(
            f"  Synthesized {synth_meta['durationSec']}s in {synth_meta['elapsedSec']}s "
            f"(peak={synth_meta['peakDbfs']} dBFS, rms={synth_meta['rmsDbfs']} dBFS, frames={synth_meta['latentsFrames']})",
            flush=True,
        )

        # Safe headroom raw native copy
        raw_native_export = cand_work / f"{key}_native_clean.wav"
        raw_arr, sr = sf.read(synth_meta["rawWavPath"], dtype="float64", always_2d=True)
        pk = float(np.max(np.abs(raw_arr)))
        if pk > 0.944:
            sf.write(str(raw_native_export), (raw_arr * (0.89125 / pk)).astype(np.float32), sr, format="WAV", subtype="FLOAT")
        else:
            shutil.copy2(synth_meta["rawWavPath"], raw_native_export)

        # Separate 6 stems
        stems_dir = cand_work / "stems"
        stem_audit = engine.separate_stems(raw_native_export, stems_dir, model="htdemucs_6s")
        stems = stem_audit["stems"]

        # Zero-vocal audit
        voc_arr, voc_sr = sf.read(stems["vocals"], dtype="float32", always_2d=True)
        mix_arr, mix_sr = sf.read(str(raw_native_export), dtype="float32", always_2d=True)
        vocal_screen = screen_vocal_leakage(
            mix_arr,
            mix_sr,
            source_kind="neural_audio",
            vocals_stem_audio=voc_arr,
            vocals_stem_sr=voc_sr,
            audio_path=raw_native_export,
            use_demucs=False,
        )
        panns_mix = run_panns_audio_tags(mix_arr, mix_sr)
        voc_rms_db = float(stem_audit["stemRmsDbfs"].get("vocals", -99.0))
        voc_to_mix_db = round(voc_rms_db - float(synth_meta["rmsDbfs"]), 2)

        # Apply subtle stem-aware studio plate/room space (non-destructive derived master export!)
        export_wav = OUT_DIR / cand["filename"]
        space_meta = apply_stem_aware_studio_space(
            raw_native_export,
            stems,
            export_wav,
            drum_wet_db=-13.0,
            melodic_wet_db=-14.5,
        )

        # Music Intelligence + mir_eval on exported mix
        rhythm = analyze_deep_rhythm(export_wav, drums_stem_path=Path(stems["drums"]))
        drum_perf = analyze_drum_performance(export_wav, drums_stem_path=Path(stems["drums"]), rhythm_profile=rhythm)
        harmony = analyze_deep_harmony(
            export_wav,
            bass_stem_path=Path(stems["bass"]),
            other_stem_path=Path(stems["other"]),
            rhythm_profile=rhythm,
        )

        dur_sec = float(synth_meta["durationSec"])
        beat_sec = 60.0 / TARGET_BPM
        bar_sec = 4.0 * beat_sec
        ref_beats = [k * beat_sec for k in range(int(dur_sec / beat_sec) + 1) if k * beat_sec <= dur_sec]
        ref_iv = [(i * bar_sec, min(dur_sec, (i + 1) * bar_sec)) for i in range(len(abc_meta["chords"])) if i * bar_sec < dur_sec - 0.05]
        ref_lbl = abc_meta["chords"][: len(ref_iv)]
        est_beats = [float(t) for t in (rhythm.get("beatGridSec") or [])]
        mir_beats = evaluate_beats(ref_beats, est_beats, f_measure_window_sec=0.07)
        est_iv, est_lbl = [], []
        for ch_ev in harmony.get("chordTimeline") or []:
            s0, s1 = float(ch_ev.get("startSec", 0.0)), float(ch_ev.get("endSec", 0.0))
            if s1 > s0 + 0.02:
                est_iv.append((s0, s1))
                est_lbl.append(str(ch_ev.get("symbol", "N")))
        mir_chords = evaluate_chords(ref_iv, ref_lbl, est_iv, est_lbl) if (ref_iv and est_iv) else {}

        print(
            f"  Vocals={voc_rms_db} dBFS ({voc_to_mix_db} dB) | BPM={rhythm.get('globalBpm')} | "
            f"Key={harmony.get('key')} | Space S/M: {space_meta['sideMidRatioBefore']} -> {space_meta['sideMidRatioAfter']} | "
            f"mir_eval AMLc={mir_beats.get('amlc')} ChordRoot={mir_chords.get('root')}",
            flush=True,
        )

        # Register immutable raw native SongAsset in YuE2StudioStore (keeps pre-reverb native .vae/.wav32 clean for yue-edit!)
        song_asset = engine.register_existing_song(
            title=cand["title"],
            master_wav_path=synth_meta["rawWavPath"],
            abc_score_path=synth_meta["abcPath"],
            semantic_tokens_path=synth_meta["tokensPath"],
            acoustic_latents_path=synth_meta["latentsPath"],
            style_prompt=cand["style"],
            lyrics="",
            cot="full",
            lm_seed=cand["seed"],
            noise_seed=cand["seed"],
            steps=32,
            cfg_scale=1.0,
            notes=f"Phase 06.2 Round 3 {key} — B2 session x B1 Fm chords x B3 groove + 3D studio plate space",
        )
        store.update_song_stems(song_asset.song_id, stems)

        results.append(
            {
                "key": key,
                "filename": cand["filename"],
                "title": cand["title"],
                "exportWavPath": str(export_wav),
                "rawNativeCleanPath": str(raw_native_export),
                "exportWavSha256": sha256_file(export_wav),
                "songAssetId": song_asset.song_id,
                "approvalState": ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
                "synthMeta": synth_meta,
                "spaceMeta": space_meta,
                "vocalGate": {
                    "screenStatus": vocal_screen.get("status"),
                    "vocalsRmsDbfs": voc_rms_db,
                    "vocalToMixDb": voc_to_mix_db,
                    "pannsMix": panns_mix,
                },
                "rhythm": {
                    "globalBpm": rhythm.get("globalBpm"),
                    "tempoStability": rhythm.get("tempoStability"),
                    "swingRatio": rhythm.get("swingRatio"),
                },
                "drumPerformance": {
                    "snareLaybackMs": drum_perf.get("snareLaybackMs"),
                    "snareFeel": drum_perf.get("snareFeel"),
                },
                "harmony": {
                    "detectedKey": harmony.get("key"),
                    "extendedChordRatio": (harmony.get("harmonicCharacter") or {}).get("extendedChordRatio"),
                    "representativeProgression": (harmony.get("harmonicCharacter") or {}).get("representativeProgression"),
                },
                "mirEval": {"beats": mir_beats, "chords": mir_chords},
            }
        )

    # Append to DAW project
    project_id = "proj_phase062_after_hours"
    colors = {"H1": "#4db3a8", "H2": "#5c9bd6", "H3": "#a675d6"}
    new_tracks: list[Track] = []
    for item in results:
        wav_p = Path(item["exportWavPath"])
        asset, _ = daw_store.import_asset_bytes(
            project_id,
            wav_p.name,
            wav_p.read_bytes(),
            kind_hint="audio",
            source="yue2_native_step01_round3_hybrid",
            provenance=f"Phase062 Round3 {item['key']} B2xB1xB3 97BPM + Studio Plate Space (seed={item['synthMeta']['seed']})",
        )
        dur_beats = round(float(item["synthMeta"]["durationSec"]) * TARGET_BPM / 60.0, 3)
        new_tracks.append(
            Track(
                id=make_id("trk"),
                name=f"Hybrid {item['key']} (B2×B1×B3 · 97 BPM Space)",
                type="audio",
                color=colors.get(item["key"], "#4db3a8"),
                mute=True,
                clips=[
                    Clip(
                        id=make_id("clp"),
                        name=item["title"],
                        type="audio",
                        assetId=asset.id,
                        timelineStartBeats=0.0,
                        durationBeats=dur_beats,
                        sourceDurationSec=float(item["synthMeta"]["durationSec"]),
                    )
                ],
            )
        )
    proj = daw_store.load_project(project_id)
    proj.tracks.extend(new_tracks)
    proj = daw_store.save_project(proj, expected_revision=proj.revision)
    print(f"\n[DAW] Updated {project_id} -> tracks={len(proj.tracks)} assets={len(proj.assets)}", flush=True)

    rep_path = OUT_DIR / "step01_b_hybrid_report.json"
    rep_path.write_text(
        json.dumps(
            {
                "phase": "Phase 06.2 — AFTER HOURS · STEP 01 Round 3 (B2 Session × B1 Chords × B3 Groove + 3D Studio Space)",
                "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "targetBpm": TARGET_BPM,
                "durationSec": DURATION_SEC,
                "approvalStatus": ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
                "candidates": results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"[DONE] Saved Round 3 Hybrid report -> {rep_path}", flush=True)


if __name__ == "__main__":
    main()
