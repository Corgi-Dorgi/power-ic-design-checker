"""판정 문항 자동 생성: 부품 정답 행 목록 + 판정 엔진으로 조건을 찾고 정답을 계산한다

부품·패키지마다 목표 판정(적합, 경계, 부적합-항목, 판정 불가)을 정하고, 조건(VIN·VOUT·IOUT·TA)을 무작위로 뽑아
judge(정답 행 목록)가 목표대로 나오는 조건을 고른다. 정답은 사람이 아니라 판정 엔진이 계산한다.
  - 부품·패키지당 최대 4문항 (같은 부품 문항은 값 하나가 틀리면 함께 뒤집혀 서로 독립이 아님)
  - 경계 문항은 경계 구간의 한가운데: 드롭아웃 여유 약 25 mV, TJ max - 5°C 근처, 필요한 on-time 약 1.05 × ton,min
  - 계산값이 판정 기준선(VDO max, VDO max + 50 mV, TJ max, TJ max - 10, 온도 행이 바뀌는 85°C, ton,min, 1.1 × ton,min,
    각 범위의 끝값)에서 ±2% 안이면 버림 (허용 오차 안의 작은 차이로 판정이 뒤집히지 않게)
  - 값을 지운 가상 부품은 지운 값 때문에 판정 불가가 되는 문항만 만듦 (다른 실패가 있으면 부적합이 되므로 버림)
  - 홀드아웃: 종류 × 정답 판정 묶음마다 20%를 무작위로 떼어 둠(split). 이전 questions.json에 있던 문항은 분할을 유지함
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "사전테스트" / "판정파일럿"))
from judge import as_rows, judge, num, pick, pkg_aliases, rows  # noqa: E402
from parts import ALL_SPEC as SPEC, BUCK_PKG, HOLDOUT2, HOLDOUT3  # noqa: E402

SYN = ROOT / "data" / "synthetic"
OUT = ROOT / "data" / "questions.json"
MAX_PER_PKG, EDGE, HOLDOUT = 4, 0.02, 0.2


TARGETS = {
    "LDO": [("적합", None), ("경계", "드롭아웃"), ("경계", "열"), ("부적합", "드롭아웃"), ("부적합", "열"),
            ("부적합", "출력 전류"), ("부적합", "주변 온도")],
    "벅": [("적합", None), ("경계", "최소 on-time"), ("부적합", "최소 on-time"), ("부적합", "출력 전류"),
           ("부적합", "최대 듀티"), ("부적합", "입력 전압"), ("판정 불가", "벅 발열")],
}
VOUTS = [0.8, 1.0, 1.05, 1.2, 1.5, 1.8, 2.5, 2.8, 3.0, 3.3, 5.0, 12.0, 15.0]


def load_parts():
    """{부품: {"doc", "type", "kind", "origin", "rows", "deleted"}} — 공개 원본 + 가상 부품.
    새 홀드아웃(HOLDOUT2) 원본과 그 가상 사본은 맨 뒤, 세 번째(HOLDOUT3)는 그 뒤: 기존 문항의 번호(Q001~)와 순서가 그대로"""
    virt = json.loads((SYN / "virtual_specs.json").read_text(encoding="utf-8"))
    parts = {}
    for wave in (0, 2, 3):
        for p, s in SPEC.items():
            if holdout_wave(p) == wave:
                parts[p] = {**s, "kind": "공개 원본", "origin": p, "deleted": {}}
        for p, s in virt.items():
            if holdout_wave(s["origin"]) == wave:
                parts[p] = {**s, "kind": "가상 " + s["kind"]}
    return parts


def holdout_wave(origin):
    """원본 부품이 속한 새 홀드아웃: 2(holdout2), 3(holdout3), 0(처음 부품)"""
    return 2 if origin in HOLDOUT2 else 3 if origin in HOLDOUT3 else 0


def packages(name, part):
    """[(코드, 이름)] — LDO는 JEDEC RθJA가 있는 패키지(값을 지운 사본은 지운 패키지만), 벅은 BUCK_PKG"""
    if part["type"] == "벅":
        return BUCK_PKG[part["origin"]]
    rs = part["rows"]
    names = {r["code"]: r.get("name") for r in as_rows(rs.get("package_names"))}
    if part["deleted"].get("rtheta_ja"):
        orig = SPEC[part["origin"]]["rows"]
        gone = {p for r in orig["rtheta_ja"] for p in r.get("packages", [])
                if str(r.get("board", "JEDEC")).upper() == "JEDEC"} - \
               {p for r in rs["rtheta_ja"] for p in r.get("packages", []) if str(r.get("board", "JEDEC")).upper() == "JEDEC"}
        return [(p, names.get(p)) for p in sorted(gone)]
    # 같은 패키지의 JEDEC 행이 여럿일 수 있음(LP2985·TPS736 신형/구형 실리콘) → 한 번만
    return list(dict.fromkeys((p, names.get(p)) for r in rs["rtheta_ja"]
                              if str(r.get("board", "JEDEC")).upper() == "JEDEC" for p in r.get("packages", [])))


def limits(spec, cond):
    """판정에 쓰는 기준값 (judge가 고르는 행과 같은 규칙)"""
    names = pkg_aliases(spec, cond["pkg"])

    def R(k):
        return rows(spec, k, cond["part"], names)
    roc = [r for r in R("iout") if str(r.get("source", "")).lower() == "roc"]
    get = lambda r, c: num(r[c]) if r else None  # noqa: E731
    return {"vin_min": get(pick(R("vin"), "min", "max"), "min"), "vin_max": get(pick(R("vin"), "max", "min"), "max"),
            "vout_min": get(pick(R("vout"), "min", "max"), "min"), "vout_max": get(pick(R("vout"), "max", "min"), "max"),
            "iout": get(pick(roc, "max", "min") or pick(R("iout"), "max", "min"), "max"),
            "ta": get(pick(R("ta"), "max", "min"), "max"), "tj": get(pick(R("tj"), "max", "min"), "max"),
            "ton": get(pick(R("ton_min"), "max", "max"), "max")}


def near_edge(cond, ans, lim):
    """계산값이 판정 기준선의 ±EDGE 안이면 True"""
    pairs = [(cond["vin"], lim["vin_min"]), (cond["vin"], lim["vin_max"]), (cond["vout"], lim["vout_min"]),
             (cond["vout"], lim["vout_max"]), (cond["iout"], lim["iout"]), (cond["ta"], lim["ta"])]
    if ans["접합온도_C"] is not None:
        pairs += [(ans["접합온도_C"], lim["tj"]), (ans["접합온도_C"], lim["tj"] - 10), (ans["접합온도_C"], 85)]
    vdo = ans["선택행"].get("vdo")
    if vdo:
        d = (cond["vin"] - cond["vout"]) * 1000
        pairs += [(d, num(vdo["max"])), (d, num(vdo["max"]) + 50)]
    if ans["필요on_time_ns"] is not None and lim["ton"]:
        pairs += [(ans["필요on_time_ns"], lim["ton"]), (ans["필요on_time_ns"], 1.1 * lim["ton"])]
    return any(b is not None and abs(a - b) <= EDGE * abs(b) for a, b in pairs)


def mid_band(ans, item, lim):
    """경계 문항이 경계 구간의 한가운데인지"""
    if item == "드롭아웃":
        return 15 <= ans["드롭아웃여유_mV"] <= 35
    if item == "열":
        return lim["tj"] - 7 <= ans["접합온도_C"] <= lim["tj"] - 3
    if item == "최소 on-time":
        return 1.03 <= ans["필요on_time_ns"] / lim["ton"] <= 1.07
    return False


def hits(ans, target, deleted):
    verdict, item = target
    if ans["판정"] != verdict:
        return False
    if verdict == "적합":
        return True
    if verdict == "경계":
        return ans["경계항목"] == [item]
    if verdict == "부적합":
        return ans["실패항목"] == [item]                  # 실패 이유가 하나뿐인 문항만 (채점이 분명하게)
    if item == "벅 발열":
        return ans["없는값"] == ["벅 발열(판정 범위 밖)"]
    # 지운 값 때문에만 판정 불가. 경계 항목도 없게 함(값을 찾았다면 적합이었을 조건)
    return bool(ans["없는값"]) and all(k in deleted for k in ans["없는값"]) and not ans["경계항목"]


def candidates(part, lim, rng, target):
    """조건 후보 하나. 목표에 따라 VIN을 드롭아웃·경계 근처로 당겨서 뽑음"""
    lo_out, hi_out = lim["vout_min"] or 0.6, lim["vout_max"] or 30
    vout = rng.choice([v for v in VOUTS if lo_out <= v <= hi_out] or [lo_out])
    imax = lim["iout"] or 1
    ta = rng.choice([25, 40, 50, 60, 70, 85])
    if part["type"] == "LDO":
        iout = round(imax * rng.choice([0.2, 0.3, 0.5, 0.6, 0.8, 1.0]), 3)
        head = rng.choice([0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0, 3.0, 5.0])
        vin = vout + head
    else:
        iout = round(imax * rng.choice([0.3, 0.5, 0.7, 0.9]), 2)
        vin = rng.choice([5, 9, 12, 15, 19, 24, 28])
        vout = rng.choice([v for v in VOUTS if lo_out <= v <= min(hi_out, vin * 0.9)] or [lo_out])
    verdict, item = target
    if item == "출력 전류" and verdict == "부적합":
        iout = round(imax * rng.choice([1.2, 1.3, 1.5]), 3)
    if item == "주변 온도":
        ta = (lim["ta"] or 85) + rng.choice([5, 10, 15])
    if item == "입력 전압":
        vin = (lim["vin_max"] or 20) + rng.choice([2, 4, 6])
    return dict(vin=round(vin, 2), vout=vout, iout=iout, ta=ta)


def refine(part, spec, cond, target, rng):
    """경계·드롭아웃 목표는 VIN을 계산해서 맞춤 (무작위로는 거의 안 나옴)"""
    verdict, item = target
    ans = judge(spec, cond)
    vdo = ans["선택행"].get("vdo")
    if item == "드롭아웃" and vdo:
        margin = rng.uniform(18, 32) if verdict == "경계" else -rng.uniform(0.15, 0.5) * num(vdo["max"])
        cond = {**cond, "vin": round(cond["vout"] + (num(vdo["max"]) + margin) / 1000, 3)}
    if item == "열" and part["type"] == "LDO":
        lim = limits(spec, cond)
        rth = ans["선택행"].get("rtheta_ja")
        if rth and lim["tj"]:
            want = lim["tj"] - rng.uniform(4, 6) if verdict == "경계" else lim["tj"] + rng.uniform(15, 60)
            p = (want - cond["ta"]) / num(rth["typ"])                     # 필요한 손실 (W)
            if p > 0:
                cond = {**cond, "iout": round(p / (cond["vin"] - cond["vout"]), 3)} if cond["vin"] > cond["vout"] else cond
    if item == "최소 on-time" and part["type"] == "벅":
        lim = limits(spec, cond)
        fsw = ans["선택행"].get("fsw")
        if lim["ton"] and fsw:
            k = rng.uniform(1.04, 1.06) if verdict == "경계" else rng.uniform(0.5, 0.85)
            duty = k * lim["ton"] * 1e-9 * num(fsw["max"]) * 1e3
            cond = {**cond, "vout": round(duty * cond["vin"], 3)}
    if item == "최대 듀티" and part["type"] == "벅":
        d = ans["선택행"].get("dmax")
        if d:
            cond = {**cond, "vin": 5.0, "vout": round(5.0 * num(d["min"]) / 100 * rng.uniform(1.05, 1.1), 3)}
    return cond


def make(name, part, pkg, target, rng, tries=3000):
    for _ in range(tries):
        cond = {"type": part["type"], "part": name, "pkg": pkg, "heat_asked": target[1] == "벅 발열"}
        cond.update(candidates(part, limits(part["rows"], {**cond, "vin": 0, "vout": 0, "iout": 0, "ta": 0}), rng, target))
        cond = refine(part, part["rows"], cond, target, rng)
        if cond["iout"] <= 0 or cond["vin"] <= cond["vout"]:
            continue
        ans = judge(part["rows"], cond)
        lim = limits(part["rows"], cond)
        if not hits(ans, target, part["deleted"]) and not (part["deleted"] and hits(ans, ("판정 불가", None), part["deleted"])):
            continue
        if near_edge(cond, ans, lim):
            continue
        if target[0] == "경계" and not mid_band(ans, target[1], lim):
            continue
        return cond, ans
    return None


def qkey(q):
    return q["part"], q["pkg"], json.dumps(q["cond"], sort_keys=True)


def split(qs, rng, prev=None):
    """종류(공개 원본 / 가상 값변경 / 가상 값삭제) × 정답 판정 묶음마다 HOLDOUT 비율(반올림, 최소 1)을 홀드아웃으로 뗌.
    문항 단위로 무작위로 떼면 작은 묶음이 홀드아웃에서 빠짐(이전 분할: 공개 원본 4, 값삭제 0)
    prev(이전 questions.json의 문항 → 분할)에 있는 문항은 분할을 그대로 둠: 개발 중에 본 문항이 홀드아웃으로 옮겨 가면
    홀드아웃이 오염되므로, 부품을 더할 때는 새 문항만 나눔"""
    prev = prev or {}
    groups = {}
    for q in qs:
        if holdout_wave(q["origin"]):   # 새 홀드아웃 부품의 문항은 모두 holdout2·holdout3 (개발에 쓰지 않음)
            q["split"] = f"holdout{holdout_wave(q['origin'])}"
        elif qkey(q) in prev:
            q["split"] = prev[qkey(q)]
        else:
            groups.setdefault((q["kind"], q["gold"]["판정"]), []).append(q)
    for _, g in sorted(groups.items()):
        pick = set(rng.sample(range(len(g)), max(1, round(len(g) * HOLDOUT)) if len(g) > 1 else 0))
        for i, q in enumerate(g):
            q["split"] = "holdout" if i in pick else "dev"


def text(name, pkg, pkg_name, c):
    p = f"{pkg} 패키지, {pkg_name}" if pkg_name else f"{pkg} 패키지"
    cur = f"{c['iout'] * 1000:g} mA" if c["iout"] < 1 else f"{c['iout']:g} A"
    q = f"{name}({p})로 입력 {c['vin']:g} V를 출력 {c['vout']:g} V로, {cur}, 주변 온도 {c['ta']:g}°C에서 써도 되나요?"
    return q + (" 발열까지 판정해 주세요." if c.get("heat_asked") else "")


def main(seed=7):
    parts, qs, short = load_parts(), [], []
    for name, part in parts.items():
        rng = random.Random(f"{seed}:{name}")   # 부품마다 따로: 부품을 더해도 다른 부품의 문항이 바뀌지 않음
        deleted = part["deleted"]
        part_made = 0   # 값삭제 사본은 사본당 MAX_PER_PKG까지(패키지가 많은 사본 하나에 판정 불가 문항이 몰리지 않게)
        for pkg, pkg_name in packages(name, part):
            if deleted and part_made >= MAX_PER_PKG:
                break
            if deleted:   # 값을 지운 사본: 판정 불가 문항 2개 (지운 값 말고는 실패가 없는 조건)
                targets = [("판정 불가", None)] * 2
            else:
                rest = TARGETS[part["type"]][1:]
                targets = [TARGETS[part["type"]][0]] + rng.sample(rest, len(rest))   # 적합 하나는 항상 넣음
            made = 0
            for t in targets:
                if made >= (2 if deleted else MAX_PER_PKG):
                    break
                got = make(name, part, pkg, t, rng)
                if got is None:
                    short.append((name, pkg, t))
                    continue
                c, ans = got
                made += 1
                part_made += 1
                qs.append({"id": f"Q{len(qs) + 1:03d}", "part": name, "pkg": pkg, "doc": part["doc"], "kind": part["kind"],
                           "origin": part["origin"], "target": list(t),
                           "cond": {k: c[k] for k in ("vin", "vout", "iout", "ta", "heat_asked")},
                           "question": text(name, pkg, pkg_name, c),
                           "gold": {k: ans[k] for k in ("판정", "실패항목", "경계항목", "없는값", "접합온도_C",
                                                         "드롭아웃여유_mV", "필요on_time_ns")}})
    prev = {qkey(q): q["split"] for q in json.loads(OUT.read_text(encoding="utf-8"))} if OUT.exists() else {}
    split(qs, random.Random(seed + 1), prev)
    OUT.write_text(json.dumps(qs, ensure_ascii=False, indent=1), encoding="utf-8")
    return qs, short


if __name__ == "__main__":
    from collections import Counter
    qs, short = main()
    print(f"{len(qs)}문항 → {OUT}")
    print("종류:", dict(Counter(q["kind"] for q in qs)))
    print("판정:", dict(Counter(q["gold"]["판정"] for q in qs)))
    print("목표:", dict(Counter(" ".join(x for x in q["target"] if x) for q in qs)))
    print("분할:", dict(Counter(q["split"] for q in qs)))
    print("부품·패키지당 최대:", max(Counter((q["part"], q["pkg"]) for q in qs).values()))
    print("못 만든 목표:", len(short), Counter(f"{t[0]} {t[1] or ''}" for _, _, t in short).most_common())
