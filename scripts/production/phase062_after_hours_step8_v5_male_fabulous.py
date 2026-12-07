"""Phase 06.2 STEP 08 v5 — Continuous 20-Bar F2-Extended Male Vocal Candidates (Dabeull 'Fabulous Kisses' Style).

Analyzed reference: Dabeull feat. Jordan Lee & Rude Jude — "Fabulous Kisses" (Analog Love, Roche Musique):
  - Smooth, velvety, romantic 1980s male R&B tenor & effortless falsetto (Jordan Lee / Michael Jackson / DeBarge / Prince vibe)
  - Lush stacked warm 80s male background harmonies & call-and-response echoes ("the way", "night and day")
  - Spacious vintage 1985 analog mix (Minimoog bass, LinnDrum, shimmering Rhodes/DX7, silky pads) leaving wide room
    for the male vocal so it blends organically INSIDE the mix rather than sitting awkwardly on top.

Key technical breakthrough:
  - Uses TRUE continuous `yue-edit` extension (`start=222`, `stop=889`, `target_length=889`, `join_frames=0`, `allow_end=True`)
    directly from locked F2 (`song_89826d564e`), producing 4 bars frozen F2 intro + 16 FULL CONTINUOUS BARS (35.56s)
    of unbroken Verse (8 bars) -> Chorus (8 bars) performance born together with F2's exact chords & groove!
  - ZERO 4-bar Frankenstein stitching!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags
from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import _load_stereo_48k, _rms
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import (
    F2_SONG_ID,
    SR,
    STUDIO_DIR,
    audit_harmonic_consonance,
)

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
WORK_V5 = OUT_DIR / "work" / "step08_v5_male_fabulous"

FABULOUS_MALE_STYLE = (
    "108 BPM romantic 1985 Los Angeles & Parisian Modern-Funk, 80s Boogie, and Deep Disco-Soul analog tape studio "
    "recording in E minor, 4/4 (Dabeull 'Analog Love' & 'Fabulous Kisses' feat. Jordan Lee & Rude Jude style), "
    "over Em9, A13, Cmaj9, B7#9. "
    "HERO VOCAL: a silky, velvety, deeply emotional, romantic MALE R&B tenor and effortless smooth falsetto singer "
    "(Jordan Lee / Michael Jackson / DeBarge / Prince 80s soul style) singing naturally right in the 108 BPM pocket, "
    "layered with lush warm stacked 1980s male background harmonies and dreamy call-and-response vocal echoes "
    "answering the lead lines, bathed in subtle warm vintage analog tape saturation, smooth tube compression, "
    "and glossy 1985 hardware studio reverb & delay so the voice melts organically INSIDE the warm mix. "
    "GROOVE & SPACE: fat, round, bouncy gliding Minimoog synth bass locked with crisp punchy LinnDrum groove, "
    "shimmering Fender Rhodes & DX7 extended jazz-funk chords, warm muted funk guitar, and silky Jupiter-8/Oberheim "
    "analog pads leaving generous warm mid-range space around the male vocal — strictly natural human male singing, "
    "NO female vocal, NO ghostly whispering."
)

FABULOUS_MALE_STYLE_ALT = (
    "108 BPM silky nocturnal Parisian 1980s Modern-Funk, French Boogie, and Retro-Futuristic Soul studio recording "
    "in E minor, 4/4 (Dabeull feat. Jordan Lee 'Fabulous Kisses' & Rush Davis 'DR. Fonk' style), over Em9, A13, Cmaj9, B7#9. "
    "HERO VOCAL: a warm, smooth, charismatic MALE soul-funk tenor with buttery chest voice gliding effortlessly into "
    "velvety romantic falsetto on the chorus, supported by rich stacked 80s male vocal harmonies and subtle call-and-response "
    "echoes, mixed inside a warm vintage reel-to-reel analog studio room with lush glossy plate reverb and subtle synced "
    "tape delay. Spacious warm Fender Rhodes Mk1, silky Oberheim pads, muted funk guitar, deep gliding Minimoog bass, "
    "and tight LinnDrum groove — strictly soulful MALE lead vocal, effortless groove, zero dissonance."
)

LYRICS_ARC_1 = """[Verse]
Two nights alone, now back in town
Meet me at midnight when the lights go down
Every melody plays inside my mind
Feeling a groove that is one of a kind
I keep dreaming all the way (keep dreaming all the way)

[Chorus]
After hours, show me the way (the way)
Real love, my life, night and day (night and day)
Hold me closer in the velvet light (velvet light)
After hours, stay right here tonight
After hours, show me the way (the way)
Falling deeper, never fade away
"""

LYRICS_ARC_2 = """[Verse]
City lights glowing down the avenue
Every shadow softly pulling me to you
Hear the soul moving through the midnight air
Close your eyes, baby, nothing can compare
I keep thinking all the way (keep thinking all the way)

[Chorus]
After hours, show me the way (the way)
Real love, my life, night and day (night and day)
Hold me closer in the velvet light (velvet light)
After hours, stay right here tonight
After hours, show me the way (the way)
Falling deeper, never fade away
"""

# 20-bar continuous ABC (4-bar frozen F2 intro + 8-bar smooth conversational Verse + 8-bar soaring falsetto-harmony Chorus)
# Strictly Em7 | A7 | Cmaj7 | B7 on EVERY 4-bar cycle with natural romantic Jordan-Lee-style male tenor/falsetto contours!
CONTINUOUS_20BAR_ABC = """X:1
T:After Hours Fabulous Male Vocal 20-Bar Continuous
M:4/4
L:1/16
Q:1/4=108
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% verse
V: Vocal
"Em7"z2G2 B2d2 B2G2 E4|"A7"z2A2 ^c2e2 ^c2A2 E4|"Cmaj7"z2G2 B2d2 B2G2 E2G2|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z2B2 d2e2 d2B2 G4|"A7"z2^c2 e2f2 e2^c2 A4|"Cmaj7"z2B2 d2e2 g2e2 d2B2|"B7"B4 A2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% chorus
V: Vocal
"Em7"e4 d2B2 G2B2 d4|"A7"e4 ^c2A2 E2A2 ^c2e2|"Cmaj7"d4 B2G2 E2G2 B2d2|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A2^c2 e4|"Cmaj7"g4 e2d2 B2G2 E2G2|"B7"F4 B4 ^D4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""


def main() -> None:
    WORK_V5.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}

    specs = [
        ("v5_male_fab_m1", FABULOUS_MALE_STYLE, LYRICS_ARC_1, 951001),
        ("v5_male_fab_m2", FABULOUS_MALE_STYLE_ALT, LYRICS_ARC_1, 951023),
        ("v5_male_fab_m3", FABULOUS_MALE_STYLE, LYRICS_ARC_2, 951047),
    ]

    results = []
    for label, style, lyrics, seed in specs:
        print(f"\n================ CONTINUOUS 20-BAR F2-EXTENDED MALE VOCAL: {label} (seed={seed}) ================", flush=True)
        if label in existing:
            song = store.get_song(existing[label].result_song_id)
            print(f"  Reusing {song.song_id} ({song.duration_sec:.2f}s)", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                F2_SONG_ID,
                start_bar=5,
                end_bar=16,
                start_frame_override=222,
                stop_frame_override=889,
                target_length=889,
                search_width=0,
                earliest=889,
                longest=889,
                join_frames=0,
                allow_end=True,
                lm_seed=seed,
                noise_seed=seed,
                style_override=style,
                lyrics_override=lyrics,
                abc_override=CONTINUOUS_20BAR_ABC,
                temperature=0.92,
                steps=32,
                cfg_scale=1.0,
                op_name="extend_male_fabulous",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"reference": "Dabeull - Fabulous Kisses (feat. Jordan Lee & Rude Jude)", "candidate": label},
                set_active=False,
                allow_low_confidence=True,
            )
            print(
                f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | "
                f"prefix_eq={prot.protected_prefix_exact}",
                flush=True,
            )

        stems_dir = WORK_V5 / label / "stems"
        voc_p = stems_dir / "aligned_48k" / "vocals.wav"
        if not voc_p.is_file():
            audit = engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            voc_p = Path(audit["stems"]["vocals"])

        voc_48k = _load_stereo_48k(voc_p)
        ext_voc = voc_48k[int(9.0 * SR) :]
        rms_db = round(20.0 * math.log10(_rms(ext_voc)), 2)
        panns = run_panns_audio_tags(ext_voc.astype(np.float32), SR)
        harm = audit_harmonic_consonance(voc_48k, start_s=9.005, n_bars=16)

        rec = {
            "label": label,
            "songId": song.song_id,
            "masterWavPath": song.master_wav_path,
            "vocalsWavPath": str(voc_p),
            "durationSec": round(len(voc_48k) / SR, 2),
            "extVocRmsDbfs": rms_db,
            "pannsVocalProb": panns.get("maxVocalProb"),
            "meanConsonancePct": harm["meanConsonancePct"],
            "meanClashPct": harm["meanClashPct"],
            "activeBars": harm["activeBars"],
            "perBar": harm["perBar"],
        }
        results.append(rec)
        print(
            f"  [AUDIT] {label:16s} | dur={rec['durationSec']}s | RMS={rms_db:6.2f} dBFS | "
            f"PANNs={rec['pannsVocalProb']} | Cons={rec['meanConsonancePct']:5.1f}% | Clash={rec['meanClashPct']:4.1f}% | ActiveBars={rec['activeBars']}/16",
            flush=True,
        )

    out_p = WORK_V5 / "v5_male_candidates_audit.json"
    out_p.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved v5 male audit -> {out_p}", flush=True)


if __name__ == "__main__":
    main()
