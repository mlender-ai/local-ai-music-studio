"""Phase 06.2 STEP 08 v3 — True F2 Audio-Conditioned Vocal Candidates via Native `yue-edit`.

Fixes the out-of-key "ghost" dissonance of independent text-only vocal takes by running
true YuE2 Native Section Editing (`yue-edit`) DIRECTLY on locked F2 (`song_89826d564e`),
keeping F2's real Bars 1–4 (`frames 0..222`) as frozen audio prefix and Bars 13–16 (`frames 667..889`)
as frozen audio suffix, so the singer literally performs IN F2's exact key (Em9-A13-Cmaj9-B7),
exact 108 BPM pocket, and exact Dabeull French Boogie-Funk groove!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags
from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import _load_stereo_48k, _rms

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STUDIO_DIR = OUT_DIR / "studio_project"
WORK_DIR = OUT_DIR / "work" / "step08_f2_conditioned_v3"
F2_SONG_ID = "song_89826d564e"
SR = 48000
BAR_SEC = 4.0 * 60.0 / 108.0

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
# Valid consonant pitch classes (chord tones + diatonic 9/11/13) per bar of Em9 | A13 | Cmaj9 | B7#9:
CONSONANT_PCS = [
    {4, 7, 11, 2, 6},       # Em9: E, G, B, D, F#
    {9, 1, 4, 7, 11, 6},    # A13: A, C#, E, G, B, F#
    {0, 4, 7, 11, 2, 9},    # Cmaj9: C, E, G, B, D, A
    {11, 3, 6, 9, 4, 2},    # B7#9: B, D#, F#, A, E, D
]
CLASH_PCS = [
    {5, 10, 8, 3},          # Clashes on Em9: F, A#, G#, D#
    {10, 5, 8, 3},          # Clashes on A13: A#, F, G#, D#
    {1, 6, 8, 10, 3},       # Clashes on Cmaj9: C#, F#, G#, A#, D#
    {0, 5, 8, 10},          # Clashes on B7: C, F, G#, A#
]

# Base F2 instrumental style (WITHOUT "no vocals"!) + clear, warm, groovy, in-key soulful Dabeull vocal!
BASE_F2_GROOVE = (
    "108 BPM nocturnal Parisian Deep Disco House and 1980s Dabeull Electro-Funk Boogie studio recording in E minor, 4/4, "
    "over Em9, A13, Cmaj9, B7#9 with heavy gliding Minimoog sub-bass, sticky LinnDrum four-on-the-floor groove, "
    "warm Fender Rhodes Mk1 chords, muted funk guitar, and lush analog synth pads. "
)

FEMALE_SOUL_STYLE = BASE_F2_GROOVE + (
    "LEAD VOCAL (Bars 5-12): a warm, clear, soulful, velvety female R&B and 80s French Boogie-Funk singer "
    "(Holybrune / Dabeull style) singing in-key melodic English lyrics with solid warm chest-voice presence, "
    "confident groovy syncopated funk phrasing locked tightly to the 108 BPM beat, crisp articulation, "
    "dreamy glossy 80s studio warmth and lush smooth harmonies — strictly sung melody, NO ghostly whispering, "
    "NO atonal moaning, NO humming."
)

MALE_DRFONK_STYLE = BASE_F2_GROOVE + (
    "LEAD VOCAL (Bars 5-12): a silky, smooth, charismatic soulful male R&B tenor and falsetto funk singer "
    "(Rush Davis on Dabeull 'DR. Fonk' / Parisian Boogie-Funk style) singing catchy, groovy, in-key English lyrics "
    "with warm chest tone, effortless falsetto lifts, tight rhythmic funk phrasing locked right in the 108 BPM pocket, "
    "warm glossy 80s studio vocal presence — strictly sung melody, NO ghostly whispering, NO atonal humming."
)

VERSE_LYRICS = """[Verse]
Midnight glowing down the avenue
Velvet shadows falling over you
Feel the rhythm pull us in the groove
Stay right here, don't ever let it move
"""

CHORUS_LYRICS = """[Chorus]
After hours, dancing through the night
Hold me closer in the neon light
After hours, feel the music glow
Don't let go, we take it nice and slow
"""

# Exact 16-bar ABC preserving F2's Bars 1-4 & Bars 13-16 Ins, while Bars 5-12 strictly lock to Em7|A7|Cmaj7|B7
# with 100% consonant chord-tone V: Vocal melodies!
def _make_f2_vocal_abc(melody_8bars: str) -> str:
    return f"""X:1
T:After Hours F2 Conditioned Vocal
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
% vocal_section
{melody_8bars}
% outro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""

VERSE_MELODY_ABC = """V: Vocal
"Em7"z2B2 B2G2 B2d2 B4|"A7"z2A2 ^c2A2 e2^c2 A4|"Cmaj7"z2G2 B2G2 e2d2 B4|"B7"z2F2 A2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z2B2 d2B2 e2d2 B4|"A7"z2^c2 e2^c2 A2G2 E4|"Cmaj7"z2G2 B2d2 e2d2 B2G2|"B7"F2A2 B2^d2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|"""

CHORUS_MELODY_ABC = """V: Vocal
"Em7"e4 d2B2 G2B2 d4|"A7"e4 ^c2A2 E2A2 ^c4|"Cmaj7"d4 B2G2 E2G2 B4|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"e4 g2e2 d2B2 G4|"A7"^c4 e2^c2 A2G2 E4|"Cmaj7"d4 e2d2 B2G2 E4|"B7"F4 B4 ^D4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|"""


def audit_harmonic_consonance(voc_48k: np.ndarray, start_s: float = 8.95, n_bars: int = 8) -> dict[str, Any]:
    """Compute bar-by-bar chord-tone consonance vs semitone/tritone clash ratio over Em9|A13|Cmaj9|B7."""
    m = voc_48k.mean(axis=1)
    cons_ratios = []
    clash_ratios = []
    per_bar = []
    for i in range(n_bars):
        s0 = int((start_s + i * BAR_SEC) * SR)
        s1 = int((start_s + (i + 1) * BAR_SEC) * SR)
        seg = m[s0 : min(len(m), s1)]
        rms = float(np.sqrt(np.mean(seg ** 2)) + 1e-12)
        if rms < 1e-3:
            continue
        f, Pxx = signal.welch(seg, fs=SR, nperseg=16384, noverlap=8192)
        mask = (f >= 140.0) & (f <= 1200.0)
        midi = 69.0 + 12.0 * np.log2(f[mask] / 440.0)
        pc = np.round(midi).astype(int) % 12
        ch = np.array([float(np.sum(Pxx[mask][pc == c])) for c in range(12)])
        tot = float(np.sum(ch)) + 1e-12
        cyc = i % 4
        c_ok = sum(ch[c] for c in CONSONANT_PCS[cyc]) / tot
        c_bad = sum(ch[c] for c in CLASH_PCS[cyc]) / tot
        cons_ratios.append(c_ok)
        clash_ratios.append(c_bad)
        top = [(NOTES[idx], round(ch[idx] / (np.max(ch) + 1e-12), 2)) for idx in np.argsort(ch)[::-1][:3]]
        per_bar.append({"bar": i + 5, "cyc": cyc, "consPct": round(c_ok * 100, 1), "clashPct": round(c_bad * 100, 1), "top": top})
    return {
        "meanConsonancePct": round(float(np.mean(cons_ratios) * 100), 1) if cons_ratios else 0.0,
        "meanClashPct": round(float(np.mean(clash_ratios) * 100), 1) if clash_ratios else 100.0,
        "activeBars": len(per_bar),
        "perBar": per_bar,
    }


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)

    candidates = [
        ("v3_female_verse", FEMALE_SOUL_STYLE, VERSE_LYRICS, _make_f2_vocal_abc(VERSE_MELODY_ABC), 881011),
        ("v3_female_chorus", FEMALE_SOUL_STYLE, CHORUS_LYRICS, _make_f2_vocal_abc(CHORUS_MELODY_ABC), 881029),
        ("v3_male_chorus", MALE_DRFONK_STYLE, CHORUS_LYRICS, _make_f2_vocal_abc(CHORUS_MELODY_ABC), 881053),
    ]

    existing_edits = {e.edit_scope_label: e for e in store.list_edits()}
    results = []

    for label, style, lyrics, abc, seed in candidates:
        print(f"\n================ F2-CONDITIONED yue-edit: {label} (seed={seed}) ================", flush=True)
        if label in existing_edits:
            song = store.get_song(existing_edits[label].result_song_id)
            print(f"  Reusing existing song={song.song_id}", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                F2_SONG_ID,
                start_bar=5,
                end_bar=12,
                start_frame_override=222,
                stop_frame_override=667,
                target_length=445,
                lm_seed=seed,
                noise_seed=seed,
                style_override=style,
                lyrics_override=lyrics,
                abc_override=abc,
                steps=32,
                cfg_scale=1.0,
                join_frames=75,
                op_name="retake",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"vocal_candidate": label},
                set_active=False,
                allow_low_confidence=True,
            )
            print(
                f"  Generated song={song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | "
                f"prefix_eq={prot.protected_prefix_exact} suffix_eq={prot.protected_suffix_exact}",
                flush=True,
            )

        # Isolate vocals via htdemucs_6s to audit vocal presence + bar-by-bar chord consonance!
        stems_dir = WORK_DIR / label / "stems"
        aligned_voc = stems_dir / "aligned_48k" / "vocals.wav"
        if aligned_voc.is_file():
            voc_path = aligned_voc
        else:
            audit = engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            voc_path = Path(audit["stems"]["vocals"])

        voc_48k = _load_stereo_48k(voc_path)
        win_voc = voc_48k[int(8.9 * SR) : int(26.7 * SR)]
        voc_rms_db = round(20.0 * math.log10(_rms(win_voc)), 2)
        panns = run_panns_audio_tags(win_voc.astype(np.float32), SR)
        harm = audit_harmonic_consonance(voc_48k, start_s=8.95, n_bars=8)

        rec = {
            "label": label,
            "songId": song.song_id,
            "masterWavPath": song.master_wav_path,
            "vocalsWavPath": str(voc_path),
            "winVocRmsDbfs": voc_rms_db,
            "pannsVocalProb": panns.get("maxVocalProb"),
            "harmonicAudit": harm,
        }
        results.append(rec)
        print(
            f"  [AUDIT] {label} | WinVoc RMS={voc_rms_db} dBFS | PANNs={panns.get('maxVocalProb')} | "
            f"Consonance={harm['meanConsonancePct']}% | Clash={harm['meanClashPct']}%",
            flush=True,
        )
        for pb in harm["perBar"]:
            print(f"    Bar {pb['bar']:2d} (cyc {pb['cyc']}): cons={pb['consPct']:5.1f}% clash={pb['clashPct']:4.1f}% top={pb['top']}", flush=True)

    out_json = WORK_DIR / "candidates_audit.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved audit -> {out_json}", flush=True)


if __name__ == "__main__":
    main()
