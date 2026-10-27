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
  - `docs/로컬모델_진행상황_김승현.pdf`
  - `docs/쉽게보는_진행상황_김승현.pdf`: 용어 없이 전체 흐름을 다시 정리한 요약. 사용자가 진행 상황을 물으면 이 수준으로 설명한다.

## 실행 (루트에서, Windows)
```
python -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt
set PYTHONIOENCODING=utf-8
cd docs\사전테스트\판정파일럿 && ..\..\..\.venv\Scripts\python test_judge.py && ..\..\..\.venv\Scripts\python run_pilot.py ..\..\..\data\raw out --only none
cd src && ..\.venv\Scripts\python test_synthetic.py && ..\.venv\Scripts\python run_virtual.py --cfg prow
```
캐시가 있으면 재채점은 비용 0이다. 기대값은 파일럿 18/20, 개발 문항(178개)은 공개 원본 70/87 · 가상 값변경 78/83 · 가상 값삭제 8/8.

## 평가 규칙 (제안서 피드백 반영, 바꾸지 말 것)
- 개선은 **하나씩** 넣고 매번 개발 문항으로 잰다. 구성 이름에 단계를 쌓는다(`run_virtual.py`의 `ORDER`).
- **홀드아웃은 동결.** 최종 로컬 모델로 한 번만 실행한다. 개발 중에는 `split == "dev"`만 푼다.
- 설정 선택은 최종적으로 로컬 모델로 다시 한다. gpt-4o-mini로 고른 구성은 잠정이다.
- LLM은 행 목록만 뽑고, 행 선택·계산·판정은 코드가 한다. 값이 없을 때의 처리는 `judge.POLICY`를 따른다.
- 가상 부품 혼입률(`leakage.py`)은 원본 값이 섞였는지 행 단위로 비교한다.
- 공용 코드를 고치면 `test_judge.py`와 `test_synthetic.py`, 그리고 파일럿 재채점(18/20 유지)으로 퇴보를 확인한다.
- `prompts.py`의 문장을 바꾸면 캐시가 무효화되어 비용이 든다. 새 문장은 새 구성에서만 켠다.

## 현재 상태 (2026-10-26, 노트북)
- 공개 원본 부품은 12개다: 파일럿 5개(`pilot_data.SPEC`)에 7개(`src/parts.py`의 `NEW`)를 더했다. 정답 값이 적어 둔 PDF 쪽에 실제로 있는지 `test_public_gold_on_page`가 확인한다.
  - 넣지 않은 부품과 이유는 `parts.py` 위쪽 설명에 있다(TLV1117·TLV767·LM2596: 입력 전압·버전 조건을 지금 형식으로 표현할 수 없음).
- 문항은 222개(개발 178 / 홀드아웃 44)다. 부품마다 따로 난수를 써서, 부품을 더해도 다른 부품의 문항은 바뀌지 않는다.
- 채택 구성은 `prow`다. sec(검색어당 3쪽 + 검색어별 추출 + 패키지 열 표시·검증 + 절대 최대 정격 바로잡기)에 근거 확인(`ground_values`)과 행 패키지 복원(`fix_row_packages`)을 더했다.
  - 개발 178문항 중 156개 정답(88%), 혼입률 0.
  - 처음 보는 새 부품 7개에서도 개선 효과가 났다: base 22/45 → sec 34/45.
  - `k4`(검색어당 4쪽)는 공개 원본 +3, 가상 −4라 채택하지 않았다.
- 남은 오답:
  - TPS7A20 드롭아웃 표('DQN, YCJ, YCK packages unless otherwise noted') 추출이 엉망
  - LP2985 드롭아웃 표 쪽(6쪽)이 검색 4위라 빠짐
  - TLV755P 계열 −40~85°C 블록 누락
  - TPS54331 출력 전압 최소를 다른 쪽의 3.3 V로 뽑음

## 로컬 모델 (2026-10-27, 데스크탑 RTX 3060)
- 데스크탑에만 Ollama가 있다. 서버는 `OLLAMA_CONTEXT_LENGTH=8192`로 띄운다(사용자 환경 변수에 저장됨). 기본 4k면 발췌가 말없이 잘린다.
- Python은 3.12다(numpy 2.5.4가 3.12 이상을 요구). 데스크탑에는 `.env`가 없어서 OpenAI 쪽은 캐시로만 돈다. 더미 키를 주면 캐시에 없는 요청은 인증 오류로 멈춘다.
- 모델은 `--llm mini|q7|q14|g12|q3`, 임베딩은 `--emb oa|bge`로 고른다(`run_virtual.py`의 `LLMS`/`EMBS`). 로컬 결과는 `결과_<llm>-<emb>.csv`로 따로 저장된다.
- `mv` 단계(`tables.fix_millivolts`): qwen2.5:14b가 vin·vout을 mV로 적는 오류를 근거와 대조해 고친다. gpt-4o-mini에서는 변화가 없다.
- `ma` 단계(`tables.fix_milliamps`): 단위 없이 iout을 mA로 적은 행(2 A → 2000)을 근거의 모든 숫자와 대조해 A로 되돌린다(1쪽 특징 줄은 열 표시가 없어서). 단위를 'mA'로 적은 행은 `to_base`가 처리하므로 그대로 둔다. TPS7A47 1000은 근거에 1000이 있어서 고치지 않는다(보수적 규칙).
- `dmv` 단계(`tables.fix_dropout_vout`): 드롭아웃 행의 출력 전압 구간(vout_min·vout_max)을 mV로 적은 것(0.6 → 600)을 같은 방식으로 V로 되돌린다. `ma`와 함께 `tables._from_milli`를 쓴다.
- `brd` 단계(`tables.fix_boards`): TLV755P 계열 열 정보 표는 보드 이름(EVM·JEDEC)이 왼쪽 칸 세로 가운데에 있어 텍스트에서 블록 중간 줄에 끼어 나온다. 한 열 정보 절에서 RθJA 줄 수와 보드 이름 수가 같으면 순서대로 짝지어 board를 바로잡는다. HBL795P DYD(JEDEC 값 삭제)도 판정 불가로 돌아왔다.
- 개발 178문항 결과: qwen2.5:14b `prow` 79 → `mv` 120 → `ma` 129 → `dmv` 133 → `brd` **152(85%)**, gpt-4o-mini는 156(네 단계 모두 변화 없음). `brd` 뒤 오답 26개 중 틀린 '적합'은 0개.
  - 남은 오답: 드롭아웃 없음(TPS736·LP2985·TPS7A20·TPS7A16·HL5937), TPS7A47·TPS7A16 iout(1000이 근거에 있음 / 400을 뽑음), 경계 → 부적합 6개.
- 예전 132문항 `sec` 기준 비교: q7 60, g12 54, q3 71(혼입 4건), q14 69. 드롭아웃 블록 누락은 모델 크기로 풀리지 않았다.
- 위 결과의 임베딩은 OpenAI 캐시다(모델 효과만 떼어 보려고).
- 완전 로컬(`--llm q14 --emb bge`, `brd`): **134/178(75%)**(55/87 · 72/83 · 7/8), 틀린 '적합' 5개. OpenAI 임베딩(152)보다 18 낮다.
  - 잃은 22문항 중 16개가 드롭아웃 값 없음(TPS7A20 8, HB7C37 4, HBL735P 4 등). bge 검색이 드롭아웃 표 쪽을 덜 찾는다.
  - 검색 적중(`--retr-only`, 상위 3쪽): 공개 원본 oa 0.92 / bge 0.87, 가상 값변경 0.96 / 0.97, 값삭제 0.98 / 0.91.

## 다음 할 일
1. **로컬 모델 이어서(데스크탑).**
   - (끝남) 형식 오류 바로잡기: iout mA는 `ma`, vdo 조건 칸 vout mV는 `dmv`.
   - (끝남) RθJA 보드 착오(EVM ↔ JEDEC)는 `brd`.
   - 완전 로컬의 검색 손실(드롭아웃 표 쪽)을 줄인다: bge에서 상위 4쪽(`k4`)이나 드롭아웃 검색어 보강을 하나씩 잰다. 그 뒤 반복 측정으로 최종 모델을 고르고 홀드아웃을 1회 실행한다.
2. **새 부품 7개의 가상 부품 만들기**(`virtual_parts.NAMES`/`DELETE`에 추가). 넣으면 문항이 늘어나니 홀드아웃은 데이터 구축이 끝난 뒤 동결한다.
3. **사내 설계 기준서 초안과 사내 기준 문항, 제안서 반영.** 반영할 것은 PDF 단계 가상 부품과 실제 개선 단계다.
