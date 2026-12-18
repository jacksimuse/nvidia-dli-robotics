#!/usr/bin/env python3
"""창고 디지털트윈 장면 파일(.usda)에 저장된 검토 결과를 표로 뽑는다 — 배치 · Variant · 측정 · 마크업 · 시점 · 물리.

앱의 Markup 내보내기(PDF · CSV)는 의견만 나온다. 측정값과 배치, 물리 설정까지
한 번에 보려고 따로 썼다. 레이어 하나만 읽으므로(합성하지 않음) 인터넷의 창고 파일은 열지 않는다.

실행 (usd-core 가 든 가상환경):
    python scene_review_summary.py ~/nvidia_dli/work/day21/dt_review.usda
    python scene_review_summary.py ~/nvidia_dli/work/day21/dt_warehouse.usda --aisle 1.8
    python scene_review_summary.py ~/nvidia_dli/work/day21/physics.usda

--aisle 을 주면 측정한 거리마다 통로 기준(예: 지게차 1.2 m + 양옆 0.3 m = 1.8 m)을 넘는지 표시한다.
"""
import argparse

from pxr import Sdf


def attr(spec, name):
    a = spec.attributes.get(name) if spec else None
    return a.default if a is not None else None


def walk(spec):
    yield spec
    for child in spec.nameChildren:
        yield from walk(child)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("usda")
    ap.add_argument("--aisle", type=float, help="통로 최소 폭 (m)")
    a = ap.parse_args()

    layer = Sdf.Layer.FindOrOpen(a.usda)
    print(f"# {a.usda}")
    print(f"subLayers: {list(layer.subLayerPaths)}")

    root = layer.GetPrimAtPath("/Root")
    if root:
        print("\n## 배치 (/Root 바로 아래)")
        for p in root.nameChildren:
            if not p.payloadList.prependedItems:
                continue  # 에셋을 놓은 프림만 (창고 원본을 덮는 over · 재질 묶음은 건너뜀)
            pay = [str(i.assetPath) for i in p.payloadList.prependedItems]
            t, r = attr(p, "xformOp:translate"), attr(p, "xformOp:rotateXYZ")
            var = dict(p.variantSelections) if p.variantSelections else {}
            t_s = f"({t[0]:.2f}, {t[1]:.2f}, {t[2]:.3f})" if t is not None else "-"
            r_s = f"({r[0]:.0f}, {r[1]:.0f}, {r[2]:.0f})" if r is not None else "-"
            print(f"- {p.name:10s} 위치 {t_s:24s} 회전 {r_s:14s} {var or ''} {pay}")

    meas = layer.GetPrimAtPath("/Viewport_Measure")
    if meas:
        print("\n## 측정 (Measure)")
        for m in meas.nameChildren:
            d = attr(m, "measure:compute:primary")
            rel = m.relationships.get("measure:meta:prim_paths_relationship")
            ends = [str(t).replace("/Root/", "") for t in rel.targetPathList.explicitItems] if rel else []
            ok = ""
            if a.aisle is not None and d is not None:
                ok = "  통과" if d >= a.aisle else f"  부족 ({a.aisle - d:.2f} m 모자람)"
            print(f"- {d:.2f} m  {' ↔ '.join(ends)}{ok}")

    for group, title in (("/Viewport_Markups", "마크업 (Markup)"), ("/Viewport_Waypoints", "시점 (Waypoint)")):
        g = layer.GetPrimAtPath(group)
        if not g:
            continue
        print(f"\n## {title}")
        for m in g.nameChildren:
            texts = [attr(s, "text").strip() for s in walk(m) if attr(s, "text")]
            print(f"- {m.name}  {attr(m, 'created') or ''}  {' / '.join(texts)}")

    scene = layer.GetPrimAtPath("/PhysicsScene")
    if scene:
        print("\n## 물리")
        print(f"- 중력 {attr(scene, 'physics:gravityMagnitude'):.2f} m/s² · 방향 {tuple(attr(scene, 'physics:gravityDirection'))}")
        for s in walk(layer.pseudoRoot):
            sf = attr(s, "physics:staticFriction")
            if sf is not None:
                print(f"- 재질 {s.path}: 정지 마찰 {sf:.2f} · 운동 마찰 {attr(s, 'physics:dynamicFriction'):.2f}")
        approx = [attr(s, "physics:approximation") for s in walk(layer.pseudoRoot) if attr(s, "physics:approximation")]
        print(f"- 충돌 모양: {dict((x, approx.count(x)) for x in set(approx))}")


if __name__ == "__main__":
    main()
