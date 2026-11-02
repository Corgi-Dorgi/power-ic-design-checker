"""가상 부품·문항 생성 검사. virtual_parts.py, make_questions.py를 실행한 뒤 돌림"""
import copy
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "사전테스트" / "판정파일럿"))
from judge import as_rows, judge, num, sane  # noqa: E402
from parts import ALL_SPEC as SPEC, HOLDOUT2, HOLDOUT3  # noqa: E402  (공개 원본 12개 + 새 홀드아웃 4개)

from leakage import mixing  # noqa: E402
from make_questions import MAX_PER_PKG, limits, load_parts, mid_band, near_edge  # noqa: E402
from virtual_parts import MIN_DIFF, OUT, values  # noqa: E402

SPECS = json.loads((OUT / "virtual_specs.json").read_text(encoding="utf-8"))
REPORT = json.loads((OUT / "virtual_report.json").read_text(encoding="utf-8"))
QS = json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))


def test_pdf_checks_pass():
    for name, rep in REPORT.items():
        assert rep["문제"] == [], (name, rep["문제"])
        assert rep["부품 번호 바꾼 곳"] > 50, name
        assert (OUT / f"{SPECS[name]['doc']}.pdf").exists(), name


def test_public_gold_on_page():
    """공개 원본 정답 행의 값이 적어 둔 쪽에 실제로 있는지 (단위를 바꿔 적은 값은 ×1000, ÷1000도 봄). 손으로 옮긴 정답 검사"""
    import re

    import pymupdf
    for part, s in SPEC.items():
        doc = pymupdf.open(ROOT / "data" / "raw" / f"{s['doc']}.pdf")
        for key, rs in s["rows"].items():
            for r in as_rows(rs):
                assert key == "package_names" or sane(key, r), (part, key, r)
                text = doc[r["page"] - 1].get_text().replace("–", "-").replace("−", "-")
                nums = {float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)}
                for c in ("min", "typ", "max"):
                    if c in r:
                        v = abs(r[c])
                        assert any(abs(v * k - n) < 1e-6 * max(1, n) for n in nums for k in (1, 1000, 0.001)), \
                            (part, key, c, v, r["page"])


def test_values_changed_consistently():
    for name, s in SPECS.items():
        orig = SPEC[s["origin"]]["rows"]
        for key, f in s["factors"].items():
            old, new = values(as_rows(orig[key])), values(as_rows(s["rows"][key]))
            assert not (old & new), (name, key)                                  # 원래 값과 겹치지 않음
            if key in s["deleted"]:                                                 # 행이 빠져 순서가 안 맞음
                continue
            for r0, r1 in zip(as_rows(orig[key]), as_rows(s["rows"][key])):
                for c in ("min", "typ", "max"):
                    if c in r1:
                        assert abs(r1[c] - r0[c]) / r0[c] >= MIN_DIFF, (name, key, r0, r1)
        for key, rs in s["rows"].items():
            for r in as_rows(rs):
                assert key == "package_names" or sane(key, r), (name, key, r)       # min ≤ typ ≤ max, 범위
        if s["kind"] == "값변경":
            assert {k: len(v) for k, v in s["rows"].items()} == {k: len(v) for k, v in orig.items()}, name


def test_order_kept():
    # 같은 배율이라 드롭아웃의 온도 행 순서(85°C 행 ≤ 125°C 행)가 유지되는지 — TLV755P 사본
    for name, s in SPECS.items():
        if s["origin"] != "TLV755P":
            continue
        rs = s["rows"]["vdo"]
        for r85 in rs:
            if r85.get("tj_max_C") != 85 or "max" not in r85:
                continue
            r125 = next(r for r in rs if r.get("tj_max_C") == 125 and r["vout_min"] == r85["vout_min"]
                        and r.get("packages") == r85.get("packages"))
            assert r85["max"] <= r125["max"], (name, r85, r125)


def test_deleted_copies():
    for name, s in SPECS.items():
        if s["kind"] != "값삭제":
            continue
        for key, vals in s["deleted"].items():
            assert not (values(as_rows(s["rows"].get(key))) & {float(v) for v in vals}), name
        qs = [q for q in QS if q["part"] == name]
        assert qs and all(q["gold"]["판정"] == "판정 불가" for q in qs), name
        assert all(set(q["gold"]["없는값"]) <= set(s["deleted"]) for q in qs), name


def test_questions():
    parts = load_parts()
    assert max(Counter((q["part"], q["pkg"]) for q in QS).values()) <= MAX_PER_PKG
    for q in QS:
        p = parts[q["part"]]
        cond = {"type": p["type"], "part": q["part"], "pkg": q["pkg"], **q["cond"]}
        ans = judge(p["rows"], cond)
        for k, v in q["gold"].items():
            assert ans[k] == v, (q["id"], k)                                       # 저장한 정답 = 판정 엔진
        lim = limits(p["rows"], cond)
        assert not near_edge(cond, ans, lim), q["id"]                              # 기준선 ±2% 밖
        if q["gold"]["판정"] == "경계":
            assert mid_band(ans, q["gold"]["경계항목"][0], lim), q["id"]
    groups = Counter((q["kind"], q["gold"]["판정"], q["split"]) for q in QS)   # 종류 × 판정 묶음마다 양쪽에 있음
    for kind, verdict in {(k, v) for k, v, _ in groups}:
        n = groups[(kind, verdict, "dev")] + groups[(kind, verdict, "holdout")]
        assert n < 2 or (groups[(kind, verdict, "dev")] and groups[(kind, verdict, "holdout")]), (kind, verdict)
    kinds = Counter(q["kind"] for q in QS)
    assert kinds["공개 원본"] and kinds["가상 값변경"] and kinds["가상 값삭제"]


def test_leakage():
    for name, s in SPECS.items():                                                  # 촘촘한 TLV755P 드롭아웃 표 포함
        o = SPEC[s["origin"]]["rows"]
        # 바꾼 값이 없고 지운 값만 있는 사본(HBB89200: TPS560200은 값변경을 안 함)은 비교할 값이 없어 혼입률이 없음
        # HL6612: 바꾼 드롭아웃을 모두 지웠고 열저항은 SKIP이라 남은 바꾼 값이 없음 → 같은 이유로 None
        left = [k for k in s["factors"] if k not in s["deleted"]]
        assert mixing(s, s["rows"])["혼입률"] == (0 if left else None), name
        if s["kind"] == "값변경":
            assert mixing(s, o)["혼입률"] == 1, name                                 # 원본 행을 그대로 뽑으면 전부 원래 값
    s = SPECS["HL5927"]
    assert mixing(s, s["rows"])["혼입률"] == 0
    assert mixing(s, SPEC["LP5907"]["rows"])["혼입률"] == 1
    half = copy.deepcopy(s["rows"])
    half["vdo"] = SPEC["LP5907"]["rows"]["vdo"]                                    # 드롭아웃만 원래 값
    m = mixing(s, half)
    assert m["원래 값"] == len([1 for r in half["vdo"] for c in ("min", "typ", "max") if num(r.get(c)) is not None])
    assert 0 < m["혼입률"] < 1


def test_internal_questions():
    """사내 기준 문항: 저장한 정답 = 판정 엔진 + 정답 규칙, 규칙 선택(현행 개정판, 제품군 → 공통, 적용 제외)"""
    from internal import choose_rules, gold_rules, judge_internal
    std = json.loads((ROOT / "data" / "standard" / "standard_gold.json").read_text(encoding="utf-8"))
    rules = gold_rules(std)
    chosen, excl, cur = choose_rules(rules, std["excluded"], "산업용")
    assert cur == "C" and not excl and chosen["tj_max"]["value"] == 100 and chosen["tj_max"]["scope"] == "산업용"
    assert chosen["vdo_margin"]["value"] == 100 and chosen["vdo_margin"]["scope"] == "공통"          # 산업용에 없으면 공통
    assert choose_rules(rules, std["excluded"], "가전")[0]["tj_max"]["value"] == 105                # 구판(110) 행은 버림
    assert choose_rules(rules, std["excluded"], "의료")[1]                                          # 적용 제외
    iqs = json.loads((ROOT / "data" / "internal_questions.json").read_text(encoding="utf-8"))
    parts = load_parts()
    for q in iqs:
        p = parts[q["part"]]
        cond = {"type": p["type"], "part": q["part"], "pkg": q["pkg"], **q["cond"]}
        ds = judge(p["rows"], cond)
        assert {k: ds[k] for k in q["gold"]} == q["gold"], q["id"]
        a = judge_internal(ds, cond, rules, std["excluded"], q["line"])
        assert {k: a[k] for k in q["gold_internal"]} == q["gold_internal"], q["id"]
        assert not p["deleted"], q["id"]
    groups = Counter(q["group"] for q in iqs)
    assert groups["사내만 부적합"] * 2 >= len(iqs)                                    # 두 기준이 갈리는 문항 절반 이상
    assert {q["split"] for q in iqs} == {"dev", "holdout", "holdout2", "holdout3"}
    assert all((q["split"] == "holdout2") == (p_origin(parts, q) in HOLDOUT2) for q in iqs)   # 새 부품 문항만 holdout2
    assert all((q["split"] == "holdout3") == (p_origin(parts, q) in HOLDOUT3) for q in iqs)


def p_origin(parts, q):
    return parts[q["part"]]["origin"]


def test_holdout2_separate():
    """새 홀드아웃(holdout2): 새 원본 부품의 문항이 모두 holdout2이고, 기존 문항(Q001~Q366)과 섞이지 않음"""
    parts = load_parts()
    for q in QS:
        assert (q["split"] == "holdout2") == (parts[q["part"]]["origin"] in HOLDOUT2), q["id"]
    ids = [int(q["id"][1:]) for q in QS if q["split"] == "holdout2"]
    assert min(ids) > max(int(q["id"][1:]) for q in QS if q["split"] not in ("holdout2", "holdout3"))   # 기존 번호 뒤에 붙음


def test_holdout3_separate():
    """세 번째 홀드아웃(holdout3): 그 원본 부품의 문항이 모두 holdout3이고, 앞 문항(Q001~Q458)보다 뒤에 붙음"""
    parts = load_parts()
    for q in QS:
        assert (q["split"] == "holdout3") == (parts[q["part"]]["origin"] in HOLDOUT3), q["id"]
    ids = [int(q["id"][1:]) for q in QS if q["split"] == "holdout3"]
    assert min(ids) > max(int(q["id"][1:]) for q in QS if q["split"] != "holdout3")


def test_dropout_gold_in_block():
    """모든 부품(공개 원본 + 가상)의 정답 드롭아웃 행이 드롭아웃 표 행 검사(tables.drop_outside_dropout_table)를 통과하는지.
    검사가 실제 드롭아웃 표 형식(이름 줄 가운데, 단위가 값 줄 끝)을 빠뜨리지 않았는지 정답으로 확인"""
    import pymupdf
    from tables import annotate_page, drop_outside_dropout_table
    n = 0
    for name, p in load_parts().items():
        rs = as_rows(p["rows"].get("vdo"))
        doc = pymupdf.open(ROOT / "data" / ("raw" if p["kind"] == "공개 원본" else "synthetic") / f"{p['doc']}.pdf")
        for pg in sorted({r["page"] for r in rs}):
            sub = [r for r in rs if r["page"] == pg]
            ctx = f"[{name} datasheet, page {pg}]\n" + annotate_page(doc[pg - 1], packages=True)
            fixed, log = drop_outside_dropout_table({"vdo": sub}, ctx)
            assert log == [], (name, pg, log)
            n += len(sub)
    assert n > 200


def test_spec_gold_in_cells_and_rows():
    """모든 부품의 정답 vin·vout·ton_min·fsw·dmax 행이 세 번째 홀드아웃 계획의 검사 2개(cel: tables.drop_untagged_spec,
    nam: tables.drop_outside_name_row)를 통과하는지. 검사가 실제 사양 표 형식을 빠뜨리지 않았는지 정답으로 확인"""
    import pymupdf
    from tables import annotate_page, drop_outside_name_row, drop_untagged_spec
    n = 0
    for name, p in load_parts().items():
        doc = pymupdf.open(ROOT / "data" / ("raw" if p["kind"] == "공개 원본" else "synthetic") / f"{p['doc']}.pdf")
        for key in ("vin", "vout", "ton_min", "fsw", "dmax"):
            rs = as_rows(p["rows"].get(key))
            for pg in sorted({r["page"] for r in rs}):
                sub = [r for r in rs if r["page"] == pg]
                ctx = f"[{name} datasheet, page {pg}]\n" + annotate_page(doc[pg - 1], packages=True)
                for check in (drop_untagged_spec, drop_outside_name_row):
                    fixed, log = check({key: sub}, ctx)
                    assert log == [], (check.__name__, name, pg, log)
                n += len(sub)
    assert n > 150


if __name__ == "__main__":
    for f in [test_pdf_checks_pass, test_values_changed_consistently, test_order_kept, test_deleted_copies,
              test_questions, test_leakage, test_internal_questions, test_holdout2_separate, test_holdout3_separate, test_public_gold_on_page, test_dropout_gold_in_block,
              test_spec_gold_in_cells_and_rows]:
        f()
    print("모든 테스트 통과")
