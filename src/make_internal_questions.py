"""사내 기준 문항 자동 생성: 데이터시트 기준 판정 + 사내 기준서(make_standard) 규칙으로 정답을 계산한다

조건은 make_questions.make로 데이터시트 기준 목표(적합·경계·부적합)에 맞게 뽑고, 제품군(차량 전장·산업용·가전·의료)을 붙여
internal.judge_internal(정답 규칙)로 사내 판정을 계산한다. 문항 묶음(제안서: 두 기준의 판정이 갈리는 문항을 절반 이상)
  사내만 부적합   데이터시트 기준 적합·경계인데 사내 기준 부적합 (24). 그중 절반 이상은 구판(Rev B) 규칙이면 적합이 되는 조건
                 → 구판 부록의 값을 쓰면 틀림
  둘 다 적합      (10)
  적용 제외       의료 제품군 → 사내 판정 불가 (4)
  데이터시트 부적합  사내도 부적합 (4)
  - 사내 기준선(사용률 × 한계, 접합 온도 상한, 드롭아웃 여유, on-time 배수)의 ±2% 안 조건은 뺌. 구판 기준선도 같음
  - 부품·패키지당 최대 2문항, 부품당 최대 4문항, 제품군당 최대 13문항(의료 제외), 같은 조건은 한 번만, 값삭제 사본은 쓰지 않음
  - 홀드아웃: 묶음마다 25%
  - 새 홀드아웃(holdout2): 새 원본 4개(parts.HOLDOUT2)로 10문항(QUOTA2)을 따로 뽑아 뒤에 붙임. 기존 42문항은 그대로
  - 세 번째 홀드아웃(holdout3): 같은 방식으로 parts.HOLDOUT3에서 10문항(같은 구성, 씨앗 따로)을 그 뒤에 붙임. 앞 52문항은 그대로
사용: python make_internal_questions.py  →  data/internal_questions.json
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "사전테스트" / "판정파일럿"))
from internal import choose_rules, gold_rules, judge_internal, margins  # noqa: E402
from judge import judge  # noqa: E402
from make_questions import EDGE, holdout_wave, load_parts, make, packages, text  # noqa: E402

STD = json.loads((ROOT / "data" / "standard" / "standard_gold.json").read_text(encoding="utf-8"))
OUT = ROOT / "data" / "internal_questions.json"
QUOTA = {"사내만 부적합": 24, "둘 다 적합": 10, "적용 제외": 4, "데이터시트 부적합": 4}
OLD_FLIP = 12   # 사내만 부적합 중 구판 규칙이면 적합이 되는 문항 수
# 새 홀드아웃: 구 홀드아웃 10문항과 같은 구성(사내만 부적합 6 · 둘 다 적합 2 · 적용 제외 1 · 데이터시트 부적합 1)
QUOTA2, OLD_FLIP2 = {"사내만 부적합": 6, "둘 다 적합": 2, "적용 제외": 1, "데이터시트 부적합": 1}, 3
HOLDOUT, PER_PKG, PER_PART, PER_LINE = 0.25, 2, 4, 13   # PER_LINE: 의료 말고 제품군당 최대
DS_TARGETS = [("적합", None), ("경계", "드롭아웃"), ("경계", "열"), ("경계", "최소 on-time"), ("부적합", "출력 전류")]
RULES = gold_rules(STD)
REV_ROWS = {rev: [r for r in RULES if r["rev"] == rev] for rev in STD["rules"]}


def values(rev, line):
    chosen, _, _ = choose_rules(REV_ROWS[rev], STD["excluded"], line)
    return {k: r["value"] for k, r in chosen.items()}


def pool(seed, new=False):
    """후보 [(부품, 패키지, 패키지 이름, 조건, 데이터시트 답, 제품군)]. new: 그 새 홀드아웃(2·3)의 원본 부품만(False = 처음 부품)"""
    wave = 2 if new is True else (new or 0)
    out = []
    for name, part in load_parts().items():
        if part["deleted"] or holdout_wave(part["origin"]) != wave:
            continue
        rng = random.Random(f"{seed}:사내:{name}")
        for pkg, pkg_name in packages(name, part):
            for t in DS_TARGETS:
                for _ in range(2):
                    got = make(name, part, pkg, t, rng, tries=1500)
                    if got:
                        cond, ds = got
                        out += [(name, part, pkg, pkg_name, cond, ds, line) for line in STD["lines"]]
    return out


def classify(part, cond, ds, line):
    """(묶음, 사내 답, 구판 사내 판정) 또는 기준선 근처면 None"""
    c = {**cond, "type": part["type"]}
    now = judge_internal(ds, c, REV_ROWS[STD["current"]], STD["excluded"], line)
    old = judge_internal(ds, c, REV_ROWS["B"], STD["excluded"], line)
    if line not in STD["excluded"]:
        for rev in ("C", "B"):
            if any(abs(a - b) <= EDGE * abs(b) for a, b in margins(ds, c, values(rev, line))):
                return None
    if ds["판정"] == "부적합":
        group = "데이터시트 부적합"
    elif now["판정"] == "판정 불가":
        group = "적용 제외"
    elif now["판정"] == "부적합":
        group = "사내만 부적합"
    elif ds["판정"] == "적합":
        group = "둘 다 적합"
    else:
        return None   # 데이터시트 경계 → 사내 적합은 생길 수 없음(사내 여유가 경계 구간보다 넓음)
    return group, now, old["판정"]


def pick_questions(cands, quota_by_group, old_flip, start):
    """후보에서 묶음별 개수대로 뽑은 문항 목록(id는 S{start}부터)"""
    # 선택 칸: 사내만 부적합은 구판이면 적합(old_flip)과 구판도 부적합으로 나눠 채움
    quota = {**{g: n for g, n in quota_by_group.items() if g != "사내만 부적합"},
             ("사내만 부적합", True): old_flip, ("사내만 부적합", False): quota_by_group["사내만 부적합"] - old_flip}
    taken, per_pkg, per_part, used = [], Counter(), Counter(), Counter()
    for name, part, pkg, pkg_name, cond, ds, line in cands:
        k = classify(part, cond, ds, line)
        if k is None:
            continue
        group, now, old = k
        slot = (group, old == "적합") if group == "사내만 부적합" else group
        if used[slot] >= quota[slot] or per_pkg[(name, pkg)] >= PER_PKG or per_part[name] >= PER_PART                 or used[line] >= PER_LINE or any(q["part"] == name and q["cond"] == {k: cond[k] for k in q["cond"]} for q in taken):
            continue
        used[slot] += 1
        used[line] += 1
        per_pkg[(name, pkg)] += 1
        per_part[name] += 1
        taken.append({"id": f"S{start + len(taken):03d}", "part": name, "pkg": pkg, "doc": part["doc"], "kind": part["kind"],
                      "origin": part["origin"], "line": line, "group": group,
                      "cond": {k: cond[k] for k in ("vin", "vout", "iout", "ta", "heat_asked")},
                      "question": f"{line} 제품에 쓸 예정입니다. " + text(name, pkg, pkg_name, cond) + " 사내 기준으로도 판정해 주세요.",
                      "gold": {k: ds[k] for k in ("판정", "실패항목", "경계항목", "없는값", "접합온도_C", "드롭아웃여유_mV",
                                                   "필요on_time_ns")},
                      "gold_internal": {"판정": now["판정"], "실패항목": now["실패항목"], "적용규칙": now["적용규칙"]},
                      "old_internal": old})
    return taken


def main(seed=11):
    cands = pool(seed)
    random.Random(seed).shuffle(cands)
    taken = pick_questions(cands, QUOTA, OLD_FLIP, 1)
    rng = random.Random(seed + 1)
    for g in QUOTA:
        qs = [q for q in taken if q["group"] == g]
        pick = set(rng.sample(range(len(qs)), max(1, round(len(qs) * HOLDOUT)))) if len(qs) > 1 else set()
        for i, q in enumerate(qs):
            q["split"] = "holdout" if i in pick else "dev"
    # 새 홀드아웃: 새 원본 부품만으로 따로 뽑음(씨앗도 따로). 모두 holdout2
    cands2 = pool(seed + 100, new=True)
    random.Random(seed + 100).shuffle(cands2)
    new = pick_questions(cands2, QUOTA2, OLD_FLIP2, len(taken) + 1)
    for q in new:
        q["split"] = "holdout2"
    taken += new
    # 세 번째 홀드아웃: 같은 구성, 씨앗 따로. 모두 holdout3
    cands3 = pool(seed + 200, new=3)
    random.Random(seed + 200).shuffle(cands3)
    new3 = pick_questions(cands3, QUOTA2, OLD_FLIP2, len(taken) + 1)
    for q in new3:
        q["split"] = "holdout3"
    taken += new3
    OUT.write_text(json.dumps(taken, ensure_ascii=False, indent=1), encoding="utf-8")
    return taken


if __name__ == "__main__":
    qs = main()
    print(f"{len(qs)}문항 → {OUT}")
    print("묶음:", dict(Counter(q["group"] for q in qs)))
    print("구판이면 적합:", sum(q["group"] == "사내만 부적합" and q["old_internal"] == "적합" for q in qs))
    print("제품군:", dict(Counter(q["line"] for q in qs)))
    print("종류:", dict(Counter(q["kind"] for q in qs)))
    print("사내 실패 항목:", dict(Counter(x for q in qs for x in q["gold_internal"]["실패항목"])))
    print("적용 규칙 범위:", dict(Counter(f"{k}:{v['scope']}" for q in qs for k, v in q["gold_internal"]["적용규칙"].items())))
    print("분할:", dict(Counter(q["split"] for q in qs)))
