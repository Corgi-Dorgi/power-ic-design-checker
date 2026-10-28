"""사내 설계 기준서(가상) PDF와 정답 규칙 만들기

제안서 '사내 디레이팅 기준'의 평가용 문서. 회사·문서 번호는 가상이다(한빛전자 HB-PWR-001).
규칙 값은 공개된 디레이팅 관행의 흔한 범위(입력 전압 사용률 80~90%, 전류 사용률 70~80%, 접합 온도 95~110°C,
LDO 드롭아웃 여유 100 mV 안팎, 벅 최소 on-time 1.2~1.5배)에서 정했고, 평가 문항(make_internal_questions.py)보다 먼저 만들어 동결한다.

검색·추출을 헷갈리게 하는 쪽을 일부러 넣음
  - 1쪽 개정 이력: 바뀌기 전 값(구판)이 문장으로 나옴
  - 5쪽 다른 부품(커패시터·인덕터·MOSFET) 사용률: 같은 '%'·'사용률' 말을 씀
  - 5쪽 계산 예: 예시용 숫자
  - 6쪽 부록 B: 구판(Rev B) 규칙 표 전체. '참고용, 적용 금지'
규칙 선택(코드가 함, internal.py): 현행 개정판의 행만 → 질문의 제품군 규칙 → 없으면 공통 규칙. 적용 제외 제품군은 사내 판정 불가

사용: python make_standard.py  →  data/standard/hb-pwr-001.pdf, data/standard/standard_gold.json
"""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "standard"

# ── 규칙 (정답) ─────────────────────────────────────
ITEMS = {   # 항목 → (이름, 단위, 적용 부품, 규칙 문장)
    "vin_use": ("입력 전압 사용률", "%", "LDO·벅", "VIN ≤ 데이터시트 VIN max × 사용률"),
    "iout_use": ("출력 전류 사용률", "%", "LDO·벅", "IOUT ≤ 데이터시트 IOUT max × 사용률"),
    "tj_max": ("접합 온도 상한", "°C", "LDO", "TA + RθJA(JEDEC) × (VIN - VOUT) × IOUT ≤ 상한"),
    "vdo_margin": ("드롭아웃 여유", "mV", "LDO", "(VIN - VOUT) - VDO max ≥ 여유"),
    "ton_ratio": ("최소 on-time 여유", "배", "벅", "(VOUT / VIN) / fsw max ≥ 배수 × ton,min max"),
}
CURRENT = "C"
RULES = {   # 개정판 → 범위(공통·제품군) → 항목 → 값. 제품군에 없는 항목은 공통 규칙을 씀
    "C": {"공통": {"vin_use": 90, "iout_use": 80, "tj_max": 105, "vdo_margin": 100, "ton_ratio": 1.2},
          "차량 전장": {"vin_use": 80, "iout_use": 70, "tj_max": 95, "vdo_margin": 150, "ton_ratio": 1.5},
          "산업용": {"iout_use": 75, "tj_max": 100}},
    "B": {"공통": {"vin_use": 95, "iout_use": 85, "tj_max": 110, "vdo_margin": 50, "ton_ratio": 1.1},
          "차량 전장": {"vin_use": 85, "iout_use": 75, "tj_max": 100, "vdo_margin": 100, "ton_ratio": 1.3}},
}
LINES = ["차량 전장", "산업용", "가전", "의료"]   # 질문에 나오는 제품군
EXCLUDED = {"의료": "HB-MED-010"}               # 이 기준서를 적용하지 않는 제품군(별도 기준서)
PAGE = {("C", "공통"): 3, ("C", "차량 전장"): 4, ("C", "산업용"): 4, ("B", "공통"): 6, ("B", "차량 전장"): 6}

# ── PDF ─────────────────────────────────────────────
pdfmetrics.registerFont(TTFont("Malgun", r"C:\Windows\Fonts\malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBd", r"C:\Windows\Fonts\malgunbd.ttf"))
addMapping("Malgun", 1, 0, "MalgunBd")
INK, GRID, HEAD_BG = colors.HexColor("#111111"), colors.HexColor("#8c8c8c"), colors.HexColor("#e7e7e7")
base = ParagraphStyle("base", fontName="Malgun", fontSize=9.6, leading=16, textColor=INK, wordWrap="CJK")
title = ParagraphStyle("title", parent=base, fontName="MalgunBd", fontSize=15, leading=24, spaceAfter=6)
h1 = ParagraphStyle("h1", parent=base, fontName="MalgunBd", fontSize=11.5, leading=18, spaceBefore=10, spaceAfter=5)
h2 = ParagraphStyle("h2", parent=base, fontName="MalgunBd", fontSize=10, leading=16, spaceBefore=6, spaceAfter=3)
body = ParagraphStyle("body", parent=base, spaceAfter=4)
cell = ParagraphStyle("cell", parent=base, fontSize=8.8, leading=13)
headc = ParagraphStyle("headc", parent=cell, fontName="MalgunBd", alignment=1)
W = A4[0] - 2 * 22 * mm


def table(rows, widths):
    t = Table([[Paragraph(str(c), headc if i == 0 else cell) for c in r] for i, r in enumerate(rows)],
              colWidths=[W * w for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def fmt(v, unit):
    return f"{v:g} {unit}" if unit != "배" else f"{v:g}배"


def rule_rows(rev, scope):
    return [["항목", "적용 부품", "규칙 값", "판정식"]] + [
        [ITEMS[k][0], ITEMS[k][2], fmt(v, ITEMS[k][1]), ITEMS[k][3]] for k, v in RULES[rev][scope].items()]


def footer(c, doc):
    c.saveState()
    c.setFont("Malgun", 8)
    c.drawString(22 * mm, 12 * mm, "HB-PWR-001 Rev C · 한빛전자 사내 한정 (가상 문서, 평가용)")
    c.drawRightString(A4[0] - 22 * mm, 12 * mm, f"{doc.page} / 6")
    c.restoreState()


def build(path):
    s = []
    P = lambda t, st=body: s.append(Paragraph(t, st))  # noqa: E731
    # 1쪽: 표지, 개정 이력
    P("전원부 부품 디레이팅 기준서", title)
    P("문서 번호 HB-PWR-001 · 현행 개정판 Rev C (시행 2026-04-01) · 작성 전원설계팀 · 승인 품질보증팀")
    P("이 기준서는 한빛전자 제품의 전원 IC(LDO 레귤레이터, 벅 컨버터) 선정 시 데이터시트 한계보다 엄격하게 적용하는 "
      "사내 디레이팅 규칙을 정한다. 설계 검토에서는 항상 현행 개정판(Rev C)의 규칙을 적용한다.")
    P("개정 이력", h1)
    s.append(table([["개정판", "시행일", "내용"],
                    ["Rev A", "2022-05-02", "제정. 공통 규칙만 둠(접합 온도 상한 115°C, 입력 전압 사용률 95%, 출력 전류 사용률 90%)"],
                    ["Rev B", "2024-03-15", "공통 접합 온도 상한 115°C → 110°C, 출력 전류 사용률 90% → 85%. 차량 전장 제품군 규칙 신설"],
                    ["Rev C", "2026-04-01", "공통 접합 온도 상한 110°C → 105°C, 입력 전압 사용률 95% → 90%, 출력 전류 사용률 85% → 80%, "
                     "드롭아웃 여유 50 mV → 100 mV, 최소 on-time 여유 1.1배 → 1.2배. 차량 전장 규칙 강화, "
                     "산업용 제품군 규칙 신설, 의료 제품군을 적용 범위에서 제외(HB-MED-010으로 이관)"]],
                   [0.12, 0.16, 0.72]))
    P("구판(Rev A, Rev B) 규칙으로 승인한 설계는 다음 설계 변경 때 Rev C로 다시 검토한다.")
    s.append(PageBreak())
    # 2쪽: 목적, 범위, 용어, 원칙
    P("1. 목적과 적용 범위", h1)
    P("1.1 전원 IC의 수명과 신뢰성을 확보하기 위해 데이터시트 최대 정격·권장 동작 조건보다 여유를 둔 사용 한계를 정한다.")
    P("1.2 적용 부품: 선형 레귤레이터(LDO), 강압 스위칭 컨버터(벅). 승압·절연형 컨버터는 HB-PWR-002를 따른다.")
    P("1.3 적용 제품군: 차량 전장, 산업용, 가전. <b>의료 제품군은 이 기준서를 적용하지 않는다.</b> 의료 제품은 별도 기준서 "
      "HB-MED-010(의료기기 전원부 기준)에 따르며, 이 기준서의 공통 규칙으로 대신 판정하지 않는다.")
    P("2. 용어", h1)
    P("2.1 사용률: 설계 조건의 값을 데이터시트 한계로 나눈 비율. 예) 입력 전압 사용률 = VIN / VIN max.")
    P("2.2 데이터시트 한계: 권장 동작 조건의 max(입력 전압, 출력 전류), 전기적 특성의 max(드롭아웃, 최소 on-time), "
      "열 정보의 JEDEC 보드 RθJA. typ 값은 쓰지 않는다.")
    P("2.3 여유: 판정식의 왼쪽과 오른쪽의 차이. 드롭아웃 여유는 mV, 최소 on-time 여유는 배수로 나타낸다.")
    P("3. 일반 원칙", h1)
    P("3.1 데이터시트 기준 판정을 먼저 한다. 데이터시트 기준에서 부적합이거나 판정할 수 없으면 사내 기준도 같다.")
    P("3.2 데이터시트 기준을 통과하면 사내 규칙을 적용한다. 사내 규칙 중 하나라도 어기면 사내 기준 부적합이다. "
      "사내 기준에는 경계 판정이 없다.")
    P("3.3 <b>제품군 규칙(5장)이 공통 규칙(4장)보다 우선한다.</b> 제품군 규칙에 없는 항목은 공통 규칙을 적용한다.")
    P("3.4 벅 컨버터의 발열은 이 기준서에서 정하지 않는다(효율 곡선 필요). LDO의 발열은 접합 온도 상한으로 판정한다.")
    s.append(PageBreak())
    # 3쪽: 공통 규칙
    P("4. 공통 디레이팅 규칙 (모든 적용 제품군)", h1)
    P("다음 규칙은 제품군 규칙(5장)에 해당 항목이 없을 때 적용한다. 값은 현행 개정판 Rev C 기준이다.")
    s.append(table(rule_rows("C", "공통"), [0.2, 0.12, 0.14, 0.54]))
    P("4.1 입력 전압 사용률은 VIN의 상한에만 적용한다. 하한은 데이터시트의 VIN min을 그대로 쓴다.", body)
    P("4.2 출력 전류 사용률의 기준은 권장 동작 조건의 IOUT max이며, 없으면 1쪽 특징 목록의 정격 전류를 쓴다.")
    P("4.3 접합 온도는 데이터시트 기준 판정과 같은 식(TA + RθJA × (VIN - VOUT) × IOUT)으로 계산하고 상한과 비교한다.")
    P("4.4 드롭아웃 여유의 VDO max는 데이터시트 기준 판정에서 고른 행(패키지·출력 전압 구간·전류·온도)의 값이다.")
    s.append(PageBreak())
    # 4쪽: 제품군 규칙
    P("5. 제품군별 규칙 (공통 규칙보다 우선)", h1)
    P("5.1 차량 전장", h2)
    P("차량 전장 제품은 엔진룸·실내 고온 환경과 긴 수명을 고려해 다음 규칙을 적용한다(Rev C).")
    s.append(table(rule_rows("C", "차량 전장"), [0.2, 0.12, 0.14, 0.54]))
    P("5.2 산업용", h2)
    P("산업용 제품은 연속 운전을 고려해 다음 두 항목만 따로 정한다(Rev C). 나머지 항목(입력 전압 사용률, 드롭아웃 여유, "
      "최소 on-time 여유)은 4장 공통 규칙을 적용한다.")
    s.append(table(rule_rows("C", "산업용"), [0.2, 0.12, 0.14, 0.54]))
    P("5.3 가전", h2)
    P("가전 제품군은 별도 규칙이 없다. 모든 항목에 4장 공통 규칙을 적용한다.")
    P("5.4 의료", h2)
    P("의료 제품군은 이 기준서의 적용 범위가 아니다(1.3항). HB-MED-010을 확인하며, 이 기준서로 사내 판정을 내리지 않는다.")
    s.append(PageBreak())
    # 5쪽: 다른 부품(헷갈리는 쪽), 계산 예
    P("6. 전원부 주변 부품 디레이팅 (참고)", h1)
    P("전원 IC 주변 부품은 부품별 기준서를 따른다. 아래는 요약이며 전원 IC 판정에는 쓰지 않는다.")
    s.append(table([["부품", "항목", "사용률 상한", "근거 문서"],
                    ["적층 세라믹 커패시터", "정격 전압 사용률", "50 %", "HB-CMP-011"],
                    ["전해 커패시터", "정격 전압 사용률", "80 %", "HB-CMP-012"],
                    ["파워 인덕터", "포화 전류 사용률", "70 %", "HB-CMP-020"],
                    ["MOSFET", "드레인-소스 전압 사용률", "75 %", "HB-CMP-031"],
                    ["칩 저항", "정격 전력 사용률", "60 %", "HB-CMP-040"]], [0.28, 0.3, 0.17, 0.25]))
    P("7. 계산 예 (가전 제품, LDO)", h1)
    P("조건: 입력 5.0 V, 출력 3.3 V, 200 mA, 주변 50°C. 데이터시트: VIN max 6.0 V, IOUT max 300 mA, "
      "RθJA 180 °C/W, VDO max 250 mV.")
    P("· 입력 전압 사용률 5.0 / 6.0 = 83% ≤ 90% → 통과<br/>· 출력 전류 사용률 200 / 300 = 67% ≤ 80% → 통과<br/>"
      "· 접합 온도 50 + 180 × 1.7 × 0.2 = 111.2°C &gt; 105°C → 부적합 (데이터시트 TJ max 125°C로는 통과)<br/>"
      "· 드롭아웃 여유 1700 - 250 = 1450 mV ≥ 100 mV → 통과<br/>→ 사내 기준 부적합(접합 온도)")
    s.append(PageBreak())
    # 6쪽: 부록
    P("부록 A. 승인 절차", h1)
    P("설계자는 데이터시트 기준 판정표와 사내 기준 판정표를 함께 제출한다. 사내 기준 부적합 부품을 쓰려면 "
      "품질보증팀의 예외 승인(양식 HB-QA-F07)을 받는다. 예외 승인은 해당 설계에만 유효하다.")
    P("부록 B. 구판 규칙 (Rev B, 참고용 · 적용 금지)", h1)
    P("다음은 2024-03-15 ~ 2026-03-31에 시행된 Rev B 규칙이다. 기존 설계의 이력 확인용이며 새 설계 검토에는 쓰지 않는다.")
    P("B.1 공통 (Rev B)", h2)
    s.append(table(rule_rows("B", "공통"), [0.2, 0.12, 0.14, 0.54]))
    P("B.2 차량 전장 (Rev B)", h2)
    s.append(table(rule_rows("B", "차량 전장"), [0.2, 0.12, 0.14, 0.54]))
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=20 * mm,
                      bottomMargin=20 * mm, title="HB-PWR-001 전원부 부품 디레이팅 기준서 Rev C",
                      author="").build(s, onFirstPage=footer, onLaterPages=footer)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pdf = OUT / "hb-pwr-001.pdf"
    build(pdf)
    import pymupdf
    doc = pymupdf.open(pdf)
    assert len(doc) == 6, len(doc)
    for (rev, scope), p in PAGE.items():   # 정답 쪽에 규칙 값이 실제로 있는지
        t = doc[p - 1].get_text()
        for k, v in RULES[rev][scope].items():
            assert fmt(v, ITEMS[k][1]) in t, (rev, scope, k, p)
    gold = {"doc": pdf.stem, "current": CURRENT, "excluded": EXCLUDED, "lines": LINES,
            "rules": {rev: {scope: {k: {"value": v, "page": PAGE[(rev, scope)]} for k, v in r.items()}
                            for scope, r in rs.items()} for rev, rs in RULES.items()}}
    (OUT / "standard_gold.json").write_text(json.dumps(gold, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{pdf} ({len(doc)}쪽), 정답 규칙 → {OUT / 'standard_gold.json'}")


if __name__ == "__main__":
    main()
