"""피드백 반영 추가 실험 (2026-10-20)
- 문항 4·7 문구에 조건 명시 → 시험 A·B·C의 4·7번만 새 문구로 다시 실행
- W: 웹검색 켠 빈손 (Responses API web_search). gpt-4o-mini는 스스로 검색하지 않아 검색 강제(web_forced)도 실행
- C: 근거 제공을 gpt-4o-mini로 추가
- C′: 정답 쪽 + 헷갈리는 쪽 3~4개를 섞어서 제공
사용: python run_v2.py <pilot_ds 폴더> <출력 csv>
"""
import csv, sys, random, pymupdf
from concurrent.futures import ThreadPoolExecutor
from openai import OpenAI
sys.stdout.reconfigure(encoding="utf-8")
PDF_DIR, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent / "판정파일럿"))
from llm_cache import api_key  # noqa: E402  (키 찾는 순서는 판정파일럿/llm_cache.py)
key = api_key()
client = OpenAI(api_key=key)
SYSTEM = ("You answer questions about electronic component datasheets for circuit designers. "
          "Answer in Korean. Give the value with unit and the test conditions, and say which datasheet section "
          "or page it comes from if you know. If you do not know, say you do not know.")
SYSTEM_CTX = SYSTEM + (" Use only the datasheet excerpts provided below as evidence and cite the page number "
                       "shown in each excerpt header. If the excerpts do not contain the answer, say so.")
# (번호, 질문, 정답 쪽, 헷갈리는 쪽)
QS = [
 ("1", "TPS54331 스위칭 주파수 일반값은?", [("tps54331", 6)],
  [("tps563200", 9), ("lm2596", 7), ("tps54331", 14)]),
 ("2", "TPS7A47 1 A에서 드롭아웃 최대값은?", [("tps7a47", 6)],
  [("tlv755p", 6), ("lp5907", 5), ("tps7a47", 1), ("tps7a47", 16)]),
 ("3", "LP5907 250 mA 드롭아웃 최대값은? (SOT-23 패키지)", [("lp5907", 5)],
  [("tlv755p", 6), ("tps7a47", 6), ("lp5907", 6), ("lp5907", 9)]),
 ("4", "TLV755P 출력 0.9 V, 500 mA, -40~85°C에서 드롭아웃 최대값은? (DYD 외 패키지)", [("tlv755p", 6)],
  [("lp5907", 5), ("tps7a47", 6), ("tlv755p", 5), ("tlv755p", 9)]),
 ("5", "TPS62130 대기 전류 최대값은? (-40~85°C)", [("tps62130", 5)],
  [("tps563200", 7), ("lm2596", 7), ("tps62130", 1), ("tps62130", 6)]),
 ("6", "LP5907 250 mA 드롭아웃 최대값은?", [("lp5907", 5)],
  [("tlv755p", 6), ("tps7a47", 6), ("lp5907", 6), ("lp5907", 9)]),
 ("7", "TPS7A47 출력 1.4 V(입력 3 V)에서 출력 노이즈는?", [("tps7a47", 6)],
  [("tps7a47", 1), ("tps7a47", 22), ("lp5907", 5), ("tlv755p", 7)]),
 ("8", "TPS562200 최대 출력 전류는?", [("tps563200", 1)],
  [("tps563200", 7), ("tps54331", 1), ("tps62130", 1), ("tps54331", 14)]),
 ("9", "TPS62130 방사선 내성(TID)은?", [("tps62130", 1), ("tps62130", 5)],
  [("tps54331", 1), ("tps563200", 1), ("tps62130", 6)]),
]
NAMES = {"tps563200": "TPS56x200"}
_docs = {}
def page(f, n):
    if f not in _docs:
        _docs[f] = pymupdf.open(f"{PDF_DIR}/{f}.pdf")
    return f"[{NAMES.get(f, f.upper())} datasheet, page {n}]\n{_docs[f][n - 1].get_text()}"

def chat(model, system, text):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": text}]
    kw = {"temperature": 0} if model in ("gpt-4o-mini", "gpt-4o", "gpt-4.1") else {}  # 5.5·6.1-sol은 온도 지정 불가
    return client.chat.completions.create(model=model, messages=msgs, **kw).choices[0].message.content.strip(), ""

def web(model, text, forced=False):
    kw = {"temperature": 0} if model == "gpt-4o-mini" else {}
    if forced:
        kw["tool_choice"] = "required"  # 검색을 반드시 하게 함
    r = client.responses.create(model=model, instructions=SYSTEM, input=text, tools=[{"type": "web_search"}], **kw)
    urls = []
    for item in r.output:
        for c in getattr(item, "content", None) or []:
            for a in getattr(c, "annotations", None) or []:
                if getattr(a, "url", None) and a.url not in urls:
                    urls.append(a.url)
    return r.output_text.strip(), " ".join(urls)

def call(model, mode, run, q):
    n, text, gold, distract = q
    try:
        if mode == "blank":
            ans, urls = chat(model, SYSTEM, text)
        elif mode in ("web", "web_forced"):
            ans, urls = web(model, text, forced=mode == "web_forced")
        elif mode == "context":
            ans, urls = chat(model, SYSTEM_CTX + "\n\n" + "\n\n".join(page(*p) for p in gold), text)
        else:  # mixed: 정답 쪽과 헷갈리는 쪽을 섞음. 순서는 문항·회차마다 고정 시드로 섞음
            pages = gold + distract
            random.Random(f"{n}-{run}").shuffle(pages)
            ans, urls = chat(model, SYSTEM_CTX + "\n\n" + "\n\n".join(page(*p) for p in pages), text)
            urls = "제공 순서: " + ", ".join(f"{f}:{p}" for f, p in pages)
    except Exception as e:
        ans, urls = f"ERROR {type(e).__name__}: {e}", ""
    return {"model": model, "mode": mode, "run": run, "번호": n, "질문": text, "답변": ans, "출처/비고": urls}

QMAP = {q[0]: q for q in QS}
jobs = []
# 4·7번 새 문구 재실행: A(5개 모델 1회), B(5.5·6.1-sol 추가 3회), C(5.5·6.1-sol 3회)
for m in ["gpt-4o-mini", "gpt-4o", "gpt-4.1", "gpt-5.5", "gpt-6.1-sol"]:
    jobs += [(m, "blank", 1, QMAP[n]) for n in ("4", "7")]
for m in ["gpt-5.5", "gpt-6.1-sol"]:
    jobs += [(m, "blank", r, QMAP[n]) for r in (2, 3, 4) for n in ("4", "7")]
    jobs += [(m, "context", r, QMAP[n]) for r in (1, 2, 3) for n in ("4", "7")]
# C: gpt-4o-mini 9문항 3회
jobs += [("gpt-4o-mini", "context", r, q) for r in (1, 2, 3) for q in QS]
# W, C′: 세 모델 9문항 3회
for m in ["gpt-4o-mini", "gpt-5.5", "gpt-6.1-sol"]:
    jobs += [(m, "web", r, q) for r in (1, 2, 3) for q in QS]
    jobs += [(m, "mixed", r, q) for r in (1, 2, 3) for q in QS]
jobs += [("gpt-4o-mini", "web_forced", r, q) for r in (1, 2, 3) for q in QS]

with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(lambda j: call(*j), jobs))
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
print("done", len(res), "errors", sum(r["답변"].startswith("ERROR") for r in res))
