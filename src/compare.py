"""두 구성의 판정 정확도 차이와 부품 단위 부트스트랩 95% 구간 (제안서: 오차는 문항이 아니라 부품 단위로)

같은 원본에서 나온 문항(공개 원본과 그 가상 사본)은 값 하나가 틀리면 함께 뒤집혀 독립이 아니므로,
원본 부품을 복원 추출로 다시 뽑아 정확도 차이의 분포를 만든다.
사용: python compare.py 결과A.csv 구성A 결과B.csv 구성B [--n 10000]
  예) python compare.py ../out/virtual_run/결과_q14-bge_holdout.csv abs ../out/virtual_run/결과_q14-bge_holdout.csv prow
"""
import csv
import random
import sys
from collections import defaultdict


def load(path, cfg):
    with open(path, encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f) if r["구성"] == cfg}


def main():
    a_path, a_cfg, b_path, b_cfg = sys.argv[1:5]
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 10000
    a, b = load(a_path, a_cfg), load(b_path, b_cfg)
    assert a.keys() == b.keys() and a, "두 결과의 문항이 같아야 함"
    by = defaultdict(list)   # 원본 부품 → [(A 정답, B 정답)]
    for i in a:
        by[a[i]["원본"]].append((a[i]["판정일치"] == "True", b[i]["판정일치"] == "True"))
    groups = list(by.values())
    q = sum(len(g) for g in groups)
    acc_a, acc_b = sum(x for g in groups for x, _ in g) / q, sum(y for g in groups for _, y in g) / q
    rng, diffs = random.Random(0), []
    for _ in range(n):
        s = [rng.choice(groups) for _ in groups]
        m = sum(len(g) for g in s)
        diffs.append((sum(x for g in s for x, _ in g) - sum(y for g in s for _, y in g)) / m)
    diffs.sort()
    lo, hi = diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]
    print(f"{a_cfg} {acc_a:.1%} vs {b_cfg} {acc_b:.1%} ({q}문항, 원본 부품 {len(groups)}개): "
          f"차이 {acc_a - acc_b:+.1%}, 부품 단위 부트스트랩 95% 구간 [{lo:+.1%}, {hi:+.1%}]")


if __name__ == "__main__":
    main()
