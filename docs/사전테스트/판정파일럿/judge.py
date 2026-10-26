"""판정 엔진: 행 목록 사양 + 설계 조건 → 행 선택 → 항목별 판정과 종합 판정

정답(gold)과 'RAG + 코드 계산' 구성이 같은 이 코드를 쓴다. 다른 점은 행 목록을 어디서 얻느냐뿐이다
(정답: 사람이 원문과 대조한 pilot_data.SPEC, RAG: LLM이 검색된 쪽에서 뽑은 행 목록).
LLM은 표의 행을 고르지 않고 모두 뽑는다. 어느 행을 쓸지는 이 코드가 조건과 계산한 접합 온도로 고른다.

행 목록 형식: {파라미터: [행, ...]}. 행 = 조건 + 값 + page
  모든 행 공통 조건 parts: 이 행이 해당하는 부품 번호 목록(없으면 문서의 모든 부품)
                 packages: 패키지 코드나 이름 목록(없으면 모든 패키지). 데이터시트에 적힌 그대로
  package_names [{code, name}]      패키지 코드와 이름 대응(예: YKE → DSBGA)
  vin, vout     {min, max}  V
  iout          {max, source: "roc"(권장 동작 조건) | "features"(1쪽)}  A
  ta, tj        {max}  °C
  rtheta_ja     {packages, board: "JEDEC" | "EVM", typ}  °C/W
  vdo           {packages, iout_A, vout_min, vout_max, tj_max_C, typ, max}  mV
                  vout_min ≤ VOUT < vout_max 구간. tj_max_C는 온도 범위의 상한(85, 125), 온도로 나누지 않으면 null
  ton_min       {typ, max}  ns,   fsw {min, typ, max}  kHz,   dmax {min, typ}  %

행 선택 규칙 (조건에 맞는 행이 여럿이면 가장 보수적인 값)
  vin·vout·iout·ta·tj: 맞는 행들의 min 중 최대, max 중 최소. iout은 roc 행이 있으면 roc, 없으면 features
  rtheta_ja: 패키지가 맞는 JEDEC 행(board가 없으면 JEDEC으로 봄) 중 최대. EVM 행은 쓰지 않음
  vdo: 패키지·출력 전압 구간이 맞고 max가 있는 행 중, 전류가 요청 전류 이상인 가장 작은 전류의 행.
       계산한 접합 온도가 85°C를 넘으면 tj_max_C=125 행, 아니면 85 행, 없으면 온도로 안 나눈 행, 그것도 없으면 다른 온도 행.
       접합 온도를 계산할 수 없으면 85 행부터 봄. 그중 max의 최대
  ton_min·fsw: max 중 최대,  dmax: min 중 최소

판정 규칙 (RULES 문자열과 같은 내용을 LLM 구성에도 그대로 준다)
  범위: VIN, VOUT, IOUT, TA(데이터시트에 있을 때)
  LDO 드롭아웃: VIN - VOUT >= VDO max
  LDO 열: TJ = TA + RθJA(JEDEC) × (VIN - VOUT) × IOUT <= TJ max
  벅 최소 on-time(데이터시트에 최소 제어 가능 on-time이 있을 때): (VOUT/VIN) / fsw max >= ton,min max
  벅 최대 듀티(있을 때): VOUT/VIN <= Dmax min
  경계: 드롭아웃 여유 0~50 mV, TJ가 TJ max - 10°C 초과, 필요한 on-time이 ton,min의 1.1배 미만
  종합: 실패가 하나라도 있으면 부적합 → 아니면 필요한 값이 없거나 범위 밖 요청(벅의 열)이면 판정 불가
        → 아니면 경계 항목이 있으면 경계 → 나머지 적합
"""
import re

RULES = """판정 규칙
- 확인 항목: 입력 전압 범위, 출력 전압 범위, 출력 전류 최대값, 주변 온도 최대값(데이터시트에 있을 때)
- LDO 드롭아웃: (VIN - VOUT) >= VDO max 이어야 함. 질문한 전류의 행에 max 값이 없으면 더 큰 전류 중 max가 있는 행을 씀.
  접합 온도 추정이 85°C를 넘으면 -40~125°C 행, 아니면 -40~85°C 행을 씀(온도별 행이 없으면 있는 행).
- LDO 열: 접합 온도 TJ = TA + RθJA × (VIN - VOUT) × IOUT 가 TJ max 이하여야 함. RθJA는 해당 패키지의 JEDEC 값.
- 벅 최소 on-time(데이터시트에 최소 제어 가능 on-time 사양이 있을 때만): 필요한 on-time = (VOUT/VIN) / fsw max 가
  ton,min의 max 값 이상이어야 함.
- 벅 최대 듀티(사양이 있을 때): VOUT/VIN <= 최대 듀티의 min 값.
- 벅의 발열(열)은 판정하지 않음. 사용자가 벅의 발열 판정을 요구하면 그 항목은 '판정 불가'.
- 경계: 드롭아웃 여유가 0 이상 50 mV 미만, TJ가 (TJ max - 10°C) 초과 TJ max 이하, 필요한 on-time이 ton,min의 1.0배 이상 1.1배 미만.
- 종합 판정: 실패 항목이 하나라도 있으면 '부적합'. 실패가 없는데 필요한 값이 문서에 없거나 판정 범위 밖 요청이 있으면 '판정 불가'.
  그것도 아니고 경계 항목이 있으면 '경계'. 나머지는 '적합'.
- 항목 이름은 다음 중에서 씀: 입력 전압, 출력 전압, 출력 전류, 주변 온도, 드롭아웃, 열, 최소 on-time, 최대 듀티"""

ITEMS = ["입력 전압", "출력 전압", "출력 전류", "주변 온도", "드롭아웃", "열", "최소 on-time", "최대 듀티"]

# 값이 없을 때의 처리 (제안서 '값이 없을 때의 처리' 표와 같음)
POLICY = {
    "vin": "판정 불가", "vout": "건너뜀", "iout": "대체(roc → features) → 판정 불가", "ta": "건너뜀",
    "tj": "판정 불가", "rtheta_ja": "판정 불가(EVM으로 대체 안 함)",
    "vdo": "대체(다른 온도 행, 더 큰 전류 행) → 판정 불가",
    "ton_min": "건너뜀", "fsw": "판정 불가(ton_min이 있을 때만 필요)", "dmax": "건너뜀",
}

PARAMS = {"LDO": ["package_names", "vin", "vout", "iout", "ta", "tj", "rtheta_ja", "vdo"],
          "벅": ["vin", "vout", "iout", "ta", "ton_min", "fsw", "dmax"]}


def num(x):
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    if isinstance(x, str):
        m = re.fullmatch(r"\s*[-+]?\d+(\.\d+)?\s*", x.replace("−", "-").replace("–", "-"))
        return float(x.replace("−", "-").replace("–", "-")) if m else None
    return None


def norm(s):
    return re.sub(r"[\s\-_()]", "", str(s)).upper()


def norm_pkg(s):
    """'DSBGA package' → DSBGA"""
    return re.sub(r"PACKAGES?$", "", norm(s))


def as_rows(x):
    """LLM이 행 하나를 목록 없이 객체로 주는 경우도 받음"""
    if isinstance(x, dict):
        return [x]
    return [r for r in x if isinstance(r, dict)] if isinstance(x, list) else []


def as_list(x):
    """parts·packages를 문자열('SOT-23, X2SON')로 주는 경우도 받음"""
    if isinstance(x, str):
        x = re.split(r"\s*[,/;]\s*|\s+and\s+", x)
    # LLM이 빈칸을 문자열 "null"로 주는 경우가 있음 → "null"이라는 패키지로 보면 그 행이 모두 버려짐
    return [p for p in x if p and str(p).strip().lower() not in NULLS] if isinstance(x, list) else []


NULLS = {"", "null", "none", "n/a", "na", "-"}


def pkg_aliases(spec, pkg):
    """요청 패키지 코드와 그 이름들 (정규화). 예: YKE → {YKE, DSBGA}"""
    names = {norm_pkg(pkg)}
    for r in as_rows(spec.get("package_names")):
        if norm_pkg(r.get("code", "")) == norm_pkg(pkg) and r.get("name"):
            names.add(norm_pkg(r["name"]))
    return names


# 값 상식 검사: 파라미터별로 물리적으로 가능한 범위. 벗어나거나 min ≤ typ ≤ max가 깨진 행은 버림(= 값이 없는 것으로 처리).
# LLM이 지어내거나 다른 칸에서 옮긴 값(예: 주변 온도 max에 접합 온도 범위의 -40)이 판정으로 이어지지 않게 함
SANE = {"vin": (0, 100), "vout": (0, 100), "iout": (0.001, 100), "ta": (25, 200), "tj": (85, 200),
        "rtheta_ja": (1, 1000), "vdo": (1, 5000), "ton_min": (1, 5000), "fsw": (1, 20000), "dmax": (1, 100)}


def sane(key, r):
    vals = [num(r.get(c)) for c in ("min", "typ", "max") if r.get(c) is not None]
    if any(v is None for v in vals):
        return False                                   # 숫자가 아닌 값
    lo, hi = SANE.get(key, (float("-inf"), float("inf")))
    if key in ("ta", "tj"):                            # 온도는 상한(max)만 범위 검사. min은 -40 등이 정상
        vals = [num(r["max"])] if num(r.get("max")) is not None else []
    if any(not (lo <= v <= hi) for v in vals):
        return False
    seq = [num(r.get(c)) for c in ("min", "typ", "max") if num(r.get(c)) is not None]
    return seq == sorted(seq)


# 단위 변환: 행에 unit이 있으면 판정 단위로 바꿈 (LLM에게 표에 적힌 그대로 받고 변환은 코드가 함)
BASE = {"vin": "V", "vout": "V", "iout": "A", "vdo": "mV", "ton_min": "NS", "fsw": "KHZ"}
SCALE = {("MV", "V"): 1e-3, ("V", "MV"): 1e3, ("MA", "A"): 1e-3, ("UA", "A"): 1e-6, ("µA", "A"): 1e-6,
         ("US", "NS"): 1e3, ("µS", "NS"): 1e3, ("MHZ", "KHZ"): 1e3, ("HZ", "KHZ"): 1e-3}


def to_base(key, r):
    """unit이 적힌 행의 min/typ/max를 판정 단위로 바꾼 사본. 모르는 단위는 그대로 둠"""
    unit = norm(r.get("unit") or "").replace("Μ", "µ")
    if not unit or key not in BASE:
        return r
    f = SCALE.get((unit, BASE[key].upper()), 1.0)
    return {**r, **{c: num(r[c]) * f for c in ("min", "typ", "max") if num(r.get(c)) is not None}}


def rows(spec, key, part=None, pkg_names=None, check=True):
    """조건(부품·패키지)이 맞고 상식 검사를 통과한 행. parts·packages가 비어 있으면 모두에 해당"""
    out = []
    for r in as_rows(spec.get(key)):
        r = to_base(key, r)
        if check and key in SANE and not sane(key, r):
            continue
        parts = as_list(r.get("parts"))
        if parts and part and norm(part) not in {norm(p) for p in parts}:
            continue
        pk = as_list(r.get("packages"))
        if pk and pkg_names and not ({norm_pkg(p) for p in pk} & pkg_names):
            continue
        out.append(r)
    return out


def pick(rs, col, how):
    """rs 중 col 값이 있는 행에서 가장 보수적인 행 하나 (how = max | min)"""
    have = [r for r in rs if num(r.get(col)) is not None]
    return (max if how == "max" else min)(have, key=lambda r: num(r[col])) if have else None


def judge(spec, cond, check=True):
    """spec: 행 목록 사양, cond: {"type", "part", "pkg", "vin", "vout", "iout", "ta", "heat_asked"}
    check: 값 상식 검사(SANE)를 할지. 파일럿의 단계별 비교에서 검사 전 결과를 재현할 때만 끔
    반환: {"판정", "실패항목", "경계항목", "없는값", "접합온도_C", "드롭아웃여유_mV", "필요on_time_ns", "선택행", "버린행"}"""
    spec = spec if isinstance(spec, dict) else {}
    vin, vout, iout, ta = cond["vin"], cond["vout"], cond["iout"], cond["ta"]
    part, names = cond.get("part"), pkg_aliases(spec, cond.get("pkg", ""))
    fails, borders, missing, chosen = [], [], [], {}
    out = {"접합온도_C": None, "드롭아웃여유_mV": None, "필요on_time_ns": None}

    def R(key):
        return rows(spec, key, part, names, check)

    def use(name, row):
        if row is not None:
            chosen[name] = row
        return row

    # 입력 전압: 판정 불가
    lo, hi = use("vin_min", pick(R("vin"), "min", "max")), use("vin_max", pick(R("vin"), "max", "min"))
    if lo is None or hi is None:
        missing.append("vin")
    elif not (num(lo["min"]) <= vin <= num(hi["max"])):
        fails.append("입력 전압")
    # 출력 전압: 건너뜀
    lo, hi = use("vout_min", pick(R("vout"), "min", "max")), use("vout_max", pick(R("vout"), "max", "min"))
    if (lo and vout < num(lo["min"])) or (hi and vout > num(hi["max"])):
        fails.append("출력 전압")
    # 출력 전류: 권장 동작 조건 → 1쪽 → 판정 불가
    rs = R("iout")
    roc = [r for r in rs if str(r.get("source", "")).lower() == "roc"]
    r = use("iout", pick(roc, "max", "min") or pick(rs, "max", "min"))
    if r is None:
        missing.append("iout")
    elif iout > num(r["max"]):
        fails.append("출력 전류")
    # 주변 온도: 건너뜀
    r = use("ta", pick(R("ta"), "max", "min"))
    if r and ta > num(r["max"]):
        fails.append("주변 온도")

    if cond["type"] == "LDO":
        tjmax = use("tj", pick(R("tj"), "max", "min"))
        jedec = [x for x in R("rtheta_ja") if str(x.get("board") or "JEDEC").upper() == "JEDEC"]
        rth = use("rtheta_ja", pick(jedec, "typ", "max") or pick(jedec, "max", "max"))
        tj = None
        if tjmax is None or rth is None:
            missing += [k for k, x in (("tj", tjmax), ("rtheta_ja", rth)) if x is None]
        else:
            theta = num(rth.get("typ")) if num(rth.get("typ")) is not None else num(rth["max"])
            tj = ta + theta * (vin - vout) * iout
            out["접합온도_C"] = round(tj, 1)
            if tj > num(tjmax["max"]):
                fails.append("열")
            elif tj > num(tjmax["max"]) - 10:
                borders.append("열")
        vdo = use("vdo", pick_vdo(R("vdo"), vout, iout, tj))
        if vdo is None:
            missing.append("vdo")
        else:
            m = (vin - vout) * 1000 - num(vdo["max"])
            out["드롭아웃여유_mV"] = round(m, 1)
            if m < 0:
                fails.append("드롭아웃")
            elif m < 50:
                borders.append("드롭아웃")
    else:
        ton = use("ton_min", pick(R("ton_min"), "max", "max"))
        if ton is not None:
            fsw = use("fsw", pick(R("fsw"), "max", "max"))
            if fsw is None:
                missing.append("fsw")
            else:
                req = (vout / vin) / (num(fsw["max"]) * 1e3) * 1e9
                out["필요on_time_ns"] = round(req, 1)
                if req < num(ton["max"]):
                    fails.append("최소 on-time")
                elif req < 1.1 * num(ton["max"]):
                    borders.append("최소 on-time")
        dmax = use("dmax", pick(R("dmax"), "min", "min"))
        if dmax is not None and vout / vin > num(dmax["min"]) / 100:
            fails.append("최대 듀티")
        if cond.get("heat_asked"):
            missing.append("벅 발열(판정 범위 밖)")

    verdict = "부적합" if fails else "판정 불가" if missing else "경계" if borders else "적합"
    dropped = {k: bad for k in SANE if (bad := [r for r in as_rows(spec.get(k)) if not sane(k, to_base(k, r))])}
    return {"판정": verdict, "실패항목": fails, "경계항목": borders, "없는값": missing, **out, "선택행": chosen,
            "버린행": dropped}


def pick_vdo(rs, vout, iout, tj):
    def in_range(r):
        lo, hi = num(r.get("vout_min")), num(r.get("vout_max"))
        return (lo is None or vout >= lo) and (hi is None or vout < hi)

    rs = [r for r in rs if num(r.get("max")) is not None and in_range(r)]
    # 전류: 요청 전류 이상 중 가장 작은 전류. 전류가 안 적힌 행은 모든 전류에 해당
    cur = sorted({num(r.get("iout_A")) for r in rs if num(r.get("iout_A")) is not None and num(r["iout_A"]) >= iout - 1e-9})
    rs = [r for r in rs if num(r.get("iout_A")) is None or (cur and num(r["iout_A"]) == cur[0])]
    # 온도: 계산한 접합 온도로 고름
    want = 125 if (tj is not None and tj > 85) else 85
    for cand in ([r for r in rs if num(r.get("tj_max_C")) == want],
                 [r for r in rs if num(r.get("tj_max_C")) is None], rs):
        if cand:
            return pick(cand, "max", "max")
    return None
