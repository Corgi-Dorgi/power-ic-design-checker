"""가상 부품 만들기: 공개 데이터시트 PDF에서 부품 번호와 판정 값을 바꾼 사본과, 바꾼 값의 정답 행 목록

모델이 기억이나 웹으로 풀 수 없는 문서를 만들기 위함(제안서 '웹에 없는 문서 만들기').
  1. 부품 번호: 문서 전체에서 부품 번호 줄기(TLV755 등)를 가상 이름으로 바꿈
  2. 값: 파라미터마다 배율 하나를 정해(원래 값과 12~35% 차이) 그 파라미터의 모든 행 값을 같은 배율로 바꿈.
     같은 배율이라 min ≤ typ ≤ max, 온도 행 순서, 전류 순서가 그대로 유지됨. 바뀐 값이 원래 값 집합과 겹치지 않게 함
  3. 바꿀 자리 찾기
     - 표: 정답 쪽에서 파라미터 이름 줄 근처(NEAR줄)에 있고, 열 표시가 붙은 값들이 정답 행 하나와 정확히 같은 줄
       (LP5907의 '250[TYP] 425[MAX] μA' 대기 전류 줄은 드롭아웃 행 {max 250}과 달라서 건드리지 않음)
     - 열 정보 표: 'junction-to-ambient'가 있는 줄의 숫자
     - 본문: 숫자 바로 뒤에 그 파라미터 단위가 붙은 자리(238mV, 570 kHz, 60.3°C/W). 드롭아웃은 근처 줄에 'dropout'도 있어야 함
  4. PDF에서 숫자 글자만 지우고(redaction) 같은 자리에 새 숫자를 씀. 표 선과 그림은 그대로 둠
     → 단어 좌표가 유지되어 표 열 표시(tables.annotate_page)가 원본과 똑같이 동작함
  5. 만든 PDF를 다시 읽어 검사: 새 정답 행이 모두 찾아지는지, 원래 값·원래 부품 번호가 남았는지, 값 상식 검사

값을 지운 사본(판정 불가 문항용)도 같은 방법으로, 새 값 대신 빈칸으로 만듦.
TJ max, 입력·출력 전압 범위처럼 문서 곳곳에 다른 뜻의 같은 숫자(125°C 시험 조건 등)로 나오는 값은 바꾸지 않음.
"""
import copy
import json
import random
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "사전테스트" / "판정파일럿"))
from judge import as_rows, num, sane  # noqa: E402
from parts import ALL_SPEC as SPEC  # noqa: E402  (공개 원본 12개)
from tables import COL, NUM, tagged_lines  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "synthetic"

# 바꾸는 파라미터. table: 정답 쪽의 표 행을 찾을 이름, line: 그 이름이 있는 줄의 숫자를 모두 봄,
# unit: 본문에서 숫자 뒤에 붙는 단위, near: 본문 자리 앞뒤 2줄에 있어야 하는 말(없으면 단위만 봄), lo·hi: 배율 범위
CHANGE = {
    "rtheta_ja": dict(line=["junction-to-ambient"], unit=["°C/W"], lo=0.65, hi=1.35),
    "vdo": dict(table=["dropout"], unit=["mV"], near=["dropout"], lo=0.65, hi=1.35),
    "ton_min": dict(table=["on time", "on-time"], unit=["ns"], lo=0.65, hi=1.35),
    "fsw": dict(table=["switching frequency"], unit=["kHz"], lo=0.65, hi=1.35),
    "dmax": dict(table=["duty"], unit=["%"], near=["duty"], lo=0.8, hi=0.88),   # 100%를 넘지 않게 줄이기만 함
    "vin": dict(table=["input voltage", "input supply voltage"], unit=["V"], near=["input"], lo=1, hi=1),   # 지우기 전용
}
MIN_DIFF, NEAR = 0.12, 20

# 원본 부품 → (문서, [(부품 번호 줄기, 가상 줄기 틀)]). {k}에 사본 번호가 들어감
NAMES = {
    "TLV755P": [("TLV755", "HBL7{k}5")],
    "LP5907": [("LP5907", "HL59{k}7")],
    "TPS7A47": [("TPS7A47", "HB7C{k}7")],
    "TPS54331": [("TPS54331", "HBB6{k}331")],
    "TPS562200": [("TPS56", "HBB6{k}")],   # TPS56x200 문서: TPS562200·TPS563200·TPS56x200
}


def decimals(v):
    s = repr(float(v))
    return 0 if float(v).is_integer() else len(s.split(".")[1])


def fmt(v, d):
    return f"{v:.{d}f}"


def values(rows):
    return {num(r[c]) for r in rows for c in ("min", "typ", "max") if num(r.get(c)) is not None}


def make_map(rows, key, rng):
    """원래 값 → 바꾼 값. 원래 값의 소수 자릿수를 유지하고, 모든 값이 MIN_DIFF 이상 바뀌고 원래 값 집합과 겹치지 않게.
    되도록 어느 원래 값과도 2% 넘게 떨어진 배율을 고름. 값이 촘촘한 표(TLV755P 드롭아웃 30행)는 그런 배율이 없어서
    겹치지만 않게 함 — 원본 값 혼입률은 같은 조건의 행끼리 비교하므로(leakage.py) 그래도 구분됨"""
    lo, hi = CHANGE[key]["lo"], CHANGE[key]["hi"]
    old = values(rows)
    for i in range(400):
        f = rng.uniform(lo, hi)
        if abs(f - 1) < MIN_DIFF + 0.01:
            continue
        m = {v: round(v * f, decimals(v)) for v in old}
        apart = i >= 200 or all(abs(n - o) > 0.02 * o for n in m.values() for o in old)
        if all(abs(m[v] - v) / v >= MIN_DIFF for v in old) and apart and not (set(m.values()) & old) \
                and len(set(m.values())) == len(old):
            return round(f, 3), m
    raise ValueError(f"{key}: 배율을 못 정함")


def rename(text, names):
    for a, b in names:
        text = re.sub(re.escape(a), b, text, flags=re.I)
    return text


def row_cols(r):
    return {c: num(r[c]) for c in ("min", "typ", "max") if num(r.get(c)) is not None}


def line_cols(line):
    """줄의 열 표시 값 {min/typ/max: 값}. 같은 열에 두 값이 있으면 None"""
    out = {}
    for w, c in line:
        if c:
            k = COL[c]
            if k in out:
                return None
            out[k] = num(re.sub(r"%$", "", w[4]))
    return out


def anchors(lines, words):
    return [i for i, l in enumerate(lines) if any(k in " ".join(w[4] for w, _ in l).lower() for k in words)]


def table_hits(page, key, rows):
    """정답 행과 열 표시 값이 정확히 같은 줄들의 (줄 번호, [(단어, 값)]), 찾은 정답 행 수"""
    lines = tagged_lines(page)
    an = anchors(lines, CHANGE[key]["table"])
    want = [row_cols(r) for r in rows]
    hits, found = [], 0
    for i, l in enumerate(lines):
        if not an or min(abs(i - a) for a in an) > NEAR:
            continue
        cols = line_cols(l)
        if cols and cols in want:
            hits.append((i, [(w, num(re.sub(r"%$", "", w[4]))) for w, c in l if c]))
    for wc in want:   # 정답 행마다 맞는 줄이 있는지 (같은 값의 행이 여럿이면 줄도 여럿 있어야 함은 따지지 않음)
        found += any(line_cols(tagged_lines(page)[i]) == wc for i, _ in hits)
    return hits, found


def thermal_hits(page, key, vals):
    lines = tagged_lines(page)
    hits = []
    for i in anchors(lines, CHANGE[key]["line"]):
        ws = [(w, num(w[4])) for w, _ in lines[i] if NUM.match(w[4])]
        hits.append((i, [(w, v) for w, v in ws if v in vals]))
    return hits


UNIT_AFTER = re.compile(r"^([–−-]?\d+(?:\.\d+)?)(?:-|\s)?(.*)$")


def text_hits(page, key, vals):
    """본문에서 값 + 단위 자리: [(단어, 값)]"""
    spec = CHANGE[key]
    lines = tagged_lines(page)
    out = []
    for i, l in enumerate(lines):
        if spec.get("near"):
            ctx = " ".join(w[4] for ll in lines[max(0, i - 2):i + 3] for w, _ in ll).lower()
            if not any(k in ctx for k in spec["near"]):
                continue
        for j, (w, _) in enumerate(l):
            m = UNIT_AFTER.match(w[4])
            if not m or num(m.group(1)) not in vals:
                continue
            rest = m.group(2) or (l[j + 1][0][4] if j + 1 < len(l) else "")
            if any(rest.startswith(u) for u in spec["unit"]):
                out.append((w, num(m.group(1))))
    return out


def font_size(page, rect):
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            for s in ln["spans"]:
                if pymupdf.Rect(s["bbox"]).intersects(rect):
                    return s["size"]
    return rect.height / 1.2


def digit_rect(page, w, text):
    rect = pymupdf.Rect(w[:4])
    hs = page.search_for(text, clip=rect)
    return hs[0] if hs else None


def edit_page(page, edits):
    """edits: [(사각형, 새 글자 또는 None)]. 지울 자리를 모두 지운 뒤 새 글자를 씀"""
    sizes = [font_size(page, r) for r, _ in edits]
    for r, _ in edits:
        page.add_redact_annot(r + (0.2, 0.6, -0.2, -0.6), fill=False)
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    for (r, t), s in zip(edits, sizes):
        if t:   # 원래 자리 폭을 넘으면 글자를 줄여 옆 단어와 겹치거나 붙지 않게 함
            s = min(s, s * (r.width + 1) / pymupdf.get_text_length(t, fontname="helv", fontsize=s))
            page.insert_text((r.x0, r.y1 - r.height * 0.2), t, fontsize=s, fontname="helv")


def plan_value_edits(doc, gold, maps):
    """maps: {파라미터: {원래 값: 새 값 또는 None}} → {쪽 번호: [(사각형, 새 글자)]}, 기록"""
    edits, log, seen = {}, [], set()

    def add(pn, w, v, key, where):
        k = (pn, round(w[0], 1), round(w[1], 1))
        if k in seen:
            return
        seen.add(k)
        new = maps[key][v]
        m = UNIT_AFTER.match(w[4])
        digits = m.group(1).lstrip("–−-")
        r = digit_rect(doc[pn], w, digits)
        if r is None:
            log.append(f"자리 못 찾음: {key} {w[4]} p{pn + 1}")
            return
        edits.setdefault(pn, []).append((r, None if new is None else fmt(new, decimals(v)) if decimals(v)
                                          else str(int(new))))
        log.append(f"{where} p{pn + 1}: {key} {digits} → {'(지움)' if new is None else edits[pn][-1][1]}")

    for key, m in maps.items():
        rows = as_rows(gold.get(key))
        targets = [r for r in rows if row_cols(r) and set(row_cols(r).values()) & set(m)]
        pages = sorted({r["page"] for r in targets})
        for p in pages:
            pg = doc[p - 1]
            if "table" in CHANGE[key]:
                hits, _ = table_hits(pg, key, [r for r in targets if r["page"] == p])
                for _, ws in hits:
                    for w, v in ws:
                        if v in m:
                            add(p - 1, w, v, key, "표")
            if "line" in CHANGE[key]:
                for _, ws in thermal_hits(pg, key, set(m)):
                    for w, v in ws:
                        add(p - 1, w, v, key, "열표")
        for pn in range(len(doc)):
            for w, v in text_hits(doc[pn], key, set(m)):
                add(pn, w, v, key, "본문")
    return edits, log


def plan_name_edits(doc, names):
    """부품 번호가 든 단어를 통째로 바꿈. 줄기만 바꾸면 새로 쓴 글자가 따로 떨어져 'HBL725 P'처럼 두 단어로 읽힘"""
    edits = {}
    pat = re.compile("|".join(re.escape(a) for a, _ in names), re.I)
    for pn, page in enumerate(doc):
        for w in page.get_text("words"):
            if pat.search(w[4]):
                edits.setdefault(pn, []).append((pymupdf.Rect(w[:4]), rename(w[4], names)))
    return edits


def build(src_pdf, dst_pdf, names, gold, maps):
    doc = pymupdf.open(src_pdf)
    value_edits, log = plan_value_edits(doc, gold, maps)
    name_edits = plan_name_edits(doc, names)
    for pn in range(len(doc)):
        e = value_edits.get(pn, []) + name_edits.get(pn, [])
        if e:
            edit_page(doc[pn], e)
    doc.set_metadata({"title": rename(doc.metadata.get("title") or "", names), "author": "", "subject": "",
                      "keywords": "", "creator": "", "producer": ""})
    doc.set_toc([[lv, rename(t, names), p] for lv, t, p in doc.get_toc()])
    dst_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc.save(dst_pdf, garbage=4, deflate=True)
    return log, sum(len(v) for v in name_edits.values())


def new_rows(gold, maps, names):
    """바꾼 값의 정답 행 목록. 지운 값(None)은 칸을 빼고, 값이 하나도 안 남은 행은 뺌"""
    out = copy.deepcopy(gold)
    for key, m in maps.items():
        rs = []
        for r in as_rows(out.get(key)):
            for c in ("min", "typ", "max"):
                v = num(r.get(c))
                if v in m:
                    if m[v] is None:
                        del r[c]
                    else:
                        r[c] = m[v]
            if row_cols(r):
                rs.append(r)
        out[key] = rs
    for rs in out.values():
        for r in rs:
            if "parts" in r:
                r["parts"] = [rename(p, names) for p in r["parts"]]
    return out


def check(dst_pdf, names, old_gold, gold, maps):
    """만든 PDF 검사 → 문제 목록 (비어 있으면 통과)"""
    doc = pymupdf.open(dst_pdf)
    problems = []
    text = "\n".join(p.get_text() for p in doc)
    for a, _ in names:
        n = len(re.findall(re.escape(a), text, flags=re.I))
        if n:
            problems.append(f"원래 부품 번호 {a} {n}곳 남음")
    for key, m in maps.items():
        rows_new = [r for r in as_rows(gold.get(key)) if row_cols(r)]
        changed_new = {v for v in m.values() if v is not None}
        left_old = set(m) - changed_new
        # 새 정답 행이 문서에 있는지
        for p in sorted({r["page"] for r in rows_new if set(row_cols(r).values()) & changed_new}):
            rs = [r for r in rows_new if r["page"] == p and set(row_cols(r).values()) & changed_new]
            if "table" in CHANGE[key]:
                _, found = table_hits(doc[p - 1], key, rs)
                in_text = values(rs) & changed_new <= {v for _, v in text_hits(doc[p - 1], key, changed_new)}
                if found < len({json.dumps(row_cols(r), sort_keys=True) for r in rs}) and not in_text:   # 1쪽 요약 값은 본문
                    problems.append(f"{key} p{p}: 새 행 {len(rs)}개 중 표에서 찾은 행 종류 {found}")
            elif "line" in CHANGE[key]:
                got = {v for _, ws in thermal_hits(doc[p - 1], key, changed_new) for _, v in ws}
                if got != values(rs) & changed_new:
                    problems.append(f"{key} p{p}: 열 정보 표에 없는 새 값 {sorted(values(rs) & changed_new - got)}")
            else:
                got = {v for _, v in text_hits(doc[p - 1], key, changed_new)}
                if not values(rs) & changed_new <= got:
                    problems.append(f"{key} p{p}: 본문에 없는 새 값 {sorted(values(rs) & changed_new - got)}")
        # 원래 값이 남았는지 (같은 감지 규칙으로)
        old_rows = [r for r in as_rows(old_gold.get(key)) if set(row_cols(r).values()) & left_old]
        for p in sorted({r["page"] for r in old_rows}):
            if "table" in CHANGE[key]:
                hits, _ = table_hits(doc[p - 1], key, [r for r in old_rows if r["page"] == p])
                for i, ws in hits:
                    problems.append(f"{key} p{p}: 원래 값 줄 남음 {[w[4] for w, _ in ws]}")
            if "line" in CHANGE[key]:
                for _, ws in thermal_hits(doc[p - 1], key, left_old):
                    for w, _ in ws:
                        problems.append(f"{key} p{p}: 열 정보 표에 원래 값 {w[4]}")
        for pn in range(len(doc)):
            for w, _ in text_hits(doc[pn], key, left_old):
                problems.append(f"{key} p{pn + 1}: 본문에 원래 값 {w[4]}")
    for key, rs in gold.items():
        for r in as_rows(rs):
            if not sane(key, r) and key != "package_names":
                problems.append(f"{key}: 상식 검사 실패 {r}")
    return problems


def virtual_part(src, k, seed, delete=None):
    """src 원본 부품에서 k번 가상 부품. delete = (파라미터, 지울 원래 값 목록)이면 값을 바꾸는 대신 지운 사본"""
    info = SPEC[src]
    names = [(a, b.format(k=k)) for a, b in NAMES[src]]
    gold = info["rows"]
    rng = random.Random(seed)
    maps, factors = {}, {}
    for key in CHANGE:
        if key == "vin" or not values(as_rows(gold.get(key))):
            continue
        factors[key], maps[key] = make_map(as_rows(gold[key]), key, rng)
    if delete:   # 값을 바꾼 위에 일부 값을 지움
        key, vals = delete
        maps.setdefault(key, {}).update({float(v): None for v in vals})
    name = rename(src, names)
    dst = OUT / f"{name.lower()}.pdf"
    log, n_names = build(RAW / f"{info['doc']}.pdf", dst, names, gold, maps)
    rows = new_rows(gold, maps, names)
    problems = check(dst, names, gold, rows, maps)
    return name, {"doc": dst.stem, "type": info["type"], "origin": src, "kind": "값삭제" if delete else "값변경",
                  "rename": dict(names), "factors": factors,
                  "deleted": {delete[0]: list(delete[1])} if delete else {},
                  "rows": rows}, {"바꾼 자리": log, "부품 번호 바꾼 곳": n_names, "문제": problems}


# 원본마다 값을 바꾼 사본 2개(k=2, 3)와, 값을 바꾼 뒤 일부를 지운 사본 1개(k=9).
# 지운 사본: 지운 값 때문에 정답이 '판정 불가'가 되도록 고름 (값이 없을 때의 처리 표)
DELETE = {
    "TLV755P": ("rtheta_ja", [92.5]),      # DYD JEDEC RθJA만 지움 → EVM 값(60.3)이 있어도 대체하지 않음
    "LP5907": ("rtheta_ja", [193.4]),      # DBV
    "TPS7A47": ("rtheta_ja", [32.5]),      # RGW (유일한 패키지)
    "TPS54331": ("fsw", [684]),            # fsw max만 지움 → ton,min이 있으니 판정 불가
    "TPS562200": ("vin", [4.5, 17]),       # 입력 전압 범위
}


def main():
    specs, report = {}, {}
    for i, src in enumerate(NAMES):
        for k in (2, 3):
            name, spec, rep = virtual_part(src, k, seed=1000 + 10 * i + k)
            specs[name], report[name] = spec, rep
        name, spec, rep = virtual_part(src, 9, seed=1000 + 10 * i + 9, delete=DELETE[src])
        specs[name], report[name] = spec, rep
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "virtual_specs.json").write_text(json.dumps(specs, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "virtual_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for name, rep in report.items():
        s = specs[name]
        print(f"{name:12} ← {s['origin']:10} {s['kind']}  배율 {s['factors'] or s['deleted']}  "
              f"값 {len(rep['바꾼 자리'])}곳, 부품 번호 {rep['부품 번호 바꾼 곳']}곳, 문제 {len(rep['문제'])}")
        for p in rep["문제"]:
            print("    !", p)


if __name__ == "__main__":
    main()
