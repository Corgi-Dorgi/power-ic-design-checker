"""설계 검증 도우미 화면 (Streamlit)

실행: 루트에서 .venv\\Scripts\\streamlit run src\\app.py
동결된 엔진(최종 구성 nam, qwen2.5:14b + bge-m3)의 저장된 추출 결과 위에 화면만 얹는다. LLM을 새로 부르지 않으므로
Ollama 없이 돌고, 판정은 평가 숫자와 같다(check_app.py). 조건 입력 → 항목별 판정표 → 데이터시트·사내 종합 판정.
"""
import html
import json

import pymupdf
import streamlit as st

from app_core import PARAM_NAMES, ROOT, doc_path, evaluate, load, page_texts, pages_to_check

st.set_page_config(page_title="전원 IC 설계 검증 도우미", layout="wide")
COLOR = {"적합": "#1b7f3b", "경계": "#b7791f", "부적합": "#c53030", "판정 불가": "#4a5568", "제품군 선택 안 함": "#a0aec0"}
MARK = {"통과": "✅ 통과", "경계": "⚠️ 경계", "실패": "❌ 실패", "확인 안 됨": "❔ 확인 안 됨", "건너뜀": "➖ 건너뜀",
        "판정 범위 밖": "➖ 판정 범위 밖", "지킴": "✅ 지킴", "어김": "❌ 어김", "계산 못 함": "❔ 계산 못 함",
        "규칙 없음": "❔ 규칙 없음"}


@st.cache_resource
def data():
    parts, runs, std = load()
    qs = json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))
    iqs = json.loads((ROOT / "data" / "internal_questions.json").read_text(encoding="utf-8"))
    return parts, runs, std, qs + iqs


@st.cache_data
def texts(doc):
    return page_texts(doc)


@st.cache_data
def page_png(doc, page):
    return pymupdf.open(doc_path(doc))[page - 1].get_pixmap(dpi=110).tobytes("png")


def badge(title, verdict, note=""):
    st.markdown(f"<div style='border-radius:10px;padding:14px 18px;background:{COLOR.get(verdict, '#4a5568')};color:white'>"
                f"<div style='font-size:0.9rem;opacity:0.85'>{title}</div>"
                f"<div style='font-size:1.8rem;font-weight:700'>{verdict}</div>"
                f"<div style='font-size:0.85rem'>{note}</div></div>", unsafe_allow_html=True)


def table(rows):
    """줄바꿈되는 정적 표(계산식이 길어 st.dataframe에서는 잘림)"""
    if not rows:
        return
    head = "".join(f"<th>{html.escape(str(k))}</th>" for k in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in r.values()) + "</tr>" for r in rows)
    st.markdown(f"<table class='jt'><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>", unsafe_allow_html=True)


st.markdown("<style>table.jt{width:100%;border-collapse:collapse;font-size:0.9rem}"
            "table.jt th{background:#edf2f7;color:#1a202c;text-align:left;padding:6px 8px;border-bottom:2px solid #cbd5e0}"
            "table.jt td{padding:6px 8px;border-bottom:1px solid #e2e8f0;vertical-align:top}"
            "table.jt th,table.jt td:nth-child(-n+2){white-space:nowrap}"
            ".stHorizontalBlock{margin-bottom:12px}</style>", unsafe_allow_html=True)
parts, runs, std, questions = data()
LINES = ["(사내 기준 안 봄)"] + sorted(std)

# ── 조건 입력 ───────────────────────────────────────
with st.sidebar:
    st.header("설계 조건")
    names = sorted({p for p, _ in runs}, key=lambda p: (parts[p]["kind"] != "공개 원본", p))
    first = next((q for q in questions if q["id"] == st.query_params.get("q")), None)
    if first and "init" not in st.session_state:   # 주소에 ?q=Q001처럼 문항을 주면 그 조건으로 시작(발표 데모용)
        st.session_state.update(part=first["part"], pkg=first["pkg"], pair=f"{first['part']}/{first['pkg']}", qid=first["id"],
                                vin=float(first["cond"]["vin"]), vout=float(first["cond"]["vout"]),
                                iout=float(first["cond"]["iout"]), ta=float(first["cond"]["ta"]),
                                heat=bool(first["cond"]["heat_asked"]), line=first.get("line", "(사내 기준 안 봄)"))
    st.session_state["init"] = True
    part = st.selectbox("부품", names, key="part", format_func=lambda p: f"{p} ({parts[p]['type']}, {parts[p]['kind']})")
    pkgs = sorted(k for p, k in runs if p == part)
    if st.session_state.get("pkg") not in pkgs:
        st.session_state["pkg"] = pkgs[0]
    pkg = st.selectbox("패키지", pkgs, key="pkg")
    run = runs[(part, pkg)]
    ptype = parts[part]["type"]
    mine = [q for q in questions if (q["part"], q["pkg"]) == (part, pkg)]
    key = f"{part}/{pkg}"
    if st.session_state.get("pair") != key:   # 부품·패키지를 바꾸면 그 부품의 첫 평가 문항 조건으로 채움
        st.session_state["pair"] = key
        c = mine[0]["cond"] if mine else {"vin": 5.0, "vout": 3.3, "iout": 0.1, "ta": 25, "heat_asked": False}
        st.session_state.update(vin=float(c["vin"]), vout=float(c["vout"]), iout=float(c["iout"]), ta=float(c["ta"]),
                                heat=bool(c["heat_asked"]))
    if mine:
        def fill():
            q = next(x for x in mine if x["id"] == st.session_state["qid"])
            st.session_state.update(vin=float(q["cond"]["vin"]), vout=float(q["cond"]["vout"]),
                                    iout=float(q["cond"]["iout"]), ta=float(q["cond"]["ta"]),
                                    heat=bool(q["cond"]["heat_asked"]))
            if q.get("line"):
                st.session_state["line"] = q["line"]
        st.selectbox("평가 문항에서 조건 불러오기", [q["id"] for q in mine], key="qid", on_change=fill,
                     format_func=lambda i: f"{i} ({next(q['split'] for q in mine if q['id'] == i)})")
    vin = st.number_input("VIN (V)", min_value=0.0, step=0.1, format="%.3f", key="vin")
    vout = st.number_input("VOUT (V)", min_value=0.0, step=0.1, format="%.3f", key="vout")
    iout = st.number_input("IOUT (A)", min_value=0.0, step=0.01, format="%.3f", key="iout")
    ta = st.number_input("TA (°C)", step=1.0, format="%.0f", key="ta")
    heat = st.checkbox("벅 발열도 판정해 달라고 함", key="heat") if ptype == "벅" else False
    line = st.selectbox("제품군(사내 기준)", LINES, key="line")
    st.caption(f"추출 결과: {run['출처']} 실행, 구성 nam (qwen2.5:14b + bge-m3). 이 화면은 LLM을 새로 부르지 않음")

cond = {"vin": vin, "vout": vout, "iout": iout, "ta": ta, "heat_asked": heat}
res = evaluate(part, pkg, cond, run, ptype, None if line == LINES[0] else line, std)
ds, items = res["ds"], res["items"]
doc = parts[part]["doc"]

st.title("전원 IC 설계 검증 도우미")
st.info("**이 화면은 저장된 추출 결과를 다시 보여주는 방식입니다.** 최종 구성 nam(qwen2.5:14b + bge-m3)이 평가 때 데이터시트에서 "
        "뽑아 둔 행 목록을 읽고, 판정은 지금 코드가 다시 계산합니다. 그래서 이미 추출한 부품은 조건(VIN·VOUT·IOUT·TA·제품군)을 바꾸면 "
        "바로 다시 판정됩니다. **새 부품은 검색·추출 단계(Ollama)를 한 번 거쳐야 이 화면에 나타납니다.**")
st.write(f"**{part}** ({pkg} 패키지, {ptype}) · VIN {vin:g} V → VOUT {vout:g} V, {iout:g} A, TA {ta:g} °C")

# ── 종합 판정 ───────────────────────────────────────
c1, c2 = st.columns(2)
with c1:
    why = ", ".join(ds["실패항목"]) or ", ".join(ds["경계항목"]) or ""
    note = {"부적합": f"실패: {why}", "경계": f"경계: {why}",
            "판정 불가": "확인되지 않은 값이 있음 (아래)", "적합": "모든 항목 통과"}[ds["판정"]]
    badge("데이터시트 기준 종합 판정", ds["판정"], note)
with c2:
    ji = res["internal"]
    if ji is None:
        badge("사내 기준 종합 판정", "제품군 선택 안 함", "제품군을 고르면 사내 기준서(HB-PWR-001)로 판정")
    else:
        if ji["적용제외"]:
            note = f"{line} 제품군은 사내 기준서 적용 제외"
        elif ds["판정"] in ("부적합", "판정 불가"):
            note = "데이터시트 판정을 그대로 따름"
        else:
            note = ("어김: " + ", ".join(ji["실패항목"])) if ji["실패항목"] else \
                ("규칙 없음: " + ", ".join(ji["없는규칙"])) if ji["없는규칙"] else f"사내 기준 Rev {res['rev']} 모두 지킴"
        badge(f"사내 기준 종합 판정 ({line})", ji["판정"], note)

# ── 항목별 판정표 ─────────────────────────────────────
st.subheader("항목별 판정 (데이터시트)")
table([{k: (MARK.get(v, v) if k == "판정" else v) for k, v in r.items() if not k.startswith("_")} for r in items])
st.caption("값은 시스템이 데이터시트에서 뽑아 코드 검사를 통과한 것 중, 조건에 맞는 가장 보수적인 행. 계산과 판정은 코드가 함.")

# ── 판정 불가: 확인되지 않은 값과 확인할 쪽 ───────────────────
tx = texts(doc)
looked = sorted({p for d, p in run["쪽"] if d == doc})
unverified = [(k, r["항목"]) for r in items if r["판정"] in ("확인 안 됨", "건너뜀") for k in r["_keys"]
              if k in ds["없는값"] or r["판정"] == "건너뜀"]
if ds["판정"] == "판정 불가" or unverified:
    st.subheader("확인되지 않은 값과 확인할 쪽")
    if ds["판정"] == "판정 불가":
        st.warning("필요한 값을 데이터시트에서 확인하지 못해 판정하지 않았습니다. 아래 쪽을 사람이 확인해 주세요. "
                   "시스템은 확인 못 한 값을 추측해 채우지 않습니다.")
    rows = []
    for k in [*ds["없는값"], *[k for k, _ in unverified if k not in ds["없는값"]]]:
        cand = pages_to_check(tx, k)
        rows.append({"값": PARAM_NAMES.get(k, k),
                     "영향": "판정 불가의 원인" if k in ds["없는값"] else "이 항목 건너뜀(값이 없으면 확인하지 않는 항목)",
                     "확인할 쪽(이름이 나오는 쪽)": ", ".join(f"{p}쪽" for p in cand[:8]) + (" …" if len(cand) > 8 else "") or "-",
                     "시스템이 읽은 쪽 중": ", ".join(f"{p}쪽" for p in cand if p in looked) or "없음(검색에서 못 찾음)"})
    table(rows)

# ── 사내 기준 ───────────────────────────────────────
if res["rule_items"]:
    st.subheader(f"항목별 판정 (사내 기준 HB-PWR-001 Rev {res['rev']}, {line})")
    table([{k: (MARK.get(v, v) if k == "판정" else v) for k, v in r.items()} for r in res["rule_items"]])
    st.caption("규칙은 현행 개정판 → 제품군 규칙 → 공통 규칙 순으로 코드가 고름. 구판(Rev B) 부록은 쓰지 않음.")

# ── 근거 보기 ───────────────────────────────────────
with st.expander("근거 쪽 보기 (데이터시트 원문)"):
    cited = sorted({int(p.replace("쪽", "")) for r in items for p in r["근거 쪽"].split(", ") if p.endswith("쪽")})
    opts = cited + [p for p in looked if p not in cited]
    if opts:
        p = st.selectbox("쪽", opts, format_func=lambda x: f"{x}쪽" + (" (판정에 쓴 값)" if x in cited else " (검색으로 읽은 쪽)"))
        st.image(page_png(doc, p), width="stretch")
with st.expander("검사가 바로잡거나 버린 값 (코드 검사 기록)"):
    st.write("\n".join(f"- {f}" for f in run["바로잡기"]) or "없음")
    if ds["버린행"]:
        st.write("상식 범위를 벗어나 버린 행:", ds["버린행"])
with st.expander("평가 문항과 비교 (개발·홀드아웃 정답)"):
    same = [q for q in mine if all(abs(float(q["cond"][x]) - cond[x]) < 1e-9 for x in ("vin", "vout", "iout", "ta"))]
    if same:
        for q in same:
            g = q.get("gold_internal") if line != LINES[0] and q.get("gold_internal") else q["gold"]
            st.write(f"{q['id']} ({q['split']}): 정답 **{g['판정']}**, 질문: {q['question']}")
    else:
        st.write("이 조건과 같은 평가 문항이 없음")
