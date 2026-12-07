# Phase 06.2 — `AFTER HOURS` 사용자 요구사항 정리 및 미달성/한계 분석 (지시서 작성용 핸드오프)

- **작성일:** 2026-12-07
- **대상 곡:** `AFTER HOURS` (`F2 · DR. Fonk × Fabulous Kisses Edition`)
- **고정 코어 DNA (`F2`):** `song_89826d564e` (`108.0000 BPM`, `E minor`: `Em9 → A13 → Cmaj9 → B9/B7#9`, `80 bars + 2-beat pickup = 182.089s`, `48 kHz / 24-bit`)
- **레퍼런스 2곡:**
  1. Dabeull & Rude Jude feat. Rush Davis — *DR. Fonk* (`https://www.youtube.com/watch?v=ZA7smVEGokk`, 특히 `2:00+` 솔로)
  2. Dabeull feat. Jordan Lee & Rude Jude — *Fabulous Kisses* (*Analog Love*, Roche Musique, `https://www.youtube.com/watch?v=zEXhMjcRqVA`)

---

## 1. 사용자 핵심 요구사항 (원문 기반 정리)

### 1.1 사운드 & 악기 편성 요구사항
1. **원곡(`F2`) 비트·그루브 훼손 금지:** 승인된 `F2` LinnDrum + 딥 미니무그 서브베이스 그루브의 깔끔하고 선명한 포켓을 유지해야 함. 퍼커션이나 추가 트랙이 기존 비트를 덮어먹거나 뭉개면 안 됨.
2. **끈적한 펑크·와우 기타 + 다양한 스튜디오 퍼커션 (`Fabulous Kisses` 수준):**
   - 단순 GM MIDI나 단조로운 룹이 아니라, 실제 1980년대 아날로그 스튜디오 녹음처럼 **끈적하게 감기는 와우/펑크 리듬 기타**와 **다양하게 살아 움직이는 퍼커션(콩가·봉고·셰이커·카바사·탬버린·클랩·스냅·윈드차임 등)**이 원곡 화성·비트와 완벽히 어우러져야 함.
3. **힘 있고 입체적인 아날로그 신스 솔로 (`1분 20초대` / `2분대`):**
   - 단음만 찍는 단조로운 솔로 금지, 어택이 없고 힘없는 솔로 금지.
   - 신스 톤에 화성감·게인·리버브가 살아 있고, 뒤에 **몽환적인 건반 코드 및 점진적으로 하나씩 쌓이는 세션 레이어**가 깔려야 함.
   - **고음부 레이어**도 살짝 깔리며, **밴딩·애드리브**가 자연스럽게 들어가야 함.
   - 두 소리가 겹쳐 **박자가 뭉개지는 현상** 절대 금지.
   - **바이올린/스트링 계열 소리(귀신 나오는 느낌)** 절대 금지.
4. **자연스러운 남성 보컬 + 몽환적 리버브/에코 (편집 가능하게 완전 분리):**
   - 여성/부자연스러운 보컬 금지, `Fabulous Kisses` 스타일의 **여유롭고 자연스러운 남성 보컬**.
   - 가사가 빡빡하거나 음정이 어색하면 안 되고, **세션 코드와 보컬 멜로디/화성이 완벽히 맞아야 함** (따로 놀거나 불협화음 금지).
   - 추후 믹싱/수정이 가능하도록 **인스트루멘탈 / 보컬 Dry / 보컬 FX(리버브·에코)**가 완전히 분리되어야 함.
5. **드럼 필인 자연스러움 & 볼륨 유지:**
   - 드럼 필인 구간에서 **갑자기 소리가 줄어들거나 먹먹해지는 현상** 절대 금지.
6. **출시 가능한 수준의 곡 전개 (루프송 금지):**
   - 2절부터 변화 없이 같은 패턴·같은 코러스·같은 솔로가 반복되는 "루프 노래"가 아니라, **출시 가능한 상업 싱글처럼 1절 → 2절 → 브릿지 → 솔로 → 파이널 코러스 → 엔딩까지 음악적으로 유기적이고 자연스럽게 전개**되어야 함.
   - **보컬 코러스 하이라이트 구간에 치는 솔로/세션**이 보컬과 충돌하거나 어색하게 튀지 않고 자연스럽게 어우러져야 함.

---

## 2. 현재까지 시도한 파이프라인과 실패/미달성 원인 (솔직한 한계 분석)

현재 코드베이스에서 크게 **두 가지 접근 방식**을 시도했으나, 각 방식이 아래의 구조적 한계로 인해 사용자의 출시 기준을 충족하지 못했습니다.

### 2.1 접근 A — 외부 오디오/MIDI/VST3 레이어링 (`step5_7`, `step9`, `step10`)
- **시도한 기술:** `F2` Demucs 스템 위에 `FluidSynth`, 파이썬 NumPy 신스, `Surge XT VST3` + `Dexed DX7 VST3`, Spotify `pedalboard`, `Signalsmith Stretch`, Apple Logic Pro Apple Loops(`09 Disco Funk`, `10 Vintage Breaks`) 및 EXS24 멀티샘플(`Vintage Strat.exs`, `05 Percussion`)을 조합.
- **미달성 항목 및 근본 원인:**
  1. **MIDI/신스 프로그래밍의 음악적 부자연스러움 ("장난감/단조로움/어색함"):**
     - 파이썬 수식 신스(v6)는 어택·표현력이 플라스틱처럼 딱딱함.
     - `Surge XT` VST3로 교체해도 코드로 작성한 MIDI 솔로/화성/기타 패턴은 실제 연주자(Dabeull, Jordan Lee)의 미세한 그루브·터치·필인·다이내믹 호흡을 흉내 내는 데 명백한 한계가 있음.
  2. **사전 녹음된 Apple Loops 합성의 치명적 한계 (v9 실패 원인):**
     - `10 Vintage Breaks` 퍼커션 루프들은 순수 퍼커션이 아니라 자체 킥/스네어가 포함된 드럼 브레이크여서 `F2` 원곡 비트를 잡아먹음(드럼 대비 `-3 dB` 충돌).
     - `09 Disco Funk` 기타/브라스 루프들은 원곡 `Em9 → A13 → Cmaj9 → B9`에 없는 크로매틱 음(`D#`, `C#`, `A#`, `F`)을 연주해 심각한 불협화음(68마디 중 64마디에서 32~41% 충돌)을 유발.
     - `Surge XT` 일부 프리셋(`Funky Sine`의 `-24st` 피치벤드 범위, `Taped Plucks`의 `-53 cents` 디튠, 옥타브 오프셋)이 사전 검증 없이 투입되어 불협을 가중.
  3. **EXS24 직접 샘플링(`Vintage Strat.exs` + Mutron-III 오토와우, v10)의 한계:**
     - 화성 불협과 비트 침범은 수치적으로 제거했으나, 단일 노트 샘플을 코드로 이어붙여 연주한 기타·신스 조합이 `YuE2`가 통째로 생성한 아날로그 밴드 사운드(v7)에 비해 **일체감(테이프 글루·룸 앰비언스·연주 그루브)이 현저히 떨어져** 사용자가 즉각 v7 복원을 요청함.

### 2.2 접근 B — `YuE2` 네이티브 섹션 생성 + Demucs 스템 분리·재조립 (`step8 v7`, `step11 v8`)
- **시도한 기술:** `YuE2EditingEngine.retake_section()`으로 `F2` (`song_89826d564e`) 및 `s2` (`song_771fd2a329`)에서 이어지는 보컬/브릿지/솔로 섹션을 생성 → `htdemucs_6s`로 6스템 분리 → 4마디 벽(`_detect_all_4bar_walls`) 기준 리샘플링 정렬 후 80마디(`3:02`) 타임라인으로 재조립.
- **미달성 항목 및 근본 원인:**
  1. **드럼 필인 먹힘 및 이질감:**
     - v7(`step8`)에서는 필인 2박 동안 `bed_tl *= 0.25` (`-12 dB`)로 밴드 전체를 깎고 얇은 파이썬 사인파 필인을 덮어 소리가 완전히 먹힘.
     - v8(`step11`)에서는 `drm_tl`/`mus_tl`을 분리해 덕킹을 없애고 Logic Pro `fill_snare_01~03`을 넣었으나, **YuE2 드럼 스템의 아날로그 룸/질감과 외부 어쿠스틱 스네어 샘플 간의 음색 이질감**, 그리고 Demucs 분리 잔여물(드럼에 묻은 보컬/키보드 블리드 또는 반주에 남은 드럼 잔향) 때문에 프로 스튜디오 드럼 필인처럼 자연스럽게 녹아들지 못함.
  2. **코러스 하이라이트 구간의 솔로/세션 어색함:**
     - `YuE2`가 생성한 보컬 코러스 직후 또는 하이라이트 구간에 서로 다른 테이크(`pa`/`pb` 등)의 반주를 이어붙이거나, `YuE2` 자체가 코러스 뒤 솔로 구간에서 밀도·리듬이 어색한 세션 패턴을 생성할 때 이를 정밀하게 제어(악기별 독립 리테이크/편곡)할 수 있는 제어력이 부족함.
     - 특히 `YuE2`는 `lyrics=""`를 주더라도 보컬이 있는 부모 곡(`s2`)에서 연장하면 계속 가짜 가사(gibberish)를 노래하는 경향이 있고, 반대로 순수 기악 부모(`F2`)에서 연장하면 보컬 테이크(`s2`)와 미세한 톤·밀도·그루브 차이가 생김.
  3. **2절 이후 "루프 노래" 탈피의 구조적 한계 (출시 퀄리티 미달):**
     - `YuE2` 1회 생성 길이가 제한적(`16~44 bars`)이어서 전체 3분(`80 bars`)을 단일 호흡으로 일관되게 전개하지 못하고, **여러 독립 테이크(`s2`, `v2_evo`, `clx_s1`, `brg_s1`, `sol_s2`, `sol_s1`, `clx_s2`)를 마디 단위로 이어붙이는(splice) 방식**에 의존함.
     - 결과적으로:
       - 섹션 전환마다 미세한 믹스 밸런스·스테레오 폭·룸 톤·보컬 음색/호흡 변화가 발생해 **한 곡의 연속된 상업 마스터처럼 흐르지 않음**.
       - `YuE2`에 새 코드 진행(`Am9 → D13 → Gmaj9 → Cmaj9 → B7`)이나 다이내믹 편곡 지시를 ABC/프롬프트로 넣어도 실제 생성 결과에서 코드/편곡 준수율과 연주 디테일(끈적한 기타 릭, 퍼커션 레이어 변화, 점진적 빌드업)이 들쭉날쭉함.
       - v8에서 브릿지 끝 가사(`"stay right here"`)가 마디 경계에 걸려 자연스러운 호흡 처리가 어려웠고, 보컬·코러스·솔로 간 유기적 편곡 완성도가 상업 출시 기준에 못 미침.
  4. **자체 QA 검증 체계의 허점 (에이전트 실행 측면):**
     - 이전 단계(v9 등)에서 스템별 불협화음(Chroma Clash %)·드럼 대비 퍼커션 레벨·VST3 패치 튜닝/피치벤드 범위를 **사전 차단 게이트(Hard Gate)**로 강제하지 않아, 들을 수 없는 수준의 불협/비트 붕괴 결과물이 사용자에게 그대로 전달되는 심각한 QA 실패가 발생함.
     - 또한 짧은 MP3 슬라이스 청취만으로 전체 곡의 흐름·출시 완성도를 과대평가하는 편향이 반복됨.

---

## 3. 현재 로컬/리포지토리 자산 및 보존 상태

### 3.1 보존된 핵심 로컬 오디오 파일 (`outputs/exports/Phase062_After_Hours/`, `.gitignore` 제외)
- **고정 `F2` 코어 그루브:** `03_Approved_Core_Groove.wav` (`song_89826d564e`)
- **v6 순수 인스트루멘탈 원본 (무변경 보존):** `07_Final_Master_AFTER_HOURS_F2_DrFonk.wav` (`SHA-256: c09827025ef0...`)
- **v8 릴리즈 시도 마스터 & 분리 스템:**
  - `08d_AFTER_HOURS_F2_With_Dreamy_Vocal_Master.wav` (v8 통합 마스터)
  - `08e_Instrumental_VocalReady_Bed.wav` (v8 인스트루멘탈 베드)
  - `08a_Vocal_Dry_Stem.wav` / `08b_Vocal_FX_Reverb_Echo_Stem.wav` / `08c_Vocal_Full_Processed_Stem.wav`
- **실험용 순수 인스트루멘탈 결과물 (참고/비교용):**
  - `09_Instrumental_AFTER_HOURS_FabulousFonk_Master.wav` (v9 — 실패 사례: 애플루프 불협 & 드럼브레이크 충돌)
  - `10_Instrumental_AFTER_HOURS_CleanStudio_Master.wav` (v10 — EXS24 Strat + 원샷 퍼커션 + Surge XT, 일체감 부족)
- **DAW 프로젝트 (`proj_phase062_after_hours`):** v8 릴리즈 인스트루멘탈/보컬 Dry/보컬 FX 3트랙 활성 상태.

### 3.2 설치 및 확인된 로컬 도구/라이브러리
- **생성/분리 엔진:** `YuE2` (`YuE2EditingEngine`), `htdemucs_6s`, `PANNs`
- **DSP / 타임스트레치 / FX:** `Signalsmith Stretch` (Apple Silicon C++11 네이티브), Spotify `pedalboard`, `yt-dlp`, `ffmpeg`, `librosa`, `scipy`
- **오픈소스 VST3/AU 신스 (`~/Library/Audio/Plug-Ins/VST3/`):** `Surge XT 1.3.4` (+ 3,563 `.fxp` 패치), `Dexed 1.1.1` (Yamaha DX7 + `.syx` 뱅크)
- **로컬 스튜디오 샘플 라이브러리:** Apple Logic Pro Factory Library (`09 Disco Funk`, `10 Vintage Breaks`, `EXS Factory Samples/05 Percussion`, `07 Guitars/Vintage Strat.exs`), `REAPER 7.86`, `FluidSynth`

### 3.3 이번 브랜치에 포함된 관련 스크립트
- `scripts/production/phase062_after_hours_step1*.py` ~ `step5_7_f2_full_production.py` (`F2` 선정 및 v6 순수 인스트루멘탈 제작)
- `scripts/production/phase062_after_hours_step8*.py` (v3~v7 보컬 조건부 생성 및 믹싱)
- `scripts/production/phase062_after_hours_step9*.py`, `step10_clean_studio_master.py` (오픈소스 신스/Logic 샘플 기반 인스트루멘탈 재제작 시도 및 포렌식 QA)
- `scripts/production/phase062_after_hours_step11*.py` (v8 논-루프 2절/브릿지/솔로/파이널 코러스 생성 및 릴리즈 마스터 시도)

---

## 4. 다음 지시서(Spec)에서 확정되어야 할 핵심 설계 결정 사항

외부에서 지시서를 가져올 때 아래 **5가지 아키텍처 축**을 명확히 규정해 주시면 시행착오 없이 바로 목표 퀄리티에 도달할 수 있습니다.

1. **메인 사운드 생성 전략 (생성형 vs 하이브리드 vs DAW/VST 중심):**
   - `YuE2` 단일 풀트랙(또는 장시간 연속 생성)으로 통째로 뽑아 스템 분리·최소 보정만 할 것인지,
   - 아니면 **검증된 오픈소스 생성 모델 / 멀티트랙 스템 생성기(예: ACE-Step, DiffRhythm, MusicGen/StemGen 등 추가 도입 포함)**를 활용할 것인지,
   - 아니면 실제 DAW(REAPER/Logic) + 프로 샘플/VST3 기반으로 편곡 아키텍처를 처음부터 재설계할 것인지?
2. **드럼 필인 처리 규칙:**
   - 외부 샘플을 덮지 않고 `YuE2`/원곡 드럼 내에서 네이티브 리테이크로 필인을 만들지, 아니면 동일 80s LinnDrum 원샷 샘플(LM-2/DMX)만 사용해 드럼 스템 내부 2박만 교체할지?
3. **곡 구조 & 보컬/솔로 배치 확정표:**
   - 정확한 마디 수, 섹션 순서(Intro / V1 / Pre-Ch / Ch1 / V2 / Ch2 / Bridge / Solo / Final Ch / Outro), 가사/코드 진행, 그리고 코러스 하이라이트 구간에서 솔로·세션의 역할(보컬 중심 유지 vs 콜앤리스폰스).
4. **화성·리듬·음색 하드 QA 게이트 기준:**
   - 사용자 전달 전 통과해야 할 객관적 수치 기준(예: 스템별 화성 충돌률 상한, 퍼커션 vs 드럼 레벨 차, 필인 전후 RMS/고역 편차 허용치, VST 패치 튜닝/피치벤드 사전 검증 체크리스트, 전 구간 풀 리스닝 통과 기준).
5. **최종 납품 형태:**
   - 순수 인스트루멘탈 마스터 먼저 확정 후 보컬 작업인지, 보컬 포함 완성 싱글 + 분리 스템(Drums / Bass / Guitars / Keys / Synths-Solo / Vocal Dry / Vocal FX) 동시 납품인지.
