"""서비스 중심 발표 자료 만들기.

원본 `docs/발표자료_서비스방식_김승현.pptx`(16장)를 읽어 새 파일
`docs/발표자료_서비스중심_김승현.pptx`(15장)를 만든다.
원본 파일은 읽기만 하고 고치지 않는다.

실행 (python-pptx 1.0.2가 있는 인터프리터):
    set PYTHONIOENCODING=utf-8
    C:\\Users\\joker\\Portfolio\\Project3\\.venv\\Scripts\\python.exe docs\\build\\build_service_deck.py
"""
import copy
import re
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

DOCS = Path(__file__).resolve().parents[1]
SRC = DOCS / "발표자료_서비스방식_김승현.pptx"
OUT = DOCS / "발표자료_서비스중심_김승현.pptx"


# ---------------------------------------------------------------- 도우미
def shape(slide, name):
    found = [s for s in slide.shapes if s.name == name]
    if len(found) != 1:
        raise KeyError(f"{name!r}: {len(found)}개")
    return found[0]


def set_paras(text_frame, specs):
    """문단을 다시 쓴다. specs = [(텍스트, 서식을 빌릴 기존 문단 번호), ...].

    빌린 문단을 복제해 첫 run에 텍스트를 넣고 나머지 run(과 줄바꿈)은 지운다.
    """
    body = text_frame._txBody
    olds = body.findall(qn("a:p"))
    templates = [copy.deepcopy(p) for p in olds]
    for p in olds:
        body.remove(p)
    for text, idx in specs:
        p = copy.deepcopy(templates[idx])
        runs = p.findall(qn("a:r"))
        for extra in runs[1:] + p.findall(qn("a:br")) + p.findall(qn("a:fld")):
            p.remove(extra)
        runs[0].find(qn("a:t")).text = text
        body.append(p)


def set_text(slide, name, *specs):
    """specs가 문자열이면 문단 i는 기존 문단 i의 서식을 쓴다(넘치면 마지막)."""
    tf = shape(slide, name).text_frame
    n = len(tf.paragraphs)
    norm = [s if isinstance(s, tuple) else (s, min(i, n - 1)) for i, s in enumerate(specs)]
    set_paras(tf, norm)


def replace_in_shape(slide, name, old, new):
    tf = shape(slide, name).text_frame
    for p in tf.paragraphs:
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                return
    raise ValueError(f"{name}: {old!r} 없음")


def set_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def replace_in_notes(slide, old, new):
    tf = slide.notes_slide.notes_text_frame
    for p in tf.paragraphs:
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                return
    raise ValueError(f"노트: {old!r} 없음")


def prefix_notes(slide, prefix):
    tf = slide.notes_slide.notes_text_frame
    tf.paragraphs[0].runs[0].text = prefix + tf.paragraphs[0].runs[0].text


def duplicate_slide(prs, src):
    """src와 같은 레이아웃으로 새 슬라이드를 만들고 도형·관계를 복사한다(맨 뒤에 붙음)."""
    new = prs.slides.add_slide(src.slide_layout)
    tree = new.shapes._spTree
    for el in list(tree):
        if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            tree.remove(el)
    # 그림 등 관계 복사 (레이아웃·노트 제외)
    rid_map = {}
    for rel in src.part.rels.values():
        kind = rel.reltype.rsplit("/", 1)[-1]
        if kind in ("slideLayout", "notesSlide"):
            continue
        if rel.is_external:
            rid_map[rel.rId] = new.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
        else:
            rid_map[rel.rId] = new.part.relate_to(rel._target, rel.reltype)
    for el in src.shapes._spTree:
        if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            continue
        el2 = copy.deepcopy(el)
        for node in el2.iter():
            for k, v in list(node.attrib.items()):
                if v in rid_map and k.startswith("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"):
                    node.set(k, rid_map[v])
        tree.append(el2)
    bg = src._element.cSld.bg
    if bg is not None:
        new._element.cSld.insert(0, copy.deepcopy(bg))
    return new


def reorder(prs, order):
    """order: 현재 슬라이드 목록(0부터)의 새 순서."""
    lst = prs.slides._sldIdLst
    ids = list(lst)
    assert sorted(order) == list(range(len(ids))), order
    for el in ids:
        lst.remove(el)
    for i in order:
        lst.append(ids[i])


# ---------------------------------------------------------------- 본문
def build():
    prs = Presentation(str(SRC))
    S = list(prs.slides)  # 원본 1~16 → S[0]~S[15]

    # 2. 문제: Card 3 마지막 줄과 노트에서 숫자 빼기
    s = S[1]
    replace_in_shape(s, "Card 3", "공개 부품은 웹검색 GPT가 20/20을 맞혔다. 문제는 그걸 쓸 수 없는 환경이다.",
                     "공개 부품이라면 웹검색 GPT로도 찾을 수 있다. 문제는 그걸 쓸 수 없는 환경이다.")
    replace_in_notes(s, "사전 조사에서 웹검색이 되는 GPT는 공개 부품 20문항을 다 맞혔습니다.",
                     "공개 부품이라면 웹검색이 되는 GPT로도 이런 값은 찾을 수 있습니다.")

    # 4(새). 사용 장면: 원본 3 복제
    n4 = duplicate_slide(prs, S[2])
    set_text(n4, "Title 1", "설계자의 하루에서 이렇게 쓴다")
    set_text(n4, "Eyebrow", "사용 장면")
    cards = [
        ("장면 ①", "후보 부품 확인", "회로 검토 중 부품·조건을 넣으면 판정과 근거 쪽이 바로 나온다"),
        ("장면 ②", "'경계'가 나오면", "여유(예: 접합 온도 한계까지 4.8 °C)를 보고 방열·전류 조건을 조정해 다시 넣는다"),
        ("장면 ③", "'판정 불가'가 나오면", "안내된 쪽을 열어 빠진 값만 사람이 확인한다"),
        ("장면 ④", "사내 기준 '부적합'이면", "데이터시트로는 통과여도 사내 디레이팅에 걸린 것을 알고 대체 부품을 검토한다"),
    ]
    for i, (lab, head, body) in enumerate(cards, 1):
        tf = shape(n4, f"Card {i}").text_frame
        last = len(tf.paragraphs) - 1  # Card 4는 문단이 4개
        set_paras(tf, [(lab, 0), (head, 1), (body, last)])
    set_text(n4, "Quote", "“설계자가 할 일은 '찾고 계산하기'에서 '근거 확인하기'로 줄어든다.”")
    set_notes(n4, (
        "이 서비스가 실제로 어떻게 쓰이는지, 설계자 한 사람의 하루로 보여드리겠습니다. "
        "회로를 검토하다가 후보 부품이 생기면, 부품과 사용 조건을 넣습니다. 판정과 근거 쪽이 바로 나옵니다. "
        "결과가 '경계'라면 여유를 봅니다. 예를 들어 접합 온도 한계까지 4.8도밖에 안 남았다면, "
        "방열을 보강하거나 전류 조건을 조정해서 다시 넣어 봅니다. "
        "'판정 불가'가 나오면 시스템이 알려준 쪽을 열어, 빠진 값 하나만 직접 확인합니다. "
        "마지막으로 데이터시트로는 통과인데 사내 기준이 '부적합'이라면, 사내 디레이팅 규칙에 걸렸다는 뜻이니 "
        "대체 부품을 검토합니다. "
        "이렇게 설계자가 할 일이 '데이터시트를 뒤져 찾고 계산하기'에서 '근거만 확인하기'로 줄어드는 것, "
        "이것이 이 서비스가 주려는 가치입니다."
    ))

    # 7. 모를 때: 빈손 숫자 빼기
    s = S[5]
    replace_in_shape(s, "Callout 1", "빈손 LLM은 지운 값 40개 중 36개를 지어내 판정했다",
                     "같은 모델을 검색 없이 쓰면 지운 값을 대부분 지어내 판정했다")
    replace_in_notes(s, "값을 지운 문항 40개 중 36개에서 값을 지어내 판정했기 때문입니다.",
                     "값을 지운 문항 대부분에서 값을 지어내 판정했기 때문입니다.")

    # 9. 두 가지 경로: 번호만 ⑦ → ⑥ (발표 순서에 맞춤)
    set_text(S[8], "Eyebrow", "서비스 방식 ⑥ · 두 가지 경로")

    # 10. 속도와 비용 (원본 8 재구성)
    s = S[7]
    set_text(s, "Title 5", "쓰는 사람이 느끼는 속도와 비용")
    set_text(s, "Eyebrow", "서비스 방식 ⑦ · 사용 경험")
    set_text(s, "Stat 1", "즉시", "조건을 바꿀 때", "이미 읽어 둔 부품은 바로 다시 판정 (0.4초)")
    set_text(s, "Stat 2", "약 1분", "새 부품을 처음 읽을 때", "한 번 읽어 두면 그 뒤로는 즉시")
    set_text(s, "Stat 3", "같은 답", "언제 다시 돌려도", "판정은 코드라 같은 값이면 같은 결과, 저장된 결과로 그대로 재현")
    set_text(s, "Stat 4", "0원", "사용 비용", "사내 PC 한 대(RTX 3060), API 요금 없음")
    set_text(s, "Measure note", "로컬 모델은 같은 설정에서도 값 읽기가 조금 흔들릴 수 있어, 판정 근거를 화면에 함께 보여 준다.")
    set_notes(s, (
        "쓰는 사람 입장에서 속도와 비용은 이렇습니다. 이미 읽어 둔 부품이면 조건을 바꾸는 즉시, "
        "0.4초 안에 다시 판정합니다. 판정이 코드라서 가능한 속도입니다. "
        "새 부품을 처음 읽을 때는 약 1분이 걸립니다. 하지만 한 번 읽어 두면 그 뒤로는 즉시입니다. "
        "그리고 언제 다시 돌려도 같은 답이 나옵니다. 판정은 코드가 하므로 같은 값이면 같은 결과이고, "
        "저장된 결과로 그대로 재현할 수 있습니다. 비용은 사내 PC 한 대, RTX 3060이면 되고 API 요금은 없습니다. "
        "한 가지 한계도 말씀드리면, 로컬 모델은 같은 설정에서도 값을 읽는 단계가 조금 흔들릴 수 있습니다. "
        "그래서 판정 근거를 화면에 함께 보여 주어, 설계자가 바로 확인할 수 있게 했습니다."
    ))

    # 11(새). 믿고 쓸 수 있나: 원본 12 복제
    n11 = duplicate_slide(prs, S[11])
    set_text(n11, "Title 1", "믿고 쓸 수 있나: 서비스가 지키는 약속")
    set_text(n11, "Eyebrow", "검증")
    set_text(n11, "Card 1", "모르면 멈춘다", "값이 없으면 판정 불가 + 확인할 쪽", "검색 없는 같은 모델은 대부분 지어냈다")
    set_text(n11, "Card 2", "0", "틀린 '적합' (최근 2회 시험)", "쓰면 안 되는 부품을 쓰라고 한 적이 없다")
    set_text(n11, "Card 3", "약 60%", "처음 보는 부품에서 바로 답", "나머지는 대부분 '판정 불가'로 사람에게 넘긴다")
    # 28pt면 '모르면 멈춘다'가 두 줄로 꺾여 카드 아래로 넘친다 → 24pt
    shape(n11, "Card 1").text_frame.paragraphs[0].runs[0].font.size = Pt(24)
    set_text(n11, "Quote", "미리 정한 합격선은 세 번 모두 넘지 못했다. 원인(다른 칸의 값을 사양으로 읽음)은 "
                           "다음 구조 변경으로 다룬다.")
    q = shape(n11, "Quote")
    q.width = Emu(8046720)  # 카드 세 장 폭에 맞춰 두 줄로
    set_notes(n11, (
        "그렇다면 믿고 쓸 수 있을까요. 평가는 이렇게 했습니다. 정답은 사람이 아니라 판정 코드가 계산하게 하고, "
        "합격선을 먼저 등록한 뒤 처음 보는 부품으로 한 번만 시험했습니다. "
        "그 결과로 서비스가 지키는 약속은 세 가지입니다. 첫째, 모르면 멈춥니다. 값이 없으면 판정 불가와 확인할 쪽을 줍니다. "
        "검색 없이 같은 모델을 쓰면 대부분 값을 지어냈습니다. "
        "둘째, 최근 두 번의 시험에서 틀린 '적합'은 0이었습니다. 쓰면 안 되는 부품을 쓰라고 한 적이 없습니다. "
        "셋째, 처음 보는 부품에서도 약 60%는 바로 답하고, 나머지는 대부분 판정 불가로 사람에게 넘깁니다. "
        "다만 정직하게 말씀드리면, 미리 정한 합격선은 세 번 모두 넘지 못했습니다. "
        "다른 칸의 값을 사양으로 읽는 같은 원인이 반복됐고, 이는 다음 단계의 구조 변경으로 다룹니다."
    ))

    # 12. 로드맵 (원본 13 재구성)
    s = S[12]
    set_text(s, "Title 1", "서비스로 키우는 순서")
    set_text(s, "Eyebrow", "다음 단계")
    gf = shape(s, "Gaps table")
    tbl = gf.table
    tbl_el = tbl._tbl
    tbl_el.append(copy.deepcopy(tbl_el.findall(qn("a:tr"))[-1]))  # 머리 + 6행
    rows = [
        ("단계", "무엇을", "설계자에게 생기는 변화"),
        ("지금", "부품 라이브러리를 읽어 두고 조건만 바꿔 판정", "즉시 재판정"),
        ("1단계", "화면에서 새 데이터시트 올리기 (색인 → 추출)", "새 부품도 직접 추가"),
        ("2단계", "모든 값에 근거 줄 + 파라미터 이름 확인 (정확도 구조 변경)", "새 부품 정답률 개선"),
        ("3단계", "자연어 질문 해석 · 빠진 조건 되묻기 · 설명 문장", "칸 입력 대신 질문으로"),
        ("4단계", "통과하는 대안 조건 제시", "'어디까지 써도 되나'를 바로 앎"),
        ("5단계", "실제 설계자 시범 운영 · 인터뷰", "현장 검증"),
    ]
    for r, vals in zip(tbl.rows, rows):
        for c, v in zip(r.cells, vals):
            set_paras(c.text_frame, [(v, 0)])
    widths = [Emu(1188720), Emu(4480560), Emu(2377440)]  # 합 8046720 (원본과 같음)
    for col, w in zip(tbl.columns, widths):
        col.width = w
    row_h = Emu(384048)
    for r in tbl.rows:
        r.height = row_h
    gf.height = Emu(row_h * len(rows))
    note = shape(s, "Note")
    set_text(s, "Note", "판정이 코드라서 대안 조건·설명 문장은 그 위에 얹기 쉽다.")
    note.top = Emu(gf.top + gf.height + 137160)
    set_notes(s, (
        "이 도구를 서비스로 키우는 순서입니다. 지금은 부품 라이브러리를 미리 읽어 두고, 설계자는 조건만 바꿔 즉시 다시 판정합니다. "
        "1단계로 화면에서 새 데이터시트를 올리면 색인하고 추출하는 경로를 붙여, 설계자가 새 부품도 직접 추가할 수 있게 합니다. "
        "2단계는 정확도를 위한 구조 변경입니다. 모든 값에 근거 줄을 붙이고 코드가 파라미터 이름을 확인해, "
        "다른 칸의 값을 사양으로 읽는 문제를 줄이고 새 부품에서의 정답률을 올립니다. "
        "3단계는 칸에 값을 넣는 대신 자연어로 질문하면 해석하고, 빠진 조건만 되묻고, 결과를 설명 문장으로 돌려주는 것입니다. "
        "4단계는 통과하는 대안 조건 제시입니다. '어디까지 써도 되나'를 바로 알 수 있습니다. "
        "판정이 코드라서 대안 조건과 설명 문장은 그 위에 비교적 쉽게 얹을 수 있습니다. "
        "마지막 5단계로 실제 설계자에게 시범 운영하고 인터뷰해서 현장에서 검증하겠습니다."
    ))

    # 평가 3장(원본 10·11·12)은 쓰지 않는다(사용자 결정 2026-11-30: 부록 없음).
    # 원본 12는 위에서 11번 슬라이드를 복제하는 데만 썼다.
    # 순서: 현재 목록 = 원본 0~15, n4 = 16, n11 = 17
    order = [0, 1, 2, 16, 3, 4, 5, 6, 8, 7, 17, 12, 13, 14, 15]
    drop = [9, 10, 11]
    lst = prs.slides._sldIdLst
    ids = list(lst)
    for k in drop:
        prs.part.drop_rel(ids[k].rId)
        lst.remove(ids[k])
    remap = {old: new for new, old in enumerate(x for x in range(len(ids)) if x not in drop)}
    reorder(prs, [remap[k] for k in order])
    prs.save(str(OUT))
    print("저장:", OUT, "슬라이드", len(prs.slides))


if __name__ == "__main__":
    build()
