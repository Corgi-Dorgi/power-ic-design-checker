"""판정 엔진 단위 테스트: 제안서 예시(손 계산 값), 행 선택 규칙, 값이 없을 때의 처리, 행 목록 채점"""
import copy

from judge import judge
from pilot_data import QS, SPEC, cond_of, gold_spec
from row_match import score

EXPECT = {  # 번호: (판정, 실패항목, 접합온도, 드롭아웃여유, 필요 on-time) — 손으로 계산한 값
    "1": ("부적합", ["열"], 174.0, 1100, None),
    "2": ("적합", [], 111.6, 1080, None),
    "3": ("부적합", ["드롭아웃"], 34.7, -50, None),
    "4": ("경계", [], 35.3, 0, None),
    "5": ("부적합", ["주변 온도"], 94.8, 250, None),
    "6": ("부적합", ["열"], 153.8, 6550, None),
    "7": ("적합", [], 65.6, 150, None),
    "8": ("부적합", ["최소 on-time"], None, None, 60.9),
    "9": ("판정 불가", [], None, None, 402.0),
    "10": ("부적합", ["출력 전류"], None, None, None),
}
# 번호: 코드가 골라야 하는 드롭아웃 max (mV) — 패키지·출력 전압 구간·전류·온도 행 선택 확인
VDO = {"1": 400, "2": 420, "3": 250, "4": 200, "5": 250, "6": 450, "7": 450}


def q(n):
    return next(x for x in QS if x[0] == n)


def run(n, spec=None):
    x = q(n)
    return judge(spec if spec is not None else gold_spec(x[1]), cond_of(x))


def test_gold():
    for x in QS:
        r = run(x[0])
        e = EXPECT[x[0]]
        assert r["판정"] == e[0], (x[0], r)
        assert r["실패항목"] == e[1], (x[0], r)
        for got, want in zip((r["접합온도_C"], r["드롭아웃여유_mV"], r["필요on_time_ns"]), e[2:]):
            assert (got is None and want is None) or abs(got - want) < 0.15, (x[0], r)


def test_row_selection():
    for n, want in VDO.items():
        assert run(n)["선택행"]["vdo"]["max"] == want, n
    assert run("1")["선택행"]["rtheta_ja"]["typ"] == 231.1          # JEDEC 열, EVM 100.8 아님
    assert run("10")["선택행"]["iout"]["max"] == 2                   # 같은 문서의 TPS563200 3 A 아님


def test_temperature_row_follows_computed_tj():
    # 같은 부품·패키지·출력 전압이라도 계산한 접합 온도가 85°C를 넘으면 -40~125°C 행(400), 아니면 -40~85°C 행(380)
    x = q("1")
    c = {**cond_of(x), "ta": 0}                                    # TJ = 0 + 104.0 > 85
    assert judge(gold_spec("TLV755P"), c)["선택행"]["vdo"]["max"] == 400
    c = {**cond_of(x), "iout": 0.1, "ta": 25}                     # TJ = 25 + 34.7 = 59.7
    assert judge(gold_spec("TLV755P"), c)["선택행"]["vdo"]["max"] == 380


def test_missing_value_policy():
    s = copy.deepcopy(gold_spec("TLV755P")); s["rtheta_ja"] = [r for r in s["rtheta_ja"] if r["board"] == "EVM"]
    assert run("2", s)["판정"] == "판정 불가"                        # JEDEC 없으면 EVM으로 대체하지 않음
    s = copy.deepcopy(gold_spec("LP5907")); s["ta"] = []
    assert run("5", s)["판정"] == "적합"                              # TA max 없으면 건너뜀
    s = copy.deepcopy(gold_spec("LP5907")); s["vdo"] = [r for r in s["vdo"] if "max" not in r]
    assert run("3", s)["판정"] == "판정 불가"                        # max 있는 드롭아웃 행이 없으면 판정 불가
    s = copy.deepcopy(gold_spec("TPS54331")); s["fsw"] = []
    assert run("8", s)["판정"] == "판정 불가"                        # ton,min이 있는데 fsw max가 없으면 판정 불가
    s = copy.deepcopy(gold_spec("TPS54331")); s["ton_min"] = []
    assert run("8", s)["판정"] == "적합"                              # ton,min 사양이 없으면 건너뜀
    s = copy.deepcopy(gold_spec("TPS54331")); s["iout"] = [{**s["iout"][0], "source": "roc", "max": 1.5}] + s["iout"]
    assert "출력 전류" in run("8", s)["실패항목"]                     # 권장 동작 조건 값이 1쪽 값보다 우선


def test_loose_llm_format():
    # LLM이 packages를 문자열로, 행 하나를 목록 없이 줘도 같은 판정
    s = copy.deepcopy(gold_spec("LP5907"))
    s["vin"] = s["vin"][0]
    for r in s["rtheta_ja"] + s["vdo"]:
        if "packages" in r:
            r["packages"] = ", ".join(r["packages"]) + " package"
    for n in ("3", "4", "5"):
        assert run(n, s)["판정"] == EXPECT[n][0], n
    assert score(gold_spec("LP5907"), s, "LDO")["합계"]["재현율"] == 1.0


def test_sanity_check():
    for part in SPEC:                                               # 정답 행은 하나도 버려지지 않아야 함
        x = next(q for q in QS if q[1] == part)
        assert judge(gold_spec(part), cond_of(x))["버린행"] == {}, part
    s = copy.deepcopy(gold_spec("TPS7A47")); s["ta"] = [{"max": -40}]
    r = run("7", s)
    assert r["판정"] == "적합" and "ta" in r["버린행"]                # 주변 온도 max -40은 버리고 건너뜀
    s = copy.deepcopy(gold_spec("LP5907")); s["vdo"][1]["max"] = 100   # typ 120 > max 100 → 버림
    assert run("4", s)["판정"] == "판정 불가"


def test_fix_columns_and_units():
    from tables import fix_columns
    text = ("IQ Quiescent current(5) VEN = 1.2V, IOUT = 250mA 250[TYP] 425[MAX] μA\n"
            "IG Ground current(6) VEN = 1.2V, IOUT = 0mA 14[TYP] μA\n"
            "VDO Dropout voltage(7) IOUT = 250mA (DSBGA package) 120[TYP] 200[MAX] mV\n"
            "IOUT = 250mA (SOT-23, X2SON packages) 250[MAX]\n")
    got = {"vdo": [{"packages": "DSBGA", "iout_A": 0.25, "typ": 120, "max": 200},
                   {"packages": "SOT-23, X2SON", "iout_A": 0.25, "typ": 250}]}   # 250을 typ에 넣은 LLM 오류
    fixed, log = fix_columns(got, text)
    assert (fixed["vdo"][1]["typ"], fixed["vdo"][1]["max"]) == (None, 250), fixed
    assert (fixed["vdo"][0]["typ"], fixed["vdo"][0]["max"]) == (120, 200)   # 맞게 읽은 행의 값은 그대로
    assert fixed["vdo"][0]["unit"] == "mV"                          # 단위는 값 줄 끝에서 붙임
    assert [l for l in log if "→ max" in l] == ["vdo 250.0: typ → max"]
    s = copy.deepcopy(gold_spec("LP5907")); s["iout"] = [{"max": 250, "unit": "mA", "source": "roc"}]
    assert run("4", s)["판정"] == "경계"                               # 250 mA → 0.25 A로 바꿔 판정
    roc = "TJ Junction temperature –40[MIN] 125[MAX] °C\nIOUT Output current 0[MIN] 250[MAX] mA\n"
    fixed, _ = fix_columns({"iout": [{"max": 250, "unit": "A", "source": "roc"}]}, roc)
    assert fixed["iout"][0]["unit"] == "mA"                         # LLM이 단위를 A로 잘못 적어도 근거 줄 끝 단위로 고침
    # 같은 숫자가 여러 줄에 다른 열로 있으면 행의 조건(출력 전압 구간)이 적힌 줄을 따름
    t = "1.8V ≤ VOUT < 2.5V 325[TYP] 380[MAX]\nVDO Dropout voltage mV\n2.5V ≤ VOUT < 3.3V 325[MAX]\n"
    fixed, log = fix_columns({"vdo": [{"vout_min": 2.5, "vout_max": 3.3, "max": 325}]}, t)
    assert fixed["vdo"][0]["max"] == 325 and log == [], log
    # LLM이 빈 패키지를 문자열 "null"로 줘도 모든 패키지에 해당하는 행으로 봄
    s = copy.deepcopy(gold_spec("TLV755P"))
    for r in s["vdo"]:
        r.setdefault("packages", "null")
    assert run("1", s)["선택행"]["vdo"]["max"] == 400
    hic = "tHiccupOff Hiccup Off Time 7[TYP] ms\ntON On time VIN = 12 V, VO = 1.05 V 150[TYP] ns\n"
    fixed, log = fix_columns({"vout": [{"min": 0.76, "max": 7}]}, hic)
    assert log == []                                                # 'output voltage'가 없는 근거에서는 vout을 건드리지 않음


def test_fix_packages():
    from tables import fix_packages
    text = ("5[DBV] PINS 4[DQN] PINS 4[YCR] PINS\n"
            "RθJA Junction-to-ambient thermal resistance 145.6[DQN] 127.7[YCR] °C/W\n"   # DBV 칸이 비어 있음
            "RθJB Junction-to-board thermal resistance 45.8[DBV] 162.1[DQN] 56.6[YCR] °C/W\n")
    got = {"rtheta_ja": [{"packages": ["DBV"], "typ": 145.6}, {"packages": "DQN", "typ": 127.7}]}   # 한 칸씩 밀림
    fixed, log = fix_packages(got, text)
    assert [r["packages"] for r in fixed["rtheta_ja"]] == [["DQN"], ["YCR"]] and len(log) == 2
    # 다른 줄(RθJB)의 값을 RθJA로 뽑으면 버림. RθJA 줄이 하나뿐이면 빠진 패키지 행을 채움(빈 DBV 칸은 채우지 않음)
    fixed, _ = fix_packages({"rtheta_ja": [{"packages": ["DBV"], "typ": 45.8}]}, text)
    assert [(r["packages"], r["typ"]) for r in fixed["rtheta_ja"]] == [(["DQN"], 145.6), (["YCR"], 127.7)]
    # 값을 지운 RθJA 줄: LLM이 지어낸 값(핀 수 20)은 버림
    gone = "20 PINS\nRθJA Junction-to-ambient thermal resistance\nRθJB Junction-to-board thermal resistance 11.9[RGW]\n"
    fixed, log = fix_packages({"rtheta_ja": [{"packages": "RGW", "typ": 20}]}, gone)
    assert fixed["rtheta_ja"] == [] and log, log
    two = text +"RθJA Junction-to-ambient thermal resistance 60.3[DQN]\n"                  # EVM·JEDEC 두 줄
    assert len(fix_packages({"rtheta_ja": []}, two)[0]["rtheta_ja"]) == 0


def test_fix_sections():
    from tables import fix_sections
    text = ("5.1 Absolute Maximum Ratings\nMIN MAX UNIT\nSupply voltage, VIN −0.3[MIN] 6.0[MAX] V\n"
            "Operating junction temperature TJ −40[MIN] 150[MAX] °C\n5.3 Recommended Operating Conditions\n"
            "MIN NOM MAX UNIT\nVIN Input voltage 1.45[MIN] 5.5[MAX] V\nTJ Junction temperature –40[MIN] 125[MAX] °C\n")
    fixed, log = fix_sections({"tj": [{"max": 150}], "vin": [{"min": 1.45, "max": 5.5}]}, text)
    assert fixed["tj"][0]["max"] == 125 and fixed["vin"][0]["max"] == 5.5 and len(log) == 1, log
    assert fix_sections({"tj": [{"max": 150}]}, text.split("5.3")[0])[1] == []      # 권장 동작 조건이 없으면 그대로


def test_fix_milli():
    """배율 바로잡기 규칙 하나(fix_milli): mv(vin·vout), ma(iout), dmv(드롭아웃 출력 전압 구간)"""
    from tables import fix_milli
    text = ("5.1 Absolute Maximum Ratings\nMIN MAX UNIT\nSupply voltage, VIN −0.3[MIN] 6.0[MAX] V\n5.3 Recommended Operating "
            "Conditions\nMIN NOM MAX UNIT\nVIN Input voltage 1.45[MIN] 5.5[MAX] V\nVDO 130[TYP] 250[MAX] mV\n")
    fixed, log = fix_milli({"vin": [{"min": 1450, "max": 5500}, {"min": -300, "max": 6000}], "vout": [{"min": 1.45, "max": 5.5}]}, text, ["mv"])
    assert fixed["vin"] == [{"min": 1.45, "max": 5.5}, {"min": -0.3, "max": 6.0}] and len(log) == 2, log
    assert fixed["vout"] == [{"min": 1.45, "max": 5.5}]                         # 이미 V면 그대로
    assert fix_milli({"vin": [{"min": 1450, "max": 9000}]}, text, ["mv"])[1] == []  # 근거에 없는 값이 섞이면 그대로
    assert fix_milli({"vin": [{"min": 130, "max": 250}]}, text, ["mv"])[1] == []    # 근거에 그대로 있는 값(드롭아웃 mV)은 그대로

    # ma
    text = "1 Features\n• 3-A Continuous Output Current\nIOUT Output current 0[MIN] 250[MAX] mA\nESD ±2000 V\n"
    fixed, log = fix_milli({"iout": [{"max": 3000, "source": "features"}]}, text, ["ma"])
    assert fixed["iout"] == [{"max": 3.0, "source": "features"}] and len(log) == 1, log   # 열 표시 없는 1쪽 특징 줄
    assert fix_milli({"iout": [{"max": 250, "unit": "mA"}]}, text, ["ma"])[1] == []   # 단위를 적은 행은 to_base가 바꿈
    assert fix_milli({"iout": [{"max": 2000}]}, text, ["ma"])[1] == []                # 근거에 그대로 있는 숫자(2000 V)면 그대로
    assert fix_milli({"iout": [{"max": 3}]}, text, ["ma"])[1] == []                   # 이미 A면 그대로

    # dmv
    text = "VDO Dropout voltage 0.6 V ≤ VOUT < 0.8 V, IOUT = 500 mA 1100[TYP] 1300[MAX] mV\n3.3 V ≤ VOUT < 5.0 V 250[TYP]\n"
    fixed, log = fix_milli({"vdo": [{"vout_min": 600, "vout_max": 800, "max": 1300},
                            {"vout_min": 3300, "vout_max": 5000, "typ": 250}]}, text, ["dmv"])
    assert fixed["vdo"][0]["vout_min"] == 0.6 and fixed["vdo"][0]["vout_max"] == 0.8 and fixed["vdo"][0]["max"] == 1300, log
    assert fixed["vdo"][1]["vout_max"] == 5.0 and fixed["vdo"][1]["typ"] == 250   # 드롭아웃 값(mV)은 그대로
    assert fix_milli({"vdo": [{"vout_min": 250, "vout_max": 5000}]}, text, ["dmv"])[1] == []  # 250이 근거에 그대로 있으면 그대로
    assert fix_milli({"vdo": [{"vout_min": 0.6, "vout_max": 0.8}]}, text, ["dmv"])[1] == []   # 이미 V면 그대로

    # 세 단계를 한 번에: 단계 순서대로 모두 고침
    t = "VIN Input voltage 1.45[MIN] 5.5[MAX] V\n• 3-A Continuous Output Current\n0.6 V ≤ VOUT < 0.8 V 1300[MAX] mV\n"
    _, log = fix_milli({"vin": [{"min": 1450, "max": 5500}], "iout": [{"max": 3000}], "vdo": [{"vout_min": 600, "vout_max": 800, "max": 1300}]},
                       t, ["mv", "ma", "dmv"])
    assert [x.split(":")[1].strip() for x in log] == ["mV → V", "mA → A", "출력 전압 구간 mV → V"], log


def test_fix_boards():
    from tables import fix_boards
    text = ("5.4 Thermal Information\nPCB THERMAL METRIC(1) UNIT\n"
            "RθJA Junction-to-ambient thermal resistance 60.3[DYD] N/A 100.8[DBV] N/A\n"
            "EVM ψJT Junction-to-top characterization parameter 14.2[DYD] N/A 23.3[DBV] N/A °C/W\n"
            "RθJA Junction-to-ambient thermal resistance 92.5[DYD] 168.4[DQN] 231.1[DBV] 100.2[DRV]\n"
            "JEDEC °C/W\nψJB Junction-to-board characterization parameter 44.9[DYD] 101.7[DQN]\n"
            "5.5 Electrical Characteristics\n")
    got = {"rtheta_ja": [{"packages": ["DYD"], "board": "JEDEC", "typ": 60.3}, {"packages": ["DQN"], "board": "EVM", "typ": 168.4},
                         {"packages": ["DYD"], "board": "JEDEC", "typ": 92.5}]}
    fixed, log = fix_boards(got, text)
    assert [r["board"] for r in fixed["rtheta_ja"]] == ["EVM", "JEDEC", "JEDEC"] and len(log) == 2, log
    one = text.replace("JEDEC °C/W\n", "°C/W\n")   # 보드 이름 수와 RθJA 줄 수가 다르면 그대로
    assert fix_boards(got, one)[1] == []


def test_drop_untagged_temps():
    from tables import drop_untagged_temps
    text = ("TA Operating ambient temperature –40[MIN] 125[MAX] °C\nTJ Junction temperature –40[MIN] 150[MAX] °C\n"
            "9.2 Typical Application\nThe design example assumes an ambient temperature of 55°C.\n")
    fixed, log = drop_untagged_temps({"ta": [{"max": 55}, {"min": -40, "max": 125}], "tj": [{"max": 150}]}, text)
    assert fixed["ta"] == [{"min": -40, "max": 125}] and fixed["tj"] == [{"max": 150}] and len(log) == 1, log


def test_ground_dropout_current():
    from tables import ground_dropout_current
    text = "VDO Dropout voltage IOUT = 50 mA 120[TYP] 150[MAX] mV\nIOUT = 150 mA 280[TYP] 350[MAX]\nIGND GND pin current 65[TYP] 95[MAX] µA\n"
    got = {"vdo": [{"iout_A": 0.05, "max": 150}, {"iout_A": 150, "max": 350}, {"iout_A": 1.5, "max": 95},
                   {"iout_A": 1.2, "vout_min": 1.2, "vout_max": 1.5, "max": 876}]}
    fixed, log = ground_dropout_current(got, text)
    assert [(r["iout_A"], r["max"]) for r in fixed["vdo"]] == [(0.05, 150), (0.15, 350), (None, 876)], log
    assert ground_dropout_current(got, "no currents here")[1] == []   # 근거에 전류 표기가 없으면 그대로


def test_drop_current_limit():
    from tables import drop_current_limit
    text = ("ILIMF High-side MOSFET forward current limit(3) VIN =12V 3.6[MIN] 4.2[TYP] 4.9[MAX] A\n"
            "• 3-A Continuous Output Current\nIOUT Output current 0[MIN] 3[MAX] A\n")
    fixed, log = drop_current_limit({"iout": [{"max": 4.9, "source": "features"}, {"max": 3, "source": "roc"}]}, text)
    assert fixed["iout"] == [{"max": 3, "source": "roc"}] and len(log) == 1, log
    assert drop_current_limit({"iout": [{"max": 7}]}, text)[1] == []   # 근거에 없는 값은 이 단계에서 건드리지 않음


def test_vu_scale_and_flatten():
    from judge import rows as jrows
    from tables import fix_scale, flatten_vu, vu_schema
    text = ("VIN Input voltage 1.45[MIN] 5.5[MAX] V\nIOUT Output current 0[MIN] 500[MAX] mA\n"
            "VDO Dropout voltage VOUT = 1.8 V, IOUT = 500 mA 250[TYP] 340[MAX] mV\n")
    got = {"vin": [{"min": 1450, "max": 5500, "unit": "mV"}, {"min": 1450, "max": 5500, "unit": "V"}],
           "iout": [{"max": 0.5, "unit": "A", "source": "roc"}, {"max": 500, "unit": "mA", "source": "roc"}],
           "vdo": [{"iout": {"value": 500, "unit": "mA"}, "vout_min": {"value": 1800, "unit": "V"}, "vout_max": None,
                    "typ": 250, "max": 340, "unit": "mV"}]}
    fixed, log = fix_scale(got, text)
    assert [(r["min"], r["unit"]) for r in fixed["vin"]] == [(1.45, "V"), (1.45, "V")], log   # 단위를 따라 바꿈 / 숫자만
    assert [(r["max"], r["unit"]) for r in fixed["iout"]] == [(500, "mA"), (500, "mA")]       # 0.5 A → 근거대로 500 mA
    assert fixed["vdo"][0]["vout_min"] == {"value": 1.8, "unit": "V"}
    flat = flatten_vu(fixed)
    assert flat["vdo"][0]["iout_A"] == 0.5 and flat["vdo"][0]["vout_min"] == 1.8 and "iout" not in flat["vdo"][0]
    assert jrows(flat, "iout")[0]["max"] == 0.5 and jrows(flat, "vin")[0]["min"] == 1.45   # 판정 단위 변환은 judge.to_base
    s = vu_schema(["vin", "vdo"])
    assert s["properties"]["vin"]["items"]["properties"]["unit"]["enum"] == ["V", "mV"]
    assert s["properties"]["vdo"]["items"]["properties"]["iout"]["properties"]["unit"]["enum"] == ["A", "mA"]


def test_drop_untagged_dropout_and_abs_only():
    from tables import drop_abs_only, drop_untagged_dropout
    text = ("VDO Dropout voltage IOUT = 500 mA mV\nVDO Dropout voltage IOUT = 1 A 300[TYP] 450[MAX] mV\n")
    fixed, log = drop_untagged_dropout({"vdo": [{"iout_A": 0.5, "typ": 500}, {"iout_A": 1, "typ": 300, "max": 450}]}, text)
    assert fixed["vdo"] == [{"iout_A": 1, "typ": 300, "max": 450}] and len(log) == 1, log   # 빈 행에 지어낸 500은 버림
    text = ("6.1 Absolute Maximum Ratings\nMIN MAX UNIT\nVIN to PGND –0.3[MIN] 38[MAX] V\nEN to AGND –0.3[MIN] 38[MAX] V\n"
            "6.3 Recommended Operating Conditions\nMIN MAX UNIT\nVOUT Output voltage 1[MIN] 24[MAX] V\n")
    fixed, log = drop_abs_only({"vin": [{"min": 0, "max": 38}], "vout": [{"min": 1, "max": 24}]}, text)
    assert fixed["vin"] == [] and fixed["vout"] == [{"min": 1, "max": 24}] and len(log) == 1, log


def test_ground_and_row_packages():
    from tables import fix_row_packages, ground_values
    text = ("tON-MIN Minimum switch on-time RNX package 68[NOM] 80[MAX] ns\n"
            "tON-MIN Minimum switch on-time DDA package 75[NOM] 108[MAX] ns\n"
            'ƒSW Switching frequency "C" Version, DDA package 1.8[MIN] 2.1[TYP] 2.4[MAX] MHz\n'
            "VDO Dropout voltage IOUT = 250mA (SOT-23, X2SON packages) 250[MAX] mV\n")
    got = {"ton_min": [{"typ": 68, "max": 80}, {"max": 108}], "fsw": [{"min": 1800, "typ": 2100, "max": 2400}],
           "vdo": [{"iout_A": 1, "typ": 200, "max": 250}]}
    fixed, _ = ground_values(got, text)
    assert fixed["vdo"][0]["typ"] is None and fixed["vdo"][0]["max"] == 250       # 근거에 없는 200은 지움
    assert fixed["fsw"][0]["max"] == 2400                                          # 2.4 MHz = 2400 kHz는 근거에 있음
    assert ground_values({"vdo": [{"typ": 200}]}, text)[0]["vdo"] == []           # 값이 안 남은 행은 버림
    fixed, log = fix_row_packages(got, text)
    assert [r.get("packages") for r in fixed["ton_min"]] == [["RNX"], ["DDA"]], log
    assert fixed["fsw"][0]["packages"] == ["DDA"]                                  # 표는 MHz, 행은 kHz
    assert "packages" not in fixed["vdo"][0]                                       # 'packages' 목록 줄은 안 건드림


def test_row_score():
    for part, sp in SPEC.items():
        assert score(sp["rows"], sp["rows"], sp["type"])["합계"]["재현율"] == 1.0, part
    got = copy.deepcopy(gold_spec("LP5907"))
    got["vdo"][2]["typ"] = 250                                      # max만 있는 칸에 typ을 적음 → 틀린 행
    s = score(gold_spec("LP5907"), got, "LDO")["vdo"]
    assert (s["맞은행"], s["추출행"]) == (2, 3)


def test_dropout_unit_and_block():
    from tables import drop_nonvolt_dropout, drop_outside_dropout_table
    fixed, log = drop_nonvolt_dropout({"vdo": [{"max": 150, "unit": "µs"}, {"max": 250, "unit": "mV"}, {"max": 300}]}, "")
    assert fixed["vdo"] == [{"max": 250, "unit": "mV"}, {"max": 300}] and len(log) == 1, log   # 시간 값은 버림, 단위 없으면 둠
    text = ("[X datasheet, page 6]\nPSRR Power-supply rejection f = 1kHz 95[TYP] dB\n"
            "IGND(DO) IGND in dropout VIN = VOUT 6.5[TYP] 15[MAX] µA\n"
            "VIN = 4.5 V, IOUT = 20 mA 60[TYP] mV\nVDO Dropout voltage\nIOUT = 100 mA 265[TYP] 500[MAX] mV\n"
            "ILIM Current limit VOUT = 90% 101[MIN] 225[TYP] 400[MAX] mA\n")
    got = {"vdo": [{"iout_A": 0.02, "typ": 60}, {"iout_A": 0.1, "typ": 265, "max": 500},
                   {"iout_A": 0.3, "typ": 95, "max": 400}, {"iout_A": 0.1, "typ": 265, "max": 15}]}
    fixed, log = drop_outside_dropout_table(got, text)
    assert fixed["vdo"] == got["vdo"][:2] and len(log) == 2, log   # PSRR 95·전류 한계 400·IGND 15는 드롭아웃 행 밖
    assert drop_outside_dropout_table({"vdo": [{"max": 60}]}, "VDO Dropout voltage mV\n")[0]["vdo"] == []   # 지운 표


if __name__ == "__main__":
    test_gold(); test_row_selection(); test_temperature_row_follows_computed_tj(); test_missing_value_policy()
    test_sanity_check(); test_fix_columns_and_units(); test_fix_packages(); test_fix_sections(); test_ground_and_row_packages(); test_fix_milli(); test_fix_boards(); test_drop_untagged_temps(); test_ground_dropout_current(); test_drop_current_limit(); test_vu_scale_and_flatten(); test_drop_untagged_dropout_and_abs_only(); test_dropout_unit_and_block(); test_row_score(); print("모든 테스트 통과")
