# 사내용 전원 IC 설계 검증 도우미

> 부트캠프 2차 개인 프로젝트

전원 IC(LDO, 벅 컨버터)를 주어진 조건에서 써도 되는지 데이터시트를 근거로 판정하는 도구입니다.

```
입력:  TPS7A20(DBV 패키지)로 입력 3.6 V를 출력 3.3 V로, 250 mA, 주변 온도 60°C에서 써도 되나요?
출력:  적합 / 경계 / 부적합 / 판정 불가 + 실패 항목(드롭아웃·열·최소 on-time 등) + 계산값 + 근거 쪽
```

보안 때문에 웹 검색이나 외부 AI를 쓸 수 없는 기업을 가정합니다. 그래서 최종 모델은 **로컬 모델**(Ollama, RTX 3060)이고, 노트북 개발 중에는 gpt-4o-mini를 대역으로 썼습니다.

## 핵심 설계
1. **RAG로 근거 쪽 찾기**: 부품 데이터시트 안에서 벡터 검색, BM25, 사양 표가 있는 쪽 가산을 섞어(RRF) 판정에 필요한 쪽을 찾습니다.
2. **LLM은 표의 행만 옮깁니다.** 드롭아웃 표처럼 조건(패키지·전류·출력 전압 구간·온도)마다 값이 다른 표를 조건과 함께 **행 목록**으로 뽑게 합니다. 어느 행을 쓸지 고르지는 않습니다.
3. **판정은 코드가 합니다.** 행 선택(계산한 접합 온도로 온도 행 고르기 등), 계산, 판정은 판정 엔진(`judge.py`)이 맡습니다. 조건에 맞는 행이 여럿이면 가장 보수적인 값을 씁니다.
4. **값이 없으면 추정하지 않습니다.** 필요한 값이 근거에 없으면 "판정 불가"를 냅니다(값이 없을 때의 처리 규칙 `judge.POLICY`).
5. **LLM 출력을 코드로 검증·보정합니다.**
   - 표 숫자에 열 표시(`250[MAX]`, `193.4[DBV]`)를 붙여 줍니다.
   - LLM이 칸이나 단위를 잘못 적으면 근거와 대조해 바로잡습니다.
   - 근거에 없는 값은 지웁니다.

## 평가 방법
- **공개 데이터시트 12개**(LDO 7, 벅 5): 정답 행 목록을 PDF 원문과 대조해 작성했습니다(`src/parts.py`). 테스트가 정답 값이 적어 둔 쪽에 실제로 있는지 확인합니다.
- **가상 부품 15개**: 공개 데이터시트 PDF에서 부품 번호와 판정 값(RθJA, 드롭아웃, on-time, 주파수 등)을 바꾼 사본입니다(`src/virtual_parts.py`).
  - 모델이 기억으로는 풀 수 없는, 사내 문서 상황을 재현합니다.
  - 일부는 값을 지워 정답이 "판정 불가"가 되도록 만들었습니다.
- **문항 222개**: 판정 엔진이 정답을 계산하는 자동 생성 문항입니다(`src/make_questions.py`).
  - 개발 178 / 홀드아웃 44로 나누고, 홀드아웃은 최종 모델로 한 번만 실행합니다.
  - 부품·패키지당 4문항 이하로 제한합니다.
  - 경계 문항은 경계 구간 한가운데에 두고, 판정 기준선 ±2% 안의 조건은 뺍니다.
- **원본 값 혼입률**: 가상 부품에서 바꾸기 전 공개 값이 답에 섞인 비율입니다(`src/leakage.py`).
- 개선은 **한 번에 하나씩** 넣고 매번 개발 문항으로 잽니다.

## 현재 결과 (개발 178문항)

| 추출 모델 | 구성 | 판정 정확도 | 원본 값 혼입률 |
|---|---|---|---|
| gpt-4o-mini (개발용 대역) | prow | 156 / 178 (88%) | 0 |
| qwen2.5:14b (로컬) | brd | 152 / 178 (85%) | 0 |

- 로컬 모델의 오답 26개 중 "부적합을 적합으로" 잘못 판정한 경우는 없습니다. 오답은 대부분 "판정 불가"이거나 더 보수적인 쪽입니다.
- 임베딩은 아직 OpenAI(캐시)입니다. 로컬 임베딩(bge-m3)으로 바꾼 완전 로컬 측정과 홀드아웃 실행이 남았습니다.
- 개선 단계별 경과와 결정 이유는 `docs/`의 진행상황 PDF에 있습니다.

## 폴더 구조
```
docs/사전테스트/판정파일럿/   판정 엔진과 공용 모듈
  judge.py        행 목록 → 행 선택 → 계산·판정, 값이 없을 때의 처리, 값 상식 검사
  tables.py       표 열 표시, 바로잡기·검증 함수 (열·단위·패키지·절·보드·근거 확인)
  retrieval.py    쪽 검색 (벡터, BM25, 하이브리드 RRF, 사양 표 쪽 가산)
  prompts.py      행 목록 추출 지시문
  llm_cache.py    API 응답 캐시(SQLite), 토큰·비용 기록, API 키 찾기
  run_pilot.py    파일럿 10문항 실행
src/
  parts.py          공개 원본 12개 정답 행 목록
  virtual_parts.py  가상 부품 PDF와 정답 생성, PDF 검사
  make_questions.py 판정 문항 생성, 홀드아웃 분리
  run_virtual.py    색인 → 검색 → 추출 → 판정 → 채점 (구성·모델·임베딩 선택)
  leakage.py        원본 값 혼입률
data/
  raw/              공개 데이터시트 PDF
  synthetic/        가상 부품 PDF와 정답(virtual_specs.json)
  questions.json    문항
out/virtual_run/    결과 CSV, 추출 JSON, API 캐시
docs/               제안서와 진행상황 PDF, docs/build/에 PDF 빌드 스크립트
```

## 실행 (Windows)
```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
```
- Python은 3.12 이상이 필요합니다(numpy 2.5.4).
- `.env`에 `OPENAI_API_KEY`를 넣습니다. `.env`는 Git에 올라가지 않습니다. API 캐시에 있는 요청은 키 없이도 다시 채점됩니다.

**테스트**
```
set PYTHONIOENCODING=utf-8
cd docs\사전테스트\판정파일럿 && ..\..\..\.venv\Scripts\python test_judge.py
cd src && ..\.venv\Scripts\python test_synthetic.py
```

**평가 실행** (`src`에서)
```
..\.venv\Scripts\python run_virtual.py --cfg prow                    # gpt-4o-mini
..\.venv\Scripts\python run_virtual.py --cfg brd --llm q14           # 로컬 qwen2.5:14b
..\.venv\Scripts\python run_virtual.py --retr-only                   # 검색만 채점 (LLM 없음)
```
- `--cfg`: 개선 단계를 고릅니다(base → … → prow → mv → ma → dmv → brd). 각 단계 설명은 `run_virtual.py` 맨 위에 있습니다.
- `--llm`: `mini`(gpt-4o-mini), `q7`(qwen2.5:7b), `q14`(qwen2.5:14b), `g12`(gemma3:12b), `q3`(qwen3:14b) 중에서 고릅니다.
- `--emb`: `oa`(OpenAI) 또는 `bge`(bge-m3 로컬)입니다.
- 로컬 모델은 Ollama(`http://localhost:11434`)를 씁니다. 발췌가 잘리지 않도록 서버를 `OLLAMA_CONTEXT_LENGTH=8192`로 띄웁니다.

**가상 부품과 문항 다시 만들기** (`src`에서)
```
..\.venv\Scripts\python virtual_parts.py
..\.venv\Scripts\python make_questions.py
```

## 남은 일
- 로컬 임베딩(bge-m3)으로 완전 로컬 측정, 반복 측정으로 최종 모델 선택, 홀드아웃 1회 실행
- 새 공개 부품 7개의 가상 부품 만들기
- 사내 설계 기준서(가상 회사)와 사내 기준 판정 문항
- 정답 형식 확장: 입력 전압 구간이나 출력 전압 버전에 따라 사양이 바뀌는 부품(TLV767, TLV1117 등)

## 데이터 출처
`data/raw/`의 데이터시트는 Texas Instruments가 공개한 문서이며, 평가 목적으로만 씁니다. `data/synthetic/`의 가상 부품은 이 문서에서 부품 번호와 값을 바꾼 것으로, 실제 제품 사양이 아닙니다.
