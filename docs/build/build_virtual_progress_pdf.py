"""진행 상황 정리 PDF: 가상 부품·문항 자동 생성 → 같은 색인 실행(원본 값 혼입률) → 개선 하나씩
사용: python build_virtual_progress_pdf.py <출력 PDF>
  그림(열 정보 표 부분)은 data/의 PDF에서 docs/build/fig/로 직접 렌더링함
  가상 부품 목록과 문항 수는 data/의 JSON에서 읽음
"""
import json
import sys
from collections import Counter
from pathlib import Path

import pymupdf
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = sys.argv[1]
DATA = Path(__file__).resolve().parents[2] / "data"
FIG = Path(__file__).resolve().parent / "fig"
FIG.mkdir(exist_ok=True)
for _f, _src in [("lp5907", "raw"), ("hl5927", "synthetic"), ("hl5997", "synthetic")]:   # 5쪽 열 정보 표 위쪽 세 줄
    pymupdf.open(DATA / _src / f"{_f}.pdf")[4].get_pixmap(dpi=150, clip=pymupdf.Rect(36, 95, 580, 188.5)).save(FIG / f"doc_{_f}.png")
SPECS = json.loads((DATA / "synthetic" / "virtual_specs.json").read_text(encoding="utf-8"))
REPORT = json.loads((DATA / "synthetic" / "virtual_report.json").read_text(encoding="utf-8"))
QS = json.loads((DATA / "questions.json").read_text(encoding="utf-8"))

pdfmetrics.registerFont(TTFont("Malgun", r"C:\Windows\Fonts\malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBd", r"C:\Windows\Fonts\malgunbd.ttf"))
for b, i in [(0, 0), (1, 0), (0, 1), (1, 1)]:
    addMapping("Malgun", b, i, "MalgunBd" if b else "Malgun")

INK = colors.HexColor("#111111")
GRAY = colors.HexColor("#555555")
HEAD_BG = colors.HexColor("#e7e7e7")
GRID = colors.HexColor("#8c8c8c")
NEW_BG = colors.HexColor("#eef3fb")
BAR = colors.HexColor("#3f6fb5")
BAR_REF = colors.HexColor("#b9b9b9")

base = ParagraphStyle("base", fontName="Malgun", fontSize=9.4, leading=16, textColor=INK, wordWrap="CJK")
title = ParagraphStyle("title", parent=base, fontName="MalgunBd", fontSize=13, leading=20, spaceAfter=6)
h1 = ParagraphStyle("h1", parent=base, fontName="MalgunBd", fontSize=11, leading=18, spaceBefore=12, spaceAfter=5,
                    keepWithNext=1)
h2 = ParagraphStyle("h2", parent=base, fontName="MalgunBd", fontSize=9.8, leading=16, spaceBefore=8, spaceAfter=3,
                    keepWithNext=1)
body = ParagraphStyle("body", parent=base, spaceAfter=4)
bullet = ParagraphStyle("bullet", parent=base, leftIndent=24, bulletIndent=9, spaceAfter=2)
note = ParagraphStyle("note", parent=base, fontSize=8.6, leading=14, textColor=GRAY, spaceAfter=4)
cell = ParagraphStyle("cell", parent=base, fontSize=8.5, leading=13)
cellc = ParagraphStyle("cellc", parent=cell, alignment=1)
headc = ParagraphStyle("headc", parent=cell, fontName="MalgunBd", alignment=1)

W = A4[0] - 2 * 22 * mm
story = []


def P(t, s=body):
    story.append(Paragraph(t, s))


def B(items):
    for t in items:
        story.append(Paragraph(t, bullet, bulletText="·"))


def T(rows, widths, center=(), extra=()):
    data = [[Paragraph(c, headc) for c in rows[0]]]
    for r in rows[1:]:
        data.append([Paragraph(c, cellc if i in center else cell) for i, c in enumerate(r)])
    t = Table(data, colWidths=[W * w for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        *extra,
    ]))
    story.append(t)
    story.append(Spacer(1, 6))


def step(no, head, problem, did, result):
    """단계 하나: 문제 / 한 일 / 결과"""
    rows = [["문제", problem], ["한 일", did], ["결과", result]]
    data = [[Paragraph(f"<b>{a}</b>", cell), Paragraph(b, cell)] for a, b in rows]
    t = Table(data, colWidths=[W * 0.12, W * 0.88])
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, GRID),
        ("BACKGROUND", (0, 0), (0, -1), HEAD_BG),
        ("BACKGROUND", (1, 2), (1, 2), NEW_BG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(KeepTogether([Paragraph(f"단계 {no}. {head}", h2), t, Spacer(1, 6)]))


def bars(items, full):
    """정확도 막대 (가로). items = [(이름, 맞힌 수, 참고 여부)]"""
    row_h, label_w, h = 17, 170, 17 * len(items) + 22
    bw = W - label_w - 60
    d = Drawing(W, h)
    for k in range(0, 101, 25):
        x = label_w + bw * k / 100
        d.add(Line(x, 16, x, h, strokeColor=colors.HexColor("#dddddd"), strokeWidth=0.5))
        d.add(String(x, 4, f"{k}%", fontName="Malgun", fontSize=7, fillColor=GRAY, textAnchor="middle"))
    for i, (name, v, ref) in enumerate(items):
        y = h - (i + 1) * row_h
        d.add(String(label_w - 6, y + 4, name, fontName="Malgun", fontSize=7.8, fillColor=INK, textAnchor="end"))
        d.add(Rect(label_w, y + 1, bw * v / full, row_h - 6, fillColor=BAR_REF if ref else BAR, strokeColor=None))
        d.add(String(label_w + bw * v / full + 4, y + 4, f"{v} / {full} ({v / full:.0%})", fontName="Malgun",
                     fontSize=7.8, fillColor=INK))
    story.append(d)
    story.append(Spacer(1, 4))


def fig(name, caption, width=W):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(str(FIG / name)).getSize()
    img = Image(str(FIG / name), width=width, height=width * ih / iw)
    story.append(KeepTogether([img, Spacer(1, 2), Paragraph(caption, note)]))


# ── 표지·요약 ─────────────────────────────────────────
dev = [q for q in QS if q["split"] == "dev"]
P("진행 상황 — 가상 부품·평가셋 구축과 RAG 개선", title)
P("2026-10-26 노트북 작업 정리(판정 파일럿 개선 과정 문서의 다음 편). 가상 부품과 판정 문항을 코드로 만들고, 원본과 같은 "
  "색인에 넣어 처음으로 넓은 문항으로 잼. 거기서 드러난 약점을 하나씩 고침. 모델은 모두 gpt-4o-mini(API, 로컬 모델의 대역).")

P("한눈에 보기", h1)
B([f"<b>가상 부품 {len(SPECS)}개</b>(값을 바꾼 사본 10, 값을 지운 사본 5)와 <b>판정 문항 {len(QS)}개</b>(개발 {len(dev)}, "
   f"홀드아웃 {len(QS) - len(dev)})를 코드로 만듦. 정답은 모두 판정 엔진이 계산",
   "<b>원본 값 혼입률 0%</b>: 가상 부품에서 원래(공개) 데이터시트 값을 쓴 경우가 없음(문서 한정 검색, 뽑은 값 349개 중 0). "
   "공개 원본과 가상 부품의 정확도도 비슷함 → RAG 구성은 모델의 기억에 기대지 않음",
   "넓은 문항에서 파일럿 채택 구성은 <b>103/140(74%)</b>에 그침(파일럿 10문항에서는 18/20). 파일럿 문항이 우연히 피해 간 "
   "약점이 드러남",
   "개선 다섯 가지를 하나씩 넣어 <b>134/140(96%)</b>. 효과가 큰 것은 검색어별 추출과 코드 쪽 검증(패키지 열, 절대 최대 정격)",
   "이번 API 비용 약 0.27달러(약 380원). 홀드아웃 문항은 한 번도 풀지 않음"])
bars([("파일럿 채택 구성 (base)", 103, False), ("+ 검색어당 3쪽 (k3)", 96, False),
      ("+ 검색어별 추출 (grp)", 117, False), ("+ 패키지 열 표시·검증 (pkg)", 123, False),
      ("+ 절대 최대 정격 바로잡기 (sec, 채택)", 134, False)], 140)
P("개발 문항 140개 판정 정확도(문서 한정 검색, gpt-4o-mini 1회). 단계는 앞 단계에 하나씩 더한 것.", note)

# ── 0. 전체 진행 ─────────────────────────────────────
P("0. 프로젝트 전체 진행 상황", h1)
T([["범위", "항목", "상태"],
   ["필수", "판정 엔진(행 목록 방식)·정답 행 목록·단위 테스트", "완료 (파일럿 5개 부품)"],
   ["필수", "가상 부품(값 변경·검사·값을 지운 사본)", "<b>완료</b> — 15개"],
   ["필수", "판정 문항 자동 생성(부품당 상한, 경계 한가운데, ±2% 제외)", "<b>완료</b> — 166개"],
   ["필수", "원본 값 혼입률 측정", "<b>완료</b> — 첫 측정 0%"],
   ["필수", "RAG + 코드 개선 하나씩", "진행 중 — gpt-4o-mini 대역으로 96%"],
   ["필수", "공개 원본 부품 늘리기(5 → 약 12개)", "미착수 — 데이터시트 수집·정답 행 대조 필요"],
   ["필수", "사내 설계 기준서와 사내 기준 문항", "미착수"],
   ["필수", "빈손 기준선을 새 평가셋으로 다시 잼", "미착수"],
   ["필수", "로컬 모델로 설정 선택·홀드아웃 최종 측정", "집 PC(RTX 3060) 필요"],
   ["포함", "값 추출·대체 부품 문항, 모델 크기 비교, 리랭커, 화면", "미착수"]],
  [0.10, 0.58, 0.32], center=(0,),
  extra=[("BACKGROUND", (2, 2), (2, 4), NEW_BG)])

# ── 1. 가상 부품 ─────────────────────────────────────
P("1. 가상 부품 만들기 (src/virtual_parts.py)", h1)
P("실제 사내 문서를 쓸 수 없어서, 모델이 기억이나 웹으로 풀 수 없는 문서를 공개 데이터시트에서 만듦. 원본마다 값을 바꾼 사본 "
  "2개와, 값을 바꾼 뒤 판정에 필요한 값 하나를 지운 사본 1개.")
T([["단계", "방법"],
   ["부품 번호", "문서 전체에서 부품 번호가 든 단어를 통째로 바꿈(TLV755P → HBL725P, 주문 번호·목차 포함, 부품당 140~510곳). "
    "줄기만 바꾸면 새 글자가 따로 떨어져 'HBL725 P' 두 단어로 읽혀서 단어 단위로 바꿈"],
   ["값", "RθJA, 드롭아웃, ton,min, fsw, 최대 듀티를 파라미터마다 <b>배율 하나</b>(0.65~1.35, 듀티는 0.80~0.88)로 바꿈. 모든 값이 "
    "원래와 12% 이상 다르고 원래 값 집합과 겹치지 않음. 같은 배율이라 min ≤ typ ≤ max, 85°C 행 ≤ 125°C 행 순서가 유지됨"],
   ["바꿀 자리", "표: 정답 행과 열 표시 값이 정확히 같은 줄만(LP5907의 대기 전류 '250[TYP] 425[MAX] μA' 줄은 드롭아웃 행과 달라서 "
    "안 건드림). 열 정보 표: RθJA 줄. 본문: 숫자 바로 뒤에 그 파라미터 단위가 붙은 자리(1쪽 '238mV', 본문 '570 kHz')"],
   ["PDF 수정", "숫자 글자만 지우고 같은 자리에 새 숫자를 씀. 표 선·그림은 그대로 → 단어 좌표가 유지되어 표 열 표시가 원본과 "
    "똑같이 동작. 새 글자가 원래 폭을 넘으면 글자 크기를 줄여 옆 단어와 붙지 않게 함"],
   ["검사", "만든 PDF를 다시 읽어 (가) 새 정답 행이 모두 찾아지는지 (나) 원래 값·원래 부품 번호가 남았는지 (다) 값 상식 검사. "
    "<b>15개 모두 문제 0</b>"]],
  [0.14, 0.86], center=(0,))
P("바꾸지 않은 값: TJ max와 입력·출력 전압 범위. 125°C 같은 숫자가 시험 조건 등에 다른 뜻으로 많이 나와 잘못 바꿀 위험이 큼. "
  "제안서에는 '텍스트 단계에서 바꿈'으로 적었지만 실제로는 PDF 단계에서 바꿈(표 열 표시가 그대로 동작하게).", note)
fig("doc_lp5907.png", "원본 LP5907 열 정보 표", W * 0.92)
fig("doc_hl5927.png", "가상 HL5927: 부품 번호와 RθJA 줄만 바뀜(배율 0.751). 다른 줄(RθJC 등)은 원본 그대로", W * 0.92)
fig("doc_hl5997.png", "값을 지운 HL5997: DBV 칸의 RθJA를 지움 → 이 패키지 문항의 정답은 '판정 불가'", W * 0.92)

rows = [["가상 부품", "원본", "종류", "배율 / 지운 값", "바꾼 값 자리"]]
for name, s in SPECS.items():
    what = ", ".join(f"{k} {v}" for k, v in s["factors"].items())
    if s["deleted"]:
        what += "<br/>지움: " + ", ".join(f"{k} {v}" for k, v in s["deleted"].items())
    rows.append([name, s["origin"], s["kind"], what, str(len(REPORT[name]["바꾼 자리"]))])
T(rows, [0.15, 0.14, 0.10, 0.48, 0.13], center=(1, 2, 4))

# ── 2. 문항 ──────────────────────────────────────────
P("2. 판정 문항 자동 생성 (src/make_questions.py)", h1)
P("부품·패키지마다 목표 판정(적합, 경계, 부적합-항목, 판정 불가)을 정하고, 조건을 무작위로 뽑아 판정 엔진이 목표대로 내는 조건을 "
  "고름. 정답은 정답 행 목록 + 판정 엔진이 계산하고, 테스트에서 저장된 정답과 엔진 결과가 같은지 다시 확인함.")
B(["<b>부품·패키지당 최대 4문항</b>(피드백 2번), 적합 1문항은 항상 넣음. 부적합은 실패 이유가 하나뿐인 조건만(채점이 분명하게)",
   "<b>경계는 구간 한가운데</b>: 드롭아웃 여유 15~35 mV, TJ max - 7~-3°C, 필요 on-time 1.03~1.07 × ton,min (피드백 3번)",
   "<b>기준선 ±2% 제외</b>: VDO max, VDO max + 50 mV, TJ max, TJ max - 10, 온도 행이 바뀌는 TJ 85°C, ton,min, 1.1 × ton,min, "
   "각 범위의 끝값",
   "<b>값을 지운 사본</b>은 지운 값 때문에만 판정 불가가 되는 조건(다른 실패·경계가 없는 조건)으로 2문항씩 (피드백 6번)",
   "홀드아웃은 문항 단위로 20% 무작위 분리"])
kinds = Counter(q["kind"] for q in QS)
verd = Counter(q["gold"]["판정"] for q in QS)
split = Counter((q["kind"], q["split"]) for q in QS)
T([["구분", "공개 원본", "가상 값변경", "가상 값삭제", "합계"],
   ["개발", *[str(split[(k, "dev")]) for k in ("공개 원본", "가상 값변경", "가상 값삭제")], str(len(dev))],
   ["홀드아웃", *[str(split[(k, "holdout")]) for k in ("공개 원본", "가상 값변경", "가상 값삭제")], str(len(QS) - len(dev))],
   ["합계", *[str(kinds[k]) for k in ("공개 원본", "가상 값변경", "가상 값삭제")], str(len(QS))]],
  [0.2, 0.2, 0.2, 0.2, 0.2], center=(0, 1, 2, 3, 4))
P(f"정답 판정 분포: 적합 {verd['적합']}, 경계 {verd['경계']}, 부적합 {verd['부적합']}, 판정 불가 {verd['판정 불가']}. "
  "만들지 못한 목표 10개는 사양이 없는 경우(예: TLV755P는 주변 온도 한계가 없어 '주변 온도 부적합'을 만들 수 없음).", note)

# ── 3. 혼입률 ────────────────────────────────────────
P("3. 원본 값 혼입률 (src/leakage.py)", h1)
P("가상 부품에서 뽑은 값 중 바꾼 값 대신 원래 공개 데이터시트 값이 나온 비율(피드백 4번). 모델의 기억에서 왔든 원본 문서가 "
  "검색되어서든 함께 셈. 비교는 <b>행 단위</b>: 뽑은 행과 조건이 같은 원래 행·가상 행을 찾아 그 행의 값끼리 비교.")
B(["처음에는 값 집합끼리 비교했는데 테스트에서 문제가 드러남: TLV755P 드롭아웃 표는 값 30개가 촘촘해서 <b>어떤 배율을 써도</b> "
   "바꾼 값 하나가 다른 행의 원래 값과 1% 안에 걸림(예: 바꾼 199와 원래 200). 같은 행의 원래 값과 바꾼 값은 항상 12% 이상 "
   "다르므로 행 단위로 바꿈",
   "한계: 조건이 맞는 행이 없으면 값 집합으로 비교해서, 다른 가상 부품의 값이 우연히 원래 값과 1% 안이면 혼입으로 셈"
   "(전체 색인 실행에서 2건이 이 경우)"])

# ── 4. 첫 측정 ───────────────────────────────────────
P("4. 같은 색인에서 첫 측정 (src/run_virtual.py, base)", h1)
P("원본 5개 + 가상 15개를 한 색인에 넣고, 파일럿 채택 구성(R-row-tbl-bmt-chk-fix-mini)으로 개발 문항 140개를 풂. 검색 범위는 "
  "두 가지: <b>문서 한정</b>(질문 속 부품의 문서 안에서만, 파일럿과 같음)과 <b>전체 색인</b>(문서를 가리지 않음).")
T([["검색 범위", "공개 원본", "가상 값변경", "가상 값삭제", "원본 값 혼입률"],
   ["문서 한정", "35/48 (73%)", "62/82 (76%)", "6/10", "0 / 241"],
   ["전체 색인", "28/48 (58%)", "40/82 (49%)", "5/10", "0 / 188"]],
  [0.2, 0.2, 0.2, 0.2, 0.2], center=(0, 1, 2, 3, 4))
P("드러난 약점", h2)
B(["<b>검색이 아슬아슬했음</b>: TLV755P 드롭아웃 표 쪽(6쪽)은 원본에서도 벡터 5위·BM25 5위였고 사양 표 가산으로 겨우 1위. "
   "가상 부품은 숫자만 바뀌었는데 상위 2쪽 밖으로 밀림. 파일럿의 검색 적중 20/21에는 운이 섞여 있었음",
   "<b>큰 표를 끝까지 못 뽑음</b>: TLV755P 드롭아웃 30행 중 원본에서도 8행만 추출. 파일럿 문항은 우연히 뽑힌 구간(1.8 V)만 씀",
   "<b>지운 칸 옆 값을 밀어 넣음</b>: HL5997(DBV RθJA 지움)에서 DQN 값을 DBV로 적어 판정 불가 대신 적합",
   "<b>전체 색인은 다른 가상 부품 쪽이 섞임</b>: 문서에는 'TPS7A4700', 'HB7C2700'처럼 적혀 있어 검색어 'TPS7A47'과 토큰이 맞지 "
   "않음. 부품 번호로 문서를 먼저 정하는 방식(문서 한정)을 기본으로 둠",
   "<b>캐시 경쟁 버그</b>: 같은 요청이 동시에 오면 두 번 호출되고 실행마다 결과가 조금씩 달라짐 → 요청별 잠금으로 고침"])

# ── 5. 개선 ──────────────────────────────────────────
P("5. 개선을 하나씩 (피드백 5번)", h1)
P("모두 개발 문항으로만 고르고 홀드아웃은 풀지 않음. 정확도는 '공개 원본 / 가상 값변경 / 가상 값삭제'.", note)
step(1, "검색어당 3쪽 (k3)",
     "드롭아웃 표 쪽이 상위 2쪽 밖으로 밀림",
     "검색어마다 상위 2쪽 → 3쪽. 먼저 LLM 없이 검색만 채점(정답 행의 근거 쪽이 검색된 비율)",
     "가상 부품 근거 쪽 재현율 <b>0.77 → 0.96</b>(공개 원본 0.97 그대로). 하지만 근거가 길어지자 한 번에 모든 파라미터를 뽑는 "
     "추출이 오히려 나빠짐: 35/48, 53/82, 8/10. → 다음 단계와 함께 써야 효과가 남")
step(2, "검색어별 추출 (grp)",
     "한 번에 모든 파라미터를 뽑으면 근거가 길고 큰 표를 끝까지 못 뽑음",
     "검색어 3개(동작 조건 / 열 정보 / 드롭아웃 등)마다 따로 호출해, 그 검색어로 찾은 쪽에서 그 검색어의 파라미터만 뽑음",
     "41/48, <b>72/82(88%)</b>, 4/10. 값삭제는 지운 칸 옆 값을 밀어 넣는 오류로 낮음")
step(3, "열 정보 표 패키지 열 표시와 검증 (pkg)",
     "열 정보 표는 MIN·TYP·MAX가 아니라 패키지 열이라 열 표시가 없음. 지운 칸·N/A 칸에서 옆 값을 밀어 넣고, 지운 RθJA 자리에 "
     "핀 수 '20'을 지어냄",
     "'THERMAL METRIC' 근처의 패키지 코드 줄로 열 위치를 찾아 '193.4[DBV]'처럼 표시(핀 수 줄 제외). 코드가 (가) RθJA 행의 패키지를 "
     "표시대로 바로잡고 (나) 보드 구분이 없는 단일 RθJA 줄이면 빠진 패키지 행을 채우고 (다) RθJA 줄에 없는 값은 버림. 패키지 "
     "안내 문장은 열 정보 표를 뽑는 호출에만 넣음(다른 호출까지 바꾸면 드롭아웃 추출이 흔들렸음)",
     "41/48, 72/82, <b>10/10</b>")
step(4, "절대 최대 정격 값 바로잡기 (sec, 코드만)",
     "TLV755P 절대 최대 정격 표에도 'Operating junction temperature 150°C'가 있어 모델이 TJ max를 150으로 뽑음(정답 125). "
     "열 경계 문항이 적합으로 빠짐",
     "범위 값(vin·vout·iout·ta·tj)이 근거에서 절대 최대 정격 절에만 나오고, 권장 동작 조건 절의 같은 파라미터 줄에 값이 있으면 "
     "그 값으로 바꿈(tables.fix_sections)",
     "<b>46/48(96%), 78/82(95%), 10/10</b>. 모델 요청이 그대로라 추가 비용 0")
step(5, "드롭아웃 블록 안내 문장 (vdo, 채택 안 함)",
     "TLV755P 드롭아웃 표에서 -40~85°C 블록을 통째로 빼먹고 125°C 블록만 뽑음",
     "드롭아웃 호출에 '온도 범위별 블록을 모두 뽑으라'는 문장을 넣음",
     "변화 없음(같은 46/48, 78/82, 10/10, 여전히 125°C 블록만) → 채택 안 함")
P("함께 고친 버그", h2)
B(["<b>문자열 'null'</b>: 모델이 빈 패키지 칸을 문자열 \"null\"로 주면 코드가 'null'이라는 패키지로 읽어 드롭아웃 행을 모두 "
   "버리고 있었음 → 빈 값으로 처리(judge.as_list)",
   "<b>열 바로잡기의 줄 고르기</b>: 같은 숫자 325가 85°C 블록의 TYP과 125°C 블록의 MAX에 모두 있을 때 엉뚱한 줄을 골라 맞는 max를 "
   "typ으로 옮김 → 행의 조건(출력 전압 구간·패키지)이 적힌 줄을 먼저 봄",
   "<b>지시문 공용 모듈</b>: 추출 지시문을 prompts.py로 분리. 파일럿 결과가 캐시에서 비용 0으로 그대로 재현되는 것(18/20)을 확인",
   "공용 코드를 바꾼 뒤 파일럿 10문항을 다시 채점해도 18/20 그대로(퇴보 없음). 단위 테스트 판정 엔진 11개 + 가상 부품 6개 통과"])

# ── 6. 결과표 ────────────────────────────────────────
P("6. 단계별 결과 (개발 140문항, gpt-4o-mini 1회)", h1)
T([["구성", "공개 원본", "가상 값변경", "가상 값삭제", "합계", "행 재현율 / 정밀도", "혼입률"],
   ["base (파일럿 채택)", "35/48", "62/82", "6/10", "103 (74%)", "0.51 / 0.73", "0/241"],
   ["+ k3", "35/48", "53/82", "8/10", "96 (69%)", "0.44 / 0.68", "0/248"],
   ["+ grp", "41/48", "72/82", "4/10", "117 (84%)", "0.55 / 0.65", "0/367"],
   ["+ pkg", "41/48", "72/82", "10/10", "123 (88%)", "0.55 / 0.67", "0/349"],
   ["<b>+ sec (채택)</b>", "<b>46/48</b>", "<b>78/82</b>", "<b>10/10</b>", "<b>134 (96%)</b>", "0.56 / 0.68", "0/349"],
   ["+ vdo (채택 안 함)", "46/48", "78/82", "8/10", "-", "0.55 / 0.67", "0/353"],
   ["참고: sec, 전체 색인", "34/48", "68/82", "7/10", "109 (78%)", "0.49 / 0.60", "2/352"]],
  [0.22, 0.11, 0.12, 0.12, 0.12, 0.17, 0.14], center=(1, 2, 3, 4, 5, 6),
  extra=[("BACKGROUND", (0, 5), (-1, 5), NEW_BG)])
P("행 재현율이 0.56에 머무는 것은 TLV755P 드롭아웃 30행 중 절반(85°C 블록)을 못 뽑기 때문. 판정은 그 행을 쓰는 문항에서만 "
  "틀림. 비용: 첫 측정 $0.08 + 개선 $0.19.", note)

# ── 7. 남은 오답 ─────────────────────────────────────
P("7. 남은 오답 (채택 구성 sec, 6문항)", h1)
T([["문항", "결과", "원인"],
   ["TLV755P·HBL725P 드롭아웃 경계·적합 5문항", "부적합·경계 (더 보수적)",
    "-40~85°C 블록을 빼먹어 125°C 행으로 판정(값이 없을 때의 처리 '다른 온도 행으로 대체'). 안내 문장으로 안 고쳐짐"],
   ["HBB622200 적합 1문항", "부적합 (출력 전압)",
    "출력 전압 범위를 1쪽(0.76~7 V)이 아니라 응용 예제 표(9쪽)의 0.76~3.3 V에서 가져옴"]],
  [0.30, 0.20, 0.50], center=(1,))
B(["오답은 모두 '더 보수적인 쪽'(못 쓰는 부품을 쓸 수 있다고 하는 오류는 없음)",
   "드롭아웃 블록 누락은 모델이 큰 표를 읽는 능력 문제로 보임 → 모델 크기 비교(로컬 7B~14B)에서 확인하거나, 코드로 표 행을 "
   "해석하는 방법을 검토"])

# ── 8. 주의할 점 ─────────────────────────────────────
P("8. 주의할 점", h1)
B(["<b>개발 문항에 맞춘 개선</b>: 다섯 단계 모두 개발 문항의 오답을 보고 만듦. 과적합 여부는 홀드아웃과 새 부품(공개 원본 확대)"
   "에서 확인해야 함",
   "<b>원본 부품이 5개뿐</b>: 가상 부품 15개도 이 5개에서 나와 문서 구조가 같음. TLV755P 계열(원본 + 가상 3개)이 문항의 많은 "
   "부분을 차지함 → 공개 원본 부품을 늘리는 것이 가장 중요",
   "<b>홀드아웃 구성이 치우침</b>: 무작위로 떼어 홀드아웃 26문항 중 공개 원본 4, 값삭제 0. 종류별로 나눠 떼도록 바꿔야 함",
   "<b>모델 답의 흔들림</b>: 같은 구성도 지시문 한 문장이나 근거 텍스트가 조금 바뀌면 몇 문항씩 달라짐(예: 핀 수 줄 표시만 "
   "바꿨는데 공개 원본 96% → 85%). 1회 측정이라 ±3~5문항 차이는 우연일 수 있음. 로컬 모델에서는 반복 측정 필요",
   "<b>gpt-4o-mini는 대역</b>: 설정 선택은 로컬 모델로 다시 해야 함(피드백 7번)",
   "<b>혼입률 지표의 한계</b>: 3절. 전체 색인의 2건은 실제 혼입이 아니라 다른 가상 부품 값이 원래 값과 1% 안이라 생긴 것"])

# ── 9. 파일 ──────────────────────────────────────────
P("9. 파일", h1)
T([["파일", "역할"],
   ["src/virtual_parts.py", "가상 부품 PDF·정답 행 목록 생성과 PDF 검사 → data/synthetic/(PDF 15개, virtual_specs.json, "
    "virtual_report.json)"],
   ["src/make_questions.py", "판정 문항 생성 → data/questions.json"],
   ["src/leakage.py", "원본 값 혼입률(행 단위 비교)"],
   ["src/run_virtual.py", "같은 색인 실행·채점. --cfg base,k3,grp,pkg,sec,vdo / --scope doc,all / --retr-only(검색만)"],
   ["src/test_synthetic.py", "테스트 6개: PDF 검사, 배율·순서 유지, 값삭제 사본, 문항 정답 재계산·±2%·경계 한가운데, 혼입률"],
   ["판정파일럿/tables.py", "추가: 패키지 열 표시(annotate_page packages=True), fix_packages, fix_sections, 열 바로잡기의 "
    "조건 줄 우선"],
   ["판정파일럿/prompts.py", "추출 지시문(EXTRACT, TAG_NOTE, PKG_NOTE, VDO_NOTE) — run_pilot.py와 공용"],
   ["판정파일럿/judge.py, llm_cache.py", "'null' 문자열 처리 / 같은 요청 동시 호출 잠금"],
   ["data/raw/", "원본 데이터시트 PDF 7개(5개 사용)"],
   ["out/virtual_run/", "결과.csv(구성·범위·문항별), 추출.json(뽑은 행·바로잡은 내역), api_cache.sqlite"]],
  [0.28, 0.72])

# ── 10. 다음 ─────────────────────────────────────────
P("10. 다음 할 일", h1)
B(["<b>공개 원본 부품 늘리기(노트북)</b>: 데이터시트 7개 더(현재 폴더의 LM2596·TPS62130 포함), 정답 행 목록을 PDF와 대조해 "
   "작성 → 가상 부품도 함께 늘어남. 가장 시간이 많이 드는 일",
   "<b>홀드아웃을 종류별로 나눠 떼기</b>, 그 뒤 동결",
   "<b>사내 설계 기준서 초안과 사내 기준 문항(노트북)</b>",
   "<b>제안서 반영</b>: 가상 부품을 PDF 단계에서 바꾼 것, 검색·추출 개선 단계(검색어별 추출, 패키지 열 표시, 절대 최대 정격 "
   "바로잡기)",
   "<b>로컬 모델(집 PC)</b>: Ollama + 로컬 임베딩으로 채택 구성을 다시 재고, 드롭아웃 블록 누락이 모델 크기로 해결되는지 확인"])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="가상 부품·평가셋 진행 상황")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
