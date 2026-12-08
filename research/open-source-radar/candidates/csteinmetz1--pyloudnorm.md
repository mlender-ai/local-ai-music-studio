# pyloudnorm

- 추천일: 2026-12-09
- 상태: NOMINATED
- 공식 GitHub/README: https://github.com/csteinmetz1/pyloudnorm
- 라이선스: MIT — https://github.com/csteinmetz1/pyloudnorm/blob/master/LICENSE
- 확인 안정 릴리스: v0.2.0 (2026-01-04) — https://github.com/csteinmetz1/pyloudnorm/releases/tag/v0.2.0 ; https://pypi.org/project/pyloudnorm/
- 유지보수: 공식 GitHub commits API에서 최신 확인 커밋 b8d67bfd3ce5deef872f688fcfa491a0ca69fddd (2026-01-04, LRA 추가 및 패키징 현대화), 같은 날 Python 3.11/3.12 CI 업데이트 31f56696af656750ab80dd80e9fbe8521a205b67 확인. https://github.com/csteinmetz1/pyloudnorm/commit/b8d67bfd3ce5deef872f688fcfa491a0ca69fddd ; 약 11개월 신규 릴리스/커밋 없음, 단일 PyPI 유지관리자 리스크. 작은 테스트 전용 라이브러리로 버전 고정 권장.
- 공식 코드/API: https://github.com/csteinmetz1/pyloudnorm/blob/v0.2.0/pyloudnorm/meter.py ; https://github.com/csteinmetz1/pyloudnorm/blob/master/pyproject.toml ; EBU LRA 표준 및 테스트 신호: https://tech.ebu.ch/publications/tech3342
- 호환성: Python >=3.9, NumPy/SciPy 의존성, Python 3.11/3.12 지원 CI 및 OS 독립 배포. 프로젝트의 Python >=3.11,<3.13, NumPy/SciPy/soundfile와 메타데이터상 적합. 실제 arm64 및 잠금 버전 조합 실행 미수행.

## 선정 이유 및 적용 방향
음악 생성이나 DAW 확장이 아닌 기존 음량 측정기의 독립적인 개발 전용 검증 후보. 공개 Phase 07의 https://github.com/mlender-ai/local-ai-music-studio/blob/a09256e7147069b3aa106df75eb92570433698b8/engine/daw_workspace/loudness.py 를 읽으면 모노를 동일한 두 채널로 복제하여 K-weighted 에너지를 합산한다. 실제 1채널 측정이 의도라면 동일 신호의 에너지가 두 배가 되므로 이론적으로 약 +3.01 LU 차이가 생길 수 있다(dual-mono 재생 보정이 의도인지 먼저 확인, 실제 측정 아님). 또한 LRA 계산은 -70 LUFS 절대 게이트만 적용한 백분위 차이로, EBU Tech 3342의 절대 게이트 이후 -20 LU 상대 게이트와 최소 10 Hz 측정 조건(현재 0.25초 hop)과 다르다. 이 두 가지는 소스 검토 결과이며 실제 음원 영향은 미측정이다.
공개 Phase 07의 audio_integrity.py는 기존 loudness.measure_loudness를 호출하고 revision_guard.py는 전체 RMS 변화를 평가한다. 기존 엔진을 교체하지 않고 pyloudnorm의 integrated_loudness와 loudness_range로 별도 결과를 산출, 원본과 후보의 청취 비교 시 레벨 차이가 품질 판단을 왜곡하지 않는지 확인한다. 현재 main 및 Phase 07 pyproject.toml과 Phase 07 requirements.lock, 두 Phase 07 테스트 파일 및 기본 브랜치 검색에서 pyloudnorm 직접 사용 확인되지 않음. 기존 세 후보 문서, INDEX 및 candidates 디렉터리와 중복 없음. 전체 브랜치/로컬 설치 여부 미확인.

## 비용·최소 검증·도입 시점
난이도 낮음, 0.5~1일 추정(실제 음악 청취·전체 표준 인증 제외), 라이선스/API/GPU 비용 없음, 로컬 CPU 사용. 다음 음악 품질 회귀 검사 또는 레벨 매칭 청취 비교 준비 시에만 검토한다. DAW UI·새 생성 모델 도입과 무관.
1. 기존 환경을 변경하지 않고 고정 v0.2.0으로 격리된 검증을 구성한다. 44.1/48 kHz 모노와 동일 신호의 dual-mono 및 서로 다른 스테레오 신호, 무음, 저레벨 구간, 길이가 충분한 합성 신호를 비교. 모노 재생 정책과 표준 단일 채널 측정을 구분한다.
2. EBU Tech 3342 공식 테스트 신호의 예상 LRA 및 허용 범위(예: 5단계 test 4의 15 ±1 LU)를 양쪽 구현에서 확인하고, integrated LUFS는 공식 테스트 신호 및 필요 시 기존 FFmpeg ebur128 등 제3 구현과 대조한다. 라이브러리 자체를 무조건 정답으로 취급하지 않는다. 무음/짧은 구간/비정상 입력은 별도 정의하고 NaN/-inf 처리 확인.
3. 사용권 있는 완곡과 수정 후보를 같은 구간에서 비교한다. 청취용 사본에만 동일 목표 LUFS를 위한 gain을 적용하고 clipping/true peak는 기존 측정기로 별도 확인. 원본 PCM 및 승인 마스터 무변경. 자동 마스터링, 음량 목표 강제 또는 자동 음악 품질 승인 금지.
4. 실제 편차와 측정 시간을 기록하고 기존 구현 보완/테스트 전용 유지가 유용할 때만 채택한다. pyloudnorm은 True Peak 검증기, 작곡/편곡 엔진 또는 음악적 완성도 판단기가 아니다. 설치, 실행 및 표준 적합성 검증 미수행.
