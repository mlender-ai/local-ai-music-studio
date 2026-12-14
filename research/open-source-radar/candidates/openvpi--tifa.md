# TIFA (Token-Imputing Forced Aligner)

- 추천일: 2026-12-15
- 상태: NOMINATED — 비상업적 로컬 연구용 검증 후보. 제품 런타임 또는 상업 이용 추천 아님.
- 공식 README: https://github.com/openvpi/TIFA
- 코드 라이선스: MIT — https://github.com/openvpi/TIFA/blob/main/LICENSE (상업적 코드 사용 가능, 고지 유지).
- 가중치: TIFA-1.0 / TIFA-1.0-ST는 CC BY-NC-SA 4.0 — https://github.com/openvpi/TIFA/releases/tag/v1.0.0 ; 상업 목적 모델 사용은 별도 허가 또는 상업 허용 대체 가중치 확보 전 금지. 공식 릴리스는 모델 파일에 조건이 적용된다고 설명하지만 학습 데이터·사전·입력 및 출력 권리를 일괄 보증하지 않는다. VED 가중치 별도 조건 미확인, 이번 PoC 제외.
- 버전/성숙도: v1.0.0 모델 2026-09-29; 코드 v1.0.1 2026-10-24 (voice event detector, two-pass alignment 추가): https://github.com/openvpi/TIFA/releases/tag/v1.0.1 . 기본 브랜치 최신 확인 커밋 2026-10-24 https://github.com/openvpi/TIFA/commit/7b210ca36ff5a2b79187fb1727af58fc977cc301 . 약 2개월간 추가 커밋 미확인. 초기 1.x 프로젝트로 제한된 비교 실험만 추천.
- 코드: https://github.com/openvpi/TIFA/blob/v1.0.1/infer.py ; https://github.com/openvpi/TIFA/blob/v1.0.1/inference/api.py ; https://github.com/openvpi/TIFA/blob/v1.0.1/requirements.txt ; https://github.com/openvpi/TIFA/blob/v1.0.1/configs/g2p.yaml ; https://github.com/openvpi/TIFA/blob/main/ONNX.md

## 해결할 문제 및 기존 구현 비교
가사 텍스트가 실제 가창의 어느 시간 구간에서 발음되었는지를 검증하고, 특정 가사/프레이즈를 수정할 때 전체 곡을 재생성하지 않도록 사람이 확인할 수 있는 시간 범위를 제시한다. 공개 제작 회고(https://github.com/mlender-ai/local-ai-music-studio/blob/6d86e0d2d829714575eb69e984ec178b8055be7b/docs/production-tests/DECEMBER_TABLE_PRODUCTION_REVIEW.md)는 요청 구간과 실제 수정 구간의 불일치 및 가사 배치 문제를 보고한다. 최신 확인 개발 브랜치(2026-12-14 커밋 https://github.com/mlender-ai/local-ai-music-studio/commit/bc0d885f86ddc4779e921a555729d1ba3098bd59)의 [vocal_intelligence.py](https://github.com/mlender-ai/local-ai-music-studio/blob/bc0d885f86ddc4779e921a555729d1ba3098bd59/engine/production_intelligence/vocal_intelligence.py)는 F0, onset, 휴지, 음색 및 가사 사전 밀도 등을 평가하고, [bar_alignment.py](https://github.com/mlender-ai/local-ai-music-studio/blob/bc0d885f86ddc4779e921a555729d1ba3098bd59/engine/yue2_studio/bar_alignment.py)는 ABC 악보·보컬 RMS·chroma·beat 기반 시간 정렬과 보컬 음표 범위를 제공한다. 다만 이 두 코드에서 실제 가창과 가사 음소를 강제 정렬하는 구현은 확인하지 못했다. pyopenjtalk-plus(기존 NOMINATED)는 생성 전 텍스트 모라 예산, TIFA는 생성 후 음소/단어 타임라인으로 상호 보완한다. Demucs는 분리, Signalsmith Stretch는 시간 변환이며 가사 정렬기가 아니다. main/Phase 07/제작 회고의 pyproject, 회고 requirements.lock, 모델 registry 및 기본 브랜치 TIFA 검색, 백로그 INDEX와 5개 후보 문서/디렉터리에서 TIFA 직접 도입 또는 기존 후보 확인되지 않음. 전체 개발 브랜치/로컬 설치는 미확인.

## 통합 위치/입출력
독립적인 오프라인 post-generation audit로만 검토. 사용권 있는 10–30초 보컬 구간(가능하면 독립 보컬, 분리 보컬이면 잔류 반주/FX 표기)과 해당 가사 txt/lab, 절대 시작시간 및 승인된 마디 지도 입력. TIFA-1.0 일본어/영어/중국어/광둥어 지원(한국어 모델 미지원), TextGrid의 단어/음소 시작·끝 및 정렬 진단을 읽어 절대 시간으로 환산. 실제 음소 타임라인과 예상 프레이즈 범위, 박자·호흡을 대조하고 불확실하면 수정 금지/수동 청취. 강제 정렬은 주어진 가사를 실제로 불렀음을 독립 증명하지 않으므로 누락·다른 가사 검증은 수동 또는 독립 전사로 병행한다. 자동 타임스트레치, 자동 가사 교체, 원본 수정 금지. 승인된 반주와 원본 PCM은 유지한다.

## 환경·비용·도입 시점
- 모델 약 40M 파라미터, 공개 zip TIFA-1.0 약 151 MB(릴리스 API 확인), 최대 문맥 약 1분; 10–30초 단위로 제한. 한국어 제외. Python 3.11/3.12 및 PyTorch 2.10/torchaudio 2.10 환경과 일부 라이브러리 겹치지만 실제 호환성 미검증. 태그 소스가 CPU checkpoint load와 Lightning Trainer 자동 장치 선택을 사용하고 CUDA 강제 지정은 해당 경로에서 확인되지 않는다. CPU/Apple Silicon PyTorch 경로를 격리 실험할 수 있으나 모델의 ARM64/MPS 전 과정, 실제 RAM/VRAM 및 속도는 미확인. ONNX는 호스트 G2P/DP/Viterbi 구현 필요하여 초기에는 보류.
- 난이도 중간, 격리 설치·일본어 사전 및 TextGrid 어댑터 1–2일, 수동 라벨링 0.5–1일 추정. 외부 API 비용 없음, 비상업 사용에 한해 모델 사용료 없음; 로컬 디스크/CPU 시간은 미측정. 신뢰한 배포본·해시 및 torch checkpoint 로딩 안전성 확인 필요. 가중치/사전/의존성 라이선스 확인 후 비상업적 연구에서만 시험. DAW 기능 개발 재개나 모델 설치 명령이 아님.
- 적절한 시점: 다음 일본어/영어 곡의 보컬 특정 구간 수정 검증이 필요할 때, 기존 가창 승인/제품 개발과 분리된 비상업 연구. 상업 이용 계획이 생기면 별도 허가 또는 대체 모델이 확보될 때까지 채택 금지.

## 최소 검증 제안 (미실행)
1. 같은 승인 원본 및 수정 요청을 대상으로 기존 음표/RMS 정렬과 TIFA를 비교. 사용권 확보한 일본어/영어 가창 10개(10–30초, 빠른 후렴, 늘인 모음, 쉼, 누락/교체 가사, 반주 잔류 포함)에 사람이 단어·음소 경계 및 가창 누락을 표시한다. 원본과 동일 가사 및 틀린 가사 negative control을 모두 제공한다.
2. 제안 기준: 단어 경계 중앙 절대 오차 100ms 이하, 90백분위 200ms 이하 및 기존 방식 대비 수정 프레이즈 위치 오류 감소. 잘못된 가사 입력은 자동 합격 금지, 진단이 불충분하면 수동 확인. 실제 음악의 의도된 당김음/레이백·멜리스마는 기계적으로 보정하지 않는다. 박자 위치와 가사 명료도는 사람이 별도 검수한다.
3. 같은 구간 수정 후 허용 편집 창(필요한 연결부 포함)을 사전에 명시, 창 밖 PCM 차이 0 및 전체 샘플 수 동일, 경계 청취 A/B 통과를 별도 검증. 정렬 모델 자체는 음원 생성/수정 또는 원본 보존을 수행하지 않는다.
4. 실제 환경에서 실행시간, 최대 메모리, 사전 설치·오프라인 동작, 실패율을 기록. 정렬 오류가 줄지 않거나 잘못된 가사에도 신뢰할 만한 경고가 없거나 조건 충족이 어렵다면 도입 보류. 실제 설치/실행/청취/성능 측정 및 제품 코드 수정 없음.
