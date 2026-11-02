"""화면(app.py)용 판정표: 동결된 엔진의 저장된 추출 결과 + 설계 조건 → 항목별 판정표와 종합 판정

엔진은 고치지 않는다. 평가에서 쓴 최종 구성 `nam`(qwen2.5:14b + bge-m3)의 추출 결과(out/virtual_run/추출_*.json)를
그대로 읽고, 판정은 judge.judge와 internal.judge_internal이 한다. 그래서 화면의 판정은 평가 숫자와 같다(check_app.py로 확인).
이 파일은 판정 결과를 사람이 읽을 표(값·근거 쪽·계산식·여유)로 풀어 쓰기만 한다.
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "docs" / "사전테스트" / "판정파일럿"
sys.path.insert(0, str(PILOT))
from internal import NAMES as RULE_NAMES, choose_rules, judge_internal, needed  # noqa: E402
from judge import judge, num  # noqa: E402
from make_questions import load_parts  # noqa: E402

OUT = ROOT / "out" / "virtual_run"
CFG = "nam"
# 저장된 추출 결과: (파일, 출처 이름). holdout1은 nam 이전 구성(abs)으로만 돌려서 넣지 않음
SOURCES = [("추출_q14-bge.json", "개발"), ("추출_q14-bge_holdout2_참고.json", "holdout2(개발 참고)"),
           ("추출_q14-bge_holdout3.json", "holdout3(평가 끝)")]
STD_FILE = "추출_사내기준서_q14-bge.json"

PARAM_NAMES = {"vin": "입력 전압 범위", "vout": "출력 전압 범위", "iout": "출력 전류 최대값", "ta": "주변 온도 최대값",
               "tj": "접합 온도 최대값(TJ max)", "rtheta_ja": "열저항 RθJA(JEDEC)", "vdo": "드롭아웃 전압(VDO max)",
               "ton_min": "최소 on-time", "fsw": "스위칭 주파수 최대값", "dmax": "최대 듀티",
               "벅 발열(판정 범위 밖)": "벅 발열(판정 범위 밖)"}
# 확인할 쪽: 값을 찾지 못한 파라미터의 이름이 데이터시트 어느 쪽에 나오는지(사람이 열어 볼 쪽)
KEYWORDS = {"vin": r"input voltage", "vout": r"output voltage", "iout": r"output current",
            "ta": r"ambient temperature|operating temperature", "tj": r"junction temperature",
            "rtheta_ja": r"R\s*θ\s*JA|junction-to-ambient", "vdo": r"dropout", "ton_min": r"on[- ]?time",
            "fsw": r"switching frequency|oscillator frequency", "dmax": r"duty"}


def load():
    """(부품 정보, {(부품, 패키지): 추출 기록}, {제품군: 규칙 추출 기록})"""
    parts = load_parts()
    runs = {}
    for f, src in SOURCES:
        for r in json.loads((OUT / f).read_text(encoding="utf-8")):
            if r["cfg"] == CFG and (r["part"], r["pkg"]) not in runs:
                runs[(r["part"], r["pkg"])] = {**r, "출처": src}
    std = {r["line"]: r for r in json.loads((OUT / STD_FILE).read_text(encoding="utf-8"))}
    return parts, runs, std


def doc_path(doc):
    raw = ROOT / "data" / "raw" / f"{doc}.pdf"
    return raw if raw.exists() else ROOT / "data" / "synthetic" / f"{doc}.pdf"


def page_texts(doc):
    return [p.get_text() for p in pymupdf.open(doc_path(doc))]


def pages_to_check(texts, key):
    """파라미터 이름이 나오는 쪽 번호(1부터)"""
    pat = re.compile(KEYWORDS.get(key, r"$^"), re.I)
    return [i + 1 for i, t in enumerate(texts) if pat.search(t)]


def fmt(x, nd=3):
    v = num(x)
    return "-" if v is None else f"{v:.{nd}g}"


def pg(*rows):
    ps = sorted({r.get("page") for r in rows if r and num(r.get("page")) is not None}, key=num)
    return ", ".join(f"{int(num(p))}쪽" for p in ps) or "-"


def evaluate(part, pkg, cond, run, ptype, line=None, std=None):
    """cond: {vin, vout, iout, ta, heat_asked}. 반환: {"ds": judge 결과, "items": 항목 표, "internal": 사내 결과 또는 None,
    "rule_items": 사내 항목 표}"""
    c = {"type": ptype, "part": part, "pkg": pkg, **cond}
    ds = judge(run["추출"], c)
    sel, fails, borders, missing = ds["선택행"], ds["실패항목"], ds["경계항목"], ds["없는값"]
    vin, vout, iout, ta = cond["vin"], cond["vout"], cond["iout"], cond["ta"]

    def state(name, keys):
        if name in fails:
            return "실패"
        if name in borders:
            return "경계"
        if any(k in missing for k in keys):
            return "확인 안 됨"
        return "통과"

    items = []

    def add(name, value, page, formula, margin, st, keys):
        items.append({"항목": name, "판정": st, "데이터시트 값": value, "근거 쪽": page, "계산식": formula, "여유": margin,
                      "_keys": keys})

    lo, hi = sel.get("vin_min"), sel.get("vin_max")
    if lo and hi:
        a, b = num(lo["min"]), num(hi["max"])
        add("입력 전압", f"{fmt(a)} ~ {fmt(b)} V", pg(lo, hi), f"{fmt(a)} ≤ VIN {fmt(vin)} ≤ {fmt(b)}",
            f"{min(vin - a, b - vin):+.2f} V", state("입력 전압", ["vin"]), ["vin"])
    else:
        add("입력 전압", "확인 안 됨", "-", "-", "-", "확인 안 됨", ["vin"])
    lo, hi = sel.get("vout_min"), sel.get("vout_max")
    if lo or hi:
        a, b = (num(lo["min"]) if lo else None), (num(hi["max"]) if hi else None)
        ms = [m for m in ((vout - a) if a is not None else None, (b - vout) if b is not None else None) if m is not None]
        add("출력 전압", f"{fmt(a)} ~ {fmt(b)} V", pg(lo, hi),
            f"{fmt(a) if a is not None else ''}{' ≤ ' if a is not None else ''}VOUT {fmt(vout)}{' ≤ ' + fmt(b) if b is not None else ''}",
            f"{min(ms):+.2f} V", state("출력 전압", []), ["vout"])
    else:
        add("출력 전압", "값 없음", "-", "-", "-", "건너뜀", ["vout"])
    r = sel.get("iout")
    if r:
        m = num(r["max"])
        src = {"roc": "권장 동작 조건", "features": "1쪽 특징"}.get(str(r.get("source", "")).lower(), "")
        add("출력 전류", f"최대 {fmt(m)} A" + (f" ({src})" if src else ""), pg(r), f"IOUT {fmt(iout)} ≤ {fmt(m)}",
            f"{m - iout:+.3g} A ({iout / m:.0%} 사용)", state("출력 전류", ["iout"]), ["iout"])
    else:
        add("출력 전류", "확인 안 됨", "-", "-", "-", "확인 안 됨", ["iout"])
    r = sel.get("ta")
    if r:
        m = num(r["max"])
        add("주변 온도", f"최대 {fmt(m)} °C", pg(r), f"TA {fmt(ta)} ≤ {fmt(m)}", f"{m - ta:+.0f} °C",
            state("주변 온도", []), ["ta"])
    else:
        add("주변 온도", "값 없음", "-", "-", "-", "건너뜀", ["ta"])

    if ptype == "LDO":
        tjr, rth = sel.get("tj"), sel.get("rtheta_ja")
        if tjr and rth and ds["접합온도_C"] is not None:
            th = num(rth.get("typ")) if num(rth.get("typ")) is not None else num(rth["max"])
            tjm, tj = num(tjr["max"]), ds["접합온도_C"]
            add("열", f"RθJA {fmt(th)} °C/W (JEDEC), TJ max {fmt(tjm)} °C", pg(tjr, rth),
                f"TJ = TA + RθJA×(VIN−VOUT)×IOUT = {fmt(ta)} + {fmt(th)}×{vin - vout:.3g}×{fmt(iout)} = {tj:.1f} °C ≤ {fmt(tjm)}",
                f"{tjm - tj:+.1f} °C (경계: 10 °C 미만)", state("열", ["tj", "rtheta_ja"]), ["tj", "rtheta_ja"])
        else:
            got = [f"RθJA {fmt(rth.get('typ') or rth.get('max'))} °C/W" if rth else "RθJA 확인 안 됨",
                   f"TJ max {fmt(tjr['max'])} °C" if tjr else "TJ max 확인 안 됨"]
            add("열", ", ".join(got), pg(tjr, rth), "TJ = TA + RθJA×(VIN−VOUT)×IOUT", "-", "확인 안 됨",
                ["tj", "rtheta_ja"])
        r = sel.get("vdo")
        if r:
            m, mg = num(r["max"]), ds["드롭아웃여유_mV"]
            cond_txt = ", ".join(x for x in (f"IOUT {fmt(r.get('iout_A'))} A" if num(r.get("iout_A")) is not None else "",
                                            f"TJ ≤ {fmt(r.get('tj_max_C'))} °C" if num(r.get("tj_max_C")) is not None else "") if x)
            add("드롭아웃", f"VDO max {fmt(m)} mV" + (f" ({cond_txt})" if cond_txt else ""), pg(r),
                f"(VIN−VOUT)×1000 − VDO max = {(vin - vout) * 1000:.0f} − {fmt(m)} = {mg:.0f} mV ≥ 0",
                f"{mg:+.0f} mV (경계: 50 mV 미만)", state("드롭아웃", ["vdo"]), ["vdo"])
        else:
            add("드롭아웃", "확인 안 됨", "-", "(VIN−VOUT)×1000 − VDO max", "-", "확인 안 됨", ["vdo"])
    else:
        ton, fsw = sel.get("ton_min"), sel.get("fsw")
        if ton and fsw and ds["필요on_time_ns"] is not None:
            t, f, req = num(ton["max"]), num(fsw["max"]), ds["필요on_time_ns"]
            add("최소 on-time", f"ton,min max {fmt(t)} ns, fsw max {fmt(f)} kHz", pg(ton, fsw),
                f"(VOUT/VIN)/fsw = ({fmt(vout)}/{fmt(vin)})/{fmt(f)} kHz = {req:.1f} ns ≥ {fmt(t)}",
                f"{req / t:.2f}배 (경계: 1.1배 미만)", state("최소 on-time", ["fsw"]), ["ton_min", "fsw"])
        elif ton:
            add("최소 on-time", f"ton,min max {fmt(ton['max'])} ns, fsw 확인 안 됨", pg(ton), "(VOUT/VIN)/fsw max", "-",
                "확인 안 됨", ["fsw"])
        else:
            add("최소 on-time", "사양 없음", "-", "-", "-", "건너뜀", ["ton_min"])
        r = sel.get("dmax")
        if r:
            d = num(r["min"])
            add("최대 듀티", f"Dmax min {fmt(d)} %", pg(r), f"VOUT/VIN = {vout / vin:.1%} ≤ {fmt(d)} %",
                f"{d - vout / vin * 100:+.1f} %p", state("최대 듀티", []), ["dmax"])
        else:
            add("최대 듀티", "사양 없음", "-", "-", "-", "건너뜀", ["dmax"])
        if cond.get("heat_asked"):
            add("발열", "-", "-", "벅의 발열은 판정하지 않음", "-", "판정 범위 밖", [])

    out = {"ds": ds, "items": items, "internal": None, "rule_items": []}
    if line and std:
        st = std[line]
        ji = judge_internal(ds, c, st["rules"], st["excluded"], line)
        chosen, excl, rev = choose_rules(st["rules"], st["excluded"], line)
        out["internal"], out["rev"] = ji, rev
        if not excl:
            out["rule_items"] = rule_items(ds, c, chosen)
    return out


def rule_items(ds, c, chosen):
    """사내 항목 표: 규칙 값과 근거 쪽, 데이터시트 값으로 만든 한계, 지켰는지(데이터시트 값이 없으면 계산 못 함)"""
    sel, rows = ds["선택행"], []
    for item in needed(ds, c):
        r = chosen.get(item)
        if r is None:
            rows.append({"항목": RULE_NAMES[item], "판정": "규칙 없음", "사내 기준": "-", "근거 쪽": "-", "계산식": "-"})
            continue
        v = num(r["value"])
        base = {"항목": RULE_NAMES[item], "사내 기준": f"{fmt(v)}{'%' if item.endswith('_use') else ''} ({r.get('scope')})",
                "근거 쪽": pg(r)}
        try:
            if item == "vin_use":
                lim = num(sel["vin_max"]["max"]) * v / 100
                ok, f = c["vin"] <= lim, f"VIN {fmt(c['vin'])} V (기준: VIN max × {fmt(v)}% = {lim:.3g} V 이하)"
            elif item == "iout_use":
                lim = num(sel["iout"]["max"]) * v / 100
                ok, f = c["iout"] <= lim, f"IOUT {fmt(c['iout'])} A (기준: IOUT max × {fmt(v)}% = {lim:.3g} A 이하)"
            elif item == "tj_max":
                ok, f = ds["접합온도_C"] <= v, f"TJ {ds['접합온도_C']:.1f} °C (기준: {fmt(v)} °C 이하)"
            elif item == "vdo_margin":
                ok, f = ds["드롭아웃여유_mV"] >= v, f"드롭아웃 여유 {ds['드롭아웃여유_mV']:.0f} mV (기준: {fmt(v)} mV 이상)"
            else:
                lim = v * num(sel["ton_min"]["max"])
                ok, f = ds["필요on_time_ns"] >= lim, f"필요 on-time {ds['필요on_time_ns']:.1f} ns (기준: ton,min × {fmt(v)} = {lim:.3g} ns 이상)"
            rows.append({**base, "판정": "지킴" if ok else "어김", "계산식": f})
        except (KeyError, TypeError):   # 데이터시트 값이 없어 계산할 수 없음
            rows.append({**base, "판정": "계산 못 함", "계산식": "데이터시트 값 확인 안 됨"})
    return rows
