# mir_eval

- 추천일: 2026-12-01
- 상태: ADOPTED
- 공식 README/라이선스: https://github.com/mir-evaluation/mir_eval (MIT)
- 안정 릴리스: 0.8.2 (2025-02-25), https://pypi.org/project/mir-eval/0.8.2/ ; https://github.com/mir-evaluation/mir_eval/releases
- 최근 유지보수: 2026-11-12 패키징·CI 현대화 및 0.9.0dev 전환 커밋 https://github.com/mir-evaluation/mir_eval/commit/862261303e42a24bb7eec6333df03d7100af5f93 ; 안정 버전 0.8.2를 초기 비교 기준으로 고정하고 dev 사용은 보류.
- 공식 코드/문서: https://github.com/mir-evaluation/mir_eval/blob/main/docs/index.rst ; https://github.com/mir-evaluation/mir_eval/blob/main/mir_eval/beat.py ; https://github.com/mir-evaluation/mir_eval/blob/main/mir_eval/chord.py
- 환경: 0.8.2의 PyPI 순수 Python wheel과 Python 3.11/3.12 classifier, NumPy/SciPy/decorator 의존성. 실제 Apple Silicon venv 및 최신 NumPy/SciPy 조합 테스트는 미수행.

## 적용 방향
기존 음악 분석기나 생성 모델을 교체하지 않고 독립적인 dev-only 정답 평가 레이어를 추가한다. 합성 테스트뿐 아니라 사용권 확보한 실제 음악을 사람이 마디/비트와 코드 구간별로 라벨링하고, 분석 결과를 고정된 정답과 대조한다. beat.f_measure 및 beat.continuity로 과다 비트 검출과 박자 누적 어긋남을 평가하며, chord.weighted_accuracy로 코드가 시간순서 및 지속시간에 맞는지 검사한다. 최신 공개 feat/daw-deep-music-intelligence의 tests/test_phase055_deep_music_intelligence.py를 확인하면 일부 테스트는 정답 비트 주변의 추정 비트 존재 여부를 recall로 검사하며 코드 검사는 검출된 심볼 집합의 포함 여부를 사용한다. 따라서 잘못된 비트가 추가되거나 코드 순서가 달라져도 일부 조건은 통과할 수 있다. 독립 표준 지표로 이러한 구멍을 보완하는 것이 핵심이며 현재 구현이 부정확하다는 실측 결론은 아니다. 공개 main 및 feat/daw-music-continuity, feat/daw-deep-music-intelligence 의존성과 최신 테스트·registry에서 mir_eval 직접 사용은 확인되지 않았고 기본 브랜치 검색 결과 없음. 기존 백로그 중복 없음. 전체 개발 브랜치·로컬 의존성 미확인.

## 비용·최소 검증
난이도 낮음~중간, 기본 평가 어댑터 1~2일 추정(실제 음원 라벨링 시간 별도), API/라이선스 비용 없음. 다음 레퍼런스 분석 및 음악 연속성 청취 평가 전에 권장. 실제 음원 3~5개의 고정 구간에 독립 라벨 작성, 기존 합성 benchmark와 별도로 beat F1(표준 허용오차 명시), beat continuity(CML/AML), 길이 가중 코드 정확도를 계산. 의도적으로 비트 중복/누락, 코드 순서 교란, 타임스탬프 오프셋 fixture를 넣고 점수가 적절히 하락하는지 확인. 자체 19종 코드 표기는 표준 chord label에 매핑하고 미지원 항목을 별도 기록; 동일 음원이나 평가 레이블을 튜닝에 재사용하지 않는다. 이 도구는 원음에서 박자/코드를 추출하지 않으며 작곡, 음질, 청취 연속성 자체를 보장하지 않는다. 청취 승인과 원본 보호 검사는 유지한다. 설치 및 실행 미수행.

## 2026-12-11 — 개발 브랜치 도입 확인 및 화성 평가 보완

- 상태 변경: NOMINATED → ADOPTED (개발 브랜치 코드 통합 확인; 기본 브랜치 병합, 설치 환경 및 실행 재현성은 미확인).
- 근거: 공개 개발 커밋 [14501bd](https://github.com/mlender-ai/local-ai-music-studio/commit/14501bdd903831cd0d539945eeeb4736097bd51d)의 [평가 어댑터](https://github.com/mlender-ai/local-ai-music-studio/blob/14501bdd903831cd0d539945eeeb4736097bd51d/engine/intelligence/mir_eval_validator.py)는 mir_eval을 직접 import하여 beat F1/continuity, chord.evaluate, melody.evaluate를 호출한다. [화성 분석기](https://github.com/mlender-ai/local-ai-music-studio/blob/14501bdd903831cd0d539945eeeb4736097bd51d/engine/production_intelligence/harmonic_context.py#L454)는 해당 어댑터를 실제 호출한다. [통합 테스트](https://github.com/mlender-ai/local-ai-music-studio/blob/14501bdd903831cd0d539945eeeb4736097bd51d/tests/test_phase062_open_source_radar.py)는 하프타임/더블타임, 비트 오프셋, 코드 순서 교란, 멜로디 음정 변경에 대한 비교를 정의한다. 테스트 실행은 이번 검토에서 수행하지 않았다.
- 공식 최신 안정판 재확인: [0.8.2](https://github.com/mir-evaluation/mir_eval/releases/tag/0.8.2), 2025-02-25, [MIT 라이선스](https://github.com/mir-evaluation/mir_eval/blob/0.8.2/LICENSE.txt), [README](https://github.com/mir-evaluation/mir_eval/blob/0.8.2/README.rst). 최근 기본 브랜치 커밋은 [2026-11-12](https://github.com/mir-evaluation/mir_eval/commit/862261303e42a24bb7eec6333df03d7100af5f93), 개발판 0.9.0dev. 안정판 유지 권장. 실제 설치 버전은 미확인이며 개발 브랜치 pyproject.toml에 mir_eval 직접 의존성이 선언되지 않아 깨끗한 환경에서 재현성 검증 필요(Python 3.11/3.12).
- 새로운 적용 사례/한계: 어댑터 to_harte_chord는 slash bass를 파싱하지만 결과에 반영하지 않아 G/B와 G를 동일하게 표현한다. Em(maj7) 등 매핑되지 않은 기호는 N(코드 없음)으로 변환된다. N과 미지원 기호를 구분하지 않으면 평가 점수가 왜곡될 수 있다. 공식 [chord API](https://mir-eval.readthedocs.io/en/latest/api/chord.html)는 bass degree 및 inversion-aware metrics를 제공한다. 이는 코드 정적 검토에 따른 위험이며 실제 음원 오차 측정 결과는 아니다.
- 권장 시점/최소 검증: 다음 화성 품질 검수 개선 시, 승인된 공개 또는 합성 테스트 자료에서 G/B vs G, Em(maj7), 진짜 N, 지원 불가 코드가 각각 분리되는지 확인한다. bass scale degree를 보존하고 inversion-aware 점수와 미지원 커버리지를 별도 출력하며, 지원 불가를 무음/무화성으로 간주하지 않는다. 테스트 환경에서 0.8.2를 고정하고 기존 negative controls를 재실행한 뒤 독립 주석 음원 3~5개로 교차 검증한다. 예상 0.5~1일(라벨링 별도), 외부 API 비용 없음, CPU 기반. 생성 품질 또는 음악적 적합성은 사용자 청취로 별도 판정한다. 본 갱신은 연구 기록만 변경하며 설치/제품 코드/설정 변경은 수행하지 않는다.
