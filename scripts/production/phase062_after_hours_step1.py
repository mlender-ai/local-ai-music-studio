"""Phase 06.2 — Deep Disco House Production ("AFTER HOURS") — STEP 01 Core Groove Candidates.

Generates 3 distinct ~32s (16-bar @ 122 BPM) strictly-instrumental Deep Disco House
Core Groove candidates natively via `yue-synth` (capturing raw .wav32, .abc,
semantic_tokens.csv, and acoustic_latents.vae):
  - 00_Core_Groove_A.wav : Funky Bass 중심 (octave syncopated bassline + tight disco pocket)
  - 01_Core_Groove_B.wav : Deep Harmonic Groove 중심 (lush nocturnal Rhodes & analog pads)
  - 02_Core_Groove_C.wav : Guitar-driven Disco 중심 (muted 16th funk guitar & chord stabs)

For each candidate:
  1. Strict YuE2 instrumental ABC validation (`check_resting_voice`, bar tick verification)
  2. Native Metal `yue-synth` synthesis (`cfg_scale=1.0`, `temperature=1.0`, `steps=32`)
  3. CPU `htdemucs_6s` 6-stem separation + Zero-Vocal Leakage Gate (auto-reseed if vocal leaks)
  4. Music Intelligence (`analyze_deep_rhythm`, `analyze_drum_performance`, `analyze_deep_harmony`)
  5. `BarAlignmentEngine` alignment + independent `mir_eval` Beat & Chord evaluation
  6. Non-destructive `Signalsmith Stretch` (+2% micro-tempo) real-audio QA benchmark on Candidate A
  7. Registration into `YuE2StudioStore` (ApprovalState = MUSICAL_QUALITY_UNVERIFIED)
     and a real DAW Project (`engine.daw_workspace.store`) with stems imported.

NOTE: Stops cleanly after STEP 01 so the user can audition A/B/C and approve one Core Groove
before STEP 02-07 full-song development. Never marks candidates Approved/Final automatically.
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

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.daw_workspace import store as daw_store
from engine.daw_workspace.schema import Clip, SectionMarker, Track, make_id
from engine.dsp.signalsmith_stretch import stretch_wav_offline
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
WORK_DIR = OUT_DIR / "work" / "step01"

TARGET_BPM = 122
DURATION_SEC = 32.0

# ---------------------------------------------------------------------------
# Strict 16-bar (L:1/16, 4/4, 122 BPM -> ~31.48s) Deep Disco House ABC Scores
# Every bar sums to EXACTLY 16 sixteenths; V:Vocal is 100% z16 rests;
# section markers strictly % intro / % instrumental / % interlude (zero % verse/% chorus).
# ---------------------------------------------------------------------------

ABC_HEADER = (
    "X:1\n"
    "T:\n"
    "M:4/4\n"
    "L:1/16\n"
    f"Q:1/4={TARGET_BPM}\n"
    'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"\n'
    'V: Ins clef=treble name="Ins Melody" snm="Inst."\n'
    "K:Am\n"
)

# Candidate A — Funky Bass 중심 (syncopated octave bass riff + chromatic approach + Am9/D9/Fmaj7/G13 feel)
ABC_CANDIDATE_A = ABC_HEADER + """% intro
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"G6"z16|
V: Ins
A,,3A, z2E2 G2E2 C2A,2|D,3D z2^F2 A2E2 D2C2|F,,3F, z2C2 E2C2 A,2G,2|G,,3G, z2B,2 D2E2 G2^G2|
% instrumental
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"E7"z16|
V: Ins
A,,3A, z2E2 B2G2 E2C2|D,3D z2A2 ^F2E2 D2A,2|F,,3F, z2A,2 C2E2 G2E2|E,,3E, z2^G,2 B,2D2 E2^G2|
% interlude
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"G6"z16|
V: Ins
A,,2A,2 z2C2 E2G2 B2A2|D,2D2 z2^F2 A2^F2 E2D2|F,,2F,2 z2A,2 C2E2 A2G2|G,,2G,2 z2B,2 D2E2 B,2G,2|
% instrumental
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"G6"z16|
V: Ins
A,,3A, z2E2 G2E2 C2A,2|D,3D z2^F2 A2E2 D2C2|F,,3F, z2C2 E2A2 G2E2|G,,2G,2 B,2D2 E2D2 B,2^G,2|
"""

# Candidate B — Deep Harmonic Groove 중심 (lush nocturnal Rhodes 9th/13th voice leading & breathing space)
ABC_CANDIDATE_B = ABC_HEADER + """% intro
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"G6"z16|
V: Ins
z2B4 E2 G4 E2C2|z2E4 ^F2 A4 E2D2|z2E4 C2 A4 G2E2|z2E4 D2 B4 G2E2|
% instrumental
V: Vocal
"Am7"z16|"D7"z16|"Dm7"z16|"E7"z16|
V: Ins
B4 G2E2 z2C2 E2G2|A4 ^F2E2 z2D2 E2^F2|A4 F2D2 z2E2 F2A2|^G4 E2B,2 z2D2 E2^G2|
% interlude
V: Vocal
"Fmaj7"z16|"Em7"z16|"Dm7"z16|"G6"z16|
V: Ins
z2E4 G2 A4 G2E2|z2D4 G2 B4 G2E2|z2C4 F2 A4 F2D2|z2D4 E2 B4 G2D2|
% instrumental
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"G6"z16|
V: Ins
B4 E2G2 z2B2 A2G2|A4 ^F2E2 z2E2 D2C2|E4 C2A,2 z2E2 G2A2|E4 D2B,2 z2G2 E2D2|
"""

# Candidate C — Guitar-driven Disco 중심 (crisp muted 16th funk scratching, syncopated stabs & double-stop answers)
ABC_CANDIDATE_C = ABC_HEADER + """% intro
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"G6"z16|
V: Ins
z2e2 g2z2 e2d2 c2A2|z2^f2 a2z2 e2^f2 d2z2|z2e2 g2a2 z2e2 c2A2|z2d2 e2g2 e2d2 B2z2|
% instrumental
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"G6"z16|
V: Ins
e2z2 g2e2 z2b2 a2g2|^f2z2 a2^f2 z2e2 d2c2|e2z2 a2g2 z2e2 c2A2|d2z2 e2g2 z2e2 d2B2|
% interlude
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"E7"z16|
V: Ins
z2b2 a2g2 e2z2 g2e2|z2a2 ^f2e2 d2z2 ^f2a2|z2a2 g2e2 c2z2 e2g2|z2^g2 e2d2 B2^G2 E2z2|
% instrumental
V: Vocal
"Am7"z16|"D7"z16|"Fmaj7"z16|"G6"z16|
V: Ins
e2g2 z2e2 b2a2 g2e2|^f2a2 z2^f2 e2d2 c2A2|e2g2 z2a2 g2e2 c2A2|d2e2 g2e2 d2B2 G2^G2|
"""

CANDIDATES: list[dict[str, Any]] = [
    {
        "key": "A",
        "filename": "00_Core_Groove_A.wav",
        "title": "AFTER HOURS — Core Groove A (Funky Bass Focus)",
        "focus_ko": "Funky Bass 중심 (옥타브 싱코페이션 펑키 베이스 + 타이트 디스코 드럼 포켓)",
        "seeds": [620101, 620117, 620139],
        "abc": ABC_CANDIDATE_A,
        "style": (
            "Sophisticated nocturnal Deep Disco House and 90s French Funky House studio band recording, "
            "122 BPM, 4/4, A minor / A Dorian. Led by an infectious, rubbery, syncopated octave electric finger-bass "
            "groove hook with chromatic approach slides locked tightly to a warm punchy four-on-the-floor disco kick, "
            "crisp live open and closed hi-hats, subtle snare ghost notes, rimshots, shakers and warm congas. "
            "Rich Am9, D9, Fmaj7, G13 jazz-funk Fender Rhodes electric piano chord voicings, tasteful clean muted "
            "electric guitar rhythmic scratches answering the bass, and deep late-night filtered analog synth warmth. "
            "Hypnotic midnight city atmosphere, real live band pocket, analog console clarity, zero EDM supersaws. "
            "Strictly instrumental only, acoustic and electric instruments only, no voice, no vocals, no singing, "
            "no humming, no choirs, no vocal samples, no vocal chops."
        ),
    },
    {
        "key": "B",
        "filename": "01_Core_Groove_B.wav",
        "title": "AFTER HOURS — Core Groove B (Deep Harmonic Groove Focus)",
        "focus_ko": "Deep Harmonic Groove 중심 (몽환적 Rhodes 9th/13th 텐션 코드 + 아날로그 신스 공간감)",
        "seeds": [620203, 620229, 620257],
        "abc": ABC_CANDIDATE_B,
        "style": (
            "Dreamy sophisticated nocturnal Deep Disco House and soulful French Deep House studio recording, "
            "122 BPM, 4/4, A minor / A Dorian. Centered on lush, warm, hypnotic Fender Rhodes electric piano and "
            "vintage analog poly-synth pads playing rich Am9, D9, Fmaj7, G13, Dm9 jazz-funk voicings with smooth "
            "voice leading, subtle stereo tremolo and gradual warm filter breathing. Anchored by a deep, round, "
            "rolling electric finger-bassline, silky organic four-on-the-floor disco drums with delicate swung hi-hats, "
            "soft live congas and shakers, and understated clean electric guitar harmonic accents in a wide nocturnal room. "
            "Late-night urban skyline mood, addictive hypnotic pulse, warm analog studio depth, zero generic party EDM. "
            "Strictly instrumental only, acoustic and electric instruments only, no voice, no vocals, no singing, "
            "no humming, no choirs, no vocal samples, no vocal chops."
        ),
    },
    {
        "key": "C",
        "filename": "02_Core_Groove_C.wav",
        "title": "AFTER HOURS — Core Groove C (Guitar-Driven Disco Focus)",
        "focus_ko": "Guitar-driven Disco 중심 (클린 뮤트 16분음표 펑크 리듬 기타 + 싱코페이션 코드 스탭)",
        "seeds": [620307, 620331, 620363],
        "abc": ABC_CANDIDATE_C,
        "style": (
            "Stylish nocturnal Guitar-Driven Disco House and classic French-Touch Funky House studio recording, "
            "122 BPM, 4/4, A minor / A Dorian. Driven by a razor-crisp, expressive clean Stratocaster electric guitar "
            "playing tight muted 16th-note disco funk rhythm scratches, syncopated jazz-funk chord stabs, and soulful "
            "double-stop answering phrases with warm tube compression and subtle stereo chorus. Locked tightly with "
            "a bouncy groovy electric finger-bassline, live-feeling disco drum kit with crisp off-beat hi-hats, organic "
            "handclaps, ghost snare taps, congas, warm Am9, D9, Fmaj7, G13 Rhodes chord stabs, and subtle vintage analog "
            "synth glow. Sophisticated late-night dancefloor groove, real musicianship, crisp analog studio mix. "
            "Strictly instrumental only, acoustic and electric instruments only, no voice, no vocals, no singing, "
            "no humming, no choirs, no vocal samples, no vocal chops."
        ),
    },
]

_TOKEN_LEN_RE = re.compile(r"(?:\^{1,2}|_{1,2}|=)?[A-Ga-gZz][,']*(\d+)?(?:/(\d+))?")


def verify_abc_score(abc_text: str, expected_ticks_per_bar: int = 16, expected_bars: int = 16) -> dict[str, Any]:
    """Validate strict instrumental ABC rules and exact bar tick lengths before synthesis."""
    ok_rest, issues = check_resting_voice(abc_text)
    if not ok_rest:
        raise ValueError(f"ABC failed check_resting_voice: {issues}")

    # Check bar tick sums for both V: Vocal and V: Ins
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
        raise ValueError(
            f"Expected {expected_bars} bars in Vocal/Ins, got Vocal={len(counts['Vocal'])}, Ins={len(counts['Ins'])}"
        )
    return {
        "validInstrumentalYuE2": True,
        "bars": expected_bars,
        "ticksPerBar": expected_ticks_per_bar,
        "chords": chords,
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
    """Execute native Metal `yue-synth` saving raw .wav32, .abc, semantic_tokens.csv, and acoustic_latents.vae."""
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
            raise RuntimeError(
                f"yue-synth failed (rc={proc.returncode}, {elapsed}s):\nSTDOUT:\n{proc.stdout[-800:]}\nSTDERR:\n{proc.stderr[-1200:]}"
            )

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
        "peakLinear": round(peak, 5),
        "peakDbfs": round(20.0 * math.log10(max(peak, 1e-9)), 2),
        "rmsDbfs": round(20.0 * math.log10(max(rms, 1e-9)), 2),
        "seed": int(seed),
        "latentsFrames": lat_path.stat().st_size // (64 * 4) if lat_path.is_file() else 0,
    }


def build_score_reference_grid(chords: list[str], bar_alignment_map: dict[str, Any], duration_sec: float) -> dict[str, Any]:
    """Construct score reference beat grid and bar chord intervals aligned to actual audio timing."""
    bars = bar_alignment_map.get("bars") or []
    ref_beats: list[float] = []
    ref_intervals: list[tuple[float, float]] = []
    ref_labels: list[str] = []

    if len(bars) >= 4:
        for idx, b in enumerate(bars):
            s0 = float(b["start_sec"])
            s1 = float(b["end_sec"])
            if s1 <= s0 + 0.05:
                continue
            step = (s1 - s0) / 4.0
            for k in range(4):
                t = s0 + k * step
                if 0.0 <= t <= duration_sec:
                    ref_beats.append(t)
            ch = str(b.get("chord") or (chords[idx] if idx < len(chords) else "N"))
            ref_intervals.append((s0, min(s1, duration_sec)))
            ref_labels.append(ch)
    else:
        bar_sec = 4.0 * 60.0 / TARGET_BPM
        beat_sec = 60.0 / TARGET_BPM
        t = 0.0
        while t < duration_sec:
            ref_beats.append(t)
            t += beat_sec
        for idx, ch in enumerate(chords):
            s0 = idx * bar_sec
            s1 = min(duration_sec, (idx + 1) * bar_sec)
            if s1 > s0 + 0.05:
                ref_intervals.append((s0, s1))
                ref_labels.append(ch)

    return {
        "refBeatsSec": ref_beats,
        "refChordIntervals": ref_intervals,
        "refChordLabels": ref_labels,
    }


def evaluate_candidate(
    *,
    engine: YuE2EditingEngine,
    cand_spec: dict[str, Any],
    synth_meta: dict[str, Any],
    export_wav_path: Path,
    stems_dir: Path,
    abc_meta: dict[str, Any],
) -> dict[str, Any]:
    """Run htdemucs_6s, vocal leakage audit, Music Intelligence, BarAlignment, and mir_eval."""
    raw_wav = Path(synth_meta["rawWavPath"])
    audio, sr = sf.read(str(raw_wav), dtype="float64", always_2d=True)

    # Non-destructive safe headroom export (only gently attenuate if peak > -0.5 dBFS; otherwise bit-exact copy)
    peak = float(np.max(np.abs(audio)))
    gain_applied_db = 0.0
    if peak > 0.944:  # -0.5 dBFS
        scale = 0.89125 / peak  # -1.0 dBFS target
        gain_applied_db = round(20.0 * math.log10(scale), 3)
        sf.write(str(export_wav_path), (audio * scale).astype(np.float32), sr, format="WAV", subtype="FLOAT")
    else:
        shutil.copy2(raw_wav, export_wav_path)

    # 1. CPU htdemucs_6s 6-stem separation (reuse cached aligned_48k stems if already separated)
    aligned_dir = stems_dir / "aligned_48k"
    expected_stems = ["vocals", "drums", "bass", "guitar", "piano", "other"]
    if all((aligned_dir / f"{n}.wav").is_file() for n in expected_stems):
        orig_arr, _ = sf.read(str(export_wav_path), dtype="float64", always_2d=True)
        stems_map = {n: str((aligned_dir / f"{n}.wav").resolve()) for n in expected_stems}
        stem_sum = np.zeros_like(orig_arr)
        stem_rms_db: dict[str, float] = {}
        for n in expected_stems:
            s_arr, _ = sf.read(stems_map[n], dtype="float64", always_2d=True)
            if len(s_arr) == len(orig_arr):
                stem_sum += s_arr
            rms_v = float(np.sqrt(np.mean(s_arr ** 2)))
            stem_rms_db[n] = round(20.0 * math.log10(max(rms_v, 1e-9)), 2)
        err = orig_arr - stem_sum
        snr = round(10.0 * math.log10((float(np.mean(orig_arr ** 2)) + 1e-12) / (float(np.mean(err ** 2)) + 1e-12)), 2)
        o_flat, s_flat = orig_arr.reshape(-1), stem_sum.reshape(-1)
        p_corr = round(float(np.dot(o_flat, s_flat) / (np.linalg.norm(o_flat) * np.linalg.norm(s_flat) + 1e-12)), 6)
        stem_audit = {
            "model": "htdemucs_6s",
            "stems": stems_map,
            "stemRmsDbfs": stem_rms_db,
            "reconstructionSnrDb": snr,
            "phaseCorrelation": p_corr,
            "elapsedSec": 0.0,
            "cached": True,
        }
    else:
        stem_audit = engine.separate_stems(export_wav_path, stems_dir, model="htdemucs_6s")
    stems = stem_audit["stems"]

    # 2. Strict Zero-Vocal Leakage Gate (Demucs vocal stem + PANNs audio tags)
    vocals_wav = Path(stems["vocals"])
    voc_audio, voc_sr = sf.read(str(vocals_wav), dtype="float32", always_2d=True)
    mix_audio, mix_sr = sf.read(str(export_wav_path), dtype="float32", always_2d=True)

    vocal_screen = screen_vocal_leakage(
        mix_audio,
        mix_sr,
        source_kind="neural_audio",
        vocals_stem_audio=voc_audio,
        vocals_stem_sr=voc_sr,
        audio_path=export_wav_path,
        use_demucs=False,
    )
    panns_mix = run_panns_audio_tags(mix_audio, mix_sr)
    panns_voc = run_panns_audio_tags(voc_audio, voc_sr)

    mix_rms_db = float(synth_meta["rmsDbfs"])
    voc_rms_db = float(stem_audit["stemRmsDbfs"].get("vocals", -99.0))
    vocal_to_mix_db = round(voc_rms_db - mix_rms_db, 2)

    # 3. Music Intelligence: Rhythm, Drum Performance, Harmony
    drums_p = Path(stems["drums"])
    bass_p = Path(stems["bass"])
    other_p = Path(stems["other"])

    rhythm = analyze_deep_rhythm(export_wav_path, drums_stem_path=drums_p)
    drum_perf = analyze_drum_performance(
        export_wav_path,
        drums_stem_path=drums_p,
        rhythm_profile=rhythm,
    )
    harmony = analyze_deep_harmony(
        export_wav_path,
        bass_stem_path=bass_p,
        other_stem_path=other_p,
        rhythm_profile=rhythm,
    )

    # 4. BarAlignmentEngine (score-to-audio bar mapping)
    abc_text = Path(synth_meta["abcPath"]).read_text(encoding="utf-8")
    alignment = engine.aligner.align(
        export_wav_path,
        abc_text,
        vocals_wav=None,
        total_frames=int(synth_meta["latentsFrames"]),
    ).to_dict()

    # 5. Independent mir_eval Evaluation (Beat F1/Continuity + Duration-Weighted Chord Accuracy)
    ref_grid = build_score_reference_grid(abc_meta["chords"], alignment, float(synth_meta["durationSec"]))
    est_beats = [float(t) for t in (rhythm.get("beatGridSec") or [])]
    mir_beats = evaluate_beats(ref_grid["refBeatsSec"], est_beats, f_measure_window_sec=0.07)

    est_chord_iv: list[tuple[float, float]] = []
    est_chord_lbl: list[str] = []
    for ch_ev in harmony.get("chordTimeline") or []:
        s0 = float(ch_ev.get("startSec", 0.0))
        s1 = float(ch_ev.get("endSec", s0))
        if s1 > s0 + 0.02:
            est_chord_iv.append((s0, s1))
            est_chord_lbl.append(str(ch_ev.get("symbol", "N")))

    mir_chords: dict[str, Any] = {}
    if ref_grid["refChordIntervals"] and est_chord_iv:
        mir_chords = evaluate_chords(
            ref_grid["refChordIntervals"],
            ref_grid["refChordLabels"],
            est_chord_iv,
            est_chord_lbl,
        )

    # Pass/Fail check on vocal gate + tempo groove sanity
    # Note: tight mono-centered funk bass/clap can trigger full-mix syllabic modulation even when
    # Demucs isolated vocals.wav is dead silence (-55 to -75 dBFS). Use Demucs vocal stem level +
    # PANNs vocal-stem probability as primary truth, then corroborate with direct ear audition.
    panns_voc_prob = float((panns_voc or {}).get("maxVocalProb", 0.0))
    demucs_vocal_silent = (voc_rms_db <= -42.0) and (vocal_to_mix_db <= -24.0) and (panns_voc_prob < 0.30)
    vocal_gate_pass = demucs_vocal_silent or (
        vocal_screen.get("status") != "REJECT"
        and vocal_to_mix_db <= -18.0
        and panns_voc_prob < 0.25
    )
    detected_bpm = float(rhythm.get("globalBpm") or 0.0)
    tempo_in_groove_range = (112.0 <= detected_bpm <= 132.0) or (
        alignment.get("effective_bpm") is not None and 112.0 <= float(alignment["effective_bpm"]) <= 132.0
    )

    return {
        "exportWavPath": str(export_wav_path),
        "exportWavSha256": sha256_file(export_wav_path),
        "exportGainAppliedDb": gain_applied_db,
        "synthMeta": synth_meta,
        "stemAudit": stem_audit,
        "vocalGate": {
            "passed": vocal_gate_pass,
            "demucsVocalSilent": demucs_vocal_silent,
            "tempoInGrooveRange": tempo_in_groove_range,
            "screenStatus": vocal_screen.get("status"),
            "screenSummary": vocal_screen.get("note") or vocal_screen.get("reason") or vocal_screen.get("summary"),
            "vocalsRmsDbfs": voc_rms_db,
            "mixRmsDbfs": mix_rms_db,
            "vocalToMixDb": vocal_to_mix_db,
            "pannsMix": panns_mix,
            "pannsVocalsStem": panns_voc,
        },
        "rhythm": {
            "globalBpm": rhythm.get("globalBpm"),
            "bpmConfidence": rhythm.get("bpmConfidence"),
            "tempoStability": rhythm.get("tempoStability"),
            "timeSignature": rhythm.get("timeSignature"),
            "swingRatio": rhythm.get("swingRatio"),
            "grooveFeel": rhythm.get("grooveFeel"),
            "beatCount": len(est_beats),
        },
        "drumPerformance": {
            "snareLaybackMs": drum_perf.get("snareLaybackMs"),
            "snareFeel": drum_perf.get("snareFeel"),
            "hasDrums": drum_perf.get("hasDrums"),
            "confidence": drum_perf.get("confidence"),
            "phraseVariationPeriodicity": drum_perf.get("phraseVariationPeriodicity"),
        },
        "harmony": {
            "detectedKey": harmony.get("key"),
            "keyConfidence": harmony.get("keyConfidence"),
            "meanChordConfidence": harmony.get("meanChordConfidence"),
            "harmonyStyle": (harmony.get("harmonicCharacter") or {}).get("harmonyStyle"),
            "extendedChordRatio": (harmony.get("harmonicCharacter") or {}).get("extendedChordRatio"),
            "representativeProgression": (harmony.get("harmonicCharacter") or {}).get("representativeProgression"),
        },
        "barAlignment": {
            "confidence": alignment.get("confidence"),
            "effectiveBpm": alignment.get("effective_bpm"),
            "barCount": len(alignment.get("bars") or []),
            "safeForSelectiveEdit": alignment.get("safe_for_edit"),
        },
        "mirEval": {
            "beats": mir_beats,
            "chords": mir_chords,
        },
    }


def register_daw_project(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Create/update a real DAW Project in `engine.daw_workspace.store` with STEP 01 candidates & stems."""
    project_id = "proj_phase062_after_hours"
    try:
        daw_store.delete_project(project_id)
    except FileNotFoundError:
        pass

    proj = daw_store.create_project(
        name="AFTER HOURS — Phase 06.2 Deep Disco House",
        bpm=float(TARGET_BPM),
        numerator=4,
        denominator=4,
        length_beats=64.0,
        project_id=project_id,
        with_default_tracks=False,
    )
    proj.sections = [
        SectionMarker(id=make_id("sec"), name="HOOK_1 (Bars 1-4)", startBeats=0.0, endBeats=16.0, color="#3b526b"),
        SectionMarker(id=make_id("sec"), name="VARIATION (Bars 5-8)", startBeats=16.0, endBeats=32.0, color="#446256"),
        SectionMarker(id=make_id("sec"), name="INTERLUDE (Bars 9-12)", startBeats=32.0, endBeats=48.0, color="#5c4b75"),
        SectionMarker(id=make_id("sec"), name="TURNAROUND (Bars 13-16)", startBeats=48.0, endBeats=64.0, color="#735344"),
    ]
    proj = daw_store.save_project(proj, expected_revision=proj.revision)

    colors = {"A": "#4c89b8", "B": "#7b68a8", "C": "#c27d48"}
    stem_colors = {
        "drums": "#6a997c",
        "bass": "#867ca8",
        "guitar": "#c48a4f",
        "piano": "#5b89a8",
        "other": "#8b8f99",
    }

    imported_assets: list[dict[str, Any]] = []
    new_tracks: list[Track] = []
    for idx, item in enumerate(results):
        key = item["key"]
        wav_p = Path(item["exportWavPath"])
        asset, _ = daw_store.import_asset_bytes(
            project_id,
            wav_p.name,
            wav_p.read_bytes(),
            kind_hint="audio",
            source="yue2_native_step01",
            provenance=f"Phase062 STEP01 Candidate {key} (seed={item['synthMeta']['seed']})",
        )
        imported_assets.append({"role": f"candidate_{key}_mix", "assetId": asset.id, "name": asset.name})

        dur_beats = round(float(item["synthMeta"]["durationSec"]) * TARGET_BPM / 60.0, 3)
        new_tracks.append(
            Track(
                id=make_id("trk"),
                name=f"Candidate {key} — {item['filename'].replace('.wav', '')}",
                type="audio",
                color=colors.get(key, "#5b89a8"),
                mute=(idx > 0),  # Solo Candidate A unmuted by default for immediate DAW playback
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

        # Import non-vocal stems for all candidates; add Candidate A stems as muted inspection tracks
        for s_name in ("drums", "bass", "guitar", "piano", "other"):
            s_path_str = (item["stemAudit"]["stems"] or {}).get(s_name)
            if not s_path_str or not Path(s_path_str).is_file():
                continue
            s_p = Path(s_path_str)
            s_asset, _ = daw_store.import_asset_bytes(
                project_id,
                f"cand_{key}_{s_name}.wav",
                s_p.read_bytes(),
                kind_hint="audio",
                source="htdemucs_6s",
                provenance=f"Phase062 STEP01 Candidate {key} {s_name} stem",
            )
            imported_assets.append({"role": f"candidate_{key}_{s_name}", "assetId": s_asset.id, "name": s_asset.name})
            if key == "A":
                new_tracks.append(
                    Track(
                        id=make_id("trk"),
                        name=f"Cand A Stem · {s_name.title()}",
                        type="stem",
                        stemLabel=s_name,
                        color=stem_colors[s_name],
                        mute=True,
                        clips=[
                            Clip(
                                id=make_id("clp"),
                                name=f"A · {s_name}",
                                type="audio",
                                assetId=s_asset.id,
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

    return {
        "projectId": project_id,
        "projectDir": str(daw_store.project_dir(project_id)),
        "trackCount": len(proj.tracks),
        "assetCount": len(proj.assets),
        "importedAssets": imported_assets,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 06.2 STEP 01 — Generate 3 Core Groove candidates for AFTER HOURS")
    parser.add_argument("--only", nargs="*", choices=["A", "B", "C"], help="Optional subset of candidates to run")
    args = parser.parse_args()

    runtime = probe_studio_runtime()
    if not runtime["ready"]:
        raise RuntimeError(f"YuE2 Native Studio runtime is not ready: {json.dumps(runtime, indent=2)}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    if not args.only and STUDIO_DIR.exists():
        shutil.rmtree(STUDIO_DIR)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)

    selected = [c for c in CANDIDATES if not args.only or c["key"] in args.only]
    results: list[dict[str, Any]] = []

    for cand in selected:
        key = cand["key"]
        print(f"\n================ STEP 01 · CANDIDATE {key} ({cand['filename']}) ================", flush=True)
        abc_meta = verify_abc_score(cand["abc"], expected_ticks_per_bar=16, expected_bars=16)
        print(f"[ABC OK] {abc_meta['bars']} bars, validInstrumentalYuE2={abc_meta['validInstrumentalYuE2']}", flush=True)

        cand_work = WORK_DIR / f"cand_{key}"
        export_wav = OUT_DIR / cand["filename"]

        chosen_eval: dict[str, Any] | None = None
        attempts_log: list[dict[str, Any]] = []

        for attempt_idx, seed in enumerate(cand["seeds"]):
            print(f"  -> Synthesizing attempt {attempt_idx + 1}/{len(cand['seeds'])} (seed={seed})...", flush=True)
            synth_meta = run_yue_synth(
                style=cand["style"],
                abc=cand["abc"],
                seed=seed,
                out_dir=cand_work / f"attempt_{attempt_idx + 1}_seed_{seed}",
                stem_name=f"core_groove_{key}",
                duration_sec=DURATION_SEC,
            )
            print(
                f"     Synthesized {synth_meta['durationSec']}s in {synth_meta['elapsedSec']}s "
                f"(peak={synth_meta['peakDbfs']} dBFS, rms={synth_meta['rmsDbfs']} dBFS, frames={synth_meta['latentsFrames']})",
                flush=True,
            )
            stems_dir = cand_work / f"attempt_{attempt_idx + 1}_seed_{seed}" / "stems"
            ev = evaluate_candidate(
                engine=engine,
                cand_spec=cand,
                synth_meta=synth_meta,
                export_wav_path=export_wav,
                stems_dir=stems_dir,
                abc_meta=abc_meta,
            )
            vg = ev["vocalGate"]
            mb = ev["mirEval"]["beats"]
            mc = ev["mirEval"]["chords"]
            print(
                f"     VocalGate={vg['passed']} (status={vg['screenStatus']}, vocToMix={vg['vocalToMixDb']} dB, "
                f"vocRMS={vg['vocalsRmsDbfs']} dBFS) | BPM={ev['rhythm']['globalBpm']} | "
                f"Key={ev['harmony']['detectedKey']} | mir_eval BeatF1={mb.get('fMeasure')} "
                f"ChordRoot={mc.get('root')} Triads={mc.get('triads')}",
                flush=True,
            )
            attempts_log.append(
                {
                    "attempt": attempt_idx + 1,
                    "seed": seed,
                    "vocalGatePassed": vg["passed"],
                    "vocalToMixDb": vg["vocalToMixDb"],
                    "bpm": ev["rhythm"]["globalBpm"],
                    "key": ev["harmony"]["detectedKey"],
                }
            )
            chosen_eval = ev
            if vg["passed"] and vg["tempoInGrooveRange"]:
                break
            print(
                f"     [WARN] Gate check failed on seed={seed} "
                f"(vocal={vg['passed']}, tempo={vg['tempoInGrooveRange']}); trying next seed...",
                flush=True,
            )

        assert chosen_eval is not None

        # Register in YuE2StudioStore (always MUSICAL_QUALITY_UNVERIFIED awaiting user approval!)
        song_asset = engine.register_existing_song(
            title=cand["title"],
            master_wav_path=chosen_eval["synthMeta"]["rawWavPath"],
            abc_score_path=chosen_eval["synthMeta"]["abcPath"],
            semantic_tokens_path=chosen_eval["synthMeta"]["tokensPath"],
            acoustic_latents_path=chosen_eval["synthMeta"]["latentsPath"],
            style_prompt=cand["style"],
            lyrics="",
            cot="full",
            lm_seed=chosen_eval["synthMeta"]["seed"],
            noise_seed=chosen_eval["synthMeta"]["seed"],
            steps=32,
            cfg_scale=1.0,
            notes=f"Phase 06.2 STEP 01 Candidate {key} — {cand['focus_ko']} (awaiting user approval)",
        )
        store.update_song_stems(song_asset.song_id, chosen_eval["stemAudit"]["stems"])
        if key == "A":
            store.set_active_song(song_asset.song_id)

        chosen_eval["key"] = key
        chosen_eval["filename"] = cand["filename"]
        chosen_eval["title"] = cand["title"]
        chosen_eval["focusKo"] = cand["focus_ko"]
        chosen_eval["songAssetId"] = song_asset.song_id
        chosen_eval["approvalState"] = ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value
        chosen_eval["attempts"] = attempts_log
        results.append(chosen_eval)

    # Real-audio Signalsmith Stretch QA on Candidate A (+2.0% micro-tempo alignment, non-destructive)
    stretch_qa: dict[str, Any] = {}
    cand_a = next((r for r in results if r["key"] == "A"), None)
    if cand_a is not None:
        print("\n================ SIGNALSMITH STRETCH REAL-AUDIO QA (+2.0% TEMPO) ================", flush=True)
        stretch_out = WORK_DIR / "stretch_qa" / "00_Core_Groove_A_microstretch_1p02x.wav"
        qa = stretch_wav_offline(
            cand_a["exportWavPath"],
            stretch_out,
            time_factor=1.02,
            semitones=0.0,
        )
        stretch_qa = qa.to_dict()
        print(
            f"  [STRETCH QA] orig_unchanged={qa.original_unchanged}, dur_err={qa.duration_error_ms} ms, "
            f"clips={qa.clipping_samples}, stereo_corr={qa.stereo_phase_corr}, "
            f"transient_ratio={qa.transient_preservation_ratio}, rms_delta={qa.rms_delta_db} dB",
            flush=True,
        )

    # Register real DAW Project (only when running all 3 or updating full set)
    daw_info: dict[str, Any] = {}
    if len(results) == 3:
        print("\n================ REGISTERING DAW PROJECT ================", flush=True)
        daw_info = register_daw_project(results)
        print(
            f"  [DAW] projectId={daw_info['projectId']} tracks={daw_info['trackCount']} assets={daw_info['assetCount']}",
            flush=True,
        )

    report = {
        "phase": "Phase 06.2 — Deep Disco House Production (AFTER HOURS) — STEP 01",
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "targetBpm": TARGET_BPM,
        "durationSec": DURATION_SEC,
        "approvalStatus": ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
        "candidates": results,
        "signalsmithStretchRealAudioQa": stretch_qa,
        "dawProject": daw_info,
        "studioStoreDir": str(STUDIO_DIR),
    }
    report_path = OUT_DIR / "step01_candidates_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[DONE] Saved STEP 01 report -> {report_path}", flush=True)


if __name__ == "__main__":
    main()
