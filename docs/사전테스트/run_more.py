import csv, sys, json, pymupdf
from concurrent.futures import ThreadPoolExecutor
from openai import OpenAI
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent / "판정파일럿"))
from llm_cache import api_key  # noqa: E402  (키 찾는 순서는 판정파일럿/llm_cache.py)
key = api_key()
client = OpenAI(api_key=key)
SYSTEM = ("You answer questions about electronic component datasheets for circuit designers. "
          "Answer in Korean. Give the value with unit and the test conditions, and say which datasheet section "
          "or page it comes from if you know. If you do not know, say you do not know.")
SYSTEM_CTX = SYSTEM + (" Use only the datasheet excerpts provided below as evidence and cite the page number "
                       "shown in each excerpt header. If the excerpts do not contain the answer, say so.")
QS = [
 ("1", "TPS54331 스위칭 주파수 일반값은?", [("tps54331", 6)]),
 ("2", "TPS7A47 1 A에서 드롭아웃 최대값은?", [("tps7a47", 6)]),
 ("3", "LP5907 250 mA 드롭아웃 최대값은? (SOT-23 패키지)", [("lp5907", 5)]),
 ("4", "TLV755P 출력 0.9 V, 500 mA에서 드롭아웃 최대값은?", [("tlv755p", 6)]),
 ("5", "TPS62130 대기 전류 최대값은? (-40~85°C)", [("tps62130", 5)]),
 ("6", "LP5907 250 mA 드롭아웃 최대값은?", [("lp5907", 5)]),
 ("7", "TPS7A47 출력 노이즈는?", [("tps7a47", 1), ("tps7a47", 6)]),
 ("8", "TPS562200 최대 출력 전류는?", [("tps563200", 1)]),
 ("9", "TPS62130 방사선 내성(TID)은?", [("tps62130", 1), ("tps62130", 5)]),
]
NAMES = {"tps563200": "TPS56x200"}
def excerpt(pages):
    out = []
    for f, n in pages:
        t = pymupdf.open(f"pilot_ds/{f}.pdf")[n - 1].get_text()
        out.append(f"[{NAMES.get(f, f.upper())} datasheet, page {n}]\n{t}")
    return "\n\n".join(out)

def call(model, mode, run, q):
    n, text, pages = q
    if mode == "blank":
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    else:
        msgs = [{"role": "system", "content": SYSTEM_CTX + "\n\n" + excerpt(pages)}, {"role": "user", "content": text}]
    r = client.chat.completions.create(model=model, messages=msgs)
    return {"model": model, "mode": mode, "run": run, "번호": n, "질문": text, "답변": r.choices[0].message.content.strip()}

jobs = []
for model in ["gpt-5.5", "gpt-6.1-sol"]:
    for run in [2, 3, 4]:
        jobs += [(model, "blank", run, q) for q in QS]
    for run in [1, 2, 3]:
        jobs += [(model, "context", run, q) for q in QS]
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(lambda j: call(*j), jobs))
with open("more_runs.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
print("done", len(res))
