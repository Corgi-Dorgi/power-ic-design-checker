"""판정 파일럿 개선 과정 정리 PDF (행 목록 방식 → 표 열 표시 → BM25 → 상식 검사 → 표 쪽 우선 → 열·단위 바로잡기)"""
import sys

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = sys.argv[1]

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
    P(f"단계 {no}. {head}", h2)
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
    story.append(t)
    story.append(Spacer(1, 6))


def bars(items):
    """판정 정확도 막대 (가로). items = [(이름, 맞힌 수, 참고 여부)], 만점 20"""
    row_h, label_w, h = 17, 150, 17 * len(items) + 22
    bw = W - label_w - 40
    d = Drawing(W, h)
    for k in range(0, 21, 5):
        x = label_w + bw * k / 20
        d.add(Line(x, 16, x, h, strokeColor=colors.HexColor("#dddddd"), strokeWidth=0.5))
        d.add(String(x, 4, str(k), fontName="Malgun", fontSize=7, fillColor=GRAY, textAnchor="middle"))
    for i, (name, v, ref) in enumerate(items):
        y = h - (i + 1) * row_h
        d.add(String(label_w - 6, y + 4, name, fontName="Malgun", fontSize=7.8, fillColor=INK, textAnchor="end"))
        d.add(Rect(label_w, y + 1, bw * v / 20, row_h - 6, fillColor=BAR_REF if ref else BAR, strokeColor=None))
        d.add(String(label_w + bw * v / 20 + 4, y + 4, f"{v} / 20", fontName="Malgun", fontSize=7.8, fillColor=INK))
    story.append(d)
    story.append(Spacer(1, 4))


# ── 표지·요약 ─────────────────────────────────────────
P("판정 파일럿 개선 과정 — 행 목록 방식부터 열 바로잡기까지", title)
P("2026-10-26 노트북 작업 정리. 피드백 1번('행 선택은 LLM이 아니라 코드가')을 반영해 판정 엔진을 바꾸고, 생긴 문제를 "
  "하나씩 고치며 같은 10문항(각 2회)으로 매번 다시 잼. 모델은 모두 gpt-4o-mini(API, 로컬 모델의 대역).")

P("한눈에 보기", h1)
B(["<b>판정 정확도 8/20 → 18/20</b>, 실패 항목 일치 12/20 → <b>20/20</b>. 예전 방식(LLM이 행을 고름)의 14/20보다 높음",
   "<b>지금까지 오답은 모두 '판정 불가'</b>. 못 쓰는 부품을 '적합'이라 하거나 그 반대로 틀리게 판정한 경우는 없음",
   "가장 효과가 컸던 것은 모델이 아니라 <b>코드 쪽 장치</b>: 표 열 표시, 사양 표 쪽 우선 검색, 열 바로잡기",
   "이번 작업 API 비용 합계 약 0.055달러(약 80원). 같은 요청은 캐시를 다시 써서 재채점은 비용 0",
   "10문항 기준이라 방향 확인용임. 본 평가셋(가상 부품 포함)과 홀드아웃에서 다시 확인해야 함"])

bars([("행 목록 (출발점)", 8, False), ("+ 표 열 표시", 11, False), ("+ BM25 하이브리드", 13, False),
      ("+ 값 상식 검사", 12, False), ("+ 사양 표 쪽 우선", 12, False), ("+ 열 바로잡기 (채택)", 18, False),
      ("참고: 예전 방식", 14, True), ("참고: 웹검색 gpt-5.5", 20, True)])
P("판정 정확도(10문항 × 2회 중 맞힌 수). 파란 막대는 이번에 쌓은 단계, 회색은 비교용 참고.", note)

# ── 1. 출발점 ────────────────────────────────────────
P("1. 무엇을 왜 바꿨나", h1)
P("이전 판정 엔진은 LLM에게 '조건에 맞는 행의 값 하나'를 고르게 했음. 그런데 드롭아웃은 접합 온도가 85°C를 넘는지에 따라 "
  "쓸 행이 달라지고, 접합 온도는 열 계산을 해야 나옴. LLM은 값을 뽑는 시점에 그걸 알 수 없음. 그래서 <b>LLM은 표의 행을 "
  "모두 뽑기만 하고, 행 선택은 코드가 계산 뒤에 하도록</b> 바꿈(피드백 1번).")
T([["", "이전", "지금"],
   ["LLM이 하는 일", "조건을 받고 맞는 행의 값 하나씩 (예: vdo_max_mV_tj125 = 400)",
    "조건 없이 파라미터의 모든 행을 조건과 함께 목록으로 (TLV755P 드롭아웃은 30행)"],
   ["코드가 하는 일", "계산과 판정", "행 선택(패키지·전류·출력 전압 구간·계산한 접합 온도) + 값이 없을 때 처리 + 계산·판정"],
   ["정답표", "질문에 쓰는 값만", "원문 표의 행을 모두 옮긴 행 목록 (PDF와 대조)"],
   ["새 지표", "-", "행 목록 추출 정확도(맞은 행 / 정답 행 / 뽑은 행)"]],
  [0.16, 0.38, 0.46], center=(0,), extra=[("BACKGROUND", (2, 1), (2, -1), NEW_BG)])

# ── 2. 단계별 ────────────────────────────────────────
P("2. 단계별로 한 일", h1)
step(1, "행 목록 방식으로 판정 엔진 교체",
     "LLM이 행을 고르면 접합 온도에 따른 온도 행 선택이 불가능하고, 패키지 행도 잘못 고름(파일럿 4번 DSBGA 대신 SOT-23)",
     "judge.py를 행 목록 입력으로 다시 씀(조건에 맞는 행이 여럿이면 가장 보수적인 값, '값이 없을 때의 처리' 표 내장). "
     "정답을 원문 표의 모든 행으로 다시 만듦. row_match.py로 행 목록 채점. 단위 테스트 추가",
     "처음 3/20 → 모델이 패키지를 목록 대신 문자열('DBV')로 주면 못 받던 코드 버그를 고쳐 <b>8/20</b>. 예전 방식(14/20)보다 "
     "낮아진 이유: PDF 텍스트는 숫자의 열 위치를 잃어서, 값이 하나뿐인 행(LP5907 '250')이 typ인지 max인지 모델이 알 수 없음")
step(2, "표 열 표시 (tables.py)",
     "근거 텍스트에서 MIN·TYP·MAX 열 정보가 사라짐. PyMuPDF 표 추출(find_tables)은 세 칸을 한 칸으로 합치고 소수점을 떼어 "
     "(193.4 → '1934 .') 쓸 수 없었음",
     "단어 좌표로 MIN·TYP·MAX 머리글의 가로 위치를 찾고, 그 아래 숫자에 '250[MAX]', '105[TYP] 130[MAX]'처럼 열을 붙임",
     "<b>11/20</b>. TPS54331 최소 on-time(130 ns max)을 맞게 읽어 8번 해결. 다만 모델이 열 표시를 무시하는 경우가 남음(LP5907)")
step(3, "BM25 하이브리드 검색 (retrieval.py)",
     "벡터 검색만으로는 1쪽(Features)의 정격 전류, 드롭아웃 표 쪽을 자주 놓침(검색 적중 13/21)",
     "키워드 검색 BM25를 직접 구현하고, 벡터 순위와 RRF로 합침",
     "검색 적중 15/21, <b>13/20</b>. TPS562200 1쪽을 찾아 10번(출력 전류 초과) 해결. BM25만 쓰면 16/21이지만 제안서 순서대로 "
     "하이브리드 유지")
step(4, "값 상식 검사 (judge.SANE)",
     "모델이 없는 값을 지어냄. TPS7A47에는 주변 온도 한계가 없는데 접합 온도 범위의 -40°C를 주변 온도 최대값으로 적어 "
     "'주변 50°C > -40°C, 부적합'이 됨",
     "파라미터별 가능한 범위(예: 주변 온도 max 25~200°C)와 min ≤ typ ≤ max를 코드가 검사해 벗어난 행은 버림(값이 없는 것으로 처리)",
     "12/20, 실패 항목 16/20. 지어낸 값으로 틀린 실패 이유가 붙던 문제가 줄어듦. 판정 수가 1 줄어든 것은 모델 답의 흔들림 범위")
step(5, "사양 표가 있는 쪽 우선 검색 (hybrid-tbl)",
     "'dropout'이 많이 나오는 설명 쪽이 표 쪽보다 앞섬. TLV755P·TPS7A47 드롭아웃 표가 5위",
     "MIN·TYP·MAX 머리글이 있는 쪽을 앞에 둔 세 번째 순위를 RRF에 더함",
     "검색 적중 <b>20/21</b>(못 찾는 1개는 판정에 쓰지 않는 값). 판정은 12/20 그대로, 실패 항목 18/20. 이제 쪽은 찾는데, 모델이 "
     "드롭아웃 max를 typ 칸에 넣어(열 표시 무시) 판정 불가가 됨")
step(6, "열 바로잡기 (tables.fix_columns)",
     "모델이 근거의 '420[MAX]'를 보고도 typ 칸에 적음",
     "모델이 적은 숫자가 근거에서 어떤 열 표시로 나왔는지 코드가 찾아 그 칸으로 옮김. 같은 숫자가 여러 곳에 있으면 파라미터 이름"
     "('Dropout' 등)에 가장 가까운 위치를 쓰고, 20줄보다 멀면 건드리지 않음. 처음 버전이 상관없는 값(TPS54331 VOUT 0.8, "
     "TPS562200 7 V)까지 옮기는 걸 발견해 이름 목록을 좁힘",
     "<b>18/20, 실패 항목 20/20</b>. TLV755P 드롭아웃 max(문항당 7~8개)와 LP5907 250 mV를 max로 옮겨 1·2·3번 해결. "
     "모델 요청은 단계 5와 같아 캐시를 다시 씀(추가 비용 0)")
step(7, "단위 바로잡기",
     "모델이 LP5907 출력 전류를 '250 A'로 적음(표에는 250 mA). 상식 검사가 버려서 판정 불가",
     "두 방법을 비교: (가) 지시문에 단위 칸을 추가해 모델이 단위를 적게 함, (나) 열 바로잡기에서 값 줄 끝에 적힌 단위(mA·mV 등)를 "
     "코드가 읽어 붙이고 judge.to_base로 변환",
     "(나)는 '250 A'를 '250 mA'로 고침. (가) 지시문 구성은 16/20으로 오히려 낮음(다른 행을 'DYD'로 잘못 적음). "
     "→ <b>(나)만 채택</b>, 지시문은 바꾸지 않음")

# ── 3. 결과표 ────────────────────────────────────────
P("3. 단계별 결과 (10문항 × 2회)", h1)
T([["단계", "구성 이름", "검색 적중", "판정", "실패 항목", "비용"],
   ["행 목록 + 일반 텍스트 + 벡터 검색", "R-row-mini", "13 / 21", "8 / 20", "12 / 20", "$0.012"],
   ["+ 표 열 표시", "R-row-tbl-mini", "13 / 21", "11 / 20", "12 / 20", "$0.009"],
   ["+ BM25 하이브리드", "R-row-tbl-bm-mini", "15 / 21", "13 / 20", "13 / 20", "$0.011"],
   ["+ 값 상식 검사", "R-row-tbl-bm-chk-mini", "15 / 21", "12 / 20", "16 / 20", "$0.011<br/>(둘 합계)"],
   ["+ 사양 표 쪽 우선", "R-row-tbl-bmt-chk-mini", "20 / 21", "12 / 20", "18 / 20", ""],
   ["<b>+ 열·단위 바로잡기 (채택)</b>", "R-row-tbl-bmt-chk-fix-mini", "20 / 21", "<b>18 / 20</b>", "<b>20 / 20</b>",
    "$0.012<br/>(둘 합계)"],
   ["+ 단위 칸 지시문 (채택 안 함)", "R-row-tbl-bmt-chk-fix-unit-mini", "20 / 21", "16 / 20", "18 / 20", ""],
   ["참고: 예전 방식 (LLM이 행을 고름)", "R-code-mini", "13 / 21", "14 / 20", "12 / 20", "-"],
   ["참고: 웹검색 gpt-5.5", "W-5.5", "-", "20 / 20", "19 / 20", "-"]],
  [0.28, 0.27, 0.11, 0.10, 0.12, 0.12], center=(2, 3, 4, 5),
  extra=[("BACKGROUND", (0, 6), (-1, 6), NEW_BG)])
P("검색 적중 = 값 종류 3개 × 부품·패키지 7조합 중 정답 쪽이 상위 2쪽 안에 든 수. 비용은 그 실행에서 새로 부른 API 비용"
  "(캐시 재사용분 제외).", note)

# ── 4. 남은 오답 ─────────────────────────────────────
P("4. 남은 오답 (채택 구성)", h1)
T([["문항", "결과", "원인", "고칠 수 있나"],
   ["7번 (TPS7A47, 적합)", "판정 불가 (2회 모두)", "드롭아웃 표 쪽(6쪽)은 검색됐지만 모델이 드롭아웃 행을 빼먹음",
    "코드로는 어려움. 모델 크기 비교에서 확인"]],
  [0.20, 0.18, 0.40, 0.22], center=(0, 1))
B(["단위 칸 지시문 구성에서는 모델이 DYD가 아닌 드롭아웃 행까지 'DYD'로 적어 1번도 판정 불가가 됨. 이런 <b>패키지 조건 "
   "오독과 행 빠뜨림은 모델이 표를 읽는 능력의 문제</b>라 코드로 고치기 어려움",
   "모든 오답이 '판정 불가'로 끝나는 것은 설계 의도대로임. 값이 없거나 말이 안 되면 추정하지 않고 판정 불가를 냄"])

# ── 5. 주의할 점 ─────────────────────────────────────
P("5. 주의할 점", h1)
B(["<b>문항 수가 적음:</b> 10문항이라 방향 확인용. 최종 수치는 본 평가셋에서 냄",
   "<b>과적합 위험:</b> 이번 개선은 파일럿 오답을 보면서 만들었음. 예를 들어 열 바로잡기의 파라미터 이름 목록과 20줄 기준은 이 "
   "10문항을 보고 정함. 효과는 본 평가셋(특히 가상 부품)과 홀드아웃에서 다시 확인해야 함",
   "<b>모델 답의 흔들림:</b> gpt-4o-mini는 온도 0이어도 같은 요청에 다른 답을 줄 때가 있음. 구성 간 ±2 차이(예: 18 대 16)는 "
   "우연일 수 있음",
   "<b>2회의 의미:</b> 같은 요청은 캐시를 다시 써서 1회차와 2회차가 같은 답인 경우가 많음. 로컬 모델로 반복할 때는 캐시를 끄고 "
   "실제로 두 번 물어야 함",
   "<b>제안서와 차이:</b> 제안서의 검색 개선 순서(④-1 표 행 청크 → ④-2 BM25 → ④-3 1쪽 포함 → ④-4 리랭커)와 달리, 실제로는 "
   "④-1을 '표 열 표시'로 했고 '값 상식 검사', '사양 표 쪽 우선', '열·단위 바로잡기'가 새로 생김. 1쪽 포함은 BM25가 이미 1쪽을 "
   "찾아 효과가 작을 것으로 보여 아직 안 함. 제안서에 반영 필요"])

# ── 6. 파일 ──────────────────────────────────────────
P("6. 파일 (docs/사전테스트/판정파일럿/)", h1)
T([["파일", "역할"],
   ["judge.py", "판정 엔진. 행 목록 입력, 행 선택 규칙, 값이 없을 때의 처리(POLICY), 값 상식 검사(SANE), 단위 변환(to_base)"],
   ["pilot_data.py", "10문항, 정답 행 목록(원문 대조), 검색어, 정답 쪽"],
   ["tables.py", "표 열 표시(annotate_page), 사양 표 쪽 판별(has_spec_table), 열·단위 바로잡기(fix_columns)"],
   ["retrieval.py", "쪽 검색: 벡터, BM25, 하이브리드(RRF), 사양 표 쪽 우선(hybrid-tbl)"],
   ["row_match.py", "행 목록 추출 정확도 채점(맞은 행 / 정답 행 / 뽑은 행)"],
   ["test_judge.py", "단위 테스트 8개: 손 계산 값, 행 선택, 온도 행 전환, 값이 없을 때, 느슨한 형식, 상식 검사, 열·단위 바로잡기, 행 채점"],
   ["run_pilot.py", "실행·채점. --only로 구성 선택, 중단 후 이어서 실행, 답마다 토큰·비용 기록"],
   ["llm_cache.py", "API 응답 캐시(SQLite)와 토큰·비용 기록"],
   ["out/", "결과 CSV(구성·회차·문항별 판정, 행 목록 정확도), 추출값 JSON(뽑은 행, 고른 행, 버린 행, 바로잡은 내역), 캐시"]],
  [0.20, 0.80])

# ── 7. 다음 ──────────────────────────────────────────
P("7. 다음 할 일", h1)
B(["<b>제안서 반영:</b> 검색·추출 개선 단계 목록을 실제 순서로 고치고, 값 상식 검사와 열·단위 바로잡기를 처리 흐름에 넣음",
   "<b>로컬 모델 환경 (집 PC, RTX 3060):</b> Ollama와 로컬 임베딩 모델 설치 후, 채택 구성을 로컬 모델로 다시 잼. 피드백 7번에 따라 "
   "설정 선택은 로컬 모델로 함",
   "<b>노트북에서 바로 할 수 있는 것:</b> 사내 설계 기준서 초안, 가상 부품 생성 코드(값 변경·검사·값을 지운 사본), 데이터시트 수집 "
   "확대와 정답 행 목록 작성"])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="판정 파일럿 개선 과정")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
