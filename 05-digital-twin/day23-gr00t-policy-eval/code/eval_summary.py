"""평가 기록(.log)을 회차별로 나눠 성공 · 실패 종류를 세고, 조건끼리 비교한다.

실행: python3 eval_summary.py 이름=기록.log [이름=기록.log ...] [--json 결과.json]

- 회차 줄의 success 는 "그 회차를 시작하기 전까지"의 성공률이다.
  그래서 회차 k 의 성공 여부는 (k+1 회차 줄의 누적 성공 수) - (k 회차 줄의 누적 성공 수) 로 구한다.
- 실패 종류는 그 회차의 마지막 표시로 정한다.
  표시 없음 = 못 잡음 / GRASP = 잡은 채 시간 끝 / RELEASE · RACK = 놓친 채 끝
- 95 % 구간은 Wilson 구간, 두 조건의 차이는 Fisher 정확 검정(양쪽)으로 구한다.
"""
import json
import re
import sys
from math import comb, sqrt

START = re.compile(r"ep (\d+), success: ([\d.]+)%\):\s+0%\|[^|]*\| 0/")
MARK = re.compile(r"\[(GRASP|RELEASE|RACK)\]")


def parse(path):
    text = open(path, errors="replace").read().replace("\r", "\n")
    starts, marks = {}, {}
    cur = None
    for line in text.split("\n"):
        if m := START.search(line):
            cur = int(m[1])
            starts.setdefault(cur, float(m[2]))
            marks.setdefault(cur, [])
        if cur and (m := MARK.search(line)):
            marks[cur].append(m[1])
    n = max(starts) - 1  # 마지막 회차는 시작하자마자 끝난다
    done = [round(starts[k] / 100 * (k - 1)) for k in range(1, n + 2)]
    rows = []
    for k in range(1, n + 1):
        ok = done[k] - done[k - 1] == 1
        last = marks[k][-1] if marks[k] else None
        kind = "성공" if ok else {None: "못 잡음", "GRASP": "잡은 채 끝"}.get(last, "놓친 채 끝")
        rows.append({"ep": k, "success": ok, "grasps": marks[k].count("GRASP"),
                     "racks": marks[k].count("RACK"), "last": last, "kind": kind})
    return rows


def wilson(s, n, z=1.96):
    p, d = s / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def fisher(a, n, b, m):
    tot = a + b
    prob = [comb(n, x) * comb(m, tot - x) / comb(n + m, tot) for x in range(max(0, tot - m), min(n, tot) + 1)]
    ref = comb(n, a) * comb(m, b) / comb(n + m, tot)
    return min(1.0, sum(p for p in prob if p <= ref * (1 + 1e-9)))


def main():
    args = sys.argv[1:]
    out = args[args.index("--json") + 1] if "--json" in args else None
    pairs = [a.split("=", 1) for a in args if "=" in a]
    if not pairs:
        sys.exit(__doc__)
    res = {}
    for name, path in pairs:
        rows = parse(path)
        s, n = sum(r["success"] for r in rows), len(rows)
        lo, hi = wilson(s, n)
        kinds = {k: sum(r["kind"] == k for r in rows) for k in ("성공", "놓친 채 끝", "잡은 채 끝", "못 잡음")}
        res[name] = {"n": n, "success": s, "rate": 100 * s / n, "ci95": [round(100 * lo, 1), round(100 * hi, 1)],
                     "kinds": kinds, "episodes": rows}
        print(f"{name:12s} {s}/{n} = {100*s/n:.0f} %  (95 % 구간 {100*lo:.0f} ~ {100*hi:.0f} %)  {kinds}")
        for r in rows:
            print(f"    {r['ep']:2d}회차 {r['kind']:8s} 잡음 {r['grasps']} · 꽂힘 표시 {r['racks']}")
    names = list(res)
    print("\nFisher 정확 검정 p 값 (두 조건의 성공 수 차이)")
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            p = fisher(res[a]["success"], res[a]["n"], res[b]["success"], res[b]["n"])
            print(f"    {a} vs {b}: p = {p:.2f}")
    if out:
        json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
