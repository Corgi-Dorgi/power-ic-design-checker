"""판정 파일럿: 10문항을 7개 구성 × 2회로 풀고 채점한다.
사용: python run_pilot.py <데이터시트 PDF 폴더> <출력 폴더> [--only 구성1,구성2]
  같은 요청은 <출력 폴더>/api_cache.sqlite에 저장한 응답을 다시 씀(비용 0). 답마다 토큰과 예상 비용을 기록함.

구성
  B-mini, B-5.5        빈손 (검색 없이 판정 규칙과 질문만)
  W-5.5, W-6.1, W-mini 웹검색 (W-mini는 검색 강제)
  R-LLM-mini           RAG + LLM이 값 추출·계산·판정을 모두 함
  R-row-mini, R-row-5.5    RAG + LLM은 파라미터의 행 목록만 뽑고, 행 선택·계산·판정은 judge.py
  R-row-tbl-mini           R-row-mini와 같은 검색 결과(쪽). 근거 텍스트의 표 숫자에 열 표시([MIN]·[TYP]·[MAX])를 붙임
  R-row-tbl-bm-mini        R-row-tbl-mini + 하이브리드 검색(벡터 + BM25, RRF)
  R-row-tbl-bm-chk-mini    R-row-tbl-bm-mini + 값 상식 검사(judge.SANE). 위 구성들은 상식 검사 없이 판정
  R-row-tbl-bmt-chk-mini   R-row-tbl-bm-chk-mini + 사양 표가 있는 쪽 가산 검색(hybrid-tbl)
  R-row-tbl-bmt-chk-fix-mini       + 열 바로잡기: LLM이 뽑은 값을 근거의 열 표시대로 코드가 옮김(tables.fix_columns).
                                   LLM 요청은 위 구성과 같아 캐시를 다시 씀
  R-row-tbl-bmt-chk-fix-unit-mini  + 단위 칸: LLM은 표에 적힌 숫자와 단위를 그대로 주고 단위 변환은 코드가 함(judge.to_base)
  (R-code-mini는 예전 방식: LLM이 조건에 맞는 행을 골라 값 하나씩 뽑음. 코드는 없애고 결과만 CSV에 남김)
R 구성의 검색은 쪽 단위, 질문 속 부품의 문서로 한정, 값 종류별 검색어 3개 × 상위 2쪽. 방식은 구성 이름에 bm이 있으면
하이브리드, 없으면 벡터 검색(retrieval.py).
입력 해석 단계(질문 → 조건)는 이번 파일럿에서 빼고 R-code에는 조건을 그대로 넘긴다.
"""
import csv
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pymupdf
from openai import OpenAI

from judge import ITEMS, PARAMS, RULES, judge
from llm_cache import Cache, api_key, cost
from prompts import EXTRACT, EXTRACT_UNIT, TAG_NOTE
from pilot_data import FIELD_QUERIES, GOLD_PAGES, QS, SPEC, cond_of, gold_spec
from retrieval import Retriever
from row_match import score
from tables import annotate_page, fix_columns, has_spec_table

sys.stdout.reconfigure(encoding="utf-8")
PDF_DIR, OUT = Path(sys.argv[1]), Path(sys.argv[2])
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
OUT.mkdir(parents=True, exist_ok=True)
CACHE = Cache(OUT / "api_cache.sqlite")
EMB = "text-embedding-3-small"
emb_tokens = 0
key = api_key()
client = OpenAI(api_key=key)

FORMAT = ('반드시 다음 JSON 하나로만 답함: {"판정": "적합|경계|부적합|판정 불가", "실패항목": [항목 이름...], '
          '"접합온도_C": 숫자 또는 null, "드롭아웃여유_mV": 숫자 또는 null, "필요on_time_ns": 숫자 또는 null, '
          '"근거": [{"값": "이름", "값과단위": "...", "쪽": 숫자 또는 null}], "설명": "한두 문장"}')
SYSTEM = ("You are a power-supply design reviewer. Decide whether the part can be used under the given conditions, "
          "following the rules exactly. Answer in Korean.\n" + RULES + "\n" + FORMAT)
SYSTEM_CTX = SYSTEM + "\n아래 데이터시트 발췌만 근거로 쓰고, 근거의 쪽 번호는 발췌 머리말의 쪽을 씀."

# ── 검색 ────────────────────────────────────────────
pages = []   # (doc, page, text). 검색(임베딩)은 모든 구성이 이 일반 텍스트를 씀
tagged = {}  # (doc, page) → 표 숫자에 열 표시를 붙인 텍스트 (R-row-tbl의 근거로만 씀)
table_pages = set()  # MIN·TYP·MAX 머리글이 있는 쪽 (hybrid-tbl 검색에서 씀)
for doc in sorted({s["doc"] for s in SPEC.values()}):
    for i, p in enumerate(pymupdf.open(PDF_DIR / f"{doc}.pdf")):
        pages.append((doc, i + 1, p.get_text()))
        tagged[(doc, i + 1)] = annotate_page(p)
        if has_spec_table(p):
            table_pages.add((doc, i + 1))
cache = OUT / "page_vectors.npy"
if cache.exists():
    vecs = np.load(cache)
else:
    vecs, emb_tokens = CACHE.embed(client, EMB, [t[:8000] or " " for _, _, t in pages])
    vecs = np.asarray(vecs, dtype=np.float32)
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    np.save(cache, vecs)

def embed_queries(qs):
    global emb_tokens
    v, t = CACHE.embed(client, EMB, qs)
    emb_tokens += t
    return v


RETRIEVER = Retriever(pages, vecs, embed_queries, table_pages)


def retrieve(part, pkg, mode="dense"):
    """(검색된 쪽 목록, 값 종류별 적중 여부)"""
    qs = [q.format(p=part, pkg=pkg) for q in FIELD_QUERIES[SPEC[part]["type"]]]
    tops = RETRIEVER.search(SPEC[part]["doc"], qs, mode)
    got = sorted({p for top in tops for p in top})
    return got, [bool(set(top) & gold) for top, gold in zip(tops, GOLD_PAGES[part])]


def excerpt(part, pg, tag=False):
    doc = SPEC[part]["doc"]
    return "\n\n".join(f"[{part} datasheet, page {p}]\n{tagged[(d, p)] if tag else t}"
                       for d, p, t in pages if d == doc and p in pg)


# ── 호출 ────────────────────────────────────────────
def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def chat(model, system, user, json_mode=True):
    kw = {"temperature": 0} if model == "gpt-4o-mini" else {}
    if json_mode:
        kw["response_format"] = {"type": "json_object"}
    return CACHE.chat(client, model=model, messages=[{"role": "system", "content": system},
                                                     {"role": "user", "content": user}], **kw)


def web(model, user):
    kw = {"temperature": 0, "tool_choice": "required"} if model == "gpt-4o-mini" else {}
    return CACHE.web(client, model=model, instructions=SYSTEM, input=user, tools=[{"type": "web_search"}], **kw)


def retr_mode(cfg):
    return "hybrid-tbl" if "-bmt" in cfg else "hybrid" if "-bm" in cfg else "dense"


def run_one(cfg, run, q):
    n, part, pkg, c, text = q
    rec = {"구성": cfg, "회차": run, "번호": n, "질문": text, "검색쪽": "", "검색적중": "", "검색함": "", "원답": "",
           "입력토큰": 0, "출력토큰": 0, "비용_USD": None, "캐시": ""}
    use = None
    try:
        if cfg in ("B-mini", "B-5.5"):
            rec["원답"], use = chat("gpt-4o-mini" if cfg == "B-mini" else "gpt-5.5", SYSTEM, text)
            ans = parse_json(rec["원답"])
        elif cfg.startswith("W-"):
            model = {"W-5.5": "gpt-5.5", "W-6.1": "gpt-6.1-sol", "W-mini": "gpt-4o-mini"}[cfg]
            rec["원답"], rec["검색함"], use = web(model, text)
            ans = parse_json(rec["원답"])
        else:
            pg, hits = RETR[retr_mode(cfg)][(part, pkg)]
            rec["검색쪽"], rec["검색적중"] = " ".join(map(str, pg)), "".join("O" if h else "X" for h in hits)
            ctx = excerpt(part, pg, tag=cfg.startswith("R-row-tbl"))
            if cfg == "R-LLM-mini":
                rec["원답"], use = chat("gpt-4o-mini", SYSTEM_CTX + "\n\n" + ctx, text)
                ans = parse_json(rec["원답"])
            else:
                model = "gpt-5.5" if cfg.endswith("5.5") else "gpt-4o-mini"
                # 조건은 주지 않음: 행 선택은 코드가 하므로 같은 부품·같은 쪽이면 같은 요청(캐시 재사용)
                user = f"Part: {part}. Parameters: {', '.join(PARAMS[SPEC[part]['type']])}"
                note = TAG_NOTE if cfg.startswith("R-row-tbl") else ""
                prompt = EXTRACT_UNIT if "-unit" in cfg else EXTRACT
                rec["원답"], use = chat(model, prompt + note + "\n\n" + ctx, user)
                spec = parse_json(rec["원답"])
                fixes = []
                if "-fix" in cfg:
                    spec, fixes = fix_columns(spec, ctx)
                ans = judge(spec, cond_of(q), check="-chk" in cfg)
                ans["열바로잡기"] = fixes
                ans["추출값"] = spec
    except Exception as e:
        rec["원답"] = f"ERROR {type(e).__name__}: {e}"
        ans = {}
    if use:
        rec.update(입력토큰=use["입력토큰"], 출력토큰=use["출력토큰"], 비용_USD=use["비용_USD"], 캐시=use["캐시"])
    rec["답"] = ans
    return rec


# ── 채점 ────────────────────────────────────────────
def norm_items(xs):
    out = set()
    for x in xs or []:
        x = str(x)
        for it in ITEMS:
            if it.replace(" ", "").lower() in x.replace(" ", "").lower():
                out.add(it)
        if "on" in x.lower() and "time" in x.lower():
            out.add("최소 on-time")
        if "발열" in x or "온도" in x and "주변" not in x:
            out.add("열")
    return out


def close(got, want, tol):
    if want is None:
        return None
    try:
        return abs(float(got) - want) <= tol
    except (TypeError, ValueError):
        return False


def grade(rec):
    q = next(x for x in QS if x[0] == rec["번호"])
    g = judge(gold_spec(q[1]), cond_of(q))
    a = rec["답"]
    rs = score(gold_spec(q[1]), a.get("추출값"), SPEC[q[1]]["type"])["합계"] if "추출값" in a else {}
    verdict = str(a.get("판정", "")).strip()
    return {**{k: rec[k] for k in ("구성", "회차", "번호", "검색쪽", "검색적중", "검색함", "입력토큰", "출력토큰", "비용_USD", "캐시")},
            "정답판정": g["판정"], "답판정": verdict, "판정일치": verdict == g["판정"],
            "정답실패항목": ",".join(g["실패항목"]), "답실패항목": ",".join(sorted(norm_items(a.get("실패항목")))),
            "실패항목일치": norm_items(a.get("실패항목")) == set(g["실패항목"]),
            "접합온도일치": close(a.get("접합온도_C"), g["접합온도_C"], max(1.0, 0.02 * abs(g["접합온도_C"] or 0))),
            "여유일치": close(a.get("드롭아웃여유_mV"), g["드롭아웃여유_mV"], 10),
            "on_time일치": close(a.get("필요on_time_ns"), g["필요on_time_ns"], 0.02 * (g["필요on_time_ns"] or 0) + 0.5),
            "정답접합온도": g["접합온도_C"], "답접합온도": a.get("접합온도_C"),
            "정답여유": g["드롭아웃여유_mV"], "답여유": a.get("드롭아웃여유_mV"),
            "정답on_time": g["필요on_time_ns"], "답on_time": a.get("필요on_time_ns"),
            "행목록재현율": rs.get("재현율", ""), "행목록정밀도": rs.get("정밀도", ""),
            "없는값": ",".join(a.get("없는값", [])) if "추출값" in a else "",
            "원답": rec["원답"][:4000]}


RETR = {m: {(q[1], q[2]): retrieve(q[1], q[2], m) for q in QS} for m in ("dense", "bm25", "hybrid", "hybrid-tbl")}
CFGS = ["B-mini", "B-5.5", "W-5.5", "W-6.1", "W-mini", "R-LLM-mini", "R-row-mini", "R-row-tbl-mini", "R-row-tbl-bm-mini", "R-row-tbl-bm-chk-mini",
        "R-row-tbl-bmt-chk-mini", "R-row-tbl-bmt-chk-fix-mini", "R-row-tbl-bmt-chk-fix-unit-mini", "R-row-5.5"]
LEGACY = ["R-code-mini"]   # 결과만 보존하는 예전 구성 (다시 실행하지 않음)
RESULT, EXTRACTED = OUT / "판정파일럿_결과.csv", OUT / "판정파일럿_추출값.json"
# 이어서 실행: 이미 성공한 답은 두고, 오류였거나 없는 답만 다시 돌림 (크레딧 소진 등으로 중단된 경우)
kept = []
if RESULT.exists():
    kept = [r for r in csv.DictReader(open(RESULT, encoding="utf-8-sig")) if not r["원답"].startswith("ERROR")]
done = {(r["구성"], str(r["회차"]), r["번호"]) for r in kept}
jobs = [(cfg, run, q) for cfg in CFGS for run in (1, 2) for q in QS
        if (cfg, str(run), q[0]) not in done and (ONLY is None or cfg in ONLY)]
print(f"이미 있는 답 {len(kept)}개, 새로 실행 {len(jobs)}개")
with ThreadPoolExecutor(8) as ex:
    recs = list(ex.map(lambda j: run_one(*j), jobs))
order = {(c, str(r), q[0]): i for i, (c, r, q) in enumerate((c, r, q) for c in CFGS + LEGACY for r in (1, 2) for q in QS)}
rows = sorted(kept + [grade(r) for r in recs], key=lambda r: order[(r["구성"], str(r["회차"]), r["번호"])])
fields = list(dict.fromkeys(k for r in rows for k in r))
with open(RESULT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fields, restval=""); w.writeheader(); w.writerows(rows)
old = [e for e in (json.load(open(EXTRACTED, encoding="utf-8")) if EXTRACTED.exists() else []) if e["답"]]
new = [{"구성": r["구성"], "회차": r["회차"], "번호": r["번호"], "답": r["답"]} for r in recs if r["구성"].startswith("R-row")]
with open(EXTRACTED, "w", encoding="utf-8") as f:
    json.dump(old + new, f, ensure_ascii=False, indent=1, default=str)
rows = [{**r, "판정일치": str(r["판정일치"]) == "True", "실패항목일치": str(r["실패항목일치"]) == "True"} for r in rows]

print("구성별 판정 일치 / 실패항목 일치")
for cfg in CFGS + LEGACY:
    rs = [r for r in rows if r["구성"] == cfg]
    if rs:
        print(f"{cfg:12s} 판정 {sum(r['판정일치'] for r in rs):2d}/{len(rs)}  실패항목 {sum(r['실패항목일치'] for r in rs):2d}/{len(rs)}")
# 행 목록 추출 정확도: 같은 부품·패키지(같은 검색 결과)의 추출은 한 번만 셈 (문항 수만큼 중복 집계하지 않음)
for cfg in [c for c in CFGS if c.startswith("R-row")]:
    seen = {}
    for e in json.load(open(EXTRACTED, encoding="utf-8")):
        if e["구성"] == cfg and isinstance(e["답"], dict) and "추출값" in e["답"]:
            q = next(x for x in QS if x[0] == e["번호"])
            seen[(e["회차"], q[1], q[2])] = score(gold_spec(q[1]), e["답"]["추출값"], SPEC[q[1]]["type"])
    if seen:
        print(f"{cfg} 행 목록 (부품·패키지·회차 {len(seen)}개, 맞은 행 / 정답 행 / 추출 행)")
        for (run, part, pkg), sc in sorted(seen.items()):
            t = sc["합계"]
            print(f"  {run}회 {part:9s} {pkg:4s} {t['맞은행']:3d} / {t['정답행']:3d} / {t['추출행']:3d}  재현율 {t['재현율']}  "
                  f"정밀도 {t['정밀도']}  틀린 파라미터: " + ", ".join(p for p, v in sc.items() if p != "합계"
                                                                and (v["맞은행"] != v["정답행"] or v["추출행"] != v["정답행"])))
fresh = [r for r in recs if r["캐시"] is False]
spent = sum(r["비용_USD"] or 0 for r in fresh) + (cost(EMB, emb_tokens, 0) or 0)
print(f"이번 실행: 새 호출 {len(fresh)}개, 캐시 재사용 {sum(r['캐시'] is True for r in recs)}개, "
      f"입력 {sum(r['입력토큰'] for r in fresh):,} / 출력 {sum(r['출력토큰'] for r in fresh):,} 토큰, "
      f"임베딩 {emb_tokens:,} 토큰, 예상 비용 ${spent:.4f}"
      + (" (가격을 모르는 모델 호출 포함, 그 비용은 빠짐)" if any(r["비용_USD"] is None for r in fresh) else ""))
for m, rr in RETR.items():
    print(f"검색 적중 {m:10s} (값 종류 3개 × 부품·패키지 7조합): {sum(h for _, hs in rr.values() for h in hs)} / {3 * len(rr)}  "
          + "  ".join(f"{p}-{k}:{''.join('O' if h else 'X' for h in hs)}" for (p, k), (_, hs) in rr.items()))
