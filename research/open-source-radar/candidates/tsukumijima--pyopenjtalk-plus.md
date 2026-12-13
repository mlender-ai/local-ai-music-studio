# pyopenjtalk-plus

- 추천일: 2026-12-12
- 상태: NOMINATED (즉시 도입 아님)
- 공식 GitHub/README: https://github.com/tsukumijima/pyopenjtalk-plus
- 라이선스: Python wrapper MIT — https://github.com/tsukumijima/pyopenjtalk-plus/blob/master/LICENSE.md ; Open JTalk Modified BSD, 동봉 사전·음성 및 Sudachi 등 의존성 별도 조건 확인 필요. 음성 합성 및 모델은 이번 범위 제외.
- 확인 배포 버전: 0.4.1.post10 (2026-10-21 PyPI), https://pypi.org/project/pyopenjtalk-plus/ ; GitHub Actions에서 태그 v0.4.1-post10의 b312c6f 빌드/테스트 성공 확인. 개별 GitHub release 페이지는 웹 조회 실패.
- 유지보수: https://github.com/tsukumijima/pyopenjtalk-plus/actions — 2026-11-11 674ba8f 패키징 정리 및 빌드/테스트 성공, 10-23 e7713f2 잘린 멀티바이트 입력 경계 읽기 수정. 후자는 post10 배포 이후이므로 설치 전 수정 포함 안정 배포 여부 및 공급망 검토. 소스는 https://github.com/tsukumijima/pyopenjtalk-plus/blob/v0.4.1-post10/pyopenjtalk/__init__.py 와 https://github.com/tsukumijima/pyopenjtalk-plus/blob/v0.4.1-post10/pyopenjtalk/types.py 를 GitHub에서 읽어 run_frontend와 NJDFeature.mora_size 확인.
- 환경: Python >=3.10; PyPI에 CPython 3.11/3.12 macOS universal2 wheel 각각 약 26.3 MB, NumPy 2 계열 지원 명시. https://github.com/tsukumijima/pyopenjtalk-plus/blob/master/pyproject.toml . Sudachi 사전 등의 추가 디스크 비용 및 기존 NumPy 조합은 미실측. PyPI wheel에는 provenance가 표시되지 않아 해시/출처 확인 필요.

## 선정 이유 및 활용
공개 Phase 07.1 제작 보고서는 일본어 곡의 운율과 호흡 개선을 다룬다: https://github.com/mlender-ai/local-ai-music-studio/blob/4a7cd0f8cd83c9b8540f472af6a65edd9eb3a8de/docs/production-tests/PHASE_071_KIERU_YUME_WO_DAITE_PRODUCTION_REPORT.md .
동일 공개 커밋의 https://github.com/mlender-ai/local-ai-music-studio/blob/4a7cd0f8cd83c9b8540f472af6a65edd9eb3a8de/engine/production_intelligence/vocal_intelligence.py 에서 _approx_syllables는 ASCII 영어 모음군과 한글 완성형만 센다. 따라서 일본어 문자만 포함한 가사는 0으로 계산되며 validate_vocal_lyric_spacing에서 EMPTY_LYRICS로 분류될 수 있다. 이는 정적 소스 추론이며 실제 생성 경로에서 호출되는지 또는 해당 곡에 발생했는지는 미검증.
일본어 입력에만 읽기/발음과 모라 수를 제공하는 선택적 생성 전 검수 어댑터를 검토한다. run_frontend에서 mora_size를 집계하고 문장부호/휴지 및 미확인 읽기를 구분; 영어·한국어 기존 규칙 유지, 혼합 언어는 수동 검수로 분기한다. 일본어 모라는 음절·음표 수와 동일하지 않으므로 별도의 장르·템포·프레이즈별 여유 기준이 필요하다. 가사 자동 수정, 보컬 재합성, 원본 오디오 변경, DAW 확장 금지. 실제 노래의 발음/호흡/음악성은 청취 검수 유지.
main, feat/music-production-intelligence-recovery, codex/v7-3-indie-experimental-rock, codex/harmony-repair-jazz-hip-hop의 pyproject.toml, Phase 07 requirements.lock 및 공개 기본 브랜치 pyopenjtalk/sudachipy 검색에서 직접 도입 확인되지 않음. 연구 INDEX와 후보 디렉터리에 중복 없음. 로컬과 전체 브랜치·간접 의존성은 미확인.

## 비용·검증·시점
- 성숙도: 기존 Open JTalk 계열의 유지보수 중인 파생 도구, 좁은 텍스트 전처리 용도. 난이도 낮음~중간, 0.5~1일 PoC 추정(언어별 기준 튜닝 별도). 라이선스/API 사용료 없음, CPU 및 사전 디스크 비용. 제품 런타임 변경 없이 격리된 개발 전용 도구로 검토.
- 다음 일본어 또는 다국어 가사 생성 전 검수 시점. 기존 모델과 DAW는 그대로 유지.
- 최소 검증: 일본어 모라 정답을 사람이 표시한 짧은 예문 20개(한자, 가나, 촉음, 장음, 요음, 문장부호, 혼합 언어). 예: きょう=2, がっこう=4. run_frontend(use_vanilla=True, run_marine=False, use_tsqyomi=False, predict_nani=False, use_sudachi_kanji_yomi=False)로 모델 다운로드 없는 기본 경로부터 검토. 실제 오프라인 동작 및 반환 필드 검증, 모라 수 오차·미확인 읽기·기존 영어/한글 회귀를 기록. 사람이 지정한 프레이즈별 모라 예산과 비교하여 밀도 경고 정확도를 검토하고 실패 시 수동 검수로 대체. 사전 읽기 오류와 노래 특유의 발음, 멜리스마, 호흡을 해결하지 못한다.
- 공급망: post10 이후 입력 처리 수정이 포함된 안정 버전 확인 또는 위험 검토 후 격리된 신뢰된 텍스트에 한해 시험. 임의 바이트 입력 금지. 실제 wheel/사전 라이선스 전체, 설치, 실행, 오프라인 검증, 음원 청취는 미수행.

## 2026-12-14 — 프레이즈별 가사 시간 예산 검증

- 새로운 공개 적용 근거: 2026-12-13 [제작 회고](https://github.com/mlender-ai/local-ai-music-studio/blob/codex/december-table-production-review/docs/production-tests/DECEMBER_TABLE_PRODUCTION_REVIEW.md) 6–7절은 앞의 두 후렴 표시 구간 약 23.25초에 비해 마지막 후렴은 19.21초이며, 한 원시 가창 구간을 4.28초에서 3.63초로 압축했다고 보고한다. 동일 모라 수라고 가정하면 전자는 약 21% 높은 시간당 밀도, 후자는 약 18% 빠른 발화 속도에 해당한다(계산 예시; 실제 가사가 다르므로 실측 모라 밀도 아님). 이 사례는 일본어 가사 사전 분석을 실제 프레이즈 시간 예산으로 연결할 이유가 된다. 원본 음원 또는 청취 결과를 이번 검토에서 재검증하지 않았다.
- [현재 공개 코드](https://github.com/mlender-ai/local-ai-music-studio/blob/codex/december-table-production-review/engine/production_intelligence/vocal_intelligence.py)의 _approx_syllables는 영어와 한글만 세고 validate_vocal_lyric_spacing은 섹션 총합/마디 평균으로 판단한다. 국소적으로 몰린 한 줄을 놓칠 수 있다. 해당 브랜치의 [pyproject.toml](https://github.com/mlender-ai/local-ai-music-studio/blob/codex/december-table-production-review/pyproject.toml)에 pyopenjtalk-plus 직접 선언 없음. 로컬 사용 여부와 실제 호출 경로는 미확인. 기존 VOICEVOX 등과 별도로 새로운 합성 엔진을 도입하자는 제안이 아니다.
- 적용: 텍스트 프레이즈별 run_frontend의 mora_size 합계, 시작/끝 시간, 가창 가능 박 수 및 사람이 지정한 숨/멜리스마/악기 진입 예약 시간을 별도로 기록한다. 모라/가창 가능 초 및 모라/가창 가능 박을 계산하고 앞선 유사 프레이즈 또는 사람이 승인한 가창 예산과 비교한다. 고정 임계값으로 음악을 자동 승인하지 말고 국소 과밀 및 미확인 읽기를 경고한다. 가사 분량·반주·마디를 임의 변경하지 않고 리듬 재설계 또는 사용자 선택으로 연결한다.
- 최소 PoC: 기존 20개 텍스트 fixture에 동일 모라 수/다른 가용 시간, 평균은 같지만 한 줄만 과밀한 두 프레이즈, 촉음·장음·요음 및 혼합 언어 예제를 추가한다. 일본어 모라 집계와 숨 여백 계산을 독립 검증하고 영어/한국어 회귀 및 기존 승인된 PCM 불변을 확인한다. 실제 발음·가사 누락 여부는 별도 청취/전사 비교 대상이다. 추가 작업 0.5–1일 추정, API 사용료 없음, CPU 기반. 다음 일본어 보컬 제작 전 선택적 검수만 권장하며 DAW 확장이나 신규 모델 설치는 범위 제외.
- 공식 [README](https://github.com/tsukumijima/pyopenjtalk-plus), [MIT](https://github.com/tsukumijima/pyopenjtalk-plus/blob/master/LICENSE.md), [PyPI](https://pypi.org/project/pyopenjtalk-plus/), [GitHub 릴리스 목록](https://github.com/tsukumijima/pyopenjtalk-plus/releases), [post10 타입](https://github.com/tsukumijima/pyopenjtalk-plus/blob/v0.4.1-post10/pyopenjtalk/types.py) 및 [2026-11-11 커밋](https://github.com/tsukumijima/pyopenjtalk-plus/commit/674ba8fb7e27e9eca0ef649ff59f2394bb691ce5) 재확인. PyPI 0.4.1.post10 (2026-10-21) 이후 유지보수 커밋이 있으며 GitHub 웹 릴리스 목록은 post9까지 표시해 배포판과 차이가 있다. [입력 경계 수정](https://github.com/tsukumijima/pyopenjtalk-plus/commit/e7713f2d6d91f392f595df5e8998ff2b62c3b6f5)은 저수준 잘린 UTF-8 bytes에 해당하며 정상 str 공개 API는 영향 없다는 upstream 설명을 확인했다. Python 3.11/3.12 호환은 메타데이터 수준이며 안정 배포본·간접 라이선스 재확인 후 격리 검토. 설치·실행·청취 미수행. 상태 NOMINATED 유지.
