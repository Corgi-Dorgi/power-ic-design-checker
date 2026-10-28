"""사내 기준 판정: 데이터시트 기준 판정(judge.judge의 결과) + 사내 기준서 규칙 행 → 사내 판정

정답(gold)과 RAG 구성이 같은 이 코드를 쓴다. 다른 점은 규칙 행을 어디서 얻느냐뿐이다
(정답: make_standard.RULES, RAG: LLM이 기준서에서 검색된 쪽에서 뽑은 행 목록).

규칙 행 형식: {"scope": "공통" | 제품군, "item": ITEMS 중 하나, "value": 숫자, "rev": 개정판 글자, "page": 쪽}
적용 제외 형식: [제품군, ...]
규칙 선택 (코드)
  1. 현행 개정판의 행만 씀: 행들의 rev 중 가장 나중 글자(구판 부록 행은 버림)
  2. 질문의 제품군이 적용 제외면 사내 판정 불가
  3. 항목마다 제품군 행 → 없으면 공통 행 → 없으면 그 항목을 판정할 수 없어 사내 판정 불가
판정 (사내 기준에는 경계가 없음)
  데이터시트 판정이 부적합·판정 불가면 그대로. 아니면 규칙 하나라도 어기면 부적합, 모두 지키면 적합
"""
from judge import num

ITEMS = ["vin_use", "iout_use", "tj_max", "vdo_margin", "ton_ratio"]
NAMES = {"vin_use": "입력 전압(사내)", "iout_use": "출력 전류(사내)", "tj_max": "열(사내)",
         "vdo_margin": "드롭아웃(사내)", "ton_ratio": "최소 on-time(사내)"}


def norm_scope(s):
    return str(s or "").replace(" ", "")


def choose_rules(rules, excluded, line):
    """규칙 행 목록 → (항목 → 고른 행, 적용 제외 여부, 현행 개정판)"""
    rs = [r for r in rules if isinstance(r, dict) and r.get("item") in ITEMS and num(r.get("value")) is not None]
    revs = sorted({str(r.get("rev") or "").strip().upper() for r in rs} - {""})
    cur = revs[-1] if revs else ""
    rs = [r for r in rs if str(r.get("rev") or "").strip().upper() == cur] if cur else rs
    if norm_scope(line) in {norm_scope(x) for x in excluded or []}:
        return {}, True, cur
    out = {}
    for item in ITEMS:
        own = [r for r in rs if r["item"] == item and norm_scope(r.get("scope")) == norm_scope(line)]
        common = [r for r in rs if r["item"] == item and norm_scope(r.get("scope")) == "공통"]
        if own or common:
            out[item] = (own or common)[0]
    return out, False, cur


def needed(ds, cond):
    """이 문항에서 판정에 쓰이는 사내 항목 (벅 on-time은 ton,min 사양이 있을 때만)"""
    if cond["type"] == "LDO":
        return ["vin_use", "iout_use", "tj_max", "vdo_margin"]
    return ["vin_use", "iout_use"] + (["ton_ratio"] if ds["선택행"].get("ton_min") else [])


def judge_internal(ds, cond, rules, excluded, line):
    """ds: judge.judge 결과, cond: 설계 조건(type, vin, vout, iout, ta), line: 제품군
    반환: {"판정", "실패항목", "적용규칙": {항목: {"scope", "value", "page"}}, "없는규칙", "적용제외"}"""
    chosen, excl, _ = choose_rules(rules, excluded, line)
    out = {"판정": None, "실패항목": [], "적용규칙": {}, "없는규칙": [], "적용제외": excl}
    if ds["판정"] in ("부적합", "판정 불가"):
        out["판정"] = ds["판정"]
        return out
    if excl:
        out["판정"] = "판정 불가"
        return out
    sel = ds["선택행"]
    for item in needed(ds, cond):
        r = chosen.get(item)
        if r is None:
            out["없는규칙"].append(item)
            continue
        v = num(r["value"])
        out["적용규칙"][item] = {"scope": r.get("scope"), "value": v, "page": r.get("page")}
        if item == "vin_use":
            bad = cond["vin"] > num(sel["vin_max"]["max"]) * v / 100
        elif item == "iout_use":
            bad = cond["iout"] > num(sel["iout"]["max"]) * v / 100
        elif item == "tj_max":
            bad = ds["접합온도_C"] > v
        elif item == "vdo_margin":
            bad = ds["드롭아웃여유_mV"] < v
        else:
            bad = ds["필요on_time_ns"] < v * num(sel["ton_min"]["max"])
        if bad:
            out["실패항목"].append(NAMES[item])
    out["판정"] = "부적합" if out["실패항목"] else "판정 불가" if out["없는규칙"] else "적합"
    return out


def gold_rules(gold):
    """standard_gold.json → 규칙 행 목록 (모든 개정판)"""
    return [{"scope": scope, "item": k, "value": x["value"], "rev": rev, "page": x["page"]}
            for rev, rs in gold["rules"].items() for scope, r in rs.items() for k, x in r.items()]


def margins(ds, cond, rule_values):
    """사내 판정 기준선까지의 거리(비율) 목록: 문항 생성에서 기준선 ±2% 조건을 뺄 때 씀"""
    sel, out = ds["선택행"], []
    v = rule_values
    if "vin_use" in v:
        out.append((cond["vin"], num(sel["vin_max"]["max"]) * v["vin_use"] / 100))
    if "iout_use" in v:
        out.append((cond["iout"], num(sel["iout"]["max"]) * v["iout_use"] / 100))
    if "tj_max" in v and ds["접합온도_C"] is not None:
        out.append((ds["접합온도_C"], v["tj_max"]))
    if "vdo_margin" in v and ds["드롭아웃여유_mV"] is not None:
        out.append((ds["드롭아웃여유_mV"], v["vdo_margin"]))
    if "ton_ratio" in v and ds["필요on_time_ns"] is not None and sel.get("ton_min"):
        out.append((ds["필요on_time_ns"], v["ton_ratio"] * num(sel["ton_min"]["max"])))
    return out
