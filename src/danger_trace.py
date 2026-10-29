"""위험한 오답(관대한 오답·판정 강행)마다 판정에 쓰인 행을 정답 행과 나란히 출력 (원인 분류용, 새 호출 없음)

사용: python danger_trace.py [_holdout] [구성]   예) python danger_trace.py _holdout abs
결과_q14-bge{태그}.csv와 추출_q14-bge{태그}.json을 읽어, 답과 정답이 다른 항목과 선택행을 보여 줌.
분류(C1~C6)는 사람이 docs/위험오답_원인분류.md에 적음.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "사전테스트" / "판정파일럿"))
from judge import judge  # noqa: E402
from make_questions import load_parts  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
TAG = sys.argv[1] if len(sys.argv) > 1 else ""
ONLY = sys.argv[2] if len(sys.argv) > 2 else None
OUT = ROOT / "out" / "virtual_run"
PARTS = load_parts()
QS = {q["id"]: q for q in json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))}
EX = {(r["cfg"], r["part"], r["pkg"]): r
      for r in json.loads((OUT / f"추출_q14-bge{TAG}.json").read_text(encoding="utf-8"))}
KEYS = ("실패항목", "경계항목", "없는값", "접합온도_C", "드롭아웃여유_mV", "필요on_time_ns")

for r in csv.DictReader(open(OUT / f"결과_q14-bge{TAG}.csv", encoding="utf-8-sig")):
    if r["결과분류"] not in ("관대한 오답", "판정 강행") or (ONLY and r["구성"] != ONLY):
        continue
    q, e = QS[r["id"]], EX[(r["구성"], r["부품"], r["패키지"])]
    p = PARTS[q["part"]]
    c = {"type": p["type"], "part": q["part"], "pkg": q["pkg"], **q["cond"]}
    a, g = judge(e["추출"], c), judge(p["rows"], c)
    print(f"== {r['구성']} {r['id']} {r['종류']} {q['part']} {q['pkg']}  정답 {r['정답판정']} / 답 {r['답판정']}  쪽 {e['쪽']}")
    print(f"   조건 {q['cond']}")
    for k in KEYS:
        if a.get(k) != g.get(k):
            print(f"   {k}: 답 {a.get(k)} / 정답 {g.get(k)}")
    for k in sorted(set(a["선택행"]) | set(g["선택행"])):
        if a["선택행"].get(k) != g["선택행"].get(k):
            print(f"   {k}: 답 {json.dumps(a['선택행'].get(k), ensure_ascii=False)}")
            print(f"   {'':{len(k)}}  정답 {json.dumps(g['선택행'].get(k), ensure_ascii=False)}")
