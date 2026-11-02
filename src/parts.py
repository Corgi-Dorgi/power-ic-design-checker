"""공개 원본 부품의 정답 행 목록 — 파일럿 5개(pilot_data.SPEC) + 추가 7개 (값은 모두 PDF 원문과 대조함, page = PDF 쪽)

형식은 judge.py와 같다. 데이터시트가 같은 조건에 값을 여러 개 주면(구형/신형 실리콘, 버전별 주파수) 행을 모두 넣고,
판정 엔진이 가장 보수적인 값을 고르게 한다. 상온(25°C)에서만 보증한 드롭아웃 행은 tj_max_C=25로 둔다
(계산한 접합 온도로 85·125 행을 찾지 못하면 전체 온도 범위 행까지 포함해 최대값을 씀).

넣지 않은 부품 (조건을 지금 형식으로 표현할 수 없음)
  TLV1117: 입력 전압 최소가 출력 전압 버전(-15, -33 등)마다 다르고, 신형/구형·고정/가변 칩마다 열 정보가 다름
  TLV767: 최대 출력 전류와 드롭아웃이 입력 전압 구간(3 V 기준)에 따라 다름 → 보수적인 값을 쓰면 틀린 정답이 됨
  LM2596: 출력 전압 버전(-3.3, -5.0, -ADJ)마다 사양이 다름
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "사전테스트" / "판정파일럿"))
from pilot_data import SPEC, R  # noqa: E402

DQN_YCJ_YCK = ["DQN", "YCJ", "YCK"]   # TPS7A20 드롭아웃 표: '(DQN, YCJ, YCK packages unless otherwise noted)'


def vdo_lp2985():
    """LP2985 6쪽 드롭아웃 표. 전류마다 상온(25°C)·전체 온도(-40~125°C) × 구형·신형 칩"""
    # (iout_A, 25°C 구형 typ, max, 25°C 신형 typ, max, 전체 구형 max, 전체 신형 max)
    t = [(0, 1, 3, 1, 2.75, 5, 3), (0.001, 7, 10, 11.5, 14, 15, 17), (0.01, 40, 60, 98, 115, 90, 148),
         (0.05, 120, 150, 120, 145, 225, 184), (0.15, 280, 350, 180, 198, 575, 254)]
    out = []
    for i, lt, lm, nt, nm, lf, nf in t:
        out += [R(6, iout_A=i, tj_max_C=25, typ=lt, max=lm), R(6, iout_A=i, tj_max_C=25, typ=nt, max=nm),
                R(6, iout_A=i, tj_max_C=125, max=lf), R(6, iout_A=i, tj_max_C=125, max=nf)]
    return out


NEW = {
    "TPS7A20": {"doc": "tps7a20", "type": "LDO", "rows": {
        "package_names": [R(6, code="DBV", name="SOT-23"), R(6, code="DQN", name="X2SON"),
                          R(6, code="YCJ", name="DSBGA"), R(6, code="YCK", name="DSBGA")],
        "vin": [R(5, min=1.6, max=6.0)], "vout": [R(5, min=0.8, max=5.5)],
        "iout": [R(5, max=0.3, source="roc")], "ta": [], "tj": [R(5, max=125)],
        "rtheta_ja": [R(6, packages=["DBV"], board="JEDEC", typ=187.1), R(6, packages=["DQN"], board="JEDEC", typ=166.1),
                      R(6, packages=["YCJ"], board="JEDEC", typ=199.6), R(6, packages=["YCK"], board="JEDEC", typ=201.4)],
        "vdo": [R(6, packages=DQN_YCJ_YCK, iout_A=0.3, vout_min=0.8, vout_max=1.0, max=690),
                R(6, packages=DQN_YCJ_YCK, iout_A=0.3, vout_min=1.0, vout_max=1.2, max=490),
                R(6, packages=DQN_YCJ_YCK, iout_A=0.3, vout_min=1.2, vout_max=1.5, max=355),
                R(6, packages=DQN_YCJ_YCK, iout_A=0.3, vout_min=1.5, vout_max=2.5, max=200),
                R(6, packages=["DBV"], iout_A=0.3, vout_min=1.5, vout_max=2.5, max=205),
                R(6, packages=DQN_YCJ_YCK, iout_A=0.3, vout_min=2.5, vout_max=5.5, max=140),
                R(6, packages=["DBV"], iout_A=0.3, vout_min=2.5, vout_max=5.5, max=145)]}},   # DBV는 1.5 V 미만 행 없음
    "TPS736": {"doc": "tps736", "type": "LDO", "rows": {
        "package_names": [R(4, code="DRB", name="VSON"), R(4, code="DCQ", name="SOT-223"), R(4, code="DBV", name="SOT-23")],
        "vin": [R(4, min=1.7, max=5.5)], "vout": [R(6, min=1.204, max=5.5)],   # VFB ~ (5.5 V - VDO)
        "iout": [R(4, max=0.4, source="roc")], "ta": [], "tj": [R(4, max=125)],
        "rtheta_ja": [R(4, packages=["DRB"], board="JEDEC", typ=49.4), R(4, packages=["DCQ"], board="JEDEC", typ=76),
                      R(4, packages=["DBV"], board="JEDEC", typ=185.2),          # 신형 실리콘
                      R(5, packages=["DRB"], board="JEDEC", typ=52.8), R(5, packages=["DCQ"], board="JEDEC", typ=118.7),
                      R(5, packages=["DBV"], board="JEDEC", typ=221.9)],         # 구형 실리콘
        "vdo": [R(6, iout_A=0.4, typ=75, max=200)]}},
    "TPS7A16": {"doc": "tps7a16", "type": "LDO", "rows": {
        "package_names": [R(6, code="DGN", name="HVSSOP"), R(6, code="DRB", name="VSON")],
        "vin": [R(5, min=3, max=60)], "vout": [R(5, min=1.169, max=18.5)],
        "iout": [R(1, max=0.1, source="features")], "ta": [], "tj": [R(5, max=125)],   # 권장 동작 조건에 전류 없음
        "rtheta_ja": [R(6, packages=["DGN"], board="JEDEC", typ=66.2), R(6, packages=["DRB"], board="JEDEC", typ=44.5)],
        "vdo": [R(6, iout_A=0.02, typ=60), R(6, iout_A=0.1, typ=265, max=500)]}},   # VOUT(NOM) = 5 V에서 잰 값
    "LP2985": {"doc": "lp2985", "type": "LDO", "rows": {
        "package_names": [R(5, code="DBV", name="SOT-23")],
        "vin": [R(4, min=2.2, max=16), R(4, min=2.5, max=16)],          # 구형, 신형 칩
        "vout": [R(4, min=1.2, max=10.0), R(4, min=1.2, max=5.0)],
        "iout": [R(4, max=0.15, source="roc")], "ta": [], "tj": [R(4, max=125)],
        "rtheta_ja": [R(5, packages=["DBV"], board="JEDEC", typ=205.4), R(5, packages=["DBV"], board="JEDEC", typ=178.6)],
        "vdo": vdo_lp2985()}},
    "TPS54202": {"doc": "tps54202", "type": "벅", "rows": {
        "vin": [R(4, min=4.5, max=28)], "vout": [],                          # 출력 전압 범위 사양 없음
        "iout": [R(1, max=2, source="features")], "ta": [],
        "ton_min": [R(5, typ=110)],                                          # max 없음 → on-time 판정은 건너뜀
        "fsw": [R(5, min=390, typ=500, max=630)], "dmax": []}},
    "LMR33630": {"doc": "lmr33630", "type": "벅", "rows": {
        "vin": [R(6, min=3.8, max=36)], "vout": [R(6, min=1, max=24)],
        "iout": [R(6, max=3, source="roc")], "ta": [],
        "ton_min": [R(8, packages=["RNX"], typ=68, max=80), R(8, packages=["DDA"], typ=75, max=108)],
        "fsw": [R(8, min=340, typ=400, max=460), R(8, min=1200, typ=1400, max=1600),   # A, B 버전
                R(8, packages=["DDA"], min=1800, typ=2100, max=2400),                    # C 버전
                R(8, packages=["RNX"], min=1800, typ=2100, max=2300)],
        "dmax": [R(9, typ=98)]}},                                           # min 없음 → 듀티 판정은 건너뜀
    "TPS62130": {"doc": "tps62130", "type": "벅", "rows": {
        "vin": [R(4, min=3, max=17)], "vout": [R(1, min=0.9, max=6)],
        "iout": [R(1, max=3, source="features")], "ta": [],
        "ton_min": [], "fsw": [R(1, typ=2500)], "dmax": []}},               # on-time은 본문 설명(약 80 ns)뿐, 사양 아님
}

# 새 홀드아웃(holdout2) 원본 4개: 시스템 코드 동결(freeze-v2-code) 뒤에 docs/새홀드아웃_계획.md 2-F 규칙으로 고름.
# 문항은 모두 split "holdout2". 선정·제외 기록은 계획 문서에 있음
HOLDOUT2 = {
    "TPS7A02": {"doc": "tps7a02", "type": "LDO", "rows": {
        "package_names": [R(1, code="DQN", name="X2SON"), R(1, code="DBV", name="SOT-23"), R(1, code="YCH", name="DSBGA")],
        "vin": [R(5, min=1.5, max=6.0)], "vout": [R(5, min=0.8, max=5.0)],
        "iout": [R(5, max=0.2, source="roc")], "ta": [], "tj": [R(5, max=125)],
        "rtheta_ja": [R(5, packages=["DQN"], board="JEDEC", typ=179.1), R(5, packages=["DBV"], board="JEDEC", typ=181.9),
                      R(5, packages=["YCH"], board="JEDEC", typ=201.1)],
        # 6쪽 드롭아웃 표: IOUT = 200 mA(각주 4), 출력 전압 구간 × 온도 블록(-40~85, -40~125°C). 맨 위 구간은 '≤ 5.0 V'
        "vdo": [R(6, iout_A=0.2, vout_min=lo, vout_max=hi, tj_max_C=tj, max=v)
                for tj, vals in ((85, (1050, 790, 650, 490, 400, 310, 270)), (125, (1100, 850, 700, 560, 450, 360, 310)))
                for (lo, hi), v in zip(((0.8, 1.0), (1.0, 1.2), (1.2, 1.5), (1.5, 1.8), (1.8, 2.5), (2.5, 3.3), (3.3, 5.0)), vals)]}},
    "TLV702": {"doc": "tlv702", "type": "LDO", "rows": {
        "package_names": [R(1, code="DBV", name="SOT-23"), R(1, code="DSE", name="WSON")],
        "vin": [R(4, min=2, max=5.5)], "vout": [R(4, min=1.2, max=4.8)],
        "iout": [R(4, max=0.3, source="roc")], "ta": [], "tj": [R(5, max=125)],   # 권장 동작 조건에 TJ 없음 → 전기 특성 표
        "rtheta_ja": [R(4, packages=["DBV"], board="JEDEC", typ=249.2), R(4, packages=["DSE"], board="JEDEC", typ=321.3)],
        "vdo": [R(5, iout_A=0.3, vout_min=2.35, typ=260, max=375)]}},   # 각주 1: VOUT(nom) ≥ 2.35 V에서 잰 값
    "TPS561208": {"doc": "tps561208", "type": "벅", "rows": {
        "vin": [R(4, min=4.5, max=17)], "vout": [R(1, min=0.76, max=7)],
        "iout": [R(1, max=1, source="features")], "ta": [],                  # 권장 동작 조건에 출력 전류 없음
        "ton_min": [], "fsw": [R(5, typ=580)], "dmax": []}},                 # 최소 on-time 사양 없음(최소 off-time만)
    "TPS560200": {"doc": "tps560200", "type": "벅", "rows": {
        "vin": [R(4, min=4.5, max=17)], "vout": [R(1, min=0.8, max=6.5)],
        "iout": [R(1, max=0.5, source="features")], "ta": [],
        "ton_min": [], "fsw": [R(1, typ=600)], "dmax": []}},                 # 5쪽 'On time 130~200 ns'는 VIN 12 V의 동작값, 최소 사양 아님
}

# 세 번째 홀드아웃(holdout3) 원본 4개: 코드 동결(freeze-v3-code) 뒤에 docs/세번째홀드아웃_계획.md 3-D 규칙으로 고름.
# 문항은 모두 split "holdout3". 선정·제외 기록은 계획 문서에 있음
HOLDOUT3 = {
    "TPS7A91": {"doc": "tps7a91", "type": "LDO", "rows": {
        "package_names": [R(1, code="DSK", name="SON")],
        "vin": [R(4, min=1.4, max=6.5)], "vout": [R(4, min=0.8, max=5.2)],
        "iout": [R(4, max=1, source="roc")], "ta": [], "tj": [R(4, max=125)],
        "rtheta_ja": [R(4, packages=["DSK"], board="JEDEC", typ=62.5)],
        "vdo": [R(5, iout_A=1.0, max=200)]}},                               # 출력 전압 구간·온도 분할 없음
    "LP5912": {"doc": "lp5912", "type": "LDO", "rows": {
        "package_names": [R(4, code="DRV", name="WSON")],                    # 1쪽은 'WSON (6)'만, 코드는 4쪽 열 정보 표
        "vin": [R(4, min=1.6, max=6.5)], "vout": [R(4, min=0.8, max=5.5)],
        "iout": [R(4, max=0.5, source="roc")], "ta": [], "tj": [R(4, max=125)],
        "rtheta_ja": [R(4, packages=["DRV"], board="JEDEC", typ=71.2)],
        # 각주 8: 출력 1.6 V 미만에서는 드롭아웃이 정의되지 않음 → 그 구간 행 없음
        "vdo": [R(5, iout_A=0.5, vout_min=1.6, vout_max=3.3, typ=170, max=250),
                R(5, iout_A=0.5, vout_min=3.3, vout_max=5.5, typ=95, max=180)]}},
    "TLV62569": {"doc": "tlv62569", "type": "벅", "rows": {
        "vin": [R(4, min=2.5, max=5.5)], "vout": [R(4, min=0.6)],           # 출력 최대는 'VIN'(숫자 아님)
        "iout": [R(4, max=2, source="roc")], "ta": [],
        "ton_min": [], "fsw": [R(5, typ=1500)], "dmax": []}},               # 5쪽 fsw는 '1.5 MHz' typ만, 최소 on-time 사양 없음
    "TPS54302": {"doc": "tps54302", "type": "벅", "rows": {
        "vin": [R(4, min=4.5, max=28)], "vout": [],                          # 4쪽 'VO Output voltage'는 BOOT-SW 핀 전압, 출력 범위 아님
        "iout": [R(1, max=3, source="features")], "ta": [],
        "ton_min": [R(5, typ=110)],                                          # max 없음 → on-time 판정은 건너뜀
        "fsw": [R(5, min=290, typ=400, max=510)], "dmax": []}},
}

ALL_SPEC = {**SPEC, **NEW, **HOLDOUT2, **HOLDOUT3}
# 벅은 정답 행 목록에 패키지 표가 없음 → 부품별 (코드, 이름)
BUCK_PKG = {"TPS54331": [("D", "SOIC-8")], "TPS562200": [("DDC", "SOT-23-6")], "TPS54202": [("DDC", "SOT-23-6")],
            "LMR33630": [("DDA", "HSOIC-8"), ("RNX", "VQFN-12")], "TPS62130": [("RGT", "VQFN-16")],
            "TPS561208": [("DDC", "SOT-23-6")], "TPS560200": [("DBV", "SOT-23-5")],
            "TLV62569": [("DBV", "SOT-23-5"), ("DRL", "SOT-563")], "TPS54302": [("DDC", "SOT-23-6")]}   # TLV62569 DDC는 P 버전만
