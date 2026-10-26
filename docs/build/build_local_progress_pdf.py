"""진행 상황 정리 PDF: 데스크탑 로컬 모델(Ollama) 첫 측정 → 오답 분석 → mv 단계 → 노트북 작업 병합
사용: python build_local_progress_pdf.py <출력 PDF>
  숫자는 out/virtual_run의 실행 결과(2026-10-26 데스크탑)를 옮겨 적음
"""
import sys

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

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


# 새 개발 문항(178개, 노트북 작업 병합 뒤) qwen2.5:14b 결과: (공개 원본, 가상 값변경, 가상 값삭제, 행 재현율/정밀도, 혼입률)
NEW_Q14 = {"prow": ("36/87", "35/83", "8/8", "0.43 / 0.45", "0/410"),
           "mv": ("58/87", "55/83", "7/8", "0.44 / 0.46", "0/410")}
NEW_Q14_SUM = {"prow": 79, "mv": 120}

# ── 표지·요약 ─────────────────────────────────────────
P("진행 상황 — 데스크탑 로컬 모델 첫 측정", title)
P("2026-10-26 데스크탑(RTX 3060) 작업 정리(가상 부품·평가셋 진행 상황 문서의 다음 편). 개발용 대역 gpt-4o-mini 자리에 "
  "Ollama 로컬 모델을 넣어 같은 채택 구성으로 처음 잼. 오답을 보고 코드 바로잡기 하나(mv)를 더함. 같은 날 노트북에서 한 "
  "공개 원본 확대(5 → 12개) 작업을 병합함.")

P("한눈에 보기", h1)
B(["<b>데스크탑 환경 완성</b>: Ollama 0.40.11 + 4비트 모델 4종(qwen2.5 7B·14B, gemma3 12B, qwen3 14B) + bge-m3. "
   "API 비용 0, 같은 요청은 캐시",
   "<b>로컬 모델은 아직 대역보다 크게 낮음</b>: 같은 구성(sec)으로 gpt-4o-mini 126/132(95%), 로컬 최고 qwen2.5:14b 69/132(52%)",
   "<b>14B 오답의 대부분은 단위 형식</b>: 63개 중 56개가 입력 전압을 mV로 적어(1.45 V → 1450) 값 상식 검사에서 버려진 "
   "'판정 불가'. 틀린 판정이 아니라 안전하게 판정을 포기한 것",
   "<b>mv 단계</b>(근거와 대조해 mV를 V로 되돌림, 코드만): qwen2.5:14b <b>69 → 94/132(71%)</b>. gpt-4o-mini는 변화 없음. "
   "노트북 작업을 병합한 새 개발 문항에서도 <b>79 → 120/178(67%)</b>(gpt-4o-mini 156)",
   "<b>드롭아웃 블록 누락은 모델 크기로 풀리지 않음</b>: 드롭아웃 정답 455행 중 7B 0, 14B 36, gpt-4o-mini 53행",
   "홀드아웃은 한 번도 풀지 않음. 임베딩은 아직 OpenAI 캐시(모델 효과만 떼어 보려고)"])
bars([("gpt-4o-mini (대역)", 126, True), ("qwen2.5:7b", 60, False), ("gemma3:12b", 54, False),
      ("qwen3:14b (생각 끔)", 71, False), ("qwen2.5:14b", 69, False), ("qwen2.5:14b + mv", 94, False)], 132)
P("예전 개발 문항 132개 판정 정확도(sec 구성, 문서 한정 검색, 1회). 회색은 비교 기준(API 모델).", note)

# ── 0. 환경 ──────────────────────────────────────────
P("0. 데스크탑 환경 구축", h1)
T([["항목", "내용"],
   ["GPU", "RTX 3060 12GB, 드라이버 610.88(Ollama 요구 충족, Windows 업데이트 뒤에도 같은 버전으로 측정)"],
   ["Python", "3.12.10(사용자 단위 설치). requirements.txt의 numpy 2.5.4가 3.12 이상을 요구해 기존 3.10으로는 설치 안 됨"],
   ["Ollama", "0.40.11. OLLAMA_CONTEXT_LENGTH=8192, OLLAMA_NUM_PARALLEL=1(사용자 환경 변수)"],
   ["모델", "qwen2.5:7b(4.7GB), qwen2.5:14b(9.0GB), gemma3:12b(8.2GB), qwen3:14b(9.3GB), bge-m3(1.2GB). 모두 4비트"],
   ["컨텍스트", "Ollama 기본(4k)이면 발췌 뒷부분이 <b>말없이 잘림</b>. 캐시 기록상 호출당 입력 최대 6.1k 토큰(gpt 토큰 기준) → "
    "처음 12k로 띄움. 실제 로컬 사용량이 최대 5.3k라 8k로 줄임: 14B가 49층 중 47층 → 49층 모두 GPU에 올라감"],
   ["API 키", "데스크탑에는 .env가 없음. OpenAI 쪽(임베딩, gpt-4o-mini 재채점)은 캐시에서만 돌고, 캐시에 없는 요청은 인증 "
    "오류로 멈춤 → 과금될 수 없음"]],
  [0.14, 0.86], center=(0,))

# ── 1. 측정 방법 ─────────────────────────────────────
P("1. 측정 방법 (src/run_virtual.py)", h1)
B(["<b>모델은 구성 단계와 따로 바꿈</b>: --llm mini|q7|q14|g12|q3(추출 모델), --emb oa|bge(임베딩). 구성 이름(ORDER)은 "
   "파이프라인 단계만 뜻함",
   "<b>임베딩은 OpenAI 캐시를 그대로</b> 씀 → 검색된 쪽이 gpt-4o-mini 실행과 똑같아서 차이는 모두 추출 모델에서 옴. "
   "완전 로컬(bge-m3)은 다음 단계",
   "지시문(prompts.py)은 그대로. 로컬 모델 결과는 결과_q14-oa.csv처럼 따로 저장해 대역 결과를 덮지 않음",
   "qwen3는 기본으로 '생각' 단계를 출력함(작은 요청도 35초·597토큰). reasoning_effort=none으로 끔(2.6초·7토큰). "
   "다른 모델과 같은 조건(생각 없이 바로 JSON)으로 비교하려는 것",
   "실행마다 호출당 최대 입력+출력 토큰을 보고해 컨텍스트에 닿지 않았는지 확인(최대 5,318 / 8,192)"])

# ── 2. 모델 비교 ─────────────────────────────────────
P("2. 모델 비교 (예전 개발 132문항, sec 구성)", h1)
T([["모델", "공개 원본", "가상 값변경", "가상 값삭제", "합계", "행 재현율 / 정밀도", "혼입률", "시간"],
   ["gpt-4o-mini (대역)", "39/41", "79/83", "8/8", "126 (95%)", "0.56 / 0.68", "0/349", "캐시"],
   ["qwen2.5:7b", "17/41", "37/83", "6/8", "60 (45%)", "0.38 / 0.45", "1/371", "5.8분"],
   ["gemma3:12b", "14/41", "34/83", "6/8", "54 (41%)", "0.27 / 0.29", "0/301", "16.8분"],
   ["qwen3:14b (생각 끔)", "25/41", "39/83", "7/8", "71 (54%)", "0.32 / 0.34", "<b>4/610</b>", "13.2분"],
   ["qwen2.5:14b", "20/41", "41/83", "8/8", "69 (52%)", "0.42 / 0.45", "0/410", "15.9분"],
   ["<b>qwen2.5:14b + mv</b>", "<b>31/41</b>", "<b>56/83</b>", "7/8", "<b>94 (71%)</b>", "0.43 / 0.46", "0/410", "캐시"]],
  [0.21, 0.10, 0.11, 0.11, 0.11, 0.15, 0.10, 0.11], center=(1, 2, 3, 4, 5, 6, 7),
  extra=[("BACKGROUND", (0, 6), (-1, 6), NEW_BG)])
P("시간은 새 호출 68개(같은 요청은 한 번만 호출) 기준. qwen2.5 두 모델은 컨텍스트 12k, gemma3·qwen3는 8k에서 잼. "
  "qwen3의 혼입 4건은 가상 부품에서 원래 공개 데이터시트 값이 나온 것 — 다른 모델에는 거의 없음.", note)

P("파라미터별 맞은 행 (7B / 14B / gpt-4o-mini / 정답 행)", h2)
T([["파라미터", "qwen2.5:7b", "qwen2.5:14b", "gpt-4o-mini", "정답 행", "보이는 문제"],
   ["드롭아웃(vdo)", "0", "36", "53", "455", "7B: typ 칸에 조건 문장, 같은 조건의 행을 지어냄. 14B: 조건 칸 출력 전압을 mV로"],
   ["패키지 이름", "102", "160", "166", "166", "7B: 코드 자리에 '20 PINS'"],
   ["입력 전압(vin)", "33", "<b>3</b>", "43", "43", "14B: V 대신 mV로 적음(1450). 필요 없는 source 칸도 붙임"],
   ["RθJA", "157", "119", "179", "193", "14B: EVM과 JEDEC 보드를 뒤바꿔 붙임"],
   ["출력 전류(iout)", "31", "36", "40", "48", "14B: A 대신 mA로 적음(1 → 1000)"]],
  [0.15, 0.125, 0.135, 0.135, 0.09, 0.365], center=(1, 2, 3, 4))
P("7B는 표를 잘못 읽고, 14B는 표는 대체로 읽지만 단위·칸 형식을 어김. JSON이 깨지거나 빈 목록을 내는 일은 거의 없었음.", note)

# ── 3. mv 단계 ───────────────────────────────────────
story.append(CondPageBreak(70 * mm))   # 제목만 쪽 끝에 남지 않게(다음 단계 표가 통째로 넘어감)
P("3. 개선: mV로 적은 전압 되돌리기 (mv, 코드만)", h1)
step(1, "mv (tables.fix_millivolts)",
     "qwen2.5:14b 오답 63개 중 62개가 '판정 불가', 그중 56개가 입력 전압 없음. 지시문은 'V로'라고 하지만 LDO 문서에서 "
     "드롭아웃(mV) 단위를 입력·출력 전압에도 씀 → judge.sane이 1450 V를 버림 → POLICY대로 판정 불가",
     "vin·vout 행의 값이 근거의 열 표시 숫자에 <b>하나도 없고</b>, 1000으로 나눈 값은 <b>모두 있을 때만</b> V로 되돌림. "
     "크기만 보고 고치지 않고 근거와 대조함. fix_columns가 값을 근거에서 찾으므로 바로잡기 중 맨 먼저 적용. 지시문은 "
     "그대로라 추가 비용 0",
     "qwen2.5:14b <b>69 → 94/132</b>(공개 원본 20 → 31, 값변경 41 → 56). 고친 행 vin 60·vout 50. qwen2.5:7b 60 그대로, "
     "gpt-4o-mini 126 그대로(이 오류가 없음). 테스트 추가(test_fix_millivolts), 파일럿 18/20 유지")
P("값삭제가 8 → 7로 하나 줄어든 이유", h2)
P("HBL795P DYD는 JEDEC 보드 RθJA를 지운 문항(정답 판정 불가). 14B가 EVM 열의 46.8을 JEDEC로 붙여 적합으로 답함. mv 전에는 "
  "입력 전압이 버려져 우연히 판정 불가로 맞았던 것이 입력 전압이 살아나며 드러남. mv의 잘못이 아니라 숨어 있던 <b>보드 착오</b>"
  "이고, 지운 값을 다른 칸에서 채운다는 점에서 위험한 오류라 따로 고쳐야 함.")

# ── 4. 병합과 새 문항 ────────────────────────────────
P("4. 노트북 작업 병합과 새 개발 문항(178개)", h1)
P("같은 날 노트북에서 공개 원본 부품을 5개에서 12개로 늘리고(문항 222개: 개발 178 / 홀드아웃 44), 코드 단계 gnd(근거에 숫자로 "
  "없는 값 지움)·prow(행 패키지 복원)를 채택함. 데스크탑 작업과 병합하면서:")
B(["mv를 채택 구성 prow 바로 뒤(채택 안 한 k4·vdo 앞)에 둠. 적용 순서는 mv가 맨 앞이라 gnd가 1450 같은 mV 값을 지우기 "
   "전에 V로 되돌림",
   "API 캐시는 바이너리라 행 단위로 합침: 노트북 1,650행 + 데스크탑에만 있는 272행. 같은 요청에 다른 응답 0",
   "병합 뒤 확인: 테스트 2개 통과, 파일럿 18/20, gpt-4o-mini prow 156/178(70/87 · 78/83 · 8/8)과 mv 156/178(변화 없음), "
   "새 호출 0"])
T([["구성 (새 개발 178문항)", "공개 원본", "가상 값변경", "가상 값삭제", "합계", "행 재현율 / 정밀도", "혼입률"],
   ["gpt-4o-mini prow (노트북 채택)", "70/87", "78/83", "8/8", "156 (88%)", "0.58 / 0.69", "0/349"],
   ["gpt-4o-mini prow + mv", "70/87", "78/83", "8/8", "156 (88%)", "0.58 / 0.69", "0/349"],
   ["qwen2.5:14b prow", *NEW_Q14["prow"][:3], f"{NEW_Q14_SUM['prow']} ({NEW_Q14_SUM['prow'] / 178:.0%})",
    *NEW_Q14["prow"][3:]],
   ["<b>qwen2.5:14b prow + mv</b>", *NEW_Q14["mv"][:3], f"<b>{NEW_Q14_SUM['mv']} ({NEW_Q14_SUM['mv'] / 178:.0%})</b>",
    *NEW_Q14["mv"][3:]]],
  [0.27, 0.11, 0.11, 0.11, 0.12, 0.16, 0.12], center=(1, 2, 3, 4, 5, 6),
  extra=[("BACKGROUND", (0, 4), (-1, 4), NEW_BG)])
P("qwen2.5:14b는 새 부품 쪽 호출 21개만 새로 생겨 3.2분 걸림(나머지는 캐시, 비용 0). 새 문항에서도 mv 효과는 그대로"
  "(+41문항). gpt-4o-mini와의 차이는 36문항.", note)

# ── 5. 주의할 점 ─────────────────────────────────────
P("5. 주의할 점", h1)
B(["<b>1회 측정</b>: 로컬 모델도 temperature 0이지만 지시문·근거가 조금만 바뀌어도 몇 문항씩 흔들림. 모델 간 차이 10문항 "
   "이상(예: 14B와 7B)은 의미가 있지만 몇 문항 차이는 반복 측정으로 확인해야 함",
   "<b>모델에 맞춘 바로잡기</b>: mv는 14B의 오류를 보고 만든 것. 근거와 대조하는 규칙이라 다른 모델·문서에서 잘못 고칠 위험은 "
   "작지만, 개발 문항에 맞춘 개선이므로 홀드아웃에서 확인해야 함",
   "<b>아직 완전 로컬이 아님</b>: 임베딩이 OpenAI 캐시. 검색 쪽(bge-m3)을 바꾸면 검색된 쪽이 달라져 숫자가 또 바뀜",
   "<b>gemma3·qwen3는 지시문을 qwen2.5·gpt-4o-mini와 똑같이</b> 줌. 모델마다 잘 맞는 지시 방식이 다를 수 있어 이 비교는 "
   "'같은 지시문에서의 비교'임. qwen3의 생각 단계를 켜면 나아질 수 있으나 호출마다 수백 토큰이 더 듦",
   "로컬 최고(71%, 예전 문항)도 gpt-4o-mini(95%)와 차이가 큼. 남은 오답 대부분은 판정 불가(보수적)라 위험한 오답은 적지만, "
   "쓸모 있는 도구가 되려면 판정 불가를 줄여야 함"])

# ── 6. 다음 ──────────────────────────────────────────
P("6. 다음 할 일", h1)
B(["<b>14B의 남은 형식 오류를 근거 대조로 고침</b>(하나씩): 출력 전류 mA(1 → 1000), 드롭아웃 조건 칸의 출력 전압 mV(0.6 → 600). "
   "mv와 같은 방식으로 일반화",
   "<b>RθJA 보드 착오</b>(EVM ↔ JEDEC): 지운 값을 채우는 위험한 오류. 열 정보 표의 보드 줄을 코드로 읽는 방법 검토",
   "<b>완전 로컬</b>: --emb bge로 검색까지 로컬로 바꿔 잼",
   "<b>최종 모델 고르기</b>: 위 바로잡기 뒤 qwen2.5:14b와 다른 후보를 반복 측정으로 비교 → 고른 구성으로 홀드아웃 1회",
   "노트북 쪽: 새 부품 7개의 가상 부품, 사내 설계 기준서와 사내 기준 문항, 제안서 반영"])

# ── 7. 파일 ──────────────────────────────────────────
P("7. 파일", h1)
T([["파일", "역할"],
   ["src/run_virtual.py", "추가: --llm / --emb, LLMS·EMBS 표(모델별 추가 옵션), mv 단계, 모델별 결과 파일, 컨텍스트 사용량 보고"],
   ["판정파일럿/tables.py", "추가: fix_millivolts"],
   ["판정파일럿/test_judge.py", "추가: test_fix_millivolts"],
   ["out/virtual_run/", "결과_&lt;모델&gt;-&lt;임베딩&gt;.csv, 추출_&lt;모델&gt;-&lt;임베딩&gt;.json, api_cache.sqlite(로컬 모델 응답 포함)"],
   ["docs/build/build_local_progress_pdf.py", "이 문서"]],
  [0.34, 0.66])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="로컬 모델 진행 상황")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
