"""Music Embedding Intelligence, Musical Relationships, Semantic Understanding & ReferenceDNA Orchestrator (Sections 20-29).

- Extracts real 1024-dim PANNs MobileNetV1 neural embeddings (global + per-section) + 527-class tags + spectral embeddings,
  saved externally under `assets/embeddings/` (never bloating project.json!).
- Quantifies all 10 Musical Relationships (Kick<->Bass, Bass<->Chords, Guitar<->Piano, Melody<->Harmony, etc.).
- Builds grounded 12-item Reference Understanding Report strictly separating MEASURED facts from AI_INTERPRETED synthesis.
- Orchestrates full-track & range-bounded Deep Reference Analysis with SHA-256 caching and Multi-Reference Conflict Detection.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.daw_workspace import references, store
from engine.daw_workspace.schema import make_id, utc_now_iso
from engine.generation.adapters.yue2_adapter import _load_panns_classifier

from .arrangement_sound import (
    analyze_arrangement_and_transitions,
    analyze_sound_fx_and_mix,
    analyze_vocal_foundation,
)
from .ingestion import analyze_stem_intelligence, preprocess_reference_audio
from .melody_performance import (
    analyze_bass_intelligence,
    analyze_guitar_intelligence,
    analyze_melody_and_motifs,
    analyze_piano_keys_intelligence,
)
from .rhythm_harmony import analyze_deep_harmony, analyze_deep_rhythm, analyze_drum_performance
from .schema import (
    REFERENCE_FEATURE_KEYS,
    CoverageInfo,
    EvidenceRecord,
    ReferenceDNA,
    ReferenceIdentity,
    ReferenceMappingItem,
    ReferenceSourceInfo,
)

# Broader AudioSet instrument + genre + mood tags for semantic understanding
_SEMANTIC_GENRE_TAGS = (
    "Rock music", "Alternative rock", "Indie rock", "Punk rock", "Psychedelic rock", "Progressive rock",
    "Pop music", "Hip hop music", "Rhythm and blues", "Soul music", "Funk", "Jazz", "Blues",
    "Electronic music", "House music", "Techno", "Ambient music", "Classical music", "Folk", "Country",
    "Acoustic guitar", "Electric guitar", "Guitar", "Strum", "Distortion", "Piano", "Electric piano",
    "Organ", "Synthesizer", "Bass guitar", "Drum kit", "Snare drum", "Bass drum", "Hi-hat", "Percussion",
    "Violin, fiddle", "Cello", "Bowed string instrument", "Brass instrument", "Saxophone", "Trumpet",
    "Singing", "Vocal music", "Speech", "Humming", "Choir",
)


def extract_music_embeddings(
    audio_path: Path,
    *,
    sections: list[dict[str, Any]] | None = None,
    out_dir: Path | None = None,
    reference_id: str | None = None,
) -> dict[str, Any]:
    """Extract real 1024-dim PANNs MobileNetV1 neural embeddings (global + per-section) + spectral fingerprint (Section 20)."""
    data, sr = sf.read(str(audio_path), frames=int(min(sf.info(str(audio_path)).frames, 180 * sf.info(str(audio_path)).samplerate)), dtype="float32", always_2d=True)
    mono = data.mean(axis=1).astype(np.float32)

    # Always compute compact 24-d spectral+chroma descriptor as reliable deterministic fallback
    g16 = math.gcd(sr, 16000)
    m16 = signal.resample_poly(mono, 16000 // g16, sr // g16).astype(np.float32) if sr != 16000 and len(mono) > 32 else mono
    mfcc_mean = np.mean(librosa.feature.mfcc(y=m16, sr=16000, n_mfcc=12), axis=1)
    chroma_mean = np.mean(librosa.feature.chroma_cqt(y=m16, sr=16000), axis=1)
    spec_vec = np.concatenate([mfcc_mean / (np.linalg.norm(mfcc_mean) + 1e-9), chroma_mean / (np.linalg.norm(chroma_mean) + 1e-9)]).astype(np.float32)

    loaded = _load_panns_classifier()
    panns_global: np.ndarray | None = None
    panns_sections: list[dict[str, Any]] = []
    all_tags: dict[str, float] = {}
    genre_cands: list[dict[str, Any]] = []
    inst_tags: dict[str, float] = {}
    vocal_max = 0.0

    if loaded is not None and len(mono) >= sr // 2:
        net, indices = loaded
        try:
            import torch

            g32 = math.gcd(sr, 32000)
            m32 = signal.resample_poly(mono, 32000 // g32, sr // g32).astype(np.float32) if sr != 32000 else mono
            win = 8 * 32000
            hop = 4 * 32000
            starts = list(range(0, max(1, len(m32) - win + 1), hop)) or [0]
            if len(m32) > win and starts[-1] + win < len(m32):
                starts.append(len(m32) - win)

            win_embs: list[np.ndarray] = []
            max_probs: dict[str, float] = {k: 0.0 for k in _SEMANTIC_GENRE_TAGS if k in indices}
            with torch.inference_mode():
                for st in starts[:45]:
                    seg = m32[st : st + win]
                    if len(seg) < 32000:
                        seg = np.pad(seg, (0, 32000 - len(seg)))
                    out = net(torch.from_numpy(seg[None]))
                    emb = out["embedding"][0].numpy().astype(np.float32)
                    probs = out["clipwise_output"][0].numpy()
                    win_embs.append(emb)
                    for k in max_probs:
                        max_probs[k] = max(max_probs[k], float(probs[indices[k]]))

                if win_embs:
                    panns_global = np.mean(np.stack(win_embs, axis=0), axis=0).astype(np.float32)
                    panns_global /= float(np.linalg.norm(panns_global)) + 1e-9

                # Per-section embeddings for Section 20 temporal style comparison
                for sec in (sections or [])[:12]:
                    t0, t1 = float(sec.get("startSec", 0.0)), float(sec.get("endSec", 0.0))
                    a, b = int(t0 * 32000), min(len(m32), int(t1 * 32000))
                    seg = m32[a:b]
                    if len(seg) < 32000:
                        seg = np.pad(seg, (0, 32000 - len(seg)))
                    elif len(seg) > 10 * 32000:
                        seg = seg[: 10 * 32000]
                    out_s = net(torch.from_numpy(seg[None]))
                    se = out_s["embedding"][0].numpy().astype(np.float32)
                    se /= float(np.linalg.norm(se)) + 1e-9
                    panns_sections.append({"sectionId": sec.get("id"), "label": sec.get("label"), "startSec": t0, "endSec": t1, "embedding": se})

            all_tags = {k: round(v, 4) for k, v in sorted(max_probs.items(), key=lambda kv: kv[1], reverse=True) if v >= 0.03}
            genre_keys = {
                "Rock music", "Alternative rock", "Indie rock", "Punk rock", "Psychedelic rock", "Progressive rock",
                "Pop music", "Hip hop music", "Rhythm and blues", "Soul music", "Funk", "Jazz", "Blues",
                "Electronic music", "House music", "Techno", "Ambient music", "Classical music", "Folk", "Country",
            }
            genre_cands = [
                {"genre": k, "probability": round(v, 4)}
                for k, v in sorted(max_probs.items(), key=lambda kv: kv[1], reverse=True)
                if k in genre_keys and v >= 0.04
            ][:6]
            inst_tags = {k: round(v, 4) for k, v in max_probs.items() if k not in genre_keys and v >= 0.04}
            vocal_max = max(float(max_probs.get(vk, 0.0)) for vk in ("Singing", "Vocal music", "Speech", "Humming", "Choir"))
        except Exception:
            panns_global = None

    # Save embeddings externally (.npz) so project.json stays small and fast!
    emb_asset_meta: list[dict[str, Any]] = []
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        eid = make_id("emb")
        npz_path = out_dir / f"{reference_id or eid}_{eid}.npz"
        save_dict: dict[str, Any] = {"spectral_chroma_24d": spec_vec}
        if panns_global is not None:
            save_dict["panns_global_1024d"] = panns_global
        for idx, ps in enumerate(panns_sections):
            save_dict[f"panns_sec_{idx}"] = ps["embedding"]
        np.savez_compressed(str(npz_path), **save_dict)
        rel_emb = f"assets/embeddings/{npz_path.name}"
        emb_asset_meta.append(
            {
                "id": eid,
                "model": "panns_mobilenetv1_1024d + spectral_chroma_24d" if panns_global is not None else "spectral_chroma_24d",
                "relativePath": rel_emb,
                "filename": npz_path.name,
                "globalDim": 1024 if panns_global is not None else 24,
                "sectionEmbeddingCount": len(panns_sections),
                "sha256": hashlib.sha256(npz_path.read_bytes()).hexdigest()[:16],
            }
        )

    return {
        "pannsAvailable": panns_global is not None,
        "pannsGlobalEmbedding": panns_global,
        "spectralChromaEmbedding": spec_vec,
        "genreCandidates": genre_cands,
        "instrumentTags": inst_tags,
        "allTags": all_tags,
        "maxVocalProb": round(vocal_max, 4),
        "embeddingAssets": emb_asset_meta,
    }


def analyze_musical_relationships(
    *,
    rhythm: dict[str, Any],
    drums: dict[str, Any],
    harmony: dict[str, Any],
    melody: dict[str, Any],
    guitar: dict[str, Any],
    piano: dict[str, Any],
    bass: dict[str, Any],
    arrangement: dict[str, Any],
    sound: dict[str, Any],
) -> list[dict[str, Any]]:
    """Quantify the 10 musical element relationships (Section 22) strictly from measured/estimated features."""
    rels: list[dict[str, Any]] = []

    # 1. Kick <-> Bass
    kb = drums.get("kickBassInteraction") or {}
    rels.append(
        {
            "pair": "Kick <-> Bass",
            "status": "MEASURED" if kb.get("measured") else "UNCERTAIN",
            "character": kb.get("relationshipCharacter") or "unmeasured_no_drums_or_bass",
            "metrics": {k: kb.get(k) for k in ("kickBassLockRatio", "meanBassOffsetFromKickMs") if kb.get(k) is not None},
            "summary": (
                f"Kick-Bass lock ratio {kb.get('kickBassLockRatio', 0):.2f} (offset {kb.get('meanBassOffsetFromKickMs')} ms): {kb.get('relationshipCharacter')}."
                if kb.get("measured")
                else "No paired drum-kick and bass events measured."
            ),
        }
    )

    # 2. Bass <-> Chord Progression
    ra = bass.get("rootAnchorRatio")
    rels.append(
        {
            "pair": "Bass <-> Chord Progression",
            "status": "MODEL_ESTIMATED" if ra is not None else "UNCERTAIN",
            "character": bass.get("playingCharacter") or "unknown",
            "metrics": {"rootAnchorRatio": ra, "bassLedHarmony": (harmony.get("harmonicCharacter") or {}).get("bassLedHarmony")},
            "summary": (
                f"Bass matches chord root {ra*100:.0f}% of events ({bass.get('playingCharacter')})."
                if ra is not None
                else "Insufficient transcribed bass notes to verify chord-root lock."
            ),
        }
    )

    # 3. Guitar <-> Piano
    g_det, p_det = bool(guitar.get("detected")), bool(piano.get("detected"))
    rels.append(
        {
            "pair": "Guitar <-> Piano",
            "status": "MODEL_ESTIMATED" if (g_det or p_det) else "UNCERTAIN",
            "character": (
                "interlocking_dual_harmony"
                if (g_det and p_det)
                else ("guitar_primary" if g_det else ("piano_keys_primary" if p_det else "neither_prominent"))
            ),
            "metrics": {"guitarProb": guitar.get("detectionProbability"), "pianoProb": piano.get("detectionProbability")},
            "summary": (
                f"Both guitar ({guitar.get('toneCharacter')}) and {piano.get('instrumentCandidate')} share harmonic space."
                if (g_det and p_det)
                else (
                    f"Guitar leads harmonic texture ({guitar.get('toneCharacter')})."
                    if g_det
                    else (f"Piano/keys ({piano.get('instrumentCandidate')}, {piano.get('voicingStyle')}) leads harmonic texture." if p_det else "Neither guitar nor piano is dominant.")
                )
            ),
        }
    )

    # 4. Melody <-> Harmony
    hc = harmony.get("harmonicCharacter") or {}
    ivd = melody.get("intervalDistribution") or {}
    rels.append(
        {
            "pair": "Melody <-> Harmony",
            "status": "MODEL_ESTIMATED" if melody.get("noteCount", 0) > 0 else "UNCERTAIN",
            "character": f"{hc.get('harmonyStyle', 'unknown')} + stepwise={ivd.get('stepwiseRatio', 0):.2f}",
            "metrics": {"harmonicTensionScore": hc.get("harmonicTensionScore"), "stepwiseRatio": ivd.get("stepwiseRatio")},
            "summary": f"Melodic register {(melody.get('register') or {}).get('noteRange', 'N/A')} moves over {harmony.get('key', 'Uncertain')} ({hc.get('harmonyStyle')}).",
        }
    )

    # 5. Lead <-> Background
    rels.append(
        {
            "pair": "Lead <-> Background",
            "status": "MODEL_ESTIMATED",
            "character": "foreground_melodic_focus" if melody.get("noteCount", 0) >= 8 else "textural_ensemble_balance",
            "metrics": {"toplineNotes": melody.get("noteCount", 0), "polyphonicNotes": melody.get("polyphonicNoteCount", 0)},
            "summary": f"{melody.get('noteCount', 0)} lead topline events vs {melody.get('polyphonicNoteCount', 0)} total polyphonic harmonic events.",
        }
    )

    # 6. Rhythm <-> Phrase
    rels.append(
        {
            "pair": "Rhythm <-> Phrase",
            "status": "MEASURED",
            "character": f"{rhythm.get('grooveFeel')} + {len(melody.get('phrases') or [])} phrases",
            "metrics": {"swingRatio": rhythm.get("swingRatio"), "snareLaybackMs": drums.get("snareLaybackMs")},
            "summary": f"Groove is {rhythm.get('grooveFeel')} (swing {rhythm.get('swingRatio')}); snare feel: {drums.get('snareFeel')}.",
        }
    )

    # 7. Arrangement <-> Energy
    secs = arrangement.get("sections") or []
    e_vals = [float(s.get("relativeEnergy", 0.5)) for s in secs]
    e_span = round(max(e_vals) - min(e_vals), 3) if len(e_vals) >= 2 else 0.0
    rels.append(
        {
            "pair": "Arrangement <-> Energy",
            "status": "MEASURED",
            "character": "wide_dynamic_arc" if e_span >= 0.30 else "steady_hypnotic_level",
            "metrics": {"sectionCount": len(secs), "energySpan": e_span},
            "summary": f"{len(secs)} structural sections with relative energy span {e_span:.2f}.",
        }
    )

    # 8. Reverb <-> Instrument Position
    spat = sound.get("spatialProfile") or {}
    rels.append(
        {
            "pair": "Reverb <-> Instrument Position",
            "status": "MEASURED",
            "character": str(spat.get("reverbCharacterCandidate") or "intimate_room"),
            "metrics": {"reverbTailSec": spat.get("reverbTailSecEstimate"), "directAmbientRatio": spat.get("directAmbientRatio")},
            "summary": f"Spatial depth reads as {spat.get('reverbCharacterCandidate')} (tail ~{spat.get('reverbTailSecEstimate')}s, direct/ambient {spat.get('directAmbientRatio')}).",
        }
    )

    # 9. Dynamics <-> Climax
    mix = sound.get("mixProfile") or {}
    rels.append(
        {
            "pair": "Dynamics <-> Climax",
            "status": "MEASURED",
            "character": str(mix.get("dynamicCharacter") or "balanced"),
            "metrics": {"crestFactorDb": mix.get("crestFactorDb"), "loudnessRangeLu": mix.get("loudnessRangeLu")},
            "summary": f"Mix crest factor {mix.get('crestFactorDb')} dB, LRA {mix.get('loudnessRangeLu')} LU ({mix.get('dynamicCharacter')}).",
        }
    )

    # 10. Motif <-> Bridge
    trans = arrangement.get("transitions") or []
    bridge_trans = [t for t in trans if t.get("transitionType") in ("harmonic_bridge_shift", "climax_lift")]
    rels.append(
        {
            "pair": "Motif <-> Bridge",
            "status": "MODEL_ESTIMATED" if bridge_trans else "UNCERTAIN",
            "character": f"{len(bridge_trans)} significant structural shifts",
            "metrics": {"motifCount": len(melody.get("motifs") or []), "bridgeShiftCount": len(bridge_trans)},
            "summary": (
                f"{len(melody.get('motifs') or [])} motif candidate(s) across {len(bridge_trans)} harmonic/energy transition(s)."
            ),
        }
    )
    return rels


def build_reference_understanding_report(dna: ReferenceDNA) -> dict[str, Any]:
    """Build the grounded 12-item Reference Understanding Report & 8-question semantic summary (Sections 21 & 26)."""
    r = dna.rhythm
    h = dna.harmony
    hc = h.get("harmonicCharacter") or {}
    m = dna.melody
    p = dna.performance
    arr = dna.arrangement
    snd = dna.sound
    mix = snd.get("mixProfile") or {}
    spat = snd.get("spatialProfile") or {}
    drums = p.get("drums") or {}
    guitar = p.get("guitar") or {}
    piano = p.get("piano") or {}
    bass = p.get("bass") or {}

    top_genres = [g["genre"] for g in (dna.identity.genreCandidates or [])[:3]]
    prog_str = " → ".join((hc.get("representativeProgression") or [])[:6]) or "불확실(N/C)"
    motifs = m.get("motifs") or []
    motif_ev = motifs[0].get("evidenceNote") if motifs else "뚜렷한 반복 모티프 미감지"

    guitar_str = (
        f"{guitar.get('guitarTypeCandidate')} ({', '.join(guitar.get('playingStyleCandidates', [])[:2])}, 톤: {guitar.get('toneCharacter')}, 역할: {guitar.get('musicalRole')})"
        if guitar.get("detected")
        else "뚜렷한 기타 비중 미감지"
    )
    piano_str = (
        f"{piano.get('instrumentCandidate')} ({piano.get('voicingStyle')}, 터치: {piano.get('dynamicTouch')}, 서스테인: {piano.get('sustainCharacter')})"
        if piano.get("detected")
        else "뚜렷한 피아노/건반 비중 미감지"
    )
    drum_str = (
        f"스네어 {drums.get('snareFeel')} ({drums.get('snareLaybackMs')} ms), 스윙 {r.get('swingRatio')}, 바별 변주={bool((drums.get('variationMap') or {}).get('hasBarByBarVariation'))}"
        if drums.get("hasDrums")
        else "드럼 없음 또는 매우 절제됨"
    )

    return {
        "evidenceStatus": "AI_INTERPRETED",
        "groundingNote": "모든 해석은 ReferenceDNA의 실제 측정값(MEASURED/MODEL_ESTIMATED)과 시간대 근거를 기반으로 요약되었습니다.",
        "compactSummaryKo": (
            f"{r.get('globalBpm')} BPM · {r.get('timeSignature')} · {h.get('key')} ({hc.get('harmonyStyle')}) · "
            f"장르 후보: {', '.join(top_genres) or '분석 추정'} · 톤: {mix.get('tonalCharacter')} / {spat.get('reverbCharacterCandidate')}"
        ),
        "sections12": {
            "01_coreIdentity": f"후보 장르: {', '.join(top_genres) or '미확정'} / 분위기: {', '.join(dna.identity.mood) or '측정 기반'} / 화성 성격: {hc.get('harmonyStyle')}",
            "02_harmonicCharacter": f"조성 {h.get('key')} (신뢰도 {h.get('keyConfidence')}), 대표 진행 [{prog_str}], 긴장도 {hc.get('harmonicTensionScore')}, 차용/반음계 화음 {hc.get('borrowedAndModalChords', [])[:4]}. {hc.get('intentionalTensionNote', '')}",
            "03_drumAndBassGroove": f"드럼: {drum_str} / 베이스: {bass.get('playingCharacter', '미감지')} (루트 고정률 {bass.get('rootAnchorRatio')})",
            "04_leadInstrumentPerformance": f"기타: {guitar_str} | 피아노/건반: {piano_str}",
            "05_melodyAndPhrasing": f"음역 {(m.get('register') or {}).get('noteRange', 'N/A')}, 프레이즈 {len(m.get('phrases') or [])}개, 모티프 근거: {motif_ev}",
            "06_arrangementAndEnergy": f"총 {len(arr.get('sections') or [])}개 구간, 전환점 {len(arr.get('transitions') or [])}개 (에너지 폭: {mix.get('loudnessRangeLu')} LU)",
            "07_timbreAndSpace": f"스펙트럼 중심 {mix.get('spectralCentroidHz')} Hz ({mix.get('tonalCharacter')}), 공간감 {spat.get('reverbCharacterCandidate')} (잔향 ~{spat.get('reverbTailSecEstimate')}s), 스테레오 폭 {mix.get('stereoWidth')}",
            "08_musicalRelationships": [rel["summary"] for rel in dna.relationships[:5]],
            "09_mustPreserveForSimilarity": [
                f"템포·박자 감각 ({r.get('globalBpm')} BPM, {r.get('timeSignature')}, {r.get('grooveFeel')})",
                f"화성적 긴장감과 조성 성격 ({h.get('key')}, {hc.get('harmonyStyle')})",
                f"음향 질감 및 공간 깊이 ({mix.get('tonalCharacter')}, {spat.get('reverbCharacterCandidate')})",
            ],
            "10_mustComposeFresh": [
                "원곡과 겹치지 않는 새로운 멜로디 라인 및 오리지널 리프 (Style Reference / Structure Reference 모드)",
                "새로운 섹션 전개 및 프레이즈 변주",
            ],
            "11_engineSupportedElements": [
                "BPM·코드 타임라인·섹션 구조의 공식 YuE2 ABC 반영",
                "악기 연주 성격·화성 긴장감·음색·분위기의 정밀 Style Prompt 컴파일",
                "사후 음향 분석 기반 DAW Studio FX(EQ/Reverb/Saturation) 적용",
            ],
            "12_engineUnsupportedElements": [
                "YuE2 스테레오 생성에서 개별 드럼 타점·기타 주법의 100% 음표 단위 LOCK 보장 불가",
                "Demucs `other` 스템에서 기타·피아노의 무손실 개별 분리 및 원본 플러그인 파라미터 역산 불가",
            ],
        },
        "semanticQA": {
            "mostDistinctiveFeature": f"{hc.get('harmonyStyle')} 화성({prog_str})과 {spat.get('reverbCharacterCandidate')} 공간감 위의 {guitar_str if guitar.get('detected') else piano_str}.",
            "whyMoodOrTensionOccurs": hc.get("intentionalTensionNote") or "화성 진행과 스펙트럼 균형에서 유래.",
            "guitarRole": guitar_str,
            "drumBassInteraction": (drums.get("kickBassInteraction") or {}).get("relationshipCharacter", "unmeasured"),
            "pianoHarmonicSpace": piano_str,
            "whereMoodShifts": [t["musicalSummary"] for t in (arr.get("transitions") or [])[:4]],
            "differenceFromGenericPop": (
                f"비팝적 요소: 화성 긴장도 {hc.get('harmonicTensionScore')}, 차용화음 {len(hc.get('borrowedAndModalChords') or [])}개, "
                f"템포 안정성 {r.get('tempoStability')}, 다이내믹 크레스트 {mix.get('crestFactorDb')} dB."
            ),
        },
    }


def validate_reference_influences(
    influences: dict[str, str] | None,
    *,
    engine_id: str = "yue2-native",
    similarity_mode: str = "style_reference",
) -> dict[str, Any]:
    """Validate 15-Feature Reference Influence Control honestly against YuE2 capabilities (Sections 27 & 28)."""
    req = dict(influences or {})
    effective: dict[str, str] = {}
    warnings_ko: list[str] = []

    # Features YuE2 cannot hard-lock at exact note/waveform level
    yue2_non_lockable = {
        "drum_groove",
        "bass_movement",
        "guitar_performance",
        "piano_performance",
        "sound_design",
        "spatial_character",
        "vocal_character",
        "energy_curve",
    }

    default_by_mode = {
        "style_reference": {
            "tempo": "REFERENCE", "time_signature": "REFERENCE", "chord_progression": "REFERENCE",
            "harmonic_character": "REFERENCE", "drum_groove": "REFERENCE", "bass_movement": "REFERENCE",
            "guitar_performance": "REFERENCE", "piano_performance": "REFERENCE", "melody_character": "FREE",
            "instrumentation": "REFERENCE", "arrangement": "FREE", "energy_curve": "REFERENCE",
            "sound_design": "REFERENCE", "spatial_character": "REFERENCE", "vocal_character": "FREE",
        },
        "musical_structure_reference": {
            "tempo": "LOCKED", "time_signature": "LOCKED", "chord_progression": "LOCKED",
            "harmonic_character": "REFERENCE", "drum_groove": "REFERENCE", "bass_movement": "REFERENCE",
            "guitar_performance": "REFERENCE", "piano_performance": "REFERENCE", "melody_character": "FREE",
            "instrumentation": "REFERENCE", "arrangement": "REFERENCE", "energy_curve": "REFERENCE",
            "sound_design": "FREE", "spatial_character": "FREE", "vocal_character": "FREE",
        },
        "sound_reference": {
            "tempo": "FREE", "time_signature": "FREE", "chord_progression": "FREE",
            "harmonic_character": "FREE", "drum_groove": "FREE", "bass_movement": "FREE",
            "guitar_performance": "FREE", "piano_performance": "FREE", "melody_character": "FREE",
            "instrumentation": "REFERENCE", "arrangement": "FREE", "energy_curve": "REFERENCE",
            "sound_design": "REFERENCE", "spatial_character": "REFERENCE", "vocal_character": "FREE",
        },
        "detailed_reinterpretation": {k: "REFERENCE" for k in REFERENCE_FEATURE_KEYS},
        "authorized_reconstruction": {
            **{k: "REFERENCE" for k in REFERENCE_FEATURE_KEYS},
            "tempo": "LOCKED", "time_signature": "LOCKED", "chord_progression": "LOCKED",
        },
    }
    defaults = default_by_mode.get(similarity_mode, default_by_mode["style_reference"])

    for feat in REFERENCE_FEATURE_KEYS:
        state = str(req.get(feat, defaults.get(feat, "REFERENCE"))).upper()
        if state not in ("LOCKED", "REFERENCE", "FREE", "UNSUPPORTED"):
            state = "REFERENCE"
        if engine_id == "yue2-native" and state == "LOCKED" and feat in yue2_non_lockable:
            effective[feat] = "UNSUPPORTED"
            warnings_ko.append(
                f"'{feat}'의 완전 고정(LOCKED)은 YuE2 Native Audio에서 지원되지 않습니다(UNSUPPORTED 표시 — REFERENCE로 완화하거나 Editable MIDI/Hybrid를 사용하세요)."
            )
        else:
            effective[feat] = state

    return {
        "engine": engine_id,
        "similarityMode": similarity_mode,
        "effectiveInfluences": effective,
        "warningsKo": warnings_ko,
        "allLocksSupported": len(warnings_ko) == 0,
    }


def detect_multi_reference_conflicts(
    reference_dnas: list[ReferenceDNA],
    feature_source_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Detect BPM, meter, key/harmony, instrument overlap, and timbre conflicts across multiple references (Section 29)."""
    if len(reference_dnas) < 2:
        return {"hasConflicts": False, "conflicts": [], "resolutionSuggestionsKo": []}

    conflicts: list[dict[str, Any]] = []
    suggestions: list[str] = []

    bpms = [(d.referenceId, float((d.rhythm or {}).get("globalBpm") or 0.0)) for d in reference_dnas if (d.rhythm or {}).get("globalBpm")]
    if len(bpms) >= 2:
        vals = [b for _, b in bpms]
        if max(vals) - min(vals) > 14.0:
            conflicts.append({"type": "bpm_mismatch", "values": bpms, "deltaBpm": round(max(vals) - min(vals), 1)})
            suggestions.append(f"BPM 차이({min(vals):.0f} vs {max(vals):.0f})가 큽니다. 리듬 기준 레퍼런스의 BPM을 우선 채택하거나 중간 템포({sum(vals)/len(vals):.0f} BPM)로 통합하세요.")

    meters = [(d.referenceId, str((d.rhythm or {}).get("timeSignature") or "4/4")) for d in reference_dnas]
    uniq_meters = {m.split()[0] for _, m in meters if not m.startswith("uncertain")}
    if len(uniq_meters) >= 2:
        conflicts.append({"type": "meter_mismatch", "values": meters})
        suggestions.append("서로 다른 박자 구조가 충돌합니다. 하나의 기준 박자를 선택해야 합니다.")

    keys = [(d.referenceId, str((d.harmony or {}).get("key") or "Uncertain")) for d in reference_dnas]
    uniq_keys = {k for _, k in keys if k != "Uncertain"}
    if len(uniq_keys) >= 2:
        conflicts.append({"type": "key_harmony_mismatch", "values": keys})
        suggestions.append("조성이 다릅니다. 화성 기준 레퍼런스의 조성으로 모든 코드·멜로디 조건을 이조(transpose)하여 통합합니다.")

    tones = [(d.referenceId, str(((d.sound or {}).get("mixProfile") or {}).get("tonalCharacter") or "")) for d in reference_dnas]
    tone_set = {t for _, t in tones if t}
    if any("dark" in t for t in tone_set) and any("bright" in t for t in tone_set):
        conflicts.append({"type": "timbre_contradiction", "values": tones})
        suggestions.append("어둡고 따뜻한 음색과 밝은 음색이 충돌합니다. 사운드 기준 레퍼런스 하나를 지정하세요.")

    if len(reference_dnas) >= 4:
        conflicts.append({"type": "over_constrained", "referenceCount": len(reference_dnas)})
        suggestions.append("4개 이상 레퍼런스를 동시에 적용하면 조건 과부하로 생성 품질이 저하될 수 있습니다(2~3개 권장).")

    return {
        "hasConflicts": len(conflicts) > 0,
        "conflicts": conflicts,
        "resolutionSuggestionsKo": suggestions,
        "featureSourceMap": dict(feature_source_map or {}),
    }


def analyze_reference_deep(
    project_id: str,
    ref_id: str,
    *,
    start_sec: float | None = None,
    end_sec: float | None = None,
    use_demucs: bool = True,
    demucs_model: str = "htdemucs",
    use_basic_pitch: bool = True,
    force_recompute: bool = False,
) -> dict[str, Any]:
    """Run complete sequential Deep Music Intelligence pipeline -> ReferenceDNA (Gates 1-6, Apple Silicon safe)."""
    ref, audio_path = references.resolve_reference_audio_path(project_id, ref_id)
    pdir = store.project_dir(project_id)
    cache_dir = pdir / "cache" / "deep_intelligence"
    cache_dir.mkdir(parents=True, exist_ok=True)

    # Mark ANALYSIS_RUNNING honestly
    proj = store.load_project(project_id)
    for r_item in proj.references:
        if r_item.get("id") == ref_id:
            r_item["accessStatus"] = "ANALYSIS_RUNNING"
            r_item["analysisStatus"] = "running"
            break
    store.save_project(proj, clear_autosave=False)

    try:
        prep = preprocess_reference_audio(audio_path, start_sec=start_sec, end_sec=end_sec)
        range_tag = f"{prep['analyzedRange']['startSec']}_{prep['analyzedRange']['endSec']}"
        cache_key = hashlib.sha256(f"{prep['sha256']}:{range_tag}:{demucs_model}:{use_demucs}:{use_basic_pitch}:v55".encode()).hexdigest()[:16]
        cache_file = cache_dir / f"{ref_id}_{cache_key}_dna.json"

        if not force_recompute and cache_file.is_file():
            dna_dict = json.loads(cache_file.read_text(encoding="utf-8"))
            dna = ReferenceDNA.model_validate(dna_dict)
            return _persist_dna_on_reference(project_id, ref_id, dna, from_cache=True)

        # If analyzing a sub-range, extract clean temporary slice WAV without modifying untouched original!
        work_audio = audio_path
        if not prep["isFullTrack"]:
            slice_wav = cache_dir / f"{ref_id}_{range_tag}_slice.wav"
            if not slice_wav.is_file():
                sr_i = prep["sampleRate"]
                f0 = int(round(prep["analyzedRange"]["startSec"] * sr_i))
                nf = max(1, int(round(prep["analyzedDurationSec"] * sr_i)))
                with sf.SoundFile(str(audio_path)) as fh:
                    fh.seek(f0)
                    seg = fh.read(frames=nf, dtype="float32", always_2d=True)
                sf.write(str(slice_wav), seg, sr_i, subtype="PCM_24")
            work_audio = slice_wav

        # 1. Stem Intelligence (cached Demucs)
        stem_info = analyze_stem_intelligence(work_audio, cache_dir, model_name=demucs_model, use_demucs=use_demucs)
        stems = stem_info.get("stems") or {}
        drums_p = Path(stems["drums"]["wavPath"]) if "drums" in stems else None
        bass_p = Path(stems["bass"]["wavPath"]) if "bass" in stems else None
        other_p = Path(stems["other"]["wavPath"]) if "other" in stems else None
        vocals_p = Path(stems["vocals"]["wavPath"]) if "vocals" in stems else None
        guitar_p = Path(stems["guitar"]["wavPath"]) if "guitar" in stems else None
        piano_p = Path(stems["piano"]["wavPath"]) if "piano" in stems else None

        # 2. Deep Rhythm (Beats, Downbeats, Dynamic Tempo Map, Multi-Meter)
        rhythm_prof = analyze_deep_rhythm(work_audio, drums_stem_path=drums_p)

        # 3. Deep 19-Quality Harmony & Harmonic Character
        harmony_prof = analyze_deep_harmony(
            work_audio,
            bass_stem_path=bass_p,
            other_stem_path=other_p,
            rhythm_profile=rhythm_prof,
            reference_id=ref_id,
        )

        # 4. Arrangement & Transitions (needed before drum section evolution & per-section embeddings)
        arr_prof = analyze_arrangement_and_transitions(
            work_audio,
            stem_info=stem_info,
            rhythm_profile=rhythm_prof,
            harmony_profile=harmony_prof,
        )

        # 5. Neural PANNs Embeddings + 527-class tags (global + per-section!)
        emb_info = extract_music_embeddings(
            work_audio,
            sections=arr_prof.get("sections"),
            out_dir=pdir / "assets" / "embeddings",
            reference_id=ref_id,
        )

        # 6. Bass, Drums, Melody/Motifs, Guitar & Piano Performance Intelligence
        bass_prof = analyze_bass_intelligence(
            work_audio,
            bass_stem_path=bass_p,
            rhythm_profile=rhythm_prof,
            chord_timeline=harmony_prof.get("chordTimeline"),
            use_basic_pitch=use_basic_pitch,
        )
        drum_prof = analyze_drum_performance(
            work_audio,
            drums_stem_path=drums_p,
            rhythm_profile=rhythm_prof,
            bass_notes=bass_prof.get("bassEvents"),
            sections=arr_prof.get("sections"),
        )
        melody_prof = analyze_melody_and_motifs(
            work_audio,
            other_stem_path=other_p,
            rhythm_profile=rhythm_prof,
            use_basic_pitch=use_basic_pitch,
        )
        guitar_prof = analyze_guitar_intelligence(
            work_audio,
            guitar_or_other_stem=guitar_p or other_p,
            panns_tags=emb_info.get("allTags"),
            poly_notes=melody_prof.get("polyNotes"),
            rhythm_profile=rhythm_prof,
            is_isolated_guitar_stem=guitar_p is not None,
        )
        piano_prof = analyze_piano_keys_intelligence(
            work_audio,
            piano_or_other_stem=piano_p or other_p,
            panns_tags=emb_info.get("allTags"),
            poly_notes=melody_prof.get("polyNotes"),
            guitar_profile=guitar_prof,
            is_isolated_piano_stem=piano_p is not None,
        )

        # 7. Sound, FX, Spatial & Mix Profile + Vocal Analysis Foundation
        sound_prof = analyze_sound_fx_and_mix(work_audio, stem_info=stem_info, rhythm_profile=rhythm_prof)
        vocal_prof = analyze_vocal_foundation(
            vocals_p,
            panns_vocal_tags={"maxVocalProb": emb_info.get("maxVocalProb", 0.0)},
        )

        # 8. Musical Relationships (10 pairs)
        rels = analyze_musical_relationships(
            rhythm=rhythm_prof,
            drums=drum_prof,
            harmony=harmony_prof,
            melody=melody_prof,
            guitar=guitar_prof,
            piano=piano_prof,
            bass=bass_prof,
            arrangement=arr_prof,
            sound=sound_prof,
        )

        # Build honest Instrumentation summary list
        inst_list: list[dict[str, Any]] = []
        if drum_prof.get("hasDrums"):
            inst_list.append({"role": "drums", "detected": True, "source": drum_prof.get("sourceKind"), "character": drum_prof.get("snareFeel"), "confidence": drum_prof.get("classificationConfidence")})
        if bass_prof.get("detected"):
            inst_list.append({"role": "bass", "detected": True, "source": bass_prof.get("sourceKind"), "character": bass_prof.get("playingCharacter"), "confidence": bass_prof.get("confidence")})
        if guitar_prof.get("detected"):
            inst_list.append({"role": "guitar", "detected": True, "source": guitar_prof.get("sourceStem"), "character": f"{guitar_prof.get('guitarTypeCandidate')} ({guitar_prof.get('toneCharacter')})", "confidence": guitar_prof.get("confidence")})
        if piano_prof.get("detected"):
            inst_list.append({"role": "piano_keys", "detected": True, "source": piano_prof.get("sourceStem"), "character": f"{piano_prof.get('instrumentCandidate')} ({piano_prof.get('voicingStyle')})", "confidence": piano_prof.get("confidence")})
        if vocal_prof and vocal_prof.get("hasVocals"):
            inst_list.append({"role": "vocals", "detected": True, "source": "demucs_vocals_stem", "character": f"range {(vocal_prof.get('vocalRange') or {}).get('minNote')}..{(vocal_prof.get('vocalRange') or {}).get('maxNote')}", "confidence": 0.78})

        # Derive mood & style descriptors strictly from measured signals!
        hc = harmony_prof.get("harmonicCharacter") or {}
        mix = sound_prof.get("mixProfile") or {}
        spat = sound_prof.get("spatialProfile") or {}
        mood_list: list[str] = []
        if "minor" in str(harmony_prof.get("key", "")).lower():
            mood_list.append("melancholic / minor-key")
        else:
            mood_list.append("bright / major-key")
        if float(hc.get("harmonicTensionScore") or 0.0) >= 0.30:
            mood_list.append("tense / chromatic harmonic color")
        if "dark" in str(mix.get("tonalCharacter", "")) or "warm" in str(mix.get("tonalCharacter", "")):
            mood_list.append("warm / intimate")
        if "hall" in str(spat.get("reverbCharacterCandidate", "")) or "plate" in str(spat.get("reverbCharacterCandidate", "")):
            mood_list.append("atmospheric / spacious")
        if float(rhythm_prof.get("globalBpm") or 100.0) >= 118.0:
            mood_list.append("driving / energetic")
        elif float(rhythm_prof.get("globalBpm") or 100.0) <= 86.0:
            mood_list.append("slow-burn / introspective")

        style_desc = [
            f"{rhythm_prof.get('grooveFeel')} rhythm ({rhythm_prof.get('globalBpm')} BPM, {rhythm_prof.get('timeSignature')})",
            f"{hc.get('harmonyStyle')} in {harmony_prof.get('key')}",
            f"{mix.get('tonalCharacter')} tone with {spat.get('reverbCharacterCandidate')}",
        ]
        if guitar_prof.get("detected"):
            style_desc.append(f"{guitar_prof.get('guitarTypeCandidate')} ({guitar_prof.get('toneCharacter')})")
        if piano_prof.get("detected"):
            style_desc.append(f"{piano_prof.get('instrumentCandidate')} ({piano_prof.get('voicingStyle')})")

        all_ev = [
            *(rhythm_prof.get("evidence") or []),
            *(harmony_prof.get("evidence") or []),
            *(melody_prof.get("evidence") or []),
            *(arr_prof.get("evidence") or []),
        ]

        # Strip heavy polyNotes from main DNA dict to keep JSON crisp (topline + phrases + motifs preserved!)
        melody_compact = {k: v for k, v in melody_prof.items() if k != "polyNotes"}
        drum_compact = {k: v for k, v in drum_prof.items() if k not in ("rawMidiNotes", "quantizedMidiNotes")}
        drum_compact["eventCount"] = len(drum_prof.get("rawMidiNotes") or [])

        dna = ReferenceDNA(
            referenceId=ref_id,
            source=ReferenceSourceInfo(
                type=str(ref.get("sourceType") or "local_audio_file"),  # type: ignore[arg-type]
                url=ref.get("url"),
                provider=ref.get("provider") or ref.get("source"),
                title=ref.get("name"),
                artist=ref.get("author"),
                durationSec=prep["originalDurationSec"],
                audioAssetId=ref_id,
                audioRelativePath=ref.get("playableRelativePath"),
                audioHash=prep["sha256"],
                accessStatus="ANALYSIS_COMPLETED" if prep["isFullTrack"] else "ANALYSIS_PARTIAL",
                authorizationNote=ref.get("authorizationNote"),
            ),
            coverage=CoverageInfo(
                originalDurationSec=prep["originalDurationSec"],
                analyzedRanges=[prep["analyzedRange"]],
                analyzedDurationSec=prep["analyzedDurationSec"],
                coveragePct=prep["coveragePct"],
                isFullTrack=prep["isFullTrack"],
            ),
            preprocessing=prep,
            stems=stem_info,
            identity=ReferenceIdentity(
                genreCandidates=emb_info.get("genreCandidates") or [],
                styleDescriptors=style_desc,
                mood=mood_list,
                musicalCharacter=f"{hc.get('harmonyStyle')} / {rhythm_prof.get('grooveFeel')} / {mix.get('tonalCharacter')}",
                evidenceStatus="MODEL_ESTIMATED",
            ),
            rhythm={k: v for k, v in rhythm_prof.items() if k != "evidence"},
            harmony={k: v for k, v in harmony_prof.items() if k != "evidence"},
            melody={k: v for k, v in melody_compact.items() if k != "evidence"},
            instrumentation=inst_list,
            performance={
                "drums": drum_compact,
                "guitar": guitar_prof,
                "piano": piano_prof,
                "bass": bass_prof,
            },
            arrangement={k: v for k, v in arr_prof.items() if k != "evidence"},
            sound=sound_prof,
            relationships=rels,
            vocalProfile=vocal_prof,
            embeddingAssets=emb_info.get("embeddingAssets") or [],
            evidence=[EvidenceRecord.model_validate(e) for e in all_ev],
            analysisProvenance=[
                {"stage": "preprocessing", "engine": "soundfile + loudness BS.1770-4", "status": "MEASURED"},
                {"stage": "stems", "engine": f"demucs:{demucs_model}" if stem_info.get("available") else "disabled", "status": "MODEL_ESTIMATED" if stem_info.get("available") else "UNSUPPORTED"},
                {"stage": "rhythm", "engine": "librosa.beat_track + multi-meter autocorrelation", "status": "MEASURED"},
                {"stage": "harmony", "engine": "viterbi_19quality_chord_tracker + modal CQT", "status": "MODEL_ESTIMATED"},
                {"stage": "melody_performance", "engine": melody_prof.get("transcriptionMethod"), "status": "MODEL_ESTIMATED"},
                {"stage": "embeddings", "engine": "panns_mobilenetv1_1024d" if emb_info.get("pannsAvailable") else "spectral_chroma_24d", "status": "MODEL_ESTIMATED"},
            ],
            generationMappings=[
                ReferenceMappingItem(feature=f, influence="REFERENCE", stage="ANALYZED") for f in REFERENCE_FEATURE_KEYS
            ],
        )
        dna.understandingReport = build_reference_understanding_report(dna)

        cache_file.write_text(json.dumps(dna.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8")
        return _persist_dna_on_reference(project_id, ref_id, dna, from_cache=False)
    except Exception as exc:
        proj = store.load_project(project_id)
        for r_item in proj.references:
            if r_item.get("id") == ref_id:
                r_item["accessStatus"] = "ANALYSIS_FAILED"
                r_item["analysisStatus"] = "failed"
                r_item["noticeKo"] = f"심층 음악 분석 실패: {exc}"
                break
        store.save_project(proj, clear_autosave=False)
        raise


def _persist_dna_on_reference(project_id: str, ref_id: str, dna: ReferenceDNA, *, from_cache: bool) -> dict[str, Any]:
    proj = store.load_project(project_id)
    target = next(r for r in proj.references if r.get("id") == ref_id)
    target["accessStatus"] = dna.source.accessStatus
    target["analysisStatus"] = "completed"
    target["referenceDna"] = dna.model_dump()
    target["updatedAt"] = utc_now_iso()
    saved = store.save_project(proj, clear_autosave=False)
    return {
        "projectId": saved.id,
        "referenceId": ref_id,
        "revision": saved.revision,
        "fromCache": from_cache,
        "accessStatus": dna.source.accessStatus,
        "referenceDna": dna.model_dump(),
    }
