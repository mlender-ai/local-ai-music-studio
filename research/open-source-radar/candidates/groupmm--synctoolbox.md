# Sync Toolbox (synctoolbox)

- 추천일: 2026-12-16
- 상태: NOMINATED
- 공식 GitHub: https://github.com/groupmm/synctoolbox
- 안정 버전: v1.4.2 (2026-05-20), https://github.com/groupmm/synctoolbox/releases/tag/v1.4.2
- PyPI: https://pypi.org/project/synctoolbox/ (동일 버전의 Python 범용 wheel 및 공개 provenance 확인)
- 공식 README: https://github.com/groupmm/synctoolbox/blob/671fd92d5a6266ff2c421e64ac1a3af03c7a0c32/README.md
- 라이선스: MIT (코드, 고지 유지 조건으로 상업 이용 가능), https://github.com/groupmm/synctoolbox/blob/671fd92d5a6266ff2c421e64ac1a3af03c7a0c32/LICENCE
- 모델 가중치: 해당 없음 (신경망 추론이 아닌 DSP/동적 계획법). README에 따르면 예제 음악·데이터는 코드 MIT 적용 대상이 아니므로 재배포/상업 이용을 별도 검토. 실험은 권리 확보한 음원만 사용.
- 유지보수: 2021년 JOSS 논문 및 다수 릴리스, 2026-02-06 v1.4.1, 2026-05-20 v1.4.2, 마지막 확인 커밋 2026-05-28 문서 URL 수정: https://github.com/groupmm/synctoolbox/commit/49b1f128c719883e0b007f5948efde985445199f. 약 6.5개월 신규 커밋 부재, 활발한 일일 유지보수로 간주하지 않음.
- 공식 문서: https://groupmm.github.io/synctoolbox/ ; 연구 논문: https://doi.org/10.21105/joss.03434
- 핵심 구현: https://github.com/groupmm/synctoolbox/blob/671fd92d5a6266ff2c421e64ac1a3af03c7a0c32/synctoolbox/dtw/mrmsdtw.py

## 해결할 문제 및 기존 구현 비교

동일 곡의 두 버전 또는 악보와 렌더링 음원 사이에서 국소적 템포 변화, 루바토, 숨/쉼표 등으로 실제 프레이즈 위치가 달라질 때 정확한 대응 시간을 추정한다. 크로마 및 선택적인 onset 특징을 결합한 다중 해상도·메모리 제한 DTW로 대응 프레임 경로를 계산하며, 수동 기준점도 받을 수 있다. 이미 있는 DSP/생성 엔진을 교체하지 않는다.

공개 개발 스냅샷 bc0d885f86ddc4779e921a555729d1ba3098bd59의 다음 모듈을 읽기 전용으로 확인했다.

- [bar_alignment.py](https://github.com/mlender-ai/local-ai-music-studio/blob/bc0d885f86ddc4779e921a555729d1ba3098bd59/engine/yue2_studio/bar_alignment.py): ABC 시간표, 보컬 에너지, 섹션 가중 FFT 상관, 강건한 직선 회귀, 박자 및 신뢰도 검사. 기존 정렬의 강점을 유지하며 비선형 국소 시간 대응을 독립적으로 비교할 여지가 있다.
- [time_alignment.py](https://github.com/mlender-ai/local-ai-music-studio/blob/bc0d885f86ddc4779e921a555729d1ba3098bd59/engine/production_intelligence/time_alignment.py): Signalsmith Stretch로 실제 길이 보정, ±1% 초기 가드. Sync Toolbox는 보정 자체가 아니라 대응 위치를 제안하므로 역할이 다르다.
- [quality_gate.py](https://github.com/mlender-ai/local-ai-music-studio/blob/bc0d885f86ddc4779e921a555729d1ba3098bd59/engine/continuity/quality_gate.py): 시간상 대응하는 창의 크로마 유사도 등 비교. 위치가 이동한 두 버전을 동일한 시간 창만으로 비교할 경우 발생할 수 있는 오판을 보조 진단한다.
- [revision_guard.py](https://github.com/mlender-ai/local-ai-music-studio/blob/bc0d885f86ddc4779e921a555729d1ba3098bd59/engine/production_intelligence/revision_guard.py): 원본 보존과 개선 여부를 따로 판정. 정렬 경로를 원본 보존 검사의 대체물로 사용하지 않는다.
- [공개 제작 회고](https://github.com/mlender-ai/local-ai-music-studio/blob/6d86e0d2d829714575eb69e984ec178b8055be7b/docs/production-tests/DECEMBER_TABLE_PRODUCTION_REVIEW.md): 수정 위치가 실제 문제보다 뒤에 있었던 과거 사례가 기록됨. 최신 수정에서 같은 문제가 지속된다고 단정하지 않는다.

기존 백로그 6개, 공개 REFERENCE_MODEL_BENCHMARK, 주요 개발 브랜치 의존성/관련 코드, 기본 브랜치 코드 검색에서 중복 등록/도입 근거를 찾지 못했다. 모든 과거 실험 브랜치나 로컬 환경은 미확인.

## 통합 방향 및 환경

입력: 권리 확보한 원본/수정 후보 WAV 또는 악보 기반 특징, 초 단위 수동 앵커, 선택된 목표 구간. 출력: 프레임 대응 경로, 원본 기준/후보 기준 구간 시작·끝(초/샘플), 앵커 잔차와 불확실성 표시. 별도 오프라인 분석 프로세스에서 JSON만 반환하고 기존 BarAlignmentMap/수정 계획의 독립 비교 자료로 활용. 확정 경계나 원본을 자동 변경하지 않는다.

- Python >=3.10,<3.15: 기존 3.11/3.12 범위 포함. CPU 중심 NumPy/Numba/SciPy 구현, GPU·VRAM·API 비용 해당 없음. 범용 Python wheel, 공식 CI 설정은 Ubuntu/Python 3.10~3.14. Apple Silicon 네이티브 실행/성능은 미검증.
- **직접 설치 충돌**: [공식 pyproject](https://github.com/groupmm/synctoolbox/blob/671fd92d5a6266ff2c421e64ac1a3af03c7a0c32/pyproject.toml)는 numpy>=2.0,<2.5 및 numba>=0.63,<0.66을 요구하지만 [프로젝트 lock](https://github.com/mlender-ai/local-ai-music-studio/blob/bc0d885f86ddc4779e921a555729d1ba3098bd59/requirements.lock)은 numpy==2.5.4, numba==0.68.1이다. 본체 lock 변경/다운그레이드 금지. 추후 독립 Python 3.11/3.12 분석 환경에서 해결 가능 여부를 검증하고, 실패하면 후보를 채택하지 않는다. 기존 librosa.sequence.dtw를 동일 데이터로 우선 비교하여 충분하면 추가 의존성 불필요.
- 난이도 중간, 독립 비교 PoC 1~2일 및 호환성/프로세스 연동 0.5~1일 추가 추정. 라이선스/API 비용 0, 로컬 CPU 시간·디스크·간접 의존성 비용 미측정.
- 적용 시점: 현재 음악 품질 검증에서 동일 곡의 여러 테이크 간 수정 위치 오차가 재현되거나 악보-음원 정렬 회귀 평가를 진행할 때. DAW 재개나 엔진 변경의 근거가 아님.

## 최소 검증 (미실행 제안)

1. 동일 원본과 동일 목표 구간 수정 요청으로 기존 bar alignment, librosa DTW, Sync Toolbox를 비교한다. 합성 테스트로 구간별 속도 차이와 중간 쉼을 주입해 정답 앵커를 확보하고, 실제 동일 곡 3쌍(반복 후렴 포함)에 수동 검수 앵커를 표시한다.
2. 성공 기준(초기 제안): 앵커 중앙 절대 오차 50ms 이하, 95백분위 150ms 이하, 기존 대비 위치 오차 감소, 반복 후렴 오매칭 0건. 불확실한 경로/비단조 앵커/악곡 구조가 달라 대응할 수 없는 구간은 자동 편집 금지 및 수동 검토. 이미 기존 방법이 동등하면 추가 의존성을 채택하지 않는다.
3. 분석 결과를 기존 편집기에 전달하는 후속 비교에서 편집 허용 구간 외 샘플 동일(동일 PCM 포맷 기준), 전체 길이·채널·샘플레이트 일치, 보존한 스템 동일, 양쪽 경계 클릭/음색·박자 튐 없음, 사용자가 수정 의도 개선을 청취 승인하는 조건을 모두 만족해야 한다. 정렬이 성공해도 원본 보존/실제 음악 품질은 별도 검사.
4. CPU 실행 시간/최대 RAM/환경 설치 충돌 기록. 로컬 설치·실행·벤치마크·청취는 이번 연구에서 수행하지 않았다.

한계: 다른 편곡·가사·화성의 음악을 잘못 대응시킬 수 있으며, 반복되는 구간은 기준점 없이 모호하다. DTW는 유사한 대응을 강제로 만들 수 있어 경로 자체를 곡의 동일성 증거로 쓰지 않는다. 생성·인페인팅·가창 음소 정렬·실제 오디오 스트레칭 기술이 아니다.
