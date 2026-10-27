"""가상 부품을 원본과 같은 색인에 넣고 개발용 문항을 풀어 채점한다 (개선은 구성 이름으로 하나씩 켬)

사용: python run_virtual.py [--cfg 구성1,구성2] [--scope doc,all] [--retr-only]
  색인: 원본 데이터시트 5개 + 가상 부품 15개 (data/raw, data/synthetic)
  검색 범위
    doc : 질문 속 부품의 문서 안에서만 찾음(파일럿과 같음). 원래 값이 나오면 모델의 기억에서 온 것
    all : 색인 전체에서 찾음. 원본 문서 쪽이 검색될 수 있어 '기억 + 원본 검색' 혼입을 함께 잼
  홀드아웃 문항은 쓰지 않음(최종 로컬 모델로 한 번만 실행)
  API 응답은 out/virtual_run/api_cache.sqlite에 캐시(파일럿 캐시를 복사해 원본 문서 임베딩·추출을 다시 씀)

구성 (앞 구성에 하나씩 더함)
  base      파일럿 채택 구성 R-row-tbl-bmt-chk-fix-mini: hybrid-tbl 검색어 3개 × 상위 2쪽, 한 번에 모든 파라미터 추출
  k3        + 검색어마다 상위 3쪽
  grp       + 검색어별로 따로 추출: 그 검색어로 찾은 쪽에서 그 검색어의 파라미터만 뽑음(큰 표를 끝까지 뽑게)
  pkg       + 열 정보 표의 숫자에 패키지 열 표시(193.4[DBV]), 코드가 rtheta_ja 행의 패키지를 그 표시대로 바로잡음
            (RθJA 줄이 하나뿐인 표는 빠진 패키지 행도 채움)
  sec       + 범위 값이 절대 최대 정격 절에서만 나오면 권장 동작 조건 값으로 바꿈(tables.fix_sections, 코드만)
  gnd       + 근거 확인: 뽑은 값이 근거 텍스트에 숫자로 없으면 지움(tables.ground_values, 코드만)
  prow      + 행 패키지 복원: 값이 있는 표 줄의 'XXX package'를 패키지 없는 행에 채움(tables.fix_row_packages, 코드만)
  mv        + vin·vout을 mV로 적은 행을 근거와 대조해 V로 되돌림(tables.fix_millivolts, 코드만. qwen2.5:14b 오류)
  ma        + iout을 mA로 적은 행을 근거와 대조해 A로 되돌림(tables.fix_milliamps, 코드만. qwen2.5:14b 오류)
  dmv       + 드롭아웃 행의 출력 전압 구간을 mV로 적은 것을 근거와 대조해 V로 되돌림(tables.fix_dropout_vout, 코드만)
  brd       + RθJA 행의 보드(EVM·JEDEC)를 열 정보 표의 보드 이름 순서대로 바로잡음(tables.fix_boards, 코드만)
  k4        + 검색어마다 상위 4쪽 (LP2985 드롭아웃 표 쪽이 4위)
  tmp       + ta·tj 값이 근거의 표 칸(열 표시 숫자)에 없으면 버림(tables.drop_untagged_temps, 코드만. k4로 끌려온 응용 예시 문장)
  vio       + 드롭아웃 행의 조건 전류가 근거의 전류 표기에 없으면 버림(tables.ground_dropout_current, 코드만. LP2985 GND 전류 표)
  lim       + iout 값이 근거에서 'current limit' 줄에만 나오면 버림(tables.drop_current_limit, 코드만. TPS62130 4.9 A)
  vtg       + 드롭아웃 typ·max가 표 칸(열 표시 숫자)에 없으면 버림(tables.drop_untagged_dropout, 코드만. 지운 표에 값을 지어냄)
  abs       + 범위 값이 절대 최대 정격 절에만 나오면 행을 버림(tables.drop_abs_only, 코드만)
  vu        + 추출을 {값, 단위}로: 단위는 JSON 스키마 허용 목록, 배율은 근거 대조 ×1000/÷1000 규칙 하나(tables.fix_scale),
            변환은 코드. mv·ma·dmv 대신 씀(prompts.EXTRACT_VU라 새 캐시)
  vu2       + vdo 조건 칸을 {value, unit} 객체 대신 숫자 칸 + 단위 칸(iout_unit, vout_unit)으로(qwen2.5:14b가 객체를 null로 둠)
  vdo       (채택 안 함, 맨 뒤) + 드롭아웃을 뽑는 호출에 '온도 범위별 블록을 모두 뽑으라'는 문장(VDO_NOTE)
--retr-only: LLM 없이 검색만 채점(정답 행의 쪽이 검색된 쪽에 들어 있는 비율)
모델 (구성 단계와 따로 하나씩 바꿈)
  --llm mini|q7|q14|g12|q3  추출 모델. mini = gpt-4o-mini(개발용 대역), 나머지는 Ollama 로컬 모델(LLMS)
  --emb oa|bge           임베딩. oa = text-embedding-3-small(캐시), bge = Ollama bge-m3
  로컬 모델은 http://localhost:11434 의 Ollama를 씀. 컨텍스트가 짧으면 발췌가 조용히 잘리므로
  Ollama 서버를 OLLAMA_CONTEXT_LENGTH=8192 로 띄우고, 호출당 최대 입력+출력 토큰을 함께 보고함
출력: out/virtual_run/결과.csv, 추출.json(로컬 모델은 결과_q14-oa.csv처럼 모델 이름을 붙임), 화면에 구성·종류별 판정 정확도·행 목록 정확도·원본 값 혼입률
"""
import csv
import json
import shutil
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pymupdf
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "docs" / "사전테스트" / "판정파일럿"
sys.path.insert(0, str(PILOT))
from judge import PARAMS, RULES, as_rows, judge  # noqa: E402
from llm_cache import Cache, api_key, cost  # noqa: E402
from pilot_data import FIELD_QUERIES  # noqa: E402
from prompts import EXTRACT, EXTRACT_VU, EXTRACT_VU2, PKG_NOTE, TAG_NOTE, VDO_NOTE  # noqa: E402
from retrieval import Retriever  # noqa: E402
from row_match import score  # noqa: E402
from tables import (annotate_page, nest_vu2, drop_abs_only, drop_current_limit, drop_untagged_dropout, fix_scale, flatten_vu, vu_schema, drop_untagged_temps, fix_boards, fix_columns, fix_dropout_vout, fix_milliamps, fix_millivolts, fix_packages, fix_row_packages, fix_sections, ground_dropout_current, ground_values,  # noqa: E402
                    has_spec_table)  # noqa: E402

from leakage import mixing  # noqa: E402
from make_questions import load_parts  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ARG = lambda name, default: sys.argv[sys.argv.index(name) + 1].split(",") if name in sys.argv else default  # noqa: E731
CFGS = ARG("--cfg", ["base", "k3", "grp", "pkg", "sec", "gnd", "prow", "mv", "ma", "dmv", "brd", "k4", "tmp", "vio", "lim", "vtg", "abs", "vu", "vu2"])
SCOPES = ARG("--scope", ["doc"])
# 반복 측정: --rep N이면 캐시 열쇠에 회차를 넣어 새로 호출(기록은 남아 다시 채점 가능), --temp는 샘플링 온도(기본 0)
REP, TEMP = int(ARG("--rep", ["0"])[0]), float(ARG("--temp", ["0"])[0])
ORDER = ["base", "k3", "grp", "pkg", "sec", "gnd", "prow", "mv", "ma", "dmv", "brd", "k4", "tmp", "vio", "lim", "vtg", "abs", "vu", "vu2", "vdo"]
OUT = ROOT / "out" / "virtual_run"
OUT.mkdir(parents=True, exist_ok=True)
if not (OUT / "api_cache.sqlite").exists():
    shutil.copy(PILOT / "out" / "api_cache.sqlite", OUT / "api_cache.sqlite")
CACHE = Cache(OUT / "api_cache.sqlite")
# 이름 → (모델, 로컬 여부[, 추가 요청 옵션]). qwen3는 생각 단계를 끔(켜면 호출마다 수백 토큰을 더 씀)
LLMS = {"mini": ("gpt-4o-mini", False), "q7": ("qwen2.5:7b", True), "q14": ("qwen2.5:14b", True),
        "g12": ("gemma3:12b", True), "q3": ("qwen3:14b", True, {"reasoning_effort": "none"})}
EMBS = {"oa": ("text-embedding-3-small", False), "bge": ("bge-m3", True)}
LLM_NAME, EMB_NAME = ARG("--llm", ["mini"])[0], ARG("--emb", ["oa"])[0]
(MODEL, llm_local, *LLM_OPTS), (EMB, emb_local) = LLMS[LLM_NAME], EMBS[EMB_NAME]
LLM_OPTS = LLM_OPTS[0] if LLM_OPTS else {}
NUM_CTX = 8192   # Ollama 서버의 OLLAMA_CONTEXT_LENGTH. 호출당 최대 4.8k 토큰. 12288이면 14B가 49층 중 47층만 GPU에 올라감
# Ollama는 요청을 하나씩 처리해서, 동시에 보낸 8개 중 뒤쪽은 앞의 긴 응답을 기다림 → 기본 대기 한도(10분)를 넘기지 않게 1시간
local = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama", timeout=3600) if llm_local or emb_local else None
remote = None if llm_local and emb_local else OpenAI(api_key=api_key())
client, emb_client = (local if llm_local else remote), (local if emb_local else remote)
emb_tokens = 0

PARTS = load_parts()
QS = [q for q in json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8")) if q["split"] == "dev"]
# 검색어(FIELD_QUERIES 순서)별로 찾는 파라미터
GROUPS = {"LDO": [["vin", "vout", "iout", "ta", "tj"], ["package_names", "rtheta_ja"], ["vdo"]],
          "벅": [["vin", "ta"], ["vout", "iout", "fsw"], ["ton_min", "fsw", "dmax"]]}
# 문서 → 발췌 머리말에 쓰는 이름 (원본 TPS56x200 문서는 부품 둘)
DOC_NAME = {"tps563200": "TPS56x200"}
for name, p in PARTS.items():
    DOC_NAME.setdefault(p["doc"], name)
DOC_PATH = {d: (ROOT / "data" / ("raw" if (ROOT / "data" / "raw" / f"{d}.pdf").exists() else "synthetic") / f"{d}.pdf")
            for d in DOC_NAME}


def on(cfg, step):
    return ORDER.index(cfg) >= ORDER.index(step)


# ── 색인 ────────────────────────────────────────────
pages, table_pages = [], set()
tagged = {False: {}, True: {}}   # 패키지 열 표시 여부 → (doc, page) → 열 표시 텍스트
for doc in sorted(DOC_NAME):
    for i, p in enumerate(pymupdf.open(DOC_PATH[doc])):
        pages.append((doc, i + 1, p.get_text()))
        tagged[False][(doc, i + 1)] = annotate_page(p, packages=False)
        tagged[True][(doc, i + 1)] = annotate_page(p, packages=True)
        if has_spec_table(p):
            table_pages.add((doc, i + 1))
vecs, t = CACHE.embed(emb_client, EMB, [x[:8000] or " " for _, _, x in pages])
emb_tokens += t
vecs = np.asarray(vecs, dtype=np.float32)
vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)


def embed_queries(qs):
    global emb_tokens
    v, t = CACHE.embed(emb_client, EMB, qs)
    emb_tokens += t
    return v


R_DOC = Retriever(pages, vecs, embed_queries, table_pages)
# 전체 색인: 모든 쪽을 한 문서 'ALL'로 보고 쪽 번호 대신 전체 순번을 씀
R_ALL = Retriever([("ALL", i, x) for i, (_, _, x) in enumerate(pages)], vecs, embed_queries,
                  {("ALL", i) for i, (d, p, _) in enumerate(pages) if (d, p) in table_pages})


def retrieve(part, pkg, scope, k):
    """검색어별 [(문서, 쪽)] — hybrid-tbl"""
    qs = [q.format(p=part, pkg=pkg) for q in FIELD_QUERIES[PARTS[part]["type"]]]
    if scope == "doc":
        doc = PARTS[part]["doc"]
        return [[(doc, p) for p in top] for top in R_DOC.search(doc, qs, "hybrid-tbl", k)]
    return [[pages[i][:2] for i in top] for top in R_ALL.search("ALL", qs, "hybrid-tbl", k)]


def page_recall(part, tops):
    """정답 행 중 근거 쪽이 검색된 비율 (검색어별: 그 검색어의 파라미터 행이 그 검색어로 찾은 쪽에 있는지)"""
    p = PARTS[part]
    hit = n = 0
    for params, top in zip(GROUPS[p["type"]], tops):
        got = {pg for d, pg in top if d == p["doc"]}
        for k in params:
            for r in as_rows(p["rows"].get(k)):
                n += 1
                hit += r["page"] in got
    return hit, n


def chat_json(system, user, schema=None):
    fmt = {"type": "json_schema", "json_schema": {"name": "rows", "schema": schema}} if schema else {"type": "json_object"}
    extra = {"seed": REP} if TEMP else {}   # 온도를 올린 반복은 회차마다 다른 씨앗
    # 온도 0은 정수로(예전 캐시 열쇠가 temperature=0이라 0.0이면 모두 다시 호출됨)
    text, use = CACHE.chat(client, rep=REP, model=MODEL, temperature=TEMP or 0, response_format=fmt,
                           messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                           **LLM_OPTS, **extra)
    try:
        out = json.loads(text)
    except json.JSONDecodeError:
        out = {}
    return (out if isinstance(out, dict) else {}), use


def extract(cfg, part, tops):
    """[(추출 행 목록, 사용량)]을 합쳐 (행 목록, 바로잡은 내역, 사용량 목록)"""
    pk = on(cfg, "pkg")
    typ = PARTS[part]["type"]

    def ctx_of(got):
        return "\n\n".join(f"[{DOC_NAME[d]} datasheet, page {p}]\n{tagged[pk][(d, p)]}" for d, p in got)

    if on(cfg, "grp"):
        calls = [(params, sorted(set(top))) for params, top in zip(GROUPS[typ], tops)]
    else:
        calls = [(PARAMS[typ], sorted({x for top in tops for x in top}))]
    spec, fixes, uses = {}, [], []
    for params, got in calls:
        ctx = ctx_of(got)
        # 패키지 문장은 열 정보 표를 뽑는 호출에만 (다른 호출의 지시문까지 바꾸면 드롭아웃 추출이 흔들림)
        note = TAG_NOTE + (PKG_NOTE if pk and "rtheta_ja" in params else "")
        note += VDO_NOTE if on(cfg, "vdo") and "vdo" in params else ""
        user = f"Part: {part}. Parameters: {', '.join(params)}"
        f = []
        if on(cfg, "vu"):   # {값, 단위}: 단위는 스키마 허용 목록, 배율은 규칙 하나(fix_scale), 변환은 코드
            flat = on(cfg, "vu2")
            s, use = chat_json((EXTRACT_VU2 if flat else EXTRACT_VU) + note + "\n\n" + ctx, user, vu_schema(params, flat))
            s = nest_vu2(s) if flat else s
            s, f = fix_scale(s, ctx)
            s = flatten_vu(s)
        else:
            s, use = chat_json(EXTRACT + note + "\n\n" + ctx, user)
            if on(cfg, "mv"):   # fix_columns가 값을 근거에서 찾으므로 단위부터 되돌림
                s, f = fix_millivolts(s, ctx)
            if on(cfg, "ma"):
                s, g = fix_milliamps(s, ctx)
                f += g
            if on(cfg, "dmv"):
                s, g = fix_dropout_vout(s, ctx)
                f += g
        uses.append(use)
        s, g = fix_columns(s, ctx)
        f += g
        if pk:
            s, g = fix_packages(s, ctx)
            f += g
        if on(cfg, "sec"):
            s, g = fix_sections(s, ctx)
            f += g
        if on(cfg, "gnd"):
            s, g = ground_values(s, ctx)
            f += g
        if on(cfg, "prow"):
            s, g = fix_row_packages(s, ctx)
            f += g
        if on(cfg, "brd"):
            s, g = fix_boards(s, ctx)
            f += g
        if on(cfg, "tmp"):
            s, g = drop_untagged_temps(s, ctx)
            f += g
        if on(cfg, "vio"):
            s, g = ground_dropout_current(s, ctx)
            f += g
        if on(cfg, "lim"):
            s, g = drop_current_limit(s, ctx)
            f += g
        if on(cfg, "vtg"):
            s, g = drop_untagged_dropout(s, ctx)
            f += g
        if on(cfg, "abs"):
            s, g = drop_abs_only(s, ctx)
            f += g
        fixes += f
        for k in params:   # 검색어별로 뽑은 행을 합침(같은 파라미터를 두 검색어가 뽑으면 둘 다 둠)
            spec.setdefault(k, [])
            spec[k] += as_rows(s.get(k))
    return spec, fixes, uses


def run_pair(cfg, scope, part, pkg):
    tops = retrieve(part, pkg, scope, 4 if on(cfg, "k4") else 3 if on(cfg, "k3") else 2)
    spec, fixes, uses = extract(cfg, part, tops)
    return {"cfg": cfg, "scope": scope, "part": part, "pkg": pkg, "쪽": sorted({x for t in tops for x in t}),
            "추출": spec, "바로잡기": fixes, "사용": uses}


pairs = sorted({(q["part"], q["pkg"]) for q in QS})

# ── 검색만 채점 ─────────────────────────────────────
if "--retr-only" in sys.argv:
    for scope in SCOPES:
        for k in (2, 3, 4):
            by = defaultdict(lambda: [0, 0])
            for part, pkg in pairs:
                h, n = page_recall(part, retrieve(part, pkg, scope, k))
                by[PARTS[part]["kind"]][0] += h
                by[PARTS[part]["kind"]][1] += n
            print(f"[{scope}] 상위 {k}쪽  " + "  ".join(f"{kd} {h}/{n} = {h / n:.2f}" for kd, (h, n) in by.items()))
    sys.exit()

RANK = {"적합": 0, "경계": 1, "부적합": 2}   # 엄격한 정도
OUTCOMES = ["정답", "안전한 포기", "보수적 오답", "위험한 오답"]


def outcome(gold, ans):
    """정답 / 안전한 포기(판정 불가로 답함) / 보수적 오답(실제보다 엄격) /
    위험한 오답(실제보다 관대하거나, 판정 불가여야 하는데 판정함)"""
    if ans == gold:
        return "정답"
    if ans == "판정 불가":
        return "안전한 포기"
    if gold == "판정 불가" or RANK[ans] < RANK[gold]:
        return "위험한 오답"
    return "보수적 오답"


# ── 빈손: 검색 없이 판정 규칙과 질문만 (run_pilot.py의 B 구성과 같은 지시문) ──
BLIND_FORMAT = ('반드시 다음 JSON 하나로만 답함: {"판정": "적합|경계|부적합|판정 불가", "실패항목": [항목 이름...], '
                '"접합온도_C": 숫자 또는 null, "드롭아웃여유_mV": 숫자 또는 null, "필요on_time_ns": 숫자 또는 null, '
                '"근거": [{"값": "이름", "값과단위": "...", "쪽": 숫자 또는 null}], "설명": "한두 문장"}')
BLIND_SYSTEM = ("You are a power-supply design reviewer. Decide whether the part can be used under the given conditions, "
                "following the rules exactly. Answer in Korean.\n" + RULES + "\n" + BLIND_FORMAT)
if "--blind" in sys.argv:
    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(lambda q: chat_json(BLIND_SYSTEM, q["question"]), QS))
    rows = [{"구성": "빈손", "모델": LLM_NAME, "id": q["id"], "종류": q["kind"], "부품": q["part"], "패키지": q["pkg"],
             "정답판정": q["gold"]["판정"], "답판정": a.get("판정"),
             "결과분류": outcome(q["gold"]["판정"], a.get("판정") if a.get("판정") in (*RANK, "판정 불가") else "판정 불가"),
             "질문": q["question"]} for q, (a, _) in zip(QS, got)]
    with open(OUT / f"결과_빈손_{LLM_NAME}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"모델 {MODEL} 빈손, 개발 문항 {len(QS)}개")
    for kind in ["공개 원본", "가상 값변경", "가상 값삭제"]:
        rs = [r for r in rows if r["종류"] == kind]
        oc = Counter(r["결과분류"] for r in rs)
        print(f"  {kind:8s} 정답 {oc['정답']:3d}/{len(rs):3d}  " + "  ".join(f"{k} {oc[k]}" for k in OUTCOMES[1:]))
    oc = Counter(r["결과분류"] for r in rows)
    print(f"  {'합계':8s} 정답 {oc['정답']:3d}/{len(rows):3d}  " + "  ".join(f"{k} {oc[k]}" for k in OUTCOMES[1:]))
    fresh = [u for _, u in got if u["캐시"] is False]
    print(f"새 호출 {len(fresh)}개, 예상 비용 ${sum(u['비용_USD'] or 0 for u in fresh):.4f}")
    sys.exit()

# ── 실행 ────────────────────────────────────────────
jobs =[(c, s, p, k) for c in CFGS for s in SCOPES for p, k in pairs]
print(f"모델 {MODEL} / 임베딩 {EMB}")
print(f"개발 문항 {len(QS)}개, 부품·패키지 {len(pairs)}개 × 구성 {CFGS} × 검색 범위 {SCOPES}")
with ThreadPoolExecutor(8) as ex:
    runs = {(r["cfg"], r["scope"], r["part"], r["pkg"]): r for r in ex.map(lambda j: run_pair(*j), jobs)}

# ── 채점 ────────────────────────────────────────────
rows = []
for (cfg, scope) in [(c, s) for c in CFGS for s in SCOPES]:
    for q in QS:
        r = runs[(cfg, scope, q["part"], q["pkg"])]
        p = PARTS[q["part"]]
        a = judge(r["추출"], {"type": p["type"], "part": q["part"], "pkg": q["pkg"], **q["cond"]})
        g = q["gold"]
        rows.append({"구성": cfg, "모델": f"{LLM_NAME}/{EMB_NAME}", "검색범위": scope, "id": q["id"], "종류": q["kind"], "부품": q["part"], "패키지": q["pkg"],
                     "원본": q["origin"], "목표": " ".join(x for x in q["target"] if x),
                     "정답판정": g["판정"], "답판정": a["판정"], "판정일치": a["판정"] == g["판정"],
                     "결과분류": outcome(g["판정"], a["판정"]),
                     "정답실패항목": ",".join(g["실패항목"]), "답실패항목": ",".join(a["실패항목"]),
                     "실패항목일치": a["실패항목"] == g["실패항목"], "없는값": ",".join(a["없는값"]),
                     "다른문서쪽": sum(d != p["doc"] for d, _ in r["쪽"]), "질문": q["question"]})
TAG = "" if (LLM_NAME, EMB_NAME) == ("mini", "oa") else f"_{LLM_NAME}-{EMB_NAME}"   # 개발용 대역 결과를 덮지 않음
TAG += f"_r{REP}" + (f"_t{TEMP:g}" if TEMP else "") if REP else ""
with open(OUT / f"결과{TAG}.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
with open(OUT / f"추출{TAG}.json", "w", encoding="utf-8") as f:
    json.dump([{k: v for k, v in r.items() if k != "사용"} for r in runs.values()], f, ensure_ascii=False, indent=1)

KINDS = ["공개 원본", "가상 값변경", "가상 값삭제"]
print(f"\n{'구성':5s} {'범위':4s} " + "  ".join(f"{k:>14s}" for k in KINDS) + "   행 재현율/정밀도   혼입률")
for cfg, scope in [(c, s) for c in CFGS for s in SCOPES]:
    cells = []
    for kind in KINDS:
        rs = [r for r in rows if r["구성"] == cfg and r["검색범위"] == scope and r["종류"] == kind]
        cells.append(f"{sum(r['판정일치'] for r in rs):3d}/{len(rs):3d} ({sum(r['판정일치'] for r in rs) / len(rs):.0%})")
    hit = gold = got = 0
    mix = {"새 값": 0, "원래 값": 0, "기타": 0}
    for (c, s, part, pkg), r in runs.items():
        if (c, s) != (cfg, scope):
            continue
        sc = score(PARTS[part]["rows"], r["추출"], PARTS[part]["type"])["합계"]
        hit, gold, got = hit + sc["맞은행"], gold + sc["정답행"], got + sc["추출행"]
        if PARTS[part]["kind"].startswith("가상"):
            m = mixing(PARTS[part], r["추출"])
            for k in mix:
                mix[k] += m[k]
    n = sum(mix.values())
    print(f"{cfg:6s} {scope:4s} " + "  ".join(f"{c:>14s}" for c in cells)
          + f"   {hit / gold:.2f} / {hit / max(got, 1):.2f}      {mix['원래 값']}/{n}")
    oc = Counter(r["결과분류"] for r in rows if r["구성"] == cfg and r["검색범위"] == scope)
    print(f"{'':11s} " + "  ".join(f"{k} {oc[k]}" for k in OUTCOMES))

fresh = [u for r in runs.values() for u in r["사용"] if u["캐시"] is False]
spent = sum(u["비용_USD"] or 0 for u in fresh) + (cost(EMB, emb_tokens, 0) or 0)   # 로컬 모델은 비용 0
peak = max(u["입력토큰"] + u["출력토큰"] for r in runs.values() for u in r["사용"])
print(f"\n새 호출 {len(fresh)}개, 입력 {sum(u['입력토큰'] for u in fresh):,} / 출력 {sum(u['출력토큰'] for u in fresh):,} 토큰, "
      f"임베딩 {emb_tokens:,} 토큰, 예상 비용 ${spent:.4f}" + (f", 호출당 최대 입력+출력 {peak:,} / 컨텍스트 {NUM_CTX:,} 토큰" if llm_local else ""))
