"""행 목록 추출 정확도: LLM이 뽑은 행 목록을 정답 행 목록과 맞춘다

정답 행 하나와 추출 행 하나는 조건(부품·패키지·전류·출력 전압 구간·온도 범위·보드·출처)과 값(min/typ/max)이 모두 같을 때
짝이 된다. 숫자는 ±1%. 정답에 없는 칸(예: typ)에 값을 적어도 틀린 것으로 본다(typ을 max 칸에 적는 오류를 잡기 위해).
쪽 번호는 비교하지 않는다(근거 쪽 정확도는 따로 잼).
  재현율 = 짝이 된 정답 행 / 정답 행,  정밀도 = 짝이 된 추출 행 / 추출 행
"""
from judge import PARAMS, as_list, as_rows, norm, norm_pkg, num, to_base

COND = ["parts", "packages", "iout_A", "vout_min", "vout_max", "tj_max_C", "board", "source", "code", "name"]
VALS = ["min", "typ", "max"]


def _same(field, a, b):
    if field in ("parts", "packages"):
        f = norm_pkg if field == "packages" else norm
        return {f(x) for x in as_list(a)} == {f(x) for x in as_list(b)}
    na, nb = num(a), num(b)
    if na is not None or nb is not None:
        return na is not None and nb is not None and abs(na - nb) <= 0.01 * max(abs(na), abs(nb), 1e-9)
    if field in ("board", "source"):   # board가 없으면 JEDEC, source는 대소문자 무시
        a, b = a or ("JEDEC" if field == "board" else ""), b or ("JEDEC" if field == "board" else "")
    return norm(a or "") == norm(b or "")


def same_row(g, x):
    return isinstance(x, dict) and all(_same(f, g.get(f), x.get(f)) for f in COND + VALS)


def score(gold, got, kind):
    """파라미터별 {"정답행", "추출행", "맞은행"}과 합계. kind = "LDO" | "벅" """
    got = got if isinstance(got, dict) else {}
    out, tg, tx, tm = {}, 0, 0, 0
    for p in PARAMS[kind]:
        gs = gold.get(p) or []
        xs = [to_base(p, x) for x in as_rows(got.get(p))]
        used, hit = set(), 0
        for g in gs:
            j = next((j for j, x in enumerate(xs) if j not in used and same_row(g, x)), None)
            if j is not None:
                used.add(j); hit += 1
        out[p] = {"정답행": len(gs), "추출행": len(xs), "맞은행": hit}
        tg, tx, tm = tg + len(gs), tx + len(xs), tm + hit
    out["합계"] = {"정답행": tg, "추출행": tx, "맞은행": tm,
                 "재현율": round(tm / tg, 3) if tg else None, "정밀도": round(tm / tx, 3) if tx else None}
    return out
