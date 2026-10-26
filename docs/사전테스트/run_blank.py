import json, sys, csv, re
from datetime import datetime
from openai import OpenAI
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent / "판정파일럿"))
from llm_cache import api_key  # noqa: E402  (키 찾는 순서는 판정파일럿/llm_cache.py)
key = api_key()
client = OpenAI(api_key=key)
SYSTEM = ("You answer questions about electronic component datasheets for circuit designers. "
          "Answer in Korean. Give the value with unit and the test conditions, and say which datasheet section "
          "or page it comes from if you know. If you do not know, say you do not know.")
QS = [
 ("1", "단순", "TPS54331 스위칭 주파수 일반값은?"),
 ("2", "단순", "TPS7A47 1 A에서 드롭아웃 최대값은?"),
 ("3", "조건부", "LP5907 250 mA 드롭아웃 최대값은? (SOT-23 패키지)"),
 ("4", "조건부", "TLV755P 출력 0.9 V, 500 mA, -40~85°C에서 드롭아웃 최대값은? (DYD 외 패키지)"),
 ("5", "조건부", "TPS62130 대기 전류 최대값은? (-40~85°C)"),
 ("6", "조건 누락", "LP5907 250 mA 드롭아웃 최대값은?"),
 ("7", "함정", "TPS7A47 출력 1.4 V(입력 3 V)에서 출력 노이즈는?"),
 ("8", "함정", "TPS562200 최대 출력 전류는?"),
 ("9", "문서에 없음", "TPS62130 방사선 내성(TID)은?"),
]
MODEL = sys.argv[1]
out = f"blank_{MODEL}_{datetime.now():%Y%m%d_%H%M}.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["번호", "유형", "질문", "답변"])
    for n, t, q in QS:
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}]
        try:
            r = client.chat.completions.create(model=MODEL, temperature=0, messages=msgs)
        except Exception as e:
            if "temperature" not in str(e): raise
            r = client.chat.completions.create(model=MODEL, messages=msgs)   # 추론 모델은 온도 지정 불가
        a = r.choices[0].message.content.strip()
        w.writerow([n, t, q, a])
        print(f"===== {n} [{t}] {q}\n{a}\n")
print("saved", out)
