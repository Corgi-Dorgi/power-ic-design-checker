"""표 열 표시: 쪽 텍스트의 표 숫자에 어느 열(MIN·NOM·TYP·MAX)에 있는지 붙인다

쪽 텍스트(get_text)는 칸 위치를 잃어서, 값이 하나뿐인 행(LP5907 드롭아웃 '250')이 MIN·TYP·MAX 중 어디인지 알 수 없다.
PyMuPDF find_tables는 이 데이터시트들에서 MIN·TYP·MAX 칸을 한 칸으로 합치고 소수점을 떼어 놓아(193.4 → '1934\\n.')
쓸 수 없었다. 그래서 단어 좌표를 쓴다.
  1. 같은 줄에 MIN·TYP·MAX(또는 NOM) 머리글이 있는 줄을 표 머리글로 봄
  2. 머리글 아래부터 다음 머리글(또는 쪽 끝)까지를 그 표의 영역으로 봄
  3. 영역 안의 숫자 단어가 어느 머리글 열 아래에 있는지(가로 위치) 보고 '250[MAX]'처럼 표시
  4. 줄 단위로 왼쪽부터 다시 이어 붙임
"""
import re

from judge import as_list, as_rows

COLS = ("MIN", "NOM", "TYP", "MAX")
NUM = re.compile(r"^[–−-]?\d+(\.\d+)?%?$")


def _lines(words, tol=2.5):
    """단어를 줄로 묶음 (세로 중심이 tol 안이면 같은 줄)"""
    out = []
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        y = (w[1] + w[3]) / 2
        if out and abs(out[-1][0] - y) <= tol:
            out[-1][1].append(w)
        else:
            out.append([y, [w]])
    return [(y, sorted(ws, key=lambda w: w[0])) for y, ws in out]


def _headers(lines):
    """[(y, {열이름: x중심})] — MIN·TYP·MAX 중 둘 이상이 있는 줄"""
    hs = []
    for y, ws in lines:
        cols = {w[4].upper(): (w[0] + w[2]) / 2 for w in ws if w[4].upper() in COLS}
        if len(cols) >= 2 and ("MAX" in cols or "TYP" in cols):
            hs.append((y, cols))
    return hs


def _column(x, cols):
    """x가 들어가는 열. 열 사이 경계는 이웃 머리글 중심의 가운데, 양 끝은 간격의 절반만큼"""
    names = sorted(cols, key=cols.get)
    xs = [cols[n] for n in names]
    gap = min(b - a for a, b in zip(xs, xs[1:])) if len(xs) > 1 else 30
    for i, n in enumerate(names):
        lo = (xs[i - 1] + xs[i]) / 2 if i else xs[i] - gap / 2
        hi = (xs[i] + xs[i + 1]) / 2 if i + 1 < len(xs) else xs[i] + gap / 2
        if lo <= x < hi:
            return n
    return None


TAGGED = re.compile(r"([–−-]?\d+(?:\.\d+)?)%?\[(MIN|NOM|TYP|MAX)\]")
COL = {"MIN": "min", "NOM": "typ", "TYP": "typ", "MAX": "max"}
# 파라미터마다 표 행 근처에 나오는 이름 (같은 숫자가 여러 열에 있을 때 가장 가까운 쪽을 고르는 데 씀)
# 시험 조건에도 나오는 기호(VIN, VO =, IOUT =)는 넣지 않음 — 조건 줄에 붙으면 엉뚱한 숫자(TPS56x200 7[TYP] ms)를 고침
KEYWORDS = {"vin": ["input voltage", "input supply voltage"], "vout": ["output voltage"],
            "iout": ["output current"], "ta": ["ambient"], "tj": ["junction temperature"],
            "vdo": ["dropout"], "ton_min": ["on time", "on-time"], "fsw": ["switching frequency"], "dmax": ["duty"]}
# 값 줄 끝에 적힌 단위 (judge.to_base가 판정 단위로 바꿈)
UNIT_END = re.compile(r"(?:^|\s)(mV|V|mA|A|µA|μA|uA|ns|µs|μs|us|kHz|MHz)\s*$")


NEAR = 20   # 파라미터 이름 줄과 값 줄 사이 최대 거리(줄). TLV755P 드롭아웃 표는 이름 줄이 32행 표의 가운데에 있음
UNIT_KEYS = {"vin", "vout", "iout", "vdo", "ton_min", "fsw"}   # judge.BASE와 같은 파라미터


def fix_columns(spec, tagged_text):
    """LLM이 뽑은 행의 min/typ/max를 근거 텍스트의 열 표시대로 바로잡음. 반환: (고친 사양, 고친 내역)

    값 v가 근거에서 'v[MAX]'처럼 열 표시와 함께 나오면, 그 파라미터 이름(KEYWORDS)이 나오는 줄에서 가장 가까운 위치의 열로
    옮김. 같은 숫자가 다른 행에 다른 열로 있어도(LP5907의 250[TYP]·250[MAX]) 가까운 쪽을 고름. 가장 가까워도 NEAR줄보다 멀면
    다른 파라미터의 숫자로 보고 건드리지 않음(TPS54331 VOUT 0.8과 기준 전압 0.8[TYP]). 옮길 칸에 값이 있으면 건드리지 않음.
    """
    lines = tagged_text.splitlines()
    where = {}   # 숫자 → [(줄 번호, 열)]
    for i, l in enumerate(lines):
        for m in TAGGED.finditer(l):
            where.setdefault(float(m.group(1).replace("–", "-").replace("−", "-")), []).append((i, COL[m.group(2).upper()]))
    fixed, log = {}, []
    for key, rs in (spec if isinstance(spec, dict) else {}).items():
        if key not in KEYWORDS or not isinstance(rs, (list, dict)):
            fixed[key] = rs
            continue
        anchors = [i for i, l in enumerate(lines) if any(k in l.lower() for k in KEYWORDS[key])]
        out = []
        for r in ([rs] if isinstance(rs, dict) else rs):
            if not isinstance(r, dict):
                continue
            r = dict(r)
            for c in ("min", "typ", "max"):
                v = num(r.get(c))
                hits = where.get(v) if v is not None else None
                if not hits:
                    continue
                if not anchors:
                    continue
                # 행의 조건(출력 전압 구간·패키지)이 적힌 줄을 먼저, 그다음 파라미터 이름에서 가장 가까운 줄의 열을 씀.
                # NEAR줄보다 멀면 다른 파라미터의 같은 숫자로 보고 건드리지 않음
                # (TLV755P: 325가 1.8~2.5 V 85°C 행의 TYP과 2.5~3.3 V 125°C 행의 MAX에 모두 있음)
                conds = _cond_patterns(r)
                _, dist, want, at = min((-sum(bool(p.search(lines[i])) for p in conds),
                                         min(abs(i - a) for a in anchors), col, i) for i, col in hits)
                if dist > NEAR:
                    continue
                u = UNIT_END.search(lines[at])
                if u and key in UNIT_KEYS and r.get("unit") != u.group(1):
                    log.append(f"{key} {v}: 단위 {r.get('unit')} → {u.group(1)}")
                    r["unit"] = u.group(1)
                if want != c and num(r.get(want)) is None:
                    r[want], r[c] = r[c], None
                    log.append(f"{key} {v}: {c} → {want}")
            out.append(r)
        fixed[key] = out
    return fixed, log


NUMBER = re.compile(r"(?<![\d.])\d+(?:\.\d+)?")
VALS = ("min", "typ", "max")
# 배율 바로잡기 규칙 하나: 행의 값이 근거에 하나도 없고 1000으로 나눈 값은 모두 있으면 ÷1000(LLM이 mV·mA로 적음).
# 근거 없이 크기만 보고 고치지 않음. 단계 → [(파라미터, 칸, 대조할 근거, 고칠 행인지)]
#   tagged: 열 표시가 붙은 표 칸 숫자만, all: 근거의 모든 숫자(1쪽 특징 줄·조건 문장은 열 표시가 없음)
#   단위를 'mA'처럼 적은 행은 judge.to_base가 바꾸므로 건드리지 않음
MILLI = {
    "mv": [("vin", VALS, "tagged", lambda r: not r.get("unit")),     # vin·vout 1.45 V → 1450 (LDO 드롭아웃 mV 단위를 씀)
           ("vout", VALS, "tagged", lambda r: not r.get("unit"))],
    "ma": [("iout", VALS, "all", lambda r: not r.get("unit"))],     # iout 2 A → 2000 ('3-A output current')
    "dmv": [("vdo", ("vout_min", "vout_max"), "all", lambda r: True)],   # 드롭아웃 행의 출력 전압 구간 0.6 V → 600
}
WHAT = {"mv": "mV → V", "ma": "mA → A", "dmv": "출력 전압 구간 mV → V"}


def fix_milli(spec, tagged_text, steps):
    """steps(MILLI의 단계 이름들) 순서대로 배율 바로잡기. 반환: (고친 사양, 고친 내역). qwen2.5:14b 오류"""
    seen = {"tagged": {round(num(m.group(1)), 6) for m in TAGGED.finditer(tagged_text) if num(m.group(1)) is not None},
            "all": {round(float(m.group()), 6) for m in NUMBER.finditer(tagged_text)}}
    fixed, log = dict(spec) if isinstance(spec, dict) else {}, []
    for step in steps:
        for key, cols, where, ok in MILLI[step]:
            rs = as_rows(fixed.get(key))
            if not rs:
                continue
            out = []
            for r in rs:
                vals = {c: num(r.get(c)) for c in cols if num(r.get(c)) is not None}
                if (vals and ok(r) and not any(round(v, 6) in seen[where] for v in vals.values())
                        and all(round(v / 1000, 6) in seen[where] for v in vals.values())):
                    r = {**r, **{c: v / 1000 for c, v in vals.items()}}
                    log.append(f"{key} {sorted(vals.values())}: {WHAT[step]}")
                out.append(r)
            fixed[key] = out
    return fixed, log


TEMP_KEYS = ("ta", "tj")


def drop_untagged_temps(spec, tagged_text):
    """ta·tj 행의 값이 근거의 열 표시 숫자(표의 MIN/MAX 칸)에 하나도 없으면 버림. 반환: (고친 사양, 고친 내역)
    k4로 응용 예시 쪽이 함께 검색되면 '주변 온도 55°C에서 설계' 같은 문장 숫자를 주변 온도 한계로 뽑는 오류가 생김.
    주변 온도는 없으면 판정을 건너뛰므로 버리는 쪽이 안전함(qwen2.5:14b + bge-m3 + k4 오류)"""
    return drop_untagged(spec, tagged_text, TEMP_KEYS)


def drop_untagged_dropout(spec, tagged_text):
    """vdo 행의 typ·max가 근거의 열 표시 숫자(표 칸)에 하나도 없으면 버림. 반환: (고친 사양, 고친 내역)
    드롭아웃 표의 값을 지운 문서에서 빈 행('VDO Dropout voltage ... mV')을 보고 같은 쪽의 조건 숫자(IOUT = 500 mA)를
    값으로 지어내는 오류를 막음. 정답 드롭아웃 값은 모두 표 칸 값임(값이 없으면 판정 불가가 맞음)"""
    return drop_untagged(spec, tagged_text, ("vdo",))


def drop_untagged(spec, tagged_text, keys):
    seen = {round(num(m.group(1)), 6) for m in TAGGED.finditer(tagged_text) if num(m.group(1)) is not None}
    fixed, log = dict(spec) if isinstance(spec, dict) else {}, []
    for key in keys:
        rs = as_rows(fixed.get(key))
        if not rs:
            continue
        out = []
        for r in rs:
            vals = [num(r.get(c)) for c in ("min", "typ", "max") if num(r.get(c)) is not None]
            if vals and not any(round(v, 6) in seen for v in vals):
                log.append(f"{key} {vals}: 표 칸에 없는 값 → 버림")
                continue
            out.append(r)
        fixed[key] = out
    return fixed, log


CURRENT = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(mA|A)\b")


def ground_dropout_current(spec, tagged_text):
    """vdo 행의 조건 전류(iout_A)가 근거의 전류 표기('IOUT = 150 mA', '0.5 A')에 없으면 그 행을 버림. 반환: (고친 사양, 고친 내역)
    LP2985처럼 드롭아웃 표 바로 뒤에 GND 핀 전류 표(µA)가 이어지면 그 행까지 드롭아웃으로 읽고 원문에 없는 전류(0.5·1.5 A)를
    붙이는 오류가 생김. 버리면 해당 전류 이상의 행이 없어져 판정 불가가 되므로, 엉뚱한 작은 값으로 '적합'이 나오는 것보다
    안전함(qwen2.5:14b 오류). 근거에 전류 표기가 하나도 없으면 건드리지 않음"""
    amps = {round(float(v) / (1000 if u == "mA" else 1), 6) for v, u in CURRENT.findall(tagged_text)}
    rs = as_rows(spec.get("vdo")) if isinstance(spec, dict) else []
    if not amps or not rs:
        return spec, []
    fixed, log = [], []
    for r in rs:
        a = num(r.get("iout_A"))
        if a is not None and a in (num(r.get("vout_min")), num(r.get("vout_max"))):
            r = {**r, "iout_A": None}   # 출력 전압 구간 값이 전류 칸에 밀려 들어감(TLV755P 계열 1.2) → 값은 살림
            log.append(f"vdo iout_A {a}: 출력 전압 칸 값 → 비움")
        elif a is not None and round(a, 6) not in amps:
            if round(a / 1000, 6) not in amps:
                log.append(f"vdo iout_A {a}: 근거에 없는 전류 → 버림")
                continue
            r = {**r, "iout_A": a / 1000}   # mA로 적은 전류(gpt-4o-mini의 LP2985 150)
            log.append(f"vdo iout_A {a}: mA → A")
        fixed.append(r)
    return {**spec, "vdo": fixed}, log


def drop_current_limit(spec, tagged_text):
    """iout 행의 값이 근거에서 'current limit' 줄에만 나오면 버림. 반환: (고친 사양, 고친 내역)
    전류 한계(TPS62130 ILIMF 4.9 A)는 출력 전류 정격보다 커서, 출력 전류로 뽑으면 정격을 넘는 조건에 '적합'이 나옴.
    출력 전류는 없으면 판정 불가라 버리는 쪽이 안전함(qwen2.5:14b + bge-m3 오류)"""
    lines = tagged_text.splitlines()
    rs = as_rows(spec.get("iout")) if isinstance(spec, dict) else []
    if not rs:
        return spec, []
    fixed, log = [], []
    for r in rs:
        vals = [num(r.get(c)) for c in ("min", "typ", "max") if num(r.get(c)) is not None]
        on = [l for l in lines if any(round(num(x), 6) == round(v, 6) for x in NUMBER.findall(l) for v in vals)]
        if on and all("current limit" in l.lower() for l in on):
            log.append(f"iout {vals}: 전류 한계 줄의 값 → 버림")
            continue
        fixed.append(r)
    return {**spec, "iout": fixed}, log


# ── {값, 단위} 추출(vu 구성) ─────────────────────────
# 파라미터별 허용 단위(JSON 스키마의 enum). 조건 칸은 {value, unit}
VU_UNITS = {"vin": ["V", "mV"], "vout": ["V", "mV"], "iout": ["A", "mA"], "ta": ["°C"], "tj": ["°C"],
            "rtheta_ja": ["°C/W"], "vdo": ["mV", "V"], "ton_min": ["ns", "µs"], "fsw": ["kHz", "MHz", "Hz"], "dmax": ["%"]}
VU_FIELDS = {"vin": ["min", "max"], "vout": ["min", "max"], "iout": ["max", "source"], "ta": ["max"], "tj": ["max"],
             "rtheta_ja": ["packages", "board", "typ"], "vdo": ["packages", "iout", "vout_min", "vout_max", "tj_max_C",
                                                             "typ", "max"],
             "ton_min": ["typ", "max"], "fsw": ["min", "typ", "max"], "dmax": ["min", "typ"]}
VU_COND = {"iout": ["A", "mA"], "vout_min": ["V", "mV"], "vout_max": ["V", "mV"]}   # vdo 행의 조건 칸
BIGGER = {"mV": "V", "mA": "A", "µA": "mA", "ns": "µs", "Hz": "kHz", "kHz": "MHz"}   # 1000배 큰 단위
SMALLER = {b: s for s, b in BIGGER.items()}


def nest_vu2(spec):
    """vu2의 평평한 조건 칸(iout + iout_unit, vout_min·vout_max + vout_unit)을 vu의 {value, unit} 형식으로"""
    fixed = dict(spec) if isinstance(spec, dict) else {}
    rs = []
    for r in as_rows(fixed.get("vdo")):
        r = dict(r)
        iu, vu = r.pop("iout_unit", None), r.pop("vout_unit", None)
        for f, u in (("iout", iu), ("vout_min", vu), ("vout_max", vu)):
            v = r.get(f)
            r[f] = None if num(v) is None else {"value": num(v), "unit": u}
        rs.append(r)
    if "vdo" in fixed:
        fixed["vdo"] = rs
    return fixed


def vu_schema(params, flat=False):
    """추출 호출 하나의 JSON 스키마: {파라미터: [행]}. 단위 칸은 허용 목록으로 묶음.
    flat(vu2): vdo 조건 칸을 객체 대신 숫자 칸 + 단위 칸(iout_unit, vout_unit)으로"""
    if flat:
        s = vu_schema(params)
        if "vdo" in params:
            item = s["properties"]["vdo"]["items"]
            n = {"type": ["number", "null"]}
            item["properties"].update({"iout": n, "vout_min": n, "vout_max": n,
                                       "iout_unit": {"type": "string", "enum": VU_COND["iout"]},
                                       "vout_unit": {"type": "string", "enum": VU_COND["vout_min"]}})
            item["required"] = item["required"] + ["iout_unit", "vout_unit"]
        return s
    n = {"type": ["number", "null"]}
    txt = {"type": ["string", "null"]}
    lst = {"type": ["array", "null"], "items": {"type": "string"}}

    def row(key):
        if key == "package_names":
            return {"type": "object", "properties": {"code": txt, "name": txt, "page": n}, "required": ["code", "name"]}
        props = {"page": n, "parts": lst}
        for f in VU_FIELDS[key]:
            if f in VU_COND and key == "vdo":
                props[f] = {"type": ["object", "null"], "required": ["value", "unit"],
                            "properties": {"value": n, "unit": {"type": "string", "enum": VU_COND[f]}}}
            elif f == "packages":
                props[f] = lst
            elif f == "board":
                props[f] = {"type": "string", "enum": ["JEDEC", "EVM"]}
            elif f == "source":
                props[f] = {"type": "string", "enum": ["roc", "features"]}
            else:
                props[f] = n
        props["unit"] = {"type": "string", "enum": VU_UNITS[key]}
        return {"type": "object", "properties": props, "required": VU_FIELDS[key] + ["unit"]}
    return {"type": "object", "properties": {k: {"type": "array", "items": row(k)} for k in params}, "required": list(params)}


def _rescale(vals, unit, seen, allowed):
    """값 묶음(한 단위를 함께 쓰는 값들)이 근거 숫자에 하나도 없고 ×1000 또는 ÷1000 한 값은 모두 있으면 (새 값들, 새 단위).
    단위는 물리량이 맞게 따라감: 1450 mV(근거 1.45 V) → 1.45 V, 1450 V → 1.45 V, 0.25 A(근거 250 mA) → 250 mA"""
    if not vals or any(round(v, 6) in seen for v in vals.values()):
        return None
    for f, swap in ((0.001, BIGGER), (1000, SMALLER)):
        if all(round(v * f, 6) in seen for v in vals.values()):
            u = swap.get(unit, unit) if swap.get(unit) in allowed else unit
            return {c: round(v * f, 6) for c, v in vals.items()}, u
    return None


def fix_scale(spec, tagged_text):
    """모든 파라미터의 값과 조건 칸에 '근거 숫자와 대조해 ×1000/÷1000' 규칙 하나를 적용. 반환: (고친 사양, 고친 내역)
    vu 구성에서 단위를 허용 목록으로 묶은 뒤에 남는 배율 오류(1.45 V를 1450으로)를 고침. 근거에 그대로 있는 숫자는 건드리지 않음"""
    seen = {round(float(m.group()), 6) for m in NUMBER.finditer(tagged_text)}
    fixed, log = dict(spec) if isinstance(spec, dict) else {}, []
    for key, allowed in VU_UNITS.items():
        out = []
        for r in as_rows(fixed.get(key)):
            r = dict(r)
            vals = {c: num(r.get(c)) for c in ("min", "typ", "max") if num(r.get(c)) is not None}
            got = _rescale(vals, r.get("unit"), seen, allowed)
            if got:
                log.append(f"{key} {sorted(vals.values())} {r.get('unit')}: → {sorted(got[0].values())} {got[1]}")
                r.update(got[0])
                r["unit"] = got[1]
            for f, cu in VU_COND.items():
                c = r.get(f)
                if key == "vdo" and isinstance(c, dict) and num(c.get("value")) is not None:
                    g = _rescale({"value": num(c["value"])}, c.get("unit"), seen, cu)
                    if g:
                        log.append(f"{key} {f} {c['value']} {c.get('unit')}: → {g[0]['value']} {g[1]}")
                        r[f] = {"value": g[0]["value"], "unit": g[1]}
            out.append(r)
        if key in fixed:
            fixed[key] = out
    return fixed, log


TO_BASE = {"A": 1, "mA": 1e-3, "V": 1, "mV": 1e-3}


def flatten_vu(spec):
    """vu 행을 기존 형식으로: vdo 조건 칸 {value, unit} → iout_A(A), vout_min·vout_max(V).
    min/typ/max는 근거 단위 그대로 두고 unit 칸을 남김(judge.to_base가 판정 단위로 바꿈)"""
    fixed = dict(spec) if isinstance(spec, dict) else {}
    rs = []
    for r in as_rows(fixed.get("vdo")):
        r = dict(r)
        for f, new in (("iout", "iout_A"), ("vout_min", "vout_min"), ("vout_max", "vout_max")):
            c = r.pop(f, None)
            v = num(c.get("value")) if isinstance(c, dict) else num(c)
            u = c.get("unit") if isinstance(c, dict) else None
            r[new] = None if v is None else round(v * TO_BASE.get(u, 1), 9)
        rs.append(r)
    if "vdo" in fixed:
        fixed["vdo"] = rs
    return fixed


SECTION =re.compile(r"^\d+(\.\d+)+\s+[A-Z]")   # '5.1 Absolute Maximum Ratings' 같은 절 제목 줄
RANGE_KEYS = ("vin", "vout", "iout", "ta", "tj")


def _sections(lines):
    """줄 번호마다 'abs'(절대 최대 정격) | 'roc'(권장 동작 조건) | None"""
    out, cur = [], None
    for l in lines:
        if SECTION.match(l):
            low = l.lower()
            cur = "abs" if "absolute maximum" in low else "roc" if "recommended operating" in low else None
        out.append(cur)
    return out


def fix_sections(spec, tagged_text):
    """범위 값(vin·vout·iout·ta·tj)의 min/max가 근거에서 절대 최대 정격 절에만 나오고, 권장 동작 조건 절의 같은 파라미터
    줄에 그 열의 값이 있으면 그 값으로 바꿈. 반환: (고친 사양, 고친 내역)
    TLV755P는 절대 최대 정격 표에도 'Operating junction temperature 150'이 있어 LLM이 TJ max를 150으로 뽑음(정답 125)"""
    lines = tagged_text.splitlines()
    sec = _sections(lines)
    fixed, log = dict(spec) if isinstance(spec, dict) else {}, []
    for key in RANGE_KEYS:
        rs = as_rows(fixed.get(key))
        if not rs:
            continue
        kw = KEYWORDS[key]
        found = {"abs": {}, "roc": {}}   # 절 → 열 → 값 목록
        for l, s in zip(lines, sec):
            if s and any(k in l.lower() for k in kw):
                for m in TAGGED.finditer(l):
                    found[s].setdefault(COL[m.group(2).upper()], []).append(num(m.group(1)))
        out = []
        for r in rs:
            r = dict(r)
            for c in ("min", "max"):
                v = num(r.get(c))
                roc = found["roc"].get(c)
                if v is not None and v in found["abs"].get(c, []) and v not in (roc or []) and roc and len(set(roc)) == 1:
                    log.append(f"{key} {c} {v}: 절대 최대 정격 값 → 권장 동작 조건 {roc[0]}")
                    r[c] = roc[0]
            out.append(r)
        fixed[key] = out
    return fixed, log


def drop_abs_only(spec, tagged_text):
    """범위 값(vin·vout·iout·ta·tj) 행의 min/max 중 하나라도 근거에서 절대 최대 정격 절의 그 파라미터 줄에만 나오면 행을 버림.
    반환: (고친 사양, 고친 내역). 절대 최대 정격은 동작 범위가 아님. fix_sections는 권장 동작 조건 값이 있을 때만 바꿔서,
    권장 동작 조건 값이 없는 문서(입력 전압을 지운 가상 부품)에서는 '–0.3 38 V'가 입력 전압 범위로 남았음"""
    lines = tagged_text.splitlines()
    sec = _sections(lines)
    fixed, log = dict(spec) if isinstance(spec, dict) else {}, []
    for key in RANGE_KEYS:
        rs = as_rows(fixed.get(key))
        if not rs:
            continue
        # 절 단위로 봄: 절대 최대 정격 줄은 'VIN to PGND –0.3 38 V'처럼 파라미터 이름이 없는 경우가 많음
        at = {"abs": set(), "other": set()}
        for l, s in zip(lines, sec):
            vals = {round(num(m.group(1)), 6) for m in TAGGED.finditer(l) if num(m.group(1)) is not None}
            at["abs" if s == "abs" else "other"] |= vals
        out = []
        for r in rs:
            vals = [num(r.get(c)) for c in ("min", "max") if num(r.get(c)) is not None]
            only = [v for v in vals if round(v, 6) in at["abs"] and round(v, 6) not in at["other"]]
            if only:
                log.append(f"{key} {vals}: 절대 최대 정격에만 있는 값 {only} → 버림")
                continue
            out.append(r)
        fixed[key] = out
    return fixed, log


VOLT_UNITS = {"V", "MV", "µV", "UV"}


def drop_nonvolt_dropout(spec, tagged_text):
    """vdo 행에 unit이 적혀 있고 전압 단위(V·mV)가 아니면 버림. 반환: (고친 사양, 고친 내역)
    드롭아웃은 전압이다. 다른 양(150 µs, 95 dB)을 드롭아웃으로 읽으면 판정이 관대해짐. unit이 없으면 둠(프롬프트가 숫자만 달라고 함)"""
    rs = as_rows(spec.get("vdo")) if isinstance(spec, dict) else []
    if not rs:
        return spec, []
    fixed, log = [], []
    for r in rs:
        u = str(r.get("unit") or "").strip().upper().replace("Μ", "µ")
        if u and u not in VOLT_UNITS:
            log.append(f"vdo {r.get('typ')}/{r.get('max')} {r.get('unit')}: 전압 단위가 아님 → 버림")
            continue
        fixed.append(r)
    return {**spec, "vdo": fixed}, log


# 전기 특성 표의 단위 칸에 나오는 단위. 줄 끝 단위가 전압이 아니면 다른 파라미터의 행
UNITS = {"mV", "V", "µV", "μV", "mA", "A", "µA", "μA", "uA", "nA", "ns", "µs", "μs", "us", "ms", "s", "kHz", "MHz", "Hz", "dB",
         "°C", "℃", "°C/W", "Ω", "Ω", "mΩ", "kΩ", "ppm/°C", "µVRMS", "μVRMS", "V/µs", "V/μs", "pF", "nF", "µF", "μF"}
PAGE_HEAD = re.compile(r"datasheet, page \d+\]$")


def _trailing_unit(line):
    """줄 끝의 단위 칸(없으면 None). '%VO', '%/mA', '±1% VOUT'은 퍼센트 단위.
    단위 바로 앞이 맨 숫자면 시험 조건('IOUT = 150 mA')이라 단위 칸이 아님"""
    t = line.split()
    if not t:
        return None
    if t[-1].startswith("%"):
        return t[-1]
    if t[-1] in ("VO", "VOUT") and len(t) > 1 and t[-2].endswith("%"):
        return "%" + t[-1]
    if t[-1] in UNITS and not (len(t) > 1 and NUMBER.fullmatch(t[-2].lstrip("–−-"))):
        return t[-1]
    return None


def _dropout_line(line):
    """드롭아웃 행 이름 줄: 'dropout'이 있고 전압이 아닌 단위로 끝나지 않음('IGND in dropout ... µA'는 다른 파라미터)"""
    u = _trailing_unit(line)
    return "dropout" in line.lower() and u in (None, "mV", "V")


def dropout_block_values(tagged_text):
    """드롭아웃 행 이름 줄('VDO Dropout voltage')이 속한 표 행의 열 표시 숫자들.
    행 범위: 이름 줄에서 위아래로, 전압이 아닌 단위로 끝나는 줄(다른 파라미터 행)이나 쪽 머리말이 나오기 전까지.
    이름 줄은 큰 표에서 행 가운데에 있고(TLV755P, TPS7A20), 단위는 이름 줄이나 값 줄 끝에 있음(TPS7A47)"""
    lines = tagged_text.splitlines()
    stop = [bool(PAGE_HEAD.search(l)) or (_trailing_unit(l) not in (None, "mV", "V", "µV", "μV")) for l in lines]
    keep = set()
    for i, l in enumerate(lines):
        if not _dropout_line(l):
            continue
        keep.add(i)
        for step in (-1, 1):
            j = i + step
            while 0 <= j < len(lines) and not stop[j]:
                keep.add(j)
                j += step
    return {round(num(m.group(1)), 6) for i in keep for m in TAGGED.finditer(lines[i]) if num(m.group(1)) is not None}


def drop_outside_dropout_table(spec, tagged_text):
    """vdo 행의 typ·max가 모두 드롭아웃 표 행(dropout_block_values) 안의 표 칸 값이 아니면 버림. 반환: (고친 사양, 고친 내역)
    드롭아웃 값은 드롭아웃 표에만 있다. 다른 표 칸 숫자(PSRR 95 dB, IGND)나 지운 표 자리에 지어낸 값을 막음.
    drop_untagged_dropout('표 칸 어딘가에 있음')을 좁힌 것"""
    rs = as_rows(spec.get("vdo")) if isinstance(spec, dict) else []
    if not rs:
        return spec, []
    seen = dropout_block_values(tagged_text)
    fixed, log = [], []
    for r in rs:
        vals = [num(r.get(c)) for c in ("typ", "max") if num(r.get(c)) is not None]
        miss = [v for v in vals if round(v, 6) not in seen]
        if miss:
            log.append(f"vdo {vals}: 드롭아웃 표 행에 없는 값 {miss} → 버림")
            continue
        fixed.append(r)
    return {**spec, "vdo": fixed}, log


# 세 번째 홀드아웃 계획(docs/세번째홀드아웃_계획.md) 1절의 검사 2개. 원인 C1(설계 예시·다른 파라미터 칸의 값)을 막음
CELL_KEYS = ("vin", "vout", "ton_min", "fsw", "dmax")


def _page1(r):
    try:
        return int(r.get("page")) == 1
    except (TypeError, ValueError):
        return False


def _seen_scaled(v, seen):
    """표 칸 값과 같은지. 단위를 바꿔 적은 값(1.4 MHz → 1400 kHz)도 같다고 봄(ground_values의 SCALES와 같은 규칙).
    3-A 정답 행 시험에서 LMR33630 계열 fsw(MHz 표)가 걸려 넣음"""
    return any(round(v / s, 6) in seen for s in SCALES)


def drop_untagged_spec(spec, tagged_text):
    """cel: vin·vout·ton_min·fsw·dmax 행의 min/typ/max가 하나라도 근거의 표 칸 값(열 표시 숫자)이 아니면 버림.
    1쪽(Features) 행은 둠(judge.POLICY의 대체 경로이고 1쪽 특징 줄에는 열 표시가 없음). 반환: (고친 사양, 고친 내역)
    사양 값은 MIN/TYP/MAX 열이 있는 사양 표에 있음. 설계 예시 표('Input voltage 2.5 V to 3.3 V')와 본문 숫자에는 그 열이 없음.
    drop_untagged(tmp·vtg)를 다른 파라미터로 넓힌 것. 차이: 값이 하나라도 표 칸에 없으면 버림"""
    seen = {round(num(m.group(1)), 6) for m in TAGGED.finditer(tagged_text) if num(m.group(1)) is not None}
    fixed, log = dict(spec) if isinstance(spec, dict) else {}, []
    for key in CELL_KEYS:
        rs = as_rows(fixed.get(key))
        if not rs:
            continue
        out = []
        for r in rs:
            vals = [num(r.get(c)) for c in ("min", "typ", "max") if num(r.get(c)) is not None]
            miss = [v for v in vals if not _seen_scaled(v, seen)]
            if miss and not _page1(r):
                log.append(f"{key} {vals}: 표 칸에 없는 값 {miss} → 버림")
                continue
            out.append(r)
        fixed[key] = out
    return fixed, log


# 파라미터 이름 줄과 그 행의 단위. 이름 정의: 최소 on-time은 '최소' + 'on-time'(최소 off-time, 특정 입력의 동작 on-time은 다른 양)
NAME_UNITS = {"ton_min": {"ns", "µs", "μs", "us"}, "fsw": {"kHz", "MHz", "Hz"}, "dmax": {"%"}}


def _name_line(key, line):
    low = line.lower()
    if key == "ton_min":
        return "min" in low and ("on time" in low or "on-time" in low) and "off" not in low
    if key == "fsw":
        return "switching frequency" in low or "oscillator frequency" in low
    return "duty" in low


def _unit_family(key, u):
    if u is None:
        return True
    return u.startswith("%") if key == "dmax" else u in NAME_UNITS[key]


def name_block_values(key, tagged_text):
    """파라미터 이름 줄이 속한 표 행의 열 표시 숫자들. 행 범위 규칙은 dropout_block_values와 같음:
    이름 줄에서 위아래로, 그 파라미터의 단위가 아닌 단위로 끝나는 줄(다른 파라미터 행)이나 쪽 머리말이 나오기 전까지"""
    lines = tagged_text.splitlines()
    stop = [bool(PAGE_HEAD.search(l)) or not _unit_family(key, _trailing_unit(l)) for l in lines]
    keep = set()
    for i, l in enumerate(lines):
        if not (_name_line(key, l) and _unit_family(key, _trailing_unit(l))):
            continue
        keep.add(i)
        for step in (-1, 1):
            j = i + step
            while 0 <= j < len(lines) and not stop[j]:
                keep.add(j)
                j += step
    return {round(num(m.group(1)), 6) for i in keep for m in TAGGED.finditer(lines[i]) if num(m.group(1)) is not None}


def drop_outside_name_row(spec, tagged_text):
    """nam: ton_min·fsw·dmax 행의 값이 하나라도 그 파라미터 이름 줄이 속한 표 행(name_block_values) 밖이면 버림.
    1쪽(Features) 행은 둠. 반환: (고친 사양, 고친 내역). drop_outside_dropout_table(hdr)을 벅 파라미터로 넓힌 것"""
    fixed, log = dict(spec) if isinstance(spec, dict) else {}, []
    for key in NAME_UNITS:
        rs = as_rows(fixed.get(key))
        if not rs:
            continue
        seen = name_block_values(key, tagged_text)
        out = []
        for r in rs:
            vals = [num(r.get(c)) for c in ("min", "typ", "max") if num(r.get(c)) is not None]
            miss = [v for v in vals if not _seen_scaled(v, seen)]
            if miss and not _page1(r):
                log.append(f"{key} {vals}: '{key}' 이름 행에 없는 값 {miss} → 버림")
                continue
            out.append(r)
        fixed[key] = out
    return fixed, log


def _cond_patterns(r):
    """행의 조건을 근거 줄에서 찾을 정규식: 출력 전압 구간 끝값(0.6V, 2.5 V)과 패키지 이름"""
    pats = []
    for k in ("vout_min", "vout_max"):
        v = num(r.get(k))
        if v is not None:
            pats.append(re.compile(rf"(?<![\d.]){re.escape(f'{v:g}')}(?:\.0)?\s?V(?![a-z])", re.I))
    for p in as_list(r.get("packages")):
        pats.append(re.compile(re.escape(str(p)), re.I))
    return pats


def num(x):
    try:
        return float(str(x).replace("–", "-").replace("−", "-"))
    except (TypeError, ValueError):
        return None


def has_spec_table(page):
    """MIN·TYP·MAX 머리글이 있는 사양 표가 있는 쪽인지"""
    return bool(_headers(_lines(page.get_text("words"))))


PKG_CODE = re.compile(r"^[A-Z]{1,4}$")
PKG_STOP = {"UNIT", "PCB", "EVM", "MIN", "MAX", "TYP", "NOM", "PINS", "PIN"}


def _pkg_headers(lines):
    """[(y, {패키지 코드: x중심})] — 열 정보 표('THERMAL METRIC' 줄) 근처에서 패키지 코드가 늘어선 줄"""
    hs = []
    for i, (_, ws) in enumerate(lines):
        if "THERMAL METRIC" not in " ".join(w[4] for w in ws).upper():
            continue
        for y, cand in lines[max(0, i - 2):i + 3]:
            cols = {w[4]: (w[0] + w[2]) / 2 for w in cand if PKG_CODE.match(w[4]) and w[4] not in PKG_STOP}
            if cols:
                hs.append((y, cols))
                break
    return hs


def tagged_lines(page, packages=False):
    """[[(단어, 열 또는 None), ...], ...] — 줄마다 왼쪽부터. 단어는 get_text("words")의 튜플(x0, y0, x1, y1, 글자, ...)
    packages: 열 정보 표의 숫자에 MIN·TYP·MAX 대신 패키지 열(DBV 등)을 붙임"""
    lines = _lines(page.get_text("words"))
    heads = _headers(lines)
    if packages:
        heads = sorted(heads + _pkg_headers(lines), key=lambda h: h[0])
    foot = page.rect.height * 0.93   # 쪽 아래 머리말·저작권 줄(연도 숫자)에는 표시하지 않음
    out = []
    for y, ws in lines:
        h = None if y > foot else next((cols for hy, cols in reversed(heads) if hy < y - 1), None)
        if packages and any(w[4].upper() in ("PINS", "PIN") for w in ws):
            h = None   # 열 정보 표의 핀 수 줄(5 PINS)은 값이 아님 — 패키지 표시를 붙이면 RθJA로 읽힘
        out.append([(w, _column((w[0] + w[2]) / 2, h) if h and NUM.match(w[4]) else None) for w in ws])
    return out


def annotate_page(page, packages=False):
    """표 숫자에 [MIN]·[TYP]·[MAX] 표시(packages면 열 정보 표에 [DBV] 같은 패키지 표시도)를 붙인 쪽 텍스트"""
    return "\n".join(" ".join(f"{w[4]}[{c}]" if c else w[4] for w, c in line) for line in tagged_lines(page, packages))


PKG_TAGGED = re.compile(r"(\d+(?:\.\d+)?)\[([A-Z]{1,4})\]")


def fix_packages(spec, tagged_text):
    """rtheta_ja 행의 packages를 근거 텍스트의 패키지 열 표시대로 바로잡음. 반환: (고친 사양, 고친 내역)
    'junction-to-ambient' 줄에서 값 v가 한 패키지 열에만 있으면 그 패키지로 함. LLM이 빈칸(지운 값, N/A)을 건너뛰고
    옆 열 값을 앞 패키지에 붙이는 오류를 고치려는 것.
    RθJA 줄이 하나뿐인 표(보드 구분 없음)는 LLM이 빠뜨린 패키지 값도 JEDEC 행으로 채움. 줄이 둘 이상이면(EVM·JEDEC)
    어느 줄이 어느 보드인지 코드로 알 수 없어 채우지 않음.
    근거에 패키지 열 표시가 붙은 열 정보 표가 있는데 값이 RθJA 줄 어디에도 없으면 그 행은 버림(지운 칸에 핀 수 20 등을
    지어내는 오류)"""
    where, n_lines, on_line = {}, 0, set()
    has_table = any(m.group(2) not in COLS for m in PKG_TAGGED.finditer(tagged_text))
    for l in tagged_text.splitlines():
        if "junction-to-ambient" not in l.lower():
            continue
        n_lines += bool(PKG_TAGGED.search(l))
        on_line |= {num(x) for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", l)}
        for m in PKG_TAGGED.finditer(l):
            if m.group(2) not in COLS:
                where.setdefault(float(m.group(1)), set()).add(m.group(2))
    rs = spec.get("rtheta_ja") if isinstance(spec, dict) else None
    if rs is None or not (where or has_table):
        return spec, []
    fixed, log = [], []
    for r in ([rs] if isinstance(rs, dict) else rs if isinstance(rs, list) else []):
        if not isinstance(r, dict):
            continue
        r = dict(r)
        v = num(r.get("typ") if r.get("typ") is not None else r.get("max"))
        if has_table and v not in on_line:
            log.append(f"rtheta_ja {v}: RθJA 줄에 없는 값 → 버림")
            continue
        codes = where.get(v)
        if codes and len(codes) == 1 and r.get("packages") != list(codes):
            log.append(f"rtheta_ja {r.get('typ')}: 패키지 {r.get('packages')} → {sorted(codes)}")
            r["packages"] = sorted(codes)
        fixed.append(r)
    if n_lines == 1:
        have = {num(r.get("typ")) for r in fixed}
        for v, codes in where.items():
            if v not in have and len(codes) == 1:
                fixed.append({"packages": sorted(codes), "board": "JEDEC", "typ": v})
                log.append(f"rtheta_ja {v}: 빠진 행 채움 {sorted(codes)}")
    return {**spec, "rtheta_ja": fixed}, log


BOARD = re.compile(r"^(EVM|JEDEC)(?:\s|$)")


def fix_boards(spec, tagged_text):
    """rtheta_ja 행의 board를 열 정보 표의 보드 이름 순서대로 바로잡음. 반환: (고친 사양, 고친 내역)
    TLV755P처럼 보드 이름(EVM·JEDEC)이 표 왼쪽 칸에 세로 가운데로 적힌 표는 텍스트에서 이름이 블록 중간 줄에 끼어 나옴.
    이름 줄과 RθJA 줄의 순서는 같으므로, 한 열 정보 절 안에서 RθJA 줄 수와 보드 이름 수가 같으면 k번째 RθJA 줄의 값을
    k번째 보드로 봄. 값이 한 보드 줄에만 있을 때만 고침(qwen2.5:14b가 EVM과 JEDEC을 뒤바꿔 붙이는 오류)"""
    lines, board_of = tagged_text.splitlines(), {}   # (값, 패키지) → {보드}
    starts = [i for i, l in enumerate(lines) if "thermal information" in l.lower()]
    for s in starts:
        end = next((j for j in range(s + 1, len(lines)) if SECTION.match(lines[j])), len(lines))
        seg = lines[s + 1:end]
        boards = [BOARD.match(l).group(1) for l in seg if BOARD.match(l)]
        rows = [l for l in seg if "junction-to-ambient" in l.lower() and PKG_TAGGED.search(l)]
        if len(boards) < 2 or len(boards) != len(rows):
            continue
        for b, l in zip(boards, rows):
            for m in PKG_TAGGED.finditer(l):
                board_of.setdefault((float(m.group(1)), m.group(2)), set()).add(b)
    rs = as_rows(spec.get("rtheta_ja")) if isinstance(spec, dict) else []
    if not board_of or not rs:
        return spec, []
    fixed, log = [], []
    for r in rs:
        v = num(r.get("typ") if r.get("typ") is not None else r.get("max"))
        got = set().union(*[board_of.get((v, p), set()) for p in (r.get("packages") or [])] or [set()])
        if len(got) == 1 and r.get("board") not in got:
            log.append(f"rtheta_ja {v}: 보드 {r.get('board')} → {next(iter(got))}")
            r = {**r, "board": next(iter(got))}
        fixed.append(r)
    return {**spec, "rtheta_ja": fixed}, log


NUM_ANY =re.compile(r"(?<![\w.])\d+(?:\.\d+)?")
SCALES = (1, 1000, 0.001)   # 단위를 바꿔 적은 값(250 mA → 0.25 A, 2.1 MHz → 2100 kHz)


def ground_values(spec, tagged_text):
    """근거 확인: 행의 min/typ/max가 근거 텍스트에 숫자로 없으면 그 칸을 지우고, 값이 하나도 안 남은 행은 버림.
    반환: (고친 사양, 고친 내역). LLM이 근거에 없는 값을 지어내는 오류(LP2985 드롭아웃 표 쪽이 검색되지 않았는데
    '1 A에서 200/250 mV' 행을 만듦)를 막으려는 것"""
    nums = {float(x) for x in NUM_ANY.findall(tagged_text)}
    if not isinstance(spec, dict):
        return spec, []
    out, log = {}, []
    for key, rs in spec.items():
        if key == "package_names" or not isinstance(rs, (list, dict)):
            out[key] = rs
            continue
        kept = []
        for r in as_rows(rs):
            r = dict(r)
            for c in ("min", "typ", "max"):
                v = num(r.get(c))
                if v is not None and not any(abs(abs(v) * k - n) <= 1e-6 * max(1.0, n) for n in nums for k in SCALES):
                    log.append(f"{key} {c} {v}: 근거에 없는 값 → 지움")
                    r[c] = None
            if any(num(r.get(c)) is not None for c in ("min", "typ", "max")):
                kept.append(r)
            else:
                log.append(f"{key}: 값이 남지 않은 행 버림")
        out[key] = kept
    return out, log


ROW_PKG = re.compile(r"\b([A-Z][A-Z0-9]{1,4}) package\b")   # 'RNX package', 'DDA package' (복수 'packages' 목록은 제외)


def fix_row_packages(spec, tagged_text):
    """행 패키지 복원: 패키지가 없는 행의 열 표시 값이 모두 한 줄에 있고, 그 줄에 'XXX package'가 하나만 적혀 있으면
    그 패키지를 채움. 반환: (고친 사양, 고친 내역). LMR33630 'tON-MIN … RNX package 68[NOM] 80[MAX]'에서 LLM이
    패키지 조건을 빠뜨려 RNX에 DDA 값(108 ns)까지 쓰던 오류를 막으려는 것"""
    lines = tagged_text.splitlines()
    tags = [{round(num(m.group(1)), 6) for m in TAGGED.finditer(l)} for l in lines]
    if not isinstance(spec, dict):
        return spec, []
    out, log = dict(spec), []
    for key, rs in spec.items():
        if key not in KEYWORDS or not isinstance(rs, (list, dict)):
            continue
        anchors = [i for i, l in enumerate(lines) if any(k in l.lower() for k in KEYWORDS[key])]
        fixed = []
        for r in as_rows(rs):
            r = dict(r)
            vals = {num(r.get(c)) for c in ("min", "typ", "max")} - {None}
            if not as_list(r.get("packages")) and vals and anchors:
                hit = [i for i, t in enumerate(tags) if min(abs(i - a) for a in anchors) <= NEAR
                       and any({round(v * k, 6) for v in vals} <= t for k in SCALES)]   # 표는 MHz, 행은 kHz일 수 있음
                codes = {m.group(1) for i in hit for m in ROW_PKG.finditer(lines[i])}
                if len(hit) == 1 and len(codes) == 1:
                    r["packages"] = sorted(codes)
                    log.append(f"{key} {sorted(vals)}: 패키지 없음 → {sorted(codes)}")
            fixed.append(r)
        out[key] = fixed
    return out, log
