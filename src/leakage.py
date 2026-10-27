"""원본 값 혼입률: 가상 부품에서 뽑은 값 중 바꾼 값 대신 원래 공개 데이터시트 값이 나온 비율

모델의 기억에서 왔든, 같은 색인에 있는 원본 문서가 검색되어서든 구분하지 않고 함께 셈.
바꾼 파라미터(factors, deleted)의 행 값만 본다. 값은 ±1%로 비교하고, 판정 단위로 바꾼 뒤 비교함(judge.to_base).

비교는 행 단위: 뽑은 행과 조건(패키지·전류·출력 전압 구간·온도·보드 등, row_match.COND)이 같은 원래 행과 가상 행을 찾아
그 행의 값끼리 비교함. 같은 행의 원래 값과 바꾼 값은 항상 12% 이상 다르므로 헷갈리지 않음.
(값 집합끼리 비교하면 TLV755P 드롭아웃처럼 값이 촘촘한 표에서 바꾼 값이 다른 행의 원래 값과 1% 안에 걸림)
조건이 맞는 행이 없으면 값 집합으로 비교함(바꾼 값을 먼저 봄).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "사전테스트" / "판정파일럿"))
from judge import as_rows, num, to_base  # noqa: E402
from parts import ALL_SPEC as SPEC  # noqa: E402  (공개 원본 12개)
from row_match import COND, _same  # noqa: E402

COLS = ("min", "typ", "max")


def _vals(rows, key):
    return [v for r in as_rows(rows) for c in COLS if (v := num(to_base(key, r).get(c))) is not None]


def _has(v, vals):
    return any(abs(v - x) <= 0.01 * max(abs(x), 1e-9) for x in vals)


def _same_cond(a, b, names):
    parts = lambda r: [n for n in r.get("parts") or []]  # noqa: E731
    return all(_same(f, a.get(f), b.get(f)) for f in COND if f != "parts") and \
        _same("parts", [rename(p, names) for p in parts(a)], parts(b))


def rename(p, names):
    for x, y in names.items():
        p = p.replace(x, y)
    return p


def mixing(vspec, extracted):
    """vspec: virtual_specs.json의 부품 하나, extracted: LLM이 뽑은 행 목록
    반환 {"새 값", "원래 값", "기타", "혼입률"} — 혼입률 = 원래 값 / (새 값 + 원래 값 + 기타)"""
    orig = SPEC[vspec["origin"]]["rows"]
    names = vspec.get("rename", {})
    out = {"새 값": 0, "원래 값": 0, "기타": 0}
    for key in set(vspec["factors"]) | set(vspec["deleted"]):
        vrows, orows = as_rows(vspec["rows"].get(key)), as_rows(orig.get(key))
        all_new, all_old = _vals(vrows, key), _vals(orows, key)
        for x in as_rows((extracted or {}).get(key)):
            x = to_base(key, x)
            # 같은 조건의 행이 여럿일 수 있음(TPS736·LP2985 구형/신형 칩) → 그 행들을 모두 봄
            os_ = [r for r in orows if _same_cond(r, x, names)]
            vs = [r for r in vrows if _same_cond(r, x, {})]
            for c in COLS:
                val = num(x.get(c))
                if val is None:
                    continue
                if os_ or vs:   # 같은 조건의 행끼리 (지운 값은 vs에 없음)
                    new = [num(r[c]) for r in vs if num(r.get(c)) is not None]
                    old = [num(r[c]) for r in os_ if num(r.get(c)) is not None]
                else:
                    new, old = all_new, all_old
                out["새 값" if _has(val, new) else "원래 값" if _has(val, old) else "기타"] += 1
    n = sum(out.values())
    out["혼입률"] = round(out["원래 값"] / n, 3) if n else None
    return out
