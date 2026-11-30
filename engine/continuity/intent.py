"""Context-First Music Edit Intent Classification & Capability-Aware Routing (Phase 05.4 · Sections 8, 9, 21-24).

Priority order (Section 9):
1. Explicit new music / full genre change request
2. Selected project / track / clip / take / time range
3. Active Music DNA (or existing musical project content)
4. Follow-up edit intent & approval/feedback phrasing
5. Target instrument / sound property / section
6. Instrument or genre keywords
7. Generic genre fallback (ONLY allowed for NEW_MUSIC!)
"""

from __future__ import annotations

import re
from typing import Any

from engine.daw_workspace.schema import Project

from .capabilities import get_continuity_capabilities
from .schema import (
    ContinuityState,
    EditIntentType,
    EditMethodType,
    MusicDNA,
    bootstrap_music_dna_from_project,
)

INSTRUMENT_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("guitar", ("기타", "guitar", "일렉", "어쿠스틱 기타", "통기타", "스트로크", "리프")),
    ("piano", ("피아노", "건반", "로즈", "키보드", "piano", "rhodes", "keys", "ep")),
    ("drums", ("드럼", "비트", "퍼커션", "스네어", "킥", "하이햇", "drum", "drums", "percussion", "beat")),
    ("bass", ("베이스", "서브", "bass", "sub")),
    ("strings", ("바이올린", "스트링", "현악", "첼로", "violin", "strings", "cello")),
    ("synth", ("신스", "패드", "synth", "pad", "arpeggio")),
    ("vocals", ("보컬", "목소리", "가사", "가창", "노래", "vocal", "vocals", "voice", "lyrics")),
]

# Instruments bundled inside Demucs `other` stem (cannot be separated cleanly from each other!)
DEMUCS_OTHER_INSTRUMENTS = frozenset(("guitar", "piano", "keys", "strings", "synth", "pad"))
DEMUCS_SEPARABLE_ROLES = frozenset(("drums", "bass", "vocals"))


def _extract_target_instruments(text: str) -> list[str]:
    low = text.lower()
    # Ignore phrase "코드 진행" so it isn't misread as piano/keys
    cleaned = re.sub(r"코드\s*진행|chord\s*progression", "", low)
    found: list[str] = []
    for role, kws in INSTRUMENT_KEYWORDS:
        if any(k in cleaned for k in kws):
            found.append(role)
    return found


def _extract_version_reference(text: str, state: ContinuityState | None) -> str | None:
    low = text.lower()
    # Explicit V1 / V2 / V3-B mention
    m = re.search(r"\b(v\d+(?:-[a-z0-9]+)?)\b", low)
    if m:
        target = m.group(1).upper()
        if state and any(v.versionId.upper() == target for v in state.versionTree.versions):
            return next(v.versionId for v in state.versionTree.versions if v.versionId.upper() == target)
        return target

    versions = list(state.versionTree.versions) if state else []
    if any(k in low for k in ("첫 번째", "첫번째", "처음 느낌", "처음 버전", "원본으로", "first version", "original version")):
        if state and state.versionTree.rootVersionId:
            return state.versionTree.rootVersionId
        return versions[0].versionId if versions else "V1"
    if any(k in low for k in ("두 번째", "두번째", "second version")):
        return versions[1].versionId if len(versions) >= 2 else "V2"
    if any(k in low for k in ("세 번째", "세번째", "third version")):
        return versions[2].versionId if len(versions) >= 3 else "V3"
    if any(k in low for k in ("이전 버전", "아까 버전", "직전 버전", "previous version", "earlier version")):
        if state and state.versionTree.activeVersionId:
            cur = next((v for v in versions if v.versionId == state.versionTree.activeVersionId), None)
            if cur and cur.parentVersionId:
                return cur.parentVersionId
        return versions[-2].versionId if len(versions) >= 2 else (versions[0].versionId if versions else None)
    return None


def _detect_feedback_signals(text: str) -> dict[str, Any]:
    low = text.lower()
    approved = any(
        k in low
        for k in (
            "이 느낌 좋아",
            "지금 느낌 좋아",
            "마음에 들어",
            "이 버전으로 계속",
            "잘 나왔어",
            "좋았어",
            "love this",
            "like this feel",
            "keep going from this",
        )
    )
    rejected = any(
        k in low
        for k in (
            "너무 밝아",
            "이상해",
            "별로",
            "마음에 안",
            "전혀 다른",
            "too bright",
            "don't like",
            "worse",
        )
    )
    protected_mentions: list[str] = []
    if any(k in low for k in ("유지", "보존", "그대로", "살려", "preserve", "keep", "protect")):
        for inst in _extract_target_instruments(text):
            # Only mark as protected if NOT being removed/changed
            if not any(
                rem in low
                for rem in (f"{inst} 빼", f"{inst}만 빼", "빼줘", "제거", "remove")
            ):
                protected_mentions.append(inst)
        if any(k in low for k in ("분위기", "느낌", "장르", "정체성", "mood", "vibe", "identity")):
            protected_mentions.append("identity")
        if any(k in low for k in ("멜로디", "모티프", "melody", "motif")):
            protected_mentions.append("melody")
        if any(k in low for k in ("코드", "화성", "chord", "harmony")):
            protected_mentions.append("harmony")
    return {
        "hasPositiveApproval": approved,
        "hasNegativeFeedback": rejected,
        "protectedMentions": list(dict.fromkeys(protected_mentions)),
    }


def _find_isolated_track_for_instrument(project: Project, inst: str) -> dict[str, Any] | None:
    aliases = dict(INSTRUMENT_KEYWORDS).get(inst, (inst,))
    assets = {a.id: a for a in project.assets}
    for trk in project.tracks:
        if not trk.clips:
            continue
        source_kind = (trk.stemMeta or {}).get("sourceKind")
        if (trk.stemLabel == "other" or source_kind == "native_full_mix" or any(
            assets[c.assetId].productionSourceKind == "native_full_mix" for c in trk.clips if c.assetId in assets
        )):
            continue
        if trk.type == "audio" and not trk.stemLabel:
            if any(k in trk.name.lower() for k in ("mix", "master", "native", "yue2", "take", "suite", "original", "v1", "v2")):
                continue
        hay = f"{trk.name} {trk.stemLabel or ''} {trk.instrumentRef or ''}".lower()
        if any(a in hay for a in aliases):
            return {"trackId": trk.id, "trackName": trk.name, "trackType": trk.type, "stemLabel": trk.stemLabel}
    return None


def classify_music_edit_intent(
    project: Project,
    instruction: str,
    *,
    selection: dict[str, Any] | None = None,
    active_reference_id: str | None = None,
    continuity_state: ContinuityState | None = None,
) -> dict[str, Any]:
    """Classify natural-language request using Context-First Routing & Capability-Aware Editing (Sections 8, 9, 21-24)."""
    text = instruction.strip()
    low = text.lower()
    sel = dict(selection or {})

    # Load or bootstrap Music DNA without mutating project
    state = continuity_state
    if state is None and project.musicContinuity:
        try:
            state = ContinuityState.model_validate(project.musicContinuity)
        except Exception:
            state = None

    active_dna: MusicDNA | None = state.musicDna if (state and state.musicDna) else bootstrap_music_dna_from_project(project)
    has_existing_music = bool(
        active_dna is not None
        or project.takes
        or any(t.clips for t in project.tracks)
    )
    active_version_id = (
        state.versionTree.activeVersionId
        if (state and state.versionTree.activeVersionId)
        else (active_dna.activeVersionId if active_dna else None)
    )
    active_version = (
        next((v for v in state.versionTree.versions if v.versionId == active_version_id), None)
        if (state and active_version_id)
        else None
    )
    has_tokens = bool(
        (active_version and active_version.tokenAssetId)
        or (active_dna and active_dna.generation.semanticTokenAssetId)
        or (state and bool(state.tokenAssets))
    )
    caps = get_continuity_capabilities()
    feedback_signals = _detect_feedback_signals(text)
    target_instruments = _extract_target_instruments(text)

    # --- Priority 1: Explicit NEW_MUSIC / completely unrelated track ---
    explicit_new_music = any(
        k in low
        for k in (
            "새로운 곡",
            "새 곡",
            "새로운 음악",
            "관계없는 음악",
            "상관없는 음악",
            "완전히 다른 장르",
            "처음부터 새로",
            "아예 새로",
            "new song",
            "brand new track",
            "completely different genre",
            "unrelated music",
            "start from scratch",
        )
    ) or (
        not has_existing_music
        and any(k in low for k in ("만들어", "작곡", "생성", "compose", "generate", "create", "make"))
    )

    if explicit_new_music:
        return {
            "intent": "NEW_MUSIC",
            "editMethod": "fresh_generation",
            "hasExistingMusic": has_existing_music,
            "inheritMusicDna": False,
            "parentVersionId": None,
            "targetInstruments": target_instruments,
            "blocked": False,
            "requiresUserChoice": False,
            "requiresYue2Regeneration": True,
            "feedbackSignals": feedback_signals,
            "alternatives": [],
            "reasonKo": "신규 음악 생성 요청으로 분류했습니다. 기존 프로젝트 Music DNA를 강제 상속하지 않습니다.",
            "reasonEn": "Classified as NEW_MUSIC. Existing Music DNA will not be forced onto the new track.",
        }

    # --- Priority 2: REVERT_OR_BRANCH (version navigation or branching from earlier version) ---
    is_revert_or_branch = any(
        k in low
        for k in (
            "돌아가",
            "되돌려",
            "복원",
            "이전 버전",
            "아까 버전",
            "직전 버전",
            "처음 느낌으로",
            "버전이 더 좋",
            "버전에서 다시",
            "에서 다시 디벨롭",
            "에서 다시 만들어",
            "revert",
            "restore version",
            "go back to",
            "branch from",
        )
    ) or (
        bool(re.search(r"\bv\d+\b", low))
        and any(k in low for k in ("좋았", "좋아", "기준", "다시", "돌아", "복원", "기타만", "드럼만", "better", "from", "revert"))
    )
    if is_revert_or_branch and has_existing_music:
        target_ver = _extract_version_reference(text, state)
        also_has_edit = any(
            k in low for k in ("바꿔", "추가", "빼", "줄여", "디벨롭", "다시 만들어", "change", "modify", "develop")
        )
        return {
            "intent": "REVERT_OR_BRANCH",
            "editMethod": "version_navigation" if not also_has_edit else "score_conditioned_variation",
            "hasExistingMusic": True,
            "inheritMusicDna": True,
            "parentVersionId": target_ver or active_version_id,
            "targetVersionId": target_ver,
            "branchRequested": also_has_edit or ("다시 디벨롭" in low) or ("branch" in low),
            "targetInstruments": target_instruments,
            "blocked": False,
            "requiresUserChoice": False,
            "requiresYue2Regeneration": False,
            "feedbackSignals": feedback_signals,
            "alternatives": [],
            "reasonKo": f"버전 복원/분기 요청으로 분류했습니다 (기준 버전: {target_ver or '이전 버전'}). 기존 다른 버전들은 삭제하지 않고 보존합니다.",
            "reasonEn": f"Classified as REVERT_OR_BRANCH targeting {target_ver or 'previous version'}. Existing sibling/child versions remain protected.",
        }

    # --- Priority 3: SOUND_DESIGN (acoustic/FX improvement WITHOUT YuE2 regeneration! Section 24) ---
    sound_design_kws = (
        "선명하게",
        "공간감",
        "먹먹해",
        "리버브",
        "딜레이",
        "이큐",
        "컴프레서",
        "컴프",
        "사이드체인",
        "날카로워",
        "따뜻하게",
        "저역",
        "고역",
        "음색을 조금",
        "음색과 공간감",
        "공간감과 음색",
        "세련되게",
        "드라이하게",
        "펀치감",
        "eq",
        "reverb",
        "delay",
        "compressor",
        "sidechain",
        "muddy",
        "harsh",
        "warmer",
        "brighter",
        "clarity",
        "spacious",
        "sound design",
    )
    is_explicit_composition_change = any(
        k in low
        for k in (
            "멜로디",
            "코드",
            "브릿지",
            "브리지",
            "이어서",
            "연장",
            "추가해줘",
            "넣어줘",
            "빼줘",
            "제거",
            "다른 버전",
            "melody",
            "chord",
            "bridge",
            "extend",
            "continue",
            "remove",
        )
    )
    if has_existing_music and any(k in low for k in sound_design_kws) and not is_explicit_composition_change:
        return {
            "intent": "SOUND_DESIGN",
            "editMethod": "studio_sound_design",
            "hasExistingMusic": True,
            "inheritMusicDna": True,
            "parentVersionId": active_version_id,
            "targetInstruments": target_instruments,
            "blocked": False,
            "requiresUserChoice": False,
            "requiresYue2Regeneration": False,
            "preserveOriginalAudioHardLock": True,
            "feedbackSignals": feedback_signals,
            "alternatives": [],
            "reasonKo": "음향·사운드 디자인 요청입니다. YuE2 전체 재생성을 실행하지 않고 원본 오디오를 보존한 채 DAW Studio FX로 처리합니다.",
            "reasonEn": "Classified as SOUND_DESIGN. Preserving original audio untouched via DAW Studio FX with ZERO YuE2 regeneration.",
        }

    # --- Priority 4: EXTEND_MUSIC (Continuation / Bridge / Climax / Outro — Section 18) ---
    is_extend = any(
        k in low
        for k in (
            "이어서",
            "이어지는",
            "뒤를 이어",
            "마디 더",
            "연장해",
            "확장해",
            "브릿지",
            "브리지",
            "후반부 클라이맥스",
            "클라이맥스 추가",
            "아웃트로 추가",
            "continue",
            "extend",
            "bridge",
            "add outro",
            "add climax",
        )
    ) and not any(k in low for k in ("구간 마커", "마커만", "marker"))
    if has_existing_music and is_extend:
        can_native_cont = bool(caps["runtime"]["yue2Available"] and has_tokens)
        bars_m = re.search(r"(\d+)\s*(?:마디|bars?)", low)
        extend_bars = max(4, min(16, int(bars_m.group(1)))) if bars_m else 8
        return {
            "intent": "EXTEND_MUSIC",
            "editMethod": "native_continuation",
            "hasExistingMusic": True,
            "inheritMusicDna": True,
            "parentVersionId": active_version_id,
            "targetInstruments": target_instruments,
            "extendBars": extend_bars,
            "hasCompatibleTokens": has_tokens,
            "blocked": False,
            "requiresUserChoice": not can_native_cont,
            "requiresYue2Regeneration": True,
            "preserveOriginalAudioHardLock": can_native_cont,
            "feedbackSignals": feedback_signals,
            "alternatives": []
            if can_native_cont
            else [
                {
                    "id": "score_conditioned_variation",
                    "labelKo": "기존 Music DNA·ABC 기반 새 섹션 재해석 (원본 토큰 없음)",
                    "labelEn": "Score-conditioned variation from Music DNA/ABC (no parent semantic tokens available)",
                }
            ],
            "reasonKo": (
                f"기존 음악의 Semantic Tokens와 Music DNA를 이어받는 Native Continuation ({extend_bars}마디 확장)으로 라우팅합니다. 원본 구간 WAV는 그대로 보호합니다."
                if can_native_cont
                else "기존 버전의 Semantic Token 자산이 없어 직접 토큰 Continuation이 제한됩니다. Music DNA/ABC 기반 재해석 또는 토큰 생성 후 확장을 선택해 주세요."
            ),
            "reasonEn": (
                f"Routed to Native Continuation ({extend_bars} bars) using parent Semantic Tokens & Music DNA while protecting original audio."
                if can_native_cont
                else "Parent version has no Semantic Token asset for native token continuation."
            ),
        }

    # --- Priority 5: SELECTIVE_REGENERATION (bar-range audio inpainting check — Section 8H & 14) ---
    bar_range_m = re.search(r"(\d+)\s*[~\-–]\s*(\d+)\s*(?:마디|bars?)", low)
    if (
        has_existing_music
        and (bar_range_m or any(k in low for k in ("이 구간만 다시", "부분만 다시 생성", "인페인팅", "inpaint", "regenerate this bar")))
        and any(k in low for k in ("다시 생성", "재생성", "다시 연주", "inpaint", "regenerate"))
    ):
        # Check if selected track is MIDI (supported via Phase 04!) vs stereo native audio (unsupported inpainting!)
        sel_trk = next((t for t in project.tracks if t.id == sel.get("selectedTrackId")), None)
        is_midi_target = bool(sel_trk and sel_trk.type == "midi")
        if not is_midi_target:
            return {
                "intent": "SELECTIVE_REGENERATION",
                "editMethod": "unsupported_selective_edit",
                "hasExistingMusic": True,
                "inheritMusicDna": True,
                "parentVersionId": active_version_id,
                "targetInstruments": target_instruments,
                "blocked": True,
                "requiresUserChoice": True,
                "requiresYue2Regeneration": False,
                "silentFallbackBlocked": True,
                "feedbackSignals": feedback_signals,
                "alternatives": [
                    {
                        "id": "native_continuation",
                        "labelKo": "해당 시점 이전까지 원본 보존 후 이후 구간을 source_tokens Continuation으로 재생성",
                        "labelEn": "Keep original audio up to cut point and continue forward with source_tokens",
                    },
                    {
                        "id": "full_reinterpretation",
                        "labelKo": "기존 Music DNA를 유지한 전체 재해석 후보 생성 (전체 파형 변경됨)",
                        "labelEn": "Generate a full DNA-preserving reinterpretation candidate (waveforms will change)",
                    },
                ],
                "reasonKo": (
                    "현재 YuE2 로컬 런타임은 스테레오 네이티브 오디오의 중간 구간 선택적 인페인팅(Selective Audio Inpainting)을 지원하지 않습니다. "
                    "전체 재생성이나 MIDI로 몰래 대체하지 않고 기존 오디오를 보호했습니다."
                ),
                "reasonEn": (
                    "Current YuE2 runtime does not support mid-track selective audio inpainting on mixed stereo audio. "
                    "Blocked cleanly without silent full regeneration or MIDI fallback."
                ),
            }

    # --- Priority 6: MODIFY_INSTRUMENT (Remove / Add / Swap / Prominent shift — Sections 22 & 23) ---
    is_removal = any(k in low for k in ("빼줘", "빼 줘", "제거해", "없애", "빼고", "없이", "remove", "drop the", "without"))
    is_strict_keep_rest = any(
        k in low
        for k in ("만 빼고", "나머지는 전부 유지", "나머지는 유지", "나머지 그대로", "keep everything else", "only remove", "just remove")
    )
    is_reduce = any(k in low for k in ("줄여", "줄이", "낮춰", "약하게", "덜", "reduce", "less", "quieter", "tone down"))
    is_add = any(k in low for k in ("추가해", "넣어줘", "넣어 줘", "얹어", "더해", "add ", "include"))
    is_swap_or_change = any(k in low for k in ("바꿔", "교체", "변경", "실험적으로", "발전시켜", "swap", "replace", "change", "more experimental"))

    if has_existing_music and target_instruments and (is_removal or is_reduce or is_add or is_swap_or_change):
        primary_inst = target_instruments[0]
        isolated_trk = _find_isolated_track_for_instrument(project, primary_inst)

        # Case 6A: Instrument Removal (Section 22 + TEST 04!)
        if is_removal and not is_add:
            # 1. Independent track exists -> Direct Audio Edit (mute/remove track cleanly!)
            if isolated_trk is not None:
                return {
                    "intent": "MODIFY_INSTRUMENT",
                    "subAction": "remove_instrument",
                    "editMethod": "direct_audio_edit",
                    "hasExistingMusic": True,
                    "inheritMusicDna": True,
                    "parentVersionId": active_version_id,
                    "targetInstruments": target_instruments,
                    "targetTrackId": isolated_trk["trackId"],
                    "blocked": False,
                    "requiresUserChoice": False,
                    "requiresYue2Regeneration": False,
                    "preserveOriginalAudioHardLock": True,
                    "feedbackSignals": feedback_signals,
                    "alternatives": [],
                    "reasonKo": f"독립 트랙 '{isolated_trk['trackName']}'이 존재하여 다른 트랙과 원본 오디오를 100% 보존하며 제거(뮤트)할 수 있습니다.",
                    "reasonEn": f"Independent track '{isolated_trk['trackName']}' found; muting non-destructively while preserving all other tracks.",
                }

            # 2. Separable Demucs stem (drums / bass / vocals ONLY — NOT guitar/piano inside `other`!)
            if primary_inst in DEMUCS_SEPARABLE_ROLES and caps["dawEditCapabilities"]["stem_based_edit"]["supported"]:
                return {
                    "intent": "MODIFY_INSTRUMENT",
                    "subAction": "remove_instrument",
                    "editMethod": "stem_based_edit",
                    "hasExistingMusic": True,
                    "inheritMusicDna": True,
                    "parentVersionId": active_version_id,
                    "targetInstruments": target_instruments,
                    "blocked": False,
                    "requiresUserChoice": False,
                    "requiresYue2Regeneration": False,
                    "preserveOriginalAudioHardLock": True,
                    "feedbackSignals": feedback_signals,
                    "alternatives": [],
                    "reasonKo": f"'{primary_inst}'는 Demucs 4-stem 분리 대상이므로 원본 오디오를 보호한 채 스템 분리 후 해당 스템만 뮤트할 수 있습니다 (약간의 스템 블리드 가능).",
                    "reasonEn": f"'{primary_inst}' can be isolated via Demucs 4-stem separation while keeping original audio untouched (minor bleed possible).",
                }

            # 3. Guitar / Piano / Keys / Strings / Synth inside a unified stereo mix -> HONEST UNSUPPORTED BLOCK! (TEST 04!)
            return {
                "intent": "MODIFY_INSTRUMENT",
                "subAction": "remove_instrument",
                "editMethod": "unsupported_selective_edit",
                "hasExistingMusic": True,
                "inheritMusicDna": True,
                "parentVersionId": active_version_id,
                "targetInstruments": target_instruments,
                "blocked": True,
                "requiresUserChoice": True,
                "requiresYue2Regeneration": False,
                "silentFallbackBlocked": True,
                "preserveOriginalAudioHardLock": True,
                "feedbackSignals": feedback_signals,
                "alternatives": [
                    {
                        "id": "full_reinterpretation",
                        "labelKo": f"기존 Music DNA(장르·화성·BPM·분위기)를 유지하면서 '{primary_inst}' 비중을 제외한 새 Native Audio 재해석 후보 생성 (개별 파형 동일 보존 불가)",
                        "labelEn": f"Generate a DNA-preserving full reinterpretation omitting '{primary_inst}' (exact waveform preservation of remaining parts not guaranteed)",
                    },
                    {
                        "id": "studio_sound_design",
                        "labelKo": "원본 오디오를 그대로 유지한 채 Parametric EQ로 해당 대역 존재감만 부드럽게 감쇠",
                        "labelEn": "Keep original audio untouched and gently attenuate target frequency band via Parametric EQ",
                    },
                ],
                "reasonKo": (
                    f"현재 스테레오 믹스에서 '{primary_inst}'만 정확히 제거하고 나머지를 100% 유지하는 독립 편집은 지원되지 않습니다. "
                    "(Demucs 4-stem 분리는 기타·피아노·건반·신스가 모두 `other` 스템에 함께 묶여 있어 기타만 제거하면 다른 화성 악기까지 함께 손상됩니다.) "
                    "기존 음악을 몰래 전체 재생성하거나 기본 MIDI로 대체하지 않고 원본을 보호했습니다. 아래 대안 중 하나를 명시적으로 선택해 주세요."
                ),
                "reasonEn": (
                    f"Exact removal of '{primary_inst}' alone while keeping all other instruments untouched is UNSUPPORTED on a unified stereo mix "
                    "(Demucs groups guitar, piano, keys, and synths together in the `other` stem). "
                    "Blocked honestly without silent full regeneration or MIDI fallback. Choose an explicit alternative."
                ),
            }

        # Case 6B: Strict "only swap/add while keeping exact rest" vs normal musical evolution (e.g. "기타 줄이고 피아노 넣어줘", "드럼을 더 실험적으로")
        if is_strict_keep_rest and isolated_trk is None:
            return {
                "intent": "MODIFY_INSTRUMENT",
                "subAction": "selective_instrument_change",
                "editMethod": "unsupported_selective_edit",
                "hasExistingMusic": True,
                "inheritMusicDna": True,
                "parentVersionId": active_version_id,
                "targetInstruments": target_instruments,
                "blocked": True,
                "requiresUserChoice": True,
                "requiresYue2Regeneration": False,
                "silentFallbackBlocked": True,
                "preserveOriginalAudioHardLock": True,
                "feedbackSignals": feedback_signals,
                "alternatives": [
                    {
                        "id": "score_conditioned_variation",
                        "labelKo": "기존 Music DNA + ABC 악보를 유지하며 요청한 악기 변화만 반영한 재해석 후보 생성",
                        "labelEn": "Score-conditioned variation preserving Music DNA & ABC with requested instrument change",
                    },
                ],
                "reasonKo": (
                    "단일 스테레오 Native Audio에서 나머지 파형을 100% 그대로 둔 채 특정 악기만 교체하는 기능은 지원되지 않습니다. "
                    "기존 Music DNA를 보존하는 재해석 후보 생성으로 진행할지 선택해 주세요."
                ),
                "reasonEn": (
                    "Exact single-instrument replacement keeping all other waveforms identical is unsupported on unified stereo audio. "
                    "Choose whether to generate a DNA-preserving score-conditioned reinterpretation."
                ),
            }

        # Normal musical instrument evolution (preserving Music DNA!)
        explicit_midi = any(k in low for k in ("midi", "미디", "편집 가능", "editable", "피아노 롤"))
        edit_method: EditMethodType = (
            "direct_audio_edit"
            if (isolated_trk is not None and is_reduce and not is_add and not is_swap_or_change)
            else "score_conditioned_variation"
        )
        return {
            "intent": "MODIFY_INSTRUMENT",
            "subAction": "add_and_balance" if (is_add and is_reduce) else ("add_instrument" if is_add else ("reduce_instrument" if is_reduce else "evolve_instrument")),
            "editMethod": edit_method,
            "hasExistingMusic": True,
            "inheritMusicDna": True,
            "parentVersionId": active_version_id,
            "targetInstruments": target_instruments,
            "explicitMidiOptIn": explicit_midi,
            "blocked": False,
            "requiresUserChoice": False,
            "requiresYue2Regeneration": edit_method != "direct_audio_edit",
            "exactWaveformPreservationGuaranteed": edit_method == "direct_audio_edit",
            "feedbackSignals": feedback_signals,
            "alternatives": [],
            "reasonKo": (
                f"기존 Music DNA(장르·화성·BPM·분위기)를 유지하면서 {', '.join(target_instruments)} 요소만 조정하는 수정 계획으로 라우팅합니다. "
                + ("(주의: Native Audio 재해석에서는 개별 악기 파형의 100% 동일 보존은 보장되지 않습니다.)" if edit_method != "direct_audio_edit" else "")
            ),
            "reasonEn": f"Routed as MODIFY_INSTRUMENT ({', '.join(target_instruments)}) inheriting active Music DNA.",
        }

    # --- Priority 7: ALTERNATIVE_TAKE ---
    if has_existing_music and any(
        k in low
        for k in (
            "다른 버전",
            "다른 해석",
            "다른 멜로디",
            "실험적인 버전",
            "alternative take",
            "another version",
            "different melody",
            "reinterpret",
        )
    ):
        return {
            "intent": "ALTERNATIVE_TAKE",
            "editMethod": "full_reinterpretation",
            "hasExistingMusic": True,
            "inheritMusicDna": True,
            "parentVersionId": active_version_id,
            "targetInstruments": target_instruments,
            "blocked": False,
            "requiresUserChoice": False,
            "requiresYue2Regeneration": True,
            "exactWaveformPreservationGuaranteed": False,
            "feedbackSignals": feedback_signals,
            "alternatives": [],
            "reasonKo": "기존 원본을 보호하면서 Music DNA 기반의 새로운 대안 버전(Alternative Take / Branch)을 생성합니다.",
            "reasonEn": "Classified as ALTERNATIVE_TAKE. Creating a new branch candidate while protecting the original.",
        }

    # --- Priority 8: REFINE_EXISTING (default whenever existing music / Music DNA is active!) ---
    if has_existing_music:
        return {
            "intent": "REFINE_EXISTING",
            "editMethod": "score_conditioned_variation",
            "hasExistingMusic": True,
            "inheritMusicDna": True,
            "parentVersionId": active_version_id,
            "targetInstruments": target_instruments,
            "blocked": False,
            "requiresUserChoice": False,
            "requiresYue2Regeneration": True,
            "exactWaveformPreservationGuaranteed": False,
            "feedbackSignals": feedback_signals,
            "alternatives": [],
            "reasonKo": "기존 활성 음악(Music DNA)을 계승하면서 요청하신 요소만 발전시키는 수정(REFINE_EXISTING)으로 라우팅합니다.",
            "reasonEn": "Classified as REFINE_EXISTING inheriting active Music DNA (no genre reset).",
        }

    # Empty project fallback -> NEW_MUSIC
    return {
        "intent": "NEW_MUSIC",
        "editMethod": "fresh_generation",
        "hasExistingMusic": False,
        "inheritMusicDna": False,
        "parentVersionId": None,
        "targetInstruments": target_instruments,
        "blocked": False,
        "requiresUserChoice": False,
        "requiresYue2Regeneration": True,
        "feedbackSignals": feedback_signals,
        "alternatives": [],
        "reasonKo": "프로젝트에 활성 음악이 없어 신규 음악 생성(NEW_MUSIC)으로 라우팅합니다.",
        "reasonEn": "No existing active music in project; routing to NEW_MUSIC.",
    }
