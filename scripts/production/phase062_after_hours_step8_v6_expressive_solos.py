"""Phase 06.2 STEP 08 v6 (Stage 2) — Expressive Real Analog Moog/Prophet Solos + Male Ad-Libs + Rich Layered Sessions.

Extends directly from our verified 4-bar chord-locked `v6_male_arc_v1ch` (`song_268bd2b4d0`, 53.32s, Cons 86.2%)
using true native `yue-edit` continuation (`start=1320`, `target=889` -> +16 bars = +35.56s, total 88.36s = 40 bars!):
  - Bars 25-28 (+4 bars): Completes Chorus Part 2 seamlessly ("Hold me closer in the velvet light / Stay right here tonight")
  - Bars 29-40 (+12 bars): Replaces the monotonous Python sawtooth solo completely with a REAL 1985 analog studio solo:
      * Expressive, funky, soulful Minimoog Model D & Prophet-5 lead solo packed with juicy pitch-wheel bends,
        bluesy portamento scoops, rapid 16th-note funk runs, expressive vibrato, and dynamic soaring build!
      * Smooth Jordan-Lee-style male soul/falsetto ad-libs ("Show me the way... Oh baby... Aah, ooh yeah...")
        floating cleanly in call-and-response between solo phrases (just like Dabeull's "Fabulous Kisses" interlude!).
      * Lush progressively layered studio session underneath: shimmering Fender Rhodes Mk1 & Yamaha DX7 chords,
        warm wah-funk rhythm guitar chops, percussive Hohner Clavinet riffs, billowing 80s analog string & Oberheim
        brass-pad swells, active funky slap-synth bass fills, disco percussion/shakers, and LinnDrum tom turnaround fills!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import _load_stereo_48k, _rms
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import SR, STUDIO_DIR, audit_harmonic_consonance
from scripts.production.phase062_after_hours_step8_v6_unified_male_and_solo import V6_24BAR_ABC, WORK_V6

PARENT_V6_ID = "song_268bd2b4d0"

SOLO_AND_ADLIB_STYLE = (
    "108 BPM luxurious 1985 Parisian & Los Angeles Modern-Funk and Deep Disco-Soul studio recording in E minor, 4/4 "
    "(Dabeull 'Fabulous Kisses' & 'DR. Fonk' on Analog Love style), strictly over Em9 -> A13 -> Cmaj9 -> B7#9. "
    "First 4 bars complete the soaring silky male tenor/falsetto chorus with lush stacked 80s male harmonies. "
    "Then the next 12 bars launch into an EPIC, ULTRA-EXPRESSIVE ANALOG SYNTH SOLO & RICH LAYERED LIVE SESSION INTERLUDE: "
    "a virtuosic, funky, deeply emotional Minimoog Model D & Prophet-5 analog lead solo filled with dramatic pitch-wheel bends, "
    "juicy portamento scoops, bluesy 16th-note funk runs, syncopated phrasing, dynamic swells and creamy vibrato — NEVER monotonous! "
    "Woven between the synth solo phrases are silky romantic MALE R&B falsetto ad-libs and call-and-response vocal echoes "
    "('Show me the way, ooh baby, aah yeah'). "
    "RICH PROGRESSIVELY LAYERED BACKING SESSION underneath the solo: shimmering Fender Rhodes Mk1 & glassy Yamaha DX7 chords, "
    "funky wah-wah muted electric guitar chops, crisp Hohner Clavinet stabs, lush billowing 1980s analog string ensemble & "
    "Oberheim OB-Xa brass-pad swells building layer by layer, bouncy rubbery Minimoog bass fills, disco shakers/congas, "
    "and punchy LinnDrum tom turnaround fills in warm 1985 hardware studio reverb."
)

SOLO_AND_ADLIB_LYRICS = """[Verse]
Two nights alone, now back in town
Meet me at midnight when the lights go down
Every melody plays inside my mind
Feeling a groove that is one of a kind

[Chorus]
After hours, show me the way (the way)
Real love, my life, night and day (night and day)
Hold me closer in the velvet light (velvet light)
After hours, stay right here tonight (tonight)

[Instrumental Solo]
(Show me the way)
(Aah, ooh oh baby)
(Show me the way, yeah)
(Oh, stay right here, ooh)
"""

# Append 4 bars Chorus Part 2 + 12 bars expressive bendy Synth Solo + Ad-Libs + Rich Layered Session (total 40 bars = 88.89s!)
V6_40BAR_ABC = V6_24BAR_ABC.rstrip() + """
% chorus_end
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A2^c2 e4|"Cmaj7"g4 e2d2 B2G2 E2G2|"B7"F4 B4 ^D4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% solo_part1_expressive
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z8 e4 d2B2|"B7"B6 z10|
V: Ins
z2G1B1 d1e3 z2d1e1 g2e2|z2^c1e1 f3e1 ^c2A1B1 ^c2e2|z2B1d1 e1g3 e2d1B1 G2B2|^d1f3 a2f1^d1 B4 z4|
% solo_part2_layered_climb
V: Vocal
"Em7"z16|"A7"z8 e4 ^c2A2|"Cmaj7"z16|"B7"z8 ^d4 f2B2|
V: Ins
e1g1a1b1 b4 a2g1e1 d2e2|a1b1^c'2 a2f1e1 ^c2e1f1 a2f2|g1a1b2 g2e1d1 B2d1e1 g2e2|f1a1b2 a2f1^d1 B2^d1f1 b4|
% solo_part3_climax_adlib
V: Vocal
"Em7"g4 e2d2 B4 z4|"A7"z16|"Cmaj7"g4 e2d2 B4 z4|"B7"B4 F4 z8|
V: Ins
b2a1g1 e2g1a1 b4 g2e2|^c'2b1a1 f2e1^c1 A2^c1e1 a2f2|b2a1g1 e2d1B1 G2B1d1 g2e2|b2a1f1 ^d2f1a1 b4 z4|
"""


def main() -> None:
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}

    results = []
    for label, seed in (("v6_chorus_solo_s1", 962011), ("v6_chorus_solo_s2", 962049)):
        print(f"\n================ EXTENDING WITH EXPRESSIVE ANALOG SOLO + AD-LIBS + LAYERED SESSION: {label} (seed={seed}) ================", flush=True)
        if label in existing:
            song = store.get_song(existing[label].result_song_id)
            print(f"  Reusing {song.song_id} ({song.duration_sec:.2f}s)", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                PARENT_V6_ID,
                start_bar=24,
                end_bar=40,
                start_frame_override=1320,
                stop_frame_override=1333,
                target_length=889,
                search_width=0,
                earliest=889,
                longest=889,
                join_frames=0,
                allow_end=True,
                lm_seed=seed,
                noise_seed=seed,
                style_override=SOLO_AND_ADLIB_STYLE,
                lyrics_override=SOLO_AND_ADLIB_LYRICS,
                abc_override=V6_40BAR_ABC,
                temperature=0.95,
                steps=32,
                cfg_scale=1.0,
                op_name="extend_v6_expressive_solo",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"parent": PARENT_V6_ID, "solo_session": label},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | prefix_eq={prot.protected_prefix_exact}", flush=True)

        stems_dir = WORK_V6 / label / "stems"
        voc_p = stems_dir / "aligned_48k" / "vocals.wav"
        if not voc_p.is_file():
            audit = engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            voc_p = Path(audit["stems"]["vocals"])

        voc_48k = _load_stereo_48k(voc_p)
        oth_48k = _load_stereo_48k(stems_dir / "aligned_48k" / "other.wav")
        solo_voc_rms = round(20.0 * math.log10(_rms(voc_48k[int(62.2 * SR) :])), 2)
        solo_oth_rms = round(20.0 * math.log10(_rms(oth_48k[int(62.2 * SR) :])), 2)
        harm = audit_harmonic_consonance(voc_48k, start_s=53.54, n_bars=12)
        rec = {
            "label": label,
            "songId": song.song_id,
            "masterWavPath": song.master_wav_path,
            "vocalsWavPath": str(voc_p),
            "durationSec": round(len(voc_48k) / SR, 2),
            "soloAdlibVocRmsDbfs": solo_voc_rms,
            "soloSynthSessionOtherRmsDbfs": solo_oth_rms,
            "meanConsonancePct": harm["meanConsonancePct"],
            "meanClashPct": harm["meanClashPct"],
        }
        results.append(rec)
        print(
            f"  [AUDIT] {label} | dur={rec['durationSec']}s | SoloAdlibRMS={solo_voc_rms} dBFS | "
            f"SoloSynthOtherRMS={solo_oth_rms} dBFS | Cons={rec['meanConsonancePct']}% | Clash={rec['meanClashPct']}%",
            flush=True,
        )

    (WORK_V6 / "stage2_solos_audit.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Stage 2 complete!", flush=True)


if __name__ == "__main__":
    main()
