"""화면의 판정이 평가 결과와 같은지 확인: 저장된 nam 추출로 app_core.evaluate를 돌려 결과 CSV의 답과 문항마다 비교

사용: python check_app.py   (LLM·Ollama 호출 없음)
"""
import csv
import json
import sys

from app_core import CFG, OUT, ROOT, evaluate, load

sys.stdout.reconfigure(encoding="utf-8")
parts, runs, std = load()
QS = {q["id"]: q for q in json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))}
IQS = {q["id"]: q for q in json.loads((ROOT / "data" / "internal_questions.json").read_text(encoding="utf-8"))}
bad = 0
for f, qs, internal in [("결과_q14-bge.csv", QS, False), ("결과_q14-bge_holdout2_참고.csv", QS, False),
                        ("결과_q14-bge_holdout3.csv", QS, False), ("결과_사내_q14-bge.csv", IQS, True),
                        ("결과_사내_q14-bge_holdout2_참고.csv", IQS, True), ("결과_사내_q14-bge_holdout3.csv", IQS, True)]:
    rs = [r for r in csv.DictReader(open(OUT / f, encoding="utf-8-sig")) if r["구성"] == CFG]
    same = 0
    for r in rs:
        q = qs[r["id"]]
        e = evaluate(q["part"], q["pkg"], q["cond"], runs[(q["part"], q["pkg"])], parts[q["part"]]["type"],
                     q.get("line"), std)
        got = e["internal"]["판정"] if internal else e["ds"]["판정"]
        same += got == r["답판정"]
        if got != r["답판정"]:
            bad += 1
            print("  다름", f, r["id"], r["답판정"], "→", got)
    print(f"{f}: {CFG} {same}/{len(rs)} 같음, 정답 {sum(r['판정일치'] == 'True' for r in rs)}")
print("모두 같음" if bad == 0 else f"다른 문항 {bad}개")
