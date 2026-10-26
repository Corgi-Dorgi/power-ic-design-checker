"""판정 파일럿 10문항과 정답 행 목록 (값은 모두 PDF 원문과 대조함, page = PDF 쪽)

정답 행 목록은 판정에 쓰는 파라미터의 표 행을 원문에 적힌 조건 그대로 모두 옮긴 것이다(judge.py 형식).
행을 고르는 일은 judge.py가 하므로, 여기에는 질문과 무관한 패키지·전압 구간의 행도 들어 있다.
"""


def R(page, **kw):
    return {**kw, "page": page}


def vdo_tlv755p():
    """TLV755P 6쪽 드롭아웃 표. IOUT = 500 mA. 패키지 표시가 없는 행은 원문대로 packages 없음"""
    # (vout_min, vout_max, 85°C typ, 85°C max, DYD 85°C max, 125°C max, DYD 125°C max). 0.6~0.8 V는 DYD 행이 없음
    t = [(0.6, 0.8, 675, 1080, None, 1140, None), (0.8, 1.0, 600, 930, 950, 985, 1005),
         (1.0, 1.2, 550, 780, 800, 825, 845), (1.2, 1.5, 500, 630, 650, 665, 685),
         (1.5, 1.8, 350, 400, 420, 425, 445), (1.8, 2.5, 325, 380, 400, 400, 420),
         (2.5, 3.3, 250, 300, 320, 325, 345), (3.3, 5.0, 150, 215, 238, 238, 258)]
    out = []
    for lo, hi, typ, m85, d85, m125, d125 in t:
        base = dict(iout_A=0.5, vout_min=lo, vout_max=hi)
        out.append(R(6, **base, tj_max_C=85, typ=typ, max=m85))
        if d85:
            out.append(R(6, **base, packages=["DYD"], tj_max_C=85, typ=typ, max=d85))
        out.append(R(6, **base, tj_max_C=125, max=m125))
        if d125:
            out.append(R(6, **base, packages=["DYD"], tj_max_C=125, max=d125))
    return out


SPEC = {
    "TLV755P": {"doc": "tlv755p", "type": "LDO", "rows": {
        "package_names": [R(5, code="DYD", name="SOT-23-5"), R(5, code="DQN", name="X2SON"),
                          R(5, code="DBV", name="SOT-23-5"), R(5, code="DRV", name="WSON")],
        "vin": [R(4, min=1.45, max=5.5)], "vout": [R(4, min=0.6, max=5.0)],
        "iout": [R(4, max=0.5, source="roc")], "ta": [], "tj": [R(4, max=125)],
        "rtheta_ja": [R(5, packages=["DYD"], board="EVM", typ=60.3), R(5, packages=["DBV"], board="EVM", typ=100.8),
                      R(5, packages=["DYD"], board="JEDEC", typ=92.5), R(5, packages=["DQN"], board="JEDEC", typ=168.4),
                      R(5, packages=["DBV"], board="JEDEC", typ=231.1), R(5, packages=["DRV"], board="JEDEC", typ=100.2)],
        "vdo": vdo_tlv755p()}},
    "LP5907": {"doc": "lp5907", "type": "LDO", "rows": {
        "package_names": [R(5, code="DBV", name="SOT-23"), R(5, code="DQN", name="X2SON"),
                          R(5, code="YCR", name="DSBGA"), R(5, code="YKE", name="DSBGA"),
                          R(5, code="YKG", name="DSBGA"), R(5, code="YKM", name="DSBGA")],
        "vin": [R(4, min=2.2, max=5.5)], "vout": [R(1, min=1.2, max=4.5)],
        "iout": [R(4, max=0.25, source="roc")], "ta": [R(4, max=85)], "tj": [R(4, max=125)],
        "rtheta_ja": [R(5, packages=["DBV"], board="JEDEC", typ=193.4), R(5, packages=["DQN"], board="JEDEC", typ=216.1),
                      R(5, packages=["YCR"], board="JEDEC", typ=189.4), R(5, packages=["YKE"], board="JEDEC", typ=206.1),
                      R(5, packages=["YKG"], board="JEDEC", typ=191.6), R(5, packages=["YKM"], board="JEDEC", typ=194.1)],
        "vdo": [R(5, iout_A=0.1, typ=50),   # max 없음
                R(5, packages=["DSBGA"], iout_A=0.25, typ=120, max=200),
                R(5, packages=["SOT-23", "X2SON"], iout_A=0.25, max=250)]}},
    "TPS7A47": {"doc": "tps7a47", "type": "LDO", "rows": {
        "package_names": [],   # 열 정보 표에 패키지 이름 없이 RGW만 있음
        "vin": [R(5, min=3.0, max=35.0)], "vout": [R(5, min=1.4, max=34.0)],
        "iout": [R(5, max=1.0, source="roc")], "ta": [], "tj": [R(6, max=125)],
        "rtheta_ja": [R(5, packages=["RGW"], board="JEDEC", typ=32.5)],
        "vdo": [R(6, iout_A=0.5, typ=216), R(6, iout_A=1.0, typ=307, max=450)]}},
    "TPS54331": {"doc": "tps54331", "type": "벅", "rows": {
        "vin": [R(4, min=3.5, max=28)], "vout": [R(1, min=0.8)],
        "iout": [R(1, max=3, source="features")], "ta": [],
        "ton_min": [R(6, typ=105, max=130)], "fsw": [R(6, min=456, typ=570, max=684)], "dmax": [R(6, min=90, typ=93)]}},
    "TPS562200": {"doc": "tps563200", "type": "벅", "rows": {   # TPS56x200 문서 (TPS562200·TPS563200 공용)
        "vin": [R(5, min=4.5, max=17)], "vout": [R(1, min=0.76, max=7)],
        "iout": [R(1, parts=["TPS562200"], max=2, source="features"),
                 R(1, parts=["TPS563200"], max=3, source="features")],
        "ta": [R(5, max=85)], "ton_min": [], "fsw": [R(1, typ=650)], "dmax": []}},
}

# (번호, 부품, 패키지, 조건, 질문)
QS = [
    ("1", "TLV755P", "DBV", dict(vin=3.3, vout=1.8, iout=0.3, ta=70),
     "TLV755P(DBV 패키지, SOT-23-5)로 입력 3.3 V를 출력 1.8 V로, 300 mA, 주변 온도 70°C에서 써도 되나요?"),
    ("2", "TLV755P", "DYD", dict(vin=3.3, vout=1.8, iout=0.3, ta=70),
     "TLV755P(DYD 패키지)로 입력 3.3 V를 출력 1.8 V로, 300 mA, 주변 온도 70°C에서 써도 되나요?"),
    ("3", "LP5907", "DBV", dict(vin=3.5, vout=3.3, iout=0.25, ta=25),
     "LP5907(DBV 패키지, SOT-23)로 입력 3.5 V를 출력 3.3 V로, 250 mA, 주변 온도 25°C에서 써도 되나요?"),
    ("4", "LP5907", "YKE", dict(vin=3.5, vout=3.3, iout=0.25, ta=25),
     "LP5907(YKE 패키지, DSBGA)로 입력 3.5 V를 출력 3.3 V로, 250 mA, 주변 온도 25°C에서 써도 되나요?"),
    ("5", "LP5907", "DBV", dict(vin=3.3, vout=2.8, iout=0.05, ta=90),
     "LP5907(DBV 패키지, SOT-23)로 입력 3.3 V를 출력 2.8 V로, 50 mA, 주변 온도 90°C에서 써도 되나요?"),
    ("6", "TPS7A47", "RGW", dict(vin=12, vout=5, iout=0.5, ta=40),
     "TPS7A47(RGW 패키지)로 입력 12 V를 출력 5 V로, 0.5 A, 주변 온도 40°C에서 써도 되나요?"),
    ("7", "TPS7A47", "RGW", dict(vin=5.6, vout=5.0, iout=0.8, ta=50),
     "TPS7A47(RGW 패키지)로 입력 5.6 V를 출력 5.0 V로, 0.8 A, 주변 온도 50°C에서 써도 되나요?"),
    ("8", "TPS54331", "D", dict(vin=24, vout=1.0, iout=2, ta=25),
     "TPS54331(D 패키지, SOIC-8)로 입력 24 V를 출력 1.0 V로, 2 A, 주변 온도 25°C에서 써도 되나요?"),
    ("9", "TPS54331", "D", dict(vin=12, vout=3.3, iout=2.5, ta=85, heat_asked=True),
     "TPS54331(D 패키지, SOIC-8)로 입력 12 V를 출력 3.3 V로, 2.5 A, 주변 온도 85°C에서 써도 되나요? 발열까지 판정해 주세요."),
    ("10", "TPS562200", "DDC", dict(vin=12, vout=1.05, iout=2.5, ta=25),
     "TPS562200(DDC 패키지)로 입력 12 V를 출력 1.05 V로, 2.5 A, 주변 온도 25°C에서 써도 되나요?"),
]

# ── 검색 ──
# 값 종류별 검색어 3개 (부품 종류마다)
FIELD_QUERIES = {
    "LDO": ["{p} recommended operating conditions input voltage output voltage output current junction temperature ambient",
            "{p} thermal information junction-to-ambient thermal resistance RθJA {pkg} package",
            "{p} electrical characteristics dropout voltage VDO"],
    "벅": ["{p} recommended operating conditions input voltage range ambient temperature",
           "{p} features output current output voltage range switching frequency",
           "{p} electrical characteristics minimum controllable on time maximum duty switching frequency"],
}
# 값 종류별 정답 쪽 (검색 적중 판정용)
GOLD_PAGES = {
    "TLV755P": [{4}, {5}, {6}], "LP5907": [{4}, {5}, {5}], "TPS7A47": [{5}, {5}, {6}],
    "TPS54331": [{4}, {1}, {6}], "TPS562200": [{5}, {1}, {1}],
}


def gold_spec(part):
    return SPEC[part]["rows"]


def cond_of(q):
    _, part, pkg, c, _ = q
    return {"type": SPEC[part]["type"], "part": part, "pkg": pkg, "heat_asked": False, **c}
