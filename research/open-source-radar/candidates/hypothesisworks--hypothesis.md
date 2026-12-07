# Hypothesis

- 추천일: 2026-12-03
- 상태: ADOPTED
- 공식 README: https://github.com/HypothesisWorks/hypothesis
- 라이선스: MPL-2.0, https://github.com/HypothesisWorks/hypothesis/blob/master/LICENSE.txt
- 버전 및 유지보수: 6.170.27 (2026-11-30), https://pypi.org/project/hypothesis/ ; https://hypothesis.readthedocs.io/en/latest/changelog.html (11월 27~30일 여러 유지보수 릴리스). 개별 최신 커밋 날짜는 미확인.
- 공식 API/소스: https://hypothesis.readthedocs.io/en/latest/reference/strategies.html ; https://github.com/HypothesisWorks/hypothesis/tree/master/hypothesis
- 호환성: Python >=3.11, pytest 및 NumPy 연동 지원. 현재 프로젝트 Python >=3.11,<3.13, pytest/NumPy/soundfile 사용. 실제 arm64 가상환경 설치와 간접 의존성은 미검증.

## 적용 방향
생성 모델을 변경하지 않는 개발 전용 속성 기반 테스트. 2026-12-03 공개 experiment/yue2-native-studio-editing/docs/STATUS.md는 선택 편집의 기존 WAV 회귀 검증 및 protectedPcmExact 통과를 보고하지만 음악 품질은 미승인이다. 실제 공개 engine/yue2_studio/protection.py의 splice_window_preserving_original은 편집 프레임, 길이 변화에 따른 sample shift, 좌우 fade/halo, WAV subtype 및 채널 등 다양한 경계 조합을 처리한다. 고정 WAV 회귀 테스트를 보존하면서 무작위/경계 조합의 작은 합성 PCM fixture로 원본 보존 계약을 별도 검증하는 가치가 있다. 기존 분석 평가 mir_eval과 용도가 다르다. 최신 공개 편집 브랜치 pyproject.toml에 직접 의존성 없음, 기본 브랜치 코드 검색 결과 없음, 연구 인덱스 및 후보 경로 중복 없음. 전체 로컬·개발 브랜치·간접 의존성 및 기존 테스트 전체는 미확인.

## 비용·최소 검증
난이도 낮음~중간, 1~2일 추정. 로컬 CPU/테스트용 디스크만 사용, 별도 모델/API 또는 라이선스 사용료 없음. 테스트 전용 dev 의존성으로 격리하고 배포 런타임에 포함하지 않는다. MPL 적용 파일을 수정·배포할 경우 해당 라이선스 의무 및 고지 검토. GPU 생성은 실행하지 않고 48kHz의 작은 합성 WAV에 대해 1/2채널, PCM16/24/FLOAT, 길이 증가·감소·동일, 시작/끝 경계, halo/fade 길이 및 잘못된 입력(샘플레이트/채널 불일치, 범위 부족)을 생성. 예상 보호 범위와 길이는 구현 내부 보고서와 독립적으로 계산하고 출력 WAV 재독립 판독으로 prefix/suffix PCM 및 원본 SHA-256 불변을 검증. 실패 입력 축소·재현 기록, 실패 시 원본 무변경과 불완전 결과의 미승인 확인. 짧은 실행 예산으로 시작하고 넓은 테스트는 분리. 승인된 기존 음원 회귀와 청취 A/B를 대체하지 않으며 음악적 완성도 개선 또는 결함 발견을 보장하지 않음. 다음 부분 편집 엔진 안정화 시 검토. 설치/실행 미수행.

## 2026-12-08 상태 이력: NOMINATED → ADOPTED (Phase 07 개발 테스트 범위)
- 공개 소스 근거: https://github.com/mlender-ai/local-ai-music-studio/blob/a09256e7147069b3aa106df75eb92570433698b8/tests/test_phase070_gate1_failure_detection.py 와 https://github.com/mlender-ai/local-ai-music-studio/blob/a09256e7147069b3aa106df75eb92570433698b8/tests/test_phase070_production_intelligence.py 에서 given/settings/strategies를 직접 사용한다. 첫 박 어택 90% 이상 보존(20개 예시 설정), 연속 생성 원본 prefix PCM 보존(12개 예시 설정)을 검증한다.
- https://github.com/mlender-ai/local-ai-music-studio/blob/a09256e7147069b3aa106df75eb92570433698b8/docs/production-tests/PHASE_070_MUSIC_QUALITY_RECOVERY.md 및 https://github.com/mlender-ai/local-ai-music-studio/blob/a09256e7147069b3aa106df75eb92570433698b8/docs/STATUS.md 는 전체 22/22 테스트 통과를 보고한다. 개발 단계 채택을 확인했으며 이번 조사에서 실행하지 않았다. 기본 브랜치 병합 및 사용자 청취 승인은 미확인.
- 공식 MPL-2.0 라이선스 및 유지보수 릴리스 재확인: https://github.com/HypothesisWorks/hypothesis/blob/master/LICENSE.txt ; https://github.com/HypothesisWorks/hypothesis/releases (v6.170.32, 2026-12-06 공개). 실제 설치 버전 미확인. Phase 07 pyproject.toml dev 의존성 목록에는 hypothesis가 아직 명시되지 않아 새 환경 재현 가능성은 미검증이다. 추후 테스트 환경 정리 시 버전 명시와 깨끗한 환경에서 재실행을 권장한다. 음악적 완성도를 보장하지 않는다.
