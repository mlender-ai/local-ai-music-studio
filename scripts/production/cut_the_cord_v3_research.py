"""Cut The Cord v3 — Scientific Vocal-Clarity & High-Gain Chord-Picking Research Pipeline.

Root causes diagnosed from v2_pro failure:
1. CFG=1.45-1.48 + temp=1.05-1.08 violated YuE2's official protocol (prompt.h: 1.0 for cot=full, 1.01 for cot=off),
   smearing vocal formants and driving RMS from -16.2 dBFS to -11.8 dBFS with clipping & 50% HF air loss.
2. Chaining 4-5 stages with match_legacy_window_gain=False accumulated loudness/NAR drift.
3. Writing monophonic high-octave (c'-g') 16th-note runs in V:Ins forced YuE2 into a thin, cheesy single-note lead
   instead of heavy high-gain fuzz chord-picking / distorted power-chord riffs.
4. Overwriting 04_'s clean 1995 British alt-rock style prompt with all-caps arena-rock buzzwords wrecked vocal clarity.

This script runs controlled SINGLE-PASS full-song continuations from frame 1468 (preserving 0:00-57.4s BIT-EXACT
with match_legacy_window_gain=True applied once) comparing:
  - Candidate A (--mode cot_off): cot='off', cfg=1.01, temp=1.0 (unshackled from monophonic ABC!)
  - Candidate B (--mode cot_full_chordpick): cot='full', cfg=1.0, temp=1.0, clean low-mid chord-picking ABC (G,-g)
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import (
    YuE2EditingEngine,
    YuE2StudioStore,
    sha256_file,
)

SRC_CTC_PROJECT = REPO_ROOT / "outputs" / "exports" / "Phase060_YuE2_Native_Studio" / "cut_the_cord_project"
OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Cut_The_Cord_v3_Research"

# Faithfully preserves 04_'s exact crisp raw British alt-rock vocal & studio mix DNA,
# while steering the guitar break toward heavy high-gain fuzz CHORD PICKING & distorted power-chord riffs
# (ZERO "single-note solo" / ZERO arena reverb mush!)
CLEAN_STYLE = (
    "British, English, 1995 raw urgent alternative rock and post-punk rock band studio recording, "
    "172 BPM, 4/4, G minor, crisp dry upfront frantic high-tenor British male rock vocal, "
    "heavy high-gain fuzz and Marshall tube overdrive electric guitars playing jagged chromatic chord picking, "
    "distorted power-chord arpeggios and gritty octave double-stops, "
    "punchy live rock drums with tight kick, sharp snare, crashes and dynamic tom fills, "
    "growling bass, raw analog studio mix with clean headroom"
)

CLEAN_LYRICS = """[Intro]

[Verse 1]
You built the cage and swallowed the key
Blaming the glass for the cracks you see
Every warning hangs in the wire
While you pour cold oil on your own small fire

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall

[Verse 2]
You painted rust across the door
And swore the ceiling was the floor
Every alibi is wearing thin
You talk in circles till you cave right in

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall

[Bridge]
Hands off the wire, step back from the edge
You hear the hum inside your head
No one is coming to pull you out
Break the lock and tear it out

[Instrumental]

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall
Cut the cord! Watch it fall!

[Outro]
"""

# Candidate B ABC: strict YuE2 dialect (blank T:, L:1/8 matching original 04_!),
# low-mid guitar register ONLY (G,-g, NEVER piccolo c'-g'!), wide chord-picking arpeggios & chromatic power chords,
# sparse backing during Verse 2 & Bridge so vocals stay razor-crisp and upfront just like Verse 1!
CHORDPICK_ABC = """X:1
T:
M:4/4
L:1/8
Q:1/4=172
V:Vocal
V:Ins
K:Gm
% intro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Ebaug" g2 ^f=e d2 cB | "Dbdim" _d2 cB A2 GF | "D" ^F2 GA d2 z2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
% verse
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Gm" G2 z2 z2 d2 | "F" F2 z2 z2 c2 | "Eb" E2 z2 z2 B2 | "D" D2 z2 z2 A2 |
V:Vocal
"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |
V:Ins
"Gm" G2 z2 d2 z2 | "Gb" ^F2 z2 ^c2 z2 | "F" F2 z2 c2 z2 | "Eb" E2 z2 B2 z2 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
% interlude
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "Eb" e2 eB e2 de |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
% verse
V:Vocal
"Cm" z2 c2 e2 g2 | "Ab" f2 e2 c2 z2 | "Bb" z2 d2 f2 dc | "Gm" d2 B2 z4 |
V:Ins
"Cm" C2 z4 G2 | "Ab" _A,2 z4 E2 | "Bb" B,2 z4 F2 | "Gm" G,2 z4 D2 |
V:Vocal
"Cm" z2 c2 e2 gf | "Ab" e2 c2 _A2 z2 | "Eb" z2 e2 g2 fe | "D7" d2 ^f2 a2 z2 |
V:Ins
"Cm" C2 G,C E2 G2 | "Ab" _A,2 E_A c2 E2 | "Eb" E2 B,E G2 B2 | "D7" D2 A,D ^F2 A2 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" G,2 DG B2 GD | "Eb" E,2 B,E G2 EB, | "F" F,2 CF A2 FC | "D" D,2 A,D ^F2 DA, |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" G2 dg d2 BG | "Ebaug" E2 B^f d2 B2 | "Eb" E2 Be B2 GE | "D" D2 A^f d2 A2 |
% bridge
V:Vocal
"Cm" z2 c2 c2 z2 | "Ab" z2 c2 _A2 z2 | "F" z2 c2 A2 F2 | "D7" ^F4 z4 |
V:Ins
"Cm" C2 z6 | "Ab" _A,2 z6 | "F" F,2 z6 | "D7" D,2 z4 A,2 |
V:Vocal
"Eb" e2 g2 b2 g2 | "F" f2 a2 c'2 a2 | "Gb" ^f2 a2 ^c'2 a2 | "D7" a4 d4 |
V:Ins
"Eb" E,2 B,E G2 BE | "F" F,2 CF A2 cF | "Gb" ^F,2 ^C^F ^A2 ^c^F | "D7" D,2 A,D ^F2 AD |
% instrumental
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Cm" C2 Gc e2 cG | "Cm/Bb" B,2 GB d2 BG | "Ab" _A,2 E_A c2 AE | "G7" G,2 DG B2 GD |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Eb" E2 Be g2 eB | "Ebaug" E2 B^f g2 ^fB | "Dbdim" _D2 _Ad f2 d_A | "D7" D2 A^f a2 ^fD |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 dg b2 gd | "Gb" ^F2 ^c^f ^a2 ^f^c | "F" F2 cf a2 fc | "Eb" E2 Be g2 eB |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Cm" C2 Gc e2 Gc | "F" F2 cf a2 cf | "D7" D2 A^f d2 A^f | "D7" D2 z2 ^F2 A2 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" G,2 DG B2 GD | "Eb" E,2 B,E G2 EB, | "F" F,2 CF A2 FC | "D" D,2 A,D ^F2 DA, |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" G2 dg d2 BG | "Ebaug" E2 B^f d2 B2 | "Eb" E2 Be B2 GE | "D" D2 A^f d2 A2 |
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 g2 a2 f2 | "Gm" g6 z2 |
V:Ins
"Gm" G,2 DG B2 GD | "Eb" E,2 B,E G2 EB, | "F" F,2 CF A2 FC | "Gm" G,2 DG d2 G2 |
% outro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G,2 DG B2 GD | "Ebaug" E2 B^f d2 B2 | "D7" D2 A^f d2 A2 | "Gm" G,4 z4 |
"""


def _audit_audio(wav_path: Path, orig_wav: Path, tag: str) -> dict:
    d, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    orig, _ = sf.read(str(orig_wav), dtype="float64", always_2d=True)
    dur = len(d) / sr
    prot_n = int(round(57.4 * sr))
    bit_exact = bool(np.array_equal(d[:prot_n], orig[:prot_n]))

    # Compare 15.5-37.5s (Original) vs 59s-end (New continuation)
    def _stats(seg: np.ndarray) -> dict:
        mono = seg.mean(axis=1).astype(np.float32)
        rms = float(np.sqrt(np.mean(seg ** 2)))
        pk = float(np.max(np.abs(seg)))
        clips = int(np.sum(np.abs(seg) >= 0.995))
        S = np.abs(librosa.stft(mono, n_fft=2048, hop_length=512))
        freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
        cent = float(np.mean(librosa.feature.spectral_centroid(S=S, sr=sr)))
        hf = float(np.sum(S[freqs >= 6000] ** 2) / (np.sum(S ** 2) + 1e-12)) * 100
        flat = float(np.mean(librosa.feature.spectral_flatness(S=S)))
        return {
            "rmsDb": round(20 * np.log10(max(rms, 1e-9)), 2),
            "peakDb": round(20 * np.log10(max(pk, 1e-9)), 2),
            "clips": clips,
            "centroidHz": round(cent, 0),
            "hfOver6kPct": round(hf, 2),
            "flatness": round(flat, 4),
        }

    orig_stats = _stats(d[int(15.5 * sr) : int(37.5 * sr)])
    new_stats = _stats(d[int(59.0 * sr) : min(len(d), int((dur - 1.0) * sr))])
    print(f"\n=== [{tag}] Audio Clarity Audit ({dur:.2f}s) ===")
    print("  Original 15.5-37.5s:", json.dumps(orig_stats))
    print("  New 59s-end        :", json.dumps(new_stats))
    print(f"  First 57.4s bit-exact: {bit_exact}")

    # Slice ~35s chunks from 54s to end for direct ear audition
    aud_dir = OUT_DIR / "audition" / tag
    aud_dir.mkdir(parents=True, exist_ok=True)
    cur = 54.0
    idx = 1
    slices = []
    while cur < dur - 2.0:
        nxt = min(dur, cur + 36.0)
        sp = aud_dir / f"part{idx}_{int(cur)}s_{int(nxt)}s.wav"
        sf.write(sp, d[int(cur * sr) : int(nxt * sr)], sr, format="WAV", subtype="PCM_16")
        slices.append(str(sp))
        cur = nxt - 2.0
        idx += 1

    print("\n  [RMS Map every 4s from 56s]:")
    for s in range(56, int(dur) + 1, 4):
        a, b = s * sr, min(len(d), (s + 4) * sr)
        if b <= a:
            break
        rms_db = 20 * np.log10(max(float(np.sqrt(np.mean(d[a:b] ** 2))), 1e-9))
        pk_db = 20 * np.log10(max(float(np.max(np.abs(d[a:b]))), 1e-9))
        print(f"    {s:3d}s-{min(s+4, int(dur)):3d}s: rms={rms_db:6.1f}  peak={pk_db:5.1f} dB")

    return {
        "durationSec": round(dur, 3),
        "bitExact57_4s": bit_exact,
        "origStats": orig_stats,
        "newStats": new_stats,
        "auditionSlices": slices,
    }


def run_candidate(mode: str, seed: int, earliest: int, longest: int) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    studio_dir = OUT_DIR / "studio_project"
    src_store = YuE2StudioStore.open(SRC_CTC_PROJECT)
    root_song = src_store.get_song(src_store.root_song_id)

    if not (studio_dir / YuE2StudioStore.MANIFEST_NAME).is_file():
        dst_store = YuE2StudioStore(studio_dir, project_id="cut_the_cord_v3_research")
        dst_store.register_song(root_song, set_active=True)
    else:
        dst_store = YuE2StudioStore.open(studio_dir)

    # IMPORTANT: for cot_off, temporarily set parent cot='off' by passing abc_override=""
    engine = YuE2EditingEngine(dst_store, max_seq=16384)
    if mode == "cot_off":
        abc_override = ""
        cfg_scale = 1.01  # official YuE2 default for cot=off!
        tag = f"candA_cotOff_seed{seed}"
    elif mode == "cot_full_chordpick":
        abc_override = CHORDPICK_ABC
        cfg_scale = 1.0  # official YuE2 default for cot=full!
        tag = f"candB_chordPick_seed{seed}"
    else:
        raise ValueError(mode)

    print(
        f"[CTC v3 {tag}] Single-pass continuation from f=1468 (58.72s) | "
        f"cfg={cfg_scale} temp=1.0 | earliest={earliest} ({earliest/25:.0f}s) longest={longest} ({longest/25:.0f}s)",
        flush=True,
    )
    t0 = time.time()
    song, edit, prot = engine.retake_section(
        root_song.song_id,
        start_frame_override=1468,
        stop_frame_override=root_song.frame_count,
        target_length=longest,
        search_width=0,
        earliest=earliest,
        longest=longest,
        allow_end=True,
        lm_seed=seed,
        style_override=CLEAN_STYLE,
        lyrics_override=CLEAN_LYRICS,
        abc_override=abc_override,
        temperature=1.0,
        cfg_scale=cfg_scale,
        op_name=f"v3_{mode}",
        edit_scope_label=f"v3_single_pass_{mode}",
        take_version=tag,
        set_active=False,
        allow_low_confidence=True,
        match_legacy_window_gain=True,
    )
    elapsed = round(time.time() - t0, 2)
    out_wav = OUT_DIR / f"{tag}.wav"
    shutil.copy2(song.master_wav_path, out_wav)
    audit = _audit_audio(out_wav, Path(root_song.master_wav_path), tag)

    meta = {
        "tag": tag,
        "mode": mode,
        "seed": seed,
        "cfgScale": cfg_scale,
        "temperature": 1.0,
        "songId": song.song_id,
        "wallSec": elapsed,
        "leftOverlapCorr": prot.left_overlap_corr,
        "windowGainApplied": prot.window_gain_applied,
        "endedNaturally": edit.metrics.get("endedNaturally"),
        "wavPath": str(out_wav),
        "sha256": sha256_file(out_wav),
        "audit": audit,
    }
    (OUT_DIR / f"{tag}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"\n[DONE {tag}] wall={elapsed}s | endedNaturally={meta['endedNaturally']} | overlapL={prot.left_overlap_corr}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["cot_off", "cot_full_chordpick"])
    ap.add_argument("--seed", type=int, default=301995)
    ap.add_argument("--earliest", type=int, default=2000)
    ap.add_argument("--longest", type=int, default=3100)
    args = ap.parse_args()
    run_candidate(args.mode, args.seed, args.earliest, args.longest)


if __name__ == "__main__":
    main()
