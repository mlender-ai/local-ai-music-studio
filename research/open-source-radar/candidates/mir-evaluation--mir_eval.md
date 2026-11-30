# mir_eval

- 추천일: 2026-12-01
- 상태: NOMINATED
- 공식 README/라이선스: https://github.com/mir-evaluation/mir_eval (MIT)
- 안정 릴리스: 0.8.2 (2025-02-25), https://pypi.org/project/mir-eval/0.8.2/ ; https://github.com/mir-evaluation/mir_eval/releases
- 최근 유지보수: 2026-11-12 패키징·CI 현대화 및 0.9.0dev 전환 커밋 https://github.com/mir-evaluation/mir_eval/commit/862261303e42a24bb7eec6333df03d7100af5f93 ; 안정 버전 0.8.2를 초기 비교 기준으로 고정하고 dev 사용은 보류.
- 공식 코드/문서: https://github.com/mir-evaluation/mir_eval/blob/main/docs/index.rst ; https://github.com/mir-evaluation/mir_eval/blob/main/mir_eval/beat.py ; https://github.com/mir-evaluation/mir_eval/blob/main/mir_eval/chord.py
- 환경: 0.8.2의 PyPI 순수 Python wheel과 Python 3.11/3.12 classifier, NumPy/SciPy/decorator 의존성. 실제 Apple Silicon venv 및 최신 NumPy/SciPy 조합 테스트는 미수행.

## 적용 방향
기존 음악 분석기나 생성 모델을 교체하지 않고 독립적인 dev-only 정답 평가 레이어를 추가한다. 합성 테스트뿐 아니라 사용권 확보한 실제 음악을 사람이 마디/비트와 코드 구간별로 라벨링하고, 분석 결과를 고정된 정답과 대조한다. beat.f_measure 및 beat.continuity로 과다 비트 검출과 박자 누적 어긋남을 평가하며, chord.weighted_accuracy로 코드가 시간순서 및 지속시간에 맞는지 검사한다. 최신 공개 feat/daw-deep-music-intelligence의 tests/test_phase055_deep_music_intelligence.py를 확인하면 일부 테스트는 정답 비트 주변의 추정 비트 존재 여부를 recall로 검사하며 코드 검사는 검출된 심볼 집합의 포함 여부를 사용한다. 따라서 잘못된 비트가 추가되거나 코드 순서가 달라져도 일부 조건은 통과할 수 있다. 독립 표준 지표로 이러한 구멍을 보완하는 것이 핵심이며 현재 구현이 부정확하다는 실측 결론은 아니다. 공개 main 및 feat/daw-music-continuity, feat/daw-deep-music-intelligence 의존성과 최신 테스트·registry에서 mir_eval 직접 사용은 확인되지 않았고 기본 브랜치 검색 결과 없음. 기존 백로그 중복 없음. 전체 개발 브랜치·로컬 의존성 미확인.

## 비용·최소 검증
난이도 낮음~중간, 기본 평가 어댑터 1~2일 추정(실제 음원 라벨링 시간 별도), API/라이선스 비용 없음. 다음 레퍼런스 분석 및 음악 연속성 청취 평가 전에 권장. 실제 음원 3~5개의 고정 구간에 독립 라벨 작성, 기존 합성 benchmark와 별도로 beat F1(표준 허용오차 명시), beat continuity(CML/AML), 길이 가중 코드 정확도를 계산. 의도적으로 비트 중복/누락, 코드 순서 교란, 타임스탬프 오프셋 fixture를 넣고 점수가 적절히 하락하는지 확인. 자체 19종 코드 표기는 표준 chord label에 매핑하고 미지원 항목을 별도 기록; 동일 음원이나 평가 레이블을 튜닝에 재사용하지 않는다. 이 도구는 원음에서 박자/코드를 추출하지 않으며 작곡, 음질, 청취 연속성 자체를 보장하지 않는다. 청취 승인과 원본 보호 검사는 유지한다. 설치 및 실행 미수행.
