# 사내용 전원 IC 설계 검증 도우미 (부트캠프 2차 개인 프로젝트)

입력(부품·패키지·VIN/VOUT/IOUT/TA)을 받아 데이터시트 값과 사내 기준을 RAG로 찾고 **적합 / 경계 / 부적합 / 판정 불가**를 내는 도구. 보안 때문에 외부 AI를 못 쓰는 기업이 대상이라 최종 모델은 **로컬**(데스크탑 RTX 3060)이고, 노트북의 gpt-4o-mini는 개발용 대역이다. 제출물은 제안서 PDF 하나(`docs/2차_개인프로젝트_제안서_*.pdf`).

## 사용자와 일하는 방식
- 답은 **한국어**로.
- API 키는 절대 출력·표시하지 않는다. `.env` 내용도 보여주지 않는다. 키는 `llm_cache.api_key()`가 찾는다(환경 변수 → 루트 `.env` → `C:\Project\.env`).
- API를 부르는 실행은 끝에 새 호출 수와 예상 비용을 보고한다. 같은 요청은 SQLite 캐시를 다시 써서 비용 0.
- 사용자가 PDF 문서를 요청하면 `docs/build/`에 reportlab 빌드 스크립트(맑은 고딕, 기존 스크립트 양식)를 만들고, 쪽마다 렌더링해 확인한 뒤 알린다.

## 구조
- 판정 엔진과 공용 모듈: `docs/사전테스트/판정파일럿/`
  - `judge.py`: 행 목록 → 행 선택 → 판정
  - `tables.py`: 표 열 표시, 바로잡기 함수들
  - `retrieval.py`, `prompts.py`, `llm_cache.py`
  - 같은 폴더의 `run_pilot.py`는 파일럿 10문항용이다.
- `src/`: 본 평가 코드. 판정파일럿 폴더를 `sys.path`로 불러 쓴다.
  - `virtual_parts.py` → `make_questions.py` → `run_virtual.py`
  - `leakage.py`
- `data/raw`: 원본 PDF
- `data/synthetic`: 가상 부품 PDF와 정답
- `data/questions.json`: 문항
- `out/virtual_run/`: 결과와 캐시
- 상세 경과는 사람용 PDF에 있다. 이유나 결정 배경이 필요할 때 읽는다.
  - `docs/판정파일럿_개선과정_김승현.pdf`
  - `docs/가상부품_평가셋_진행상황_김승현.pdf`

## 실행 (루트에서, Windows)
```
python -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt
set PYTHONIOENCODING=utf-8
cd docs\사전테스트\판정파일럿 && ..\..\..\.venv\Scripts\python test_judge.py && ..\..\..\.venv\Scripts\python run_pilot.py ..\..\..\data\raw out --only none
cd src && ..\.venv\Scripts\python test_synthetic.py && ..\.venv\Scripts\python run_virtual.py --cfg sec
```
캐시가 있으면 재채점은 비용 0이다. 기대값은 파일럿 18/20, 개발 문항(132개)은 공개 원본 39/41 · 가상 값변경 79/83 · 가상 값삭제 8/8.

## 평가 규칙 (제안서 피드백 반영, 바꾸지 말 것)
- 개선은 **하나씩** 넣고 매번 개발 문항으로 잰다. 구성 이름에 단계를 쌓는다(`run_virtual.py`의 `ORDER`).
- **홀드아웃은 동결.** 최종 로컬 모델로 한 번만 실행한다. 개발 중에는 `split == "dev"`만 푼다.
- 설정 선택은 최종적으로 로컬 모델로 다시 한다. gpt-4o-mini로 고른 구성은 잠정이다.
- LLM은 행 목록만 뽑고, 행 선택·계산·판정은 코드가 한다. 값이 없을 때의 처리는 `judge.POLICY`를 따른다.
- 가상 부품 혼입률(`leakage.py`)은 원본 값이 섞였는지 행 단위로 비교한다.
- 공용 코드를 고치면 `test_judge.py`와 `test_synthetic.py`, 그리고 파일럿 재채점(18/20 유지)으로 퇴보를 확인한다.
- `prompts.py`의 문장을 바꾸면 캐시가 무효화되어 비용이 든다. 새 문장은 새 구성에서만 켠다.

## 현재 상태 (2026-10-26, 노트북)
- 채택 구성은 `sec`(검색어당 3쪽 + 검색어별 추출 + 패키지 열 표시·검증 + 절대 최대 정격 바로잡기)다. 개발 132문항 중 126개 정답(95%), 혼입률 0.
- 홀드아웃 34문항은 종류 × 정답 판정 묶음별로 뗐다(`make_questions.split`). 진행상황 PDF의 140/26 분할은 그 이전 기록이다.
- 남은 오답:
  - TLV755P 계열 드롭아웃 표에서 −40~85°C 블록 누락
  - TPS56x200 출력 전압을 응용 예제 표에서 뽑음

## 다음 할 일
1. **데스크탑 로컬 모델.**
   - NVIDIA 드라이버를 맞추고 Ollama를 설치한다.
   - 7B~14B 4비트 모델과 로컬 임베딩(bge-m3 등)을 받는다.
   - `run_virtual.py`의 `MODEL`/`EMB` 호출을 로컬로 바꾸는 구성을 추가해 잰다. 드롭아웃 블록 누락이 모델 크기로 풀리는지도 확인한다.
2. **공개 원본 부품을 5개에서 약 12개로 늘린다.**
   - 정답 행 목록을 PDF와 대조해 `pilot_data.SPEC` 형식으로 작성한다.
   - `virtual_parts.NAMES`/`DELETE`에도 추가한다.
3. **사내 설계 기준서 초안과 사내 기준 문항, 제안서 반영.** 반영할 것은 PDF 단계 가상 부품과 실제 개선 단계다.
