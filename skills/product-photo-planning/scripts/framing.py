#!/usr/bin/env python3
"""Estimate one tabletop composition in centimetres. Standard library, no image I/O."""
import argparse
import json
import math


def finite(s):
    v = float(s)
    if not math.isfinite(v):
        raise argparse.ArgumentTypeError("请输入有限数值")
    return v


def plan(a):
    w, d, h = a.item
    side, gap = a.gaps
    height, distance, down = a.camera
    offsets = a.offsets if a.offsets is not None else [0.] * len(a.rows)
    depth = len(a.rows) * (d + gap) - gap
    near = distance - depth / 2
    if min(w, d, h, *a.frame, *a.rows) <= 0 or min(a.gaps) < 0:
        raise ValueError("尺寸、画幅、每排件数须为正，净间距不可为负")
    if len(offsets) != len(a.rows):
        raise ValueError("每排需要一个横向偏移量")
    if near <= 0 or height <= h or not (0 <= down <= 90 and 0 < a.vfov < 180):
        raise ValueError("相机须高于商品且在首排前方，俯角 0–90°，垂直视场角在 0° 和 180° 之间")
    if a.surface and min(a.surface) <= 0:
        raise ValueError("可用台面尺寸须为正")
    if a.background and a.background[0] <= distance + depth / 2:
        raise ValueError("背景距离应从相机垂足量起，且位于商品之后")
    if sum(a.rows) > 500:
        raise ValueError("仅供小规模桌面布景估算，请按区域拆分")
    theta = math.radians(down)
    c, s = math.cos(theta), math.sin(theta)
    k = 0.5 / math.tan(math.radians(a.vfov / 2))
    aspect = a.frame[0] / a.frame[1]

    def project(x, y, z):
        # x goes away from the camera, y to its right and z upward from the table.
        axial = x * c + (height - z) * s
        if axial <= 0:
            raise ValueError("有测量点在镜头后方，请调整机位或背景点")
        return (0.5 + k * y / (aspect * axial),
                0.5 + k * ((height - z) * c - x * s) / axial)

    def bounds(r):
        return (min(pt[0] for pt in r), min(pt[1] for pt in r),
                max(pt[0] for pt in r), max(pt[1] for pt in r))

    def pct(q):
        return round(q * 100, 2)

    all_points, footprints, projections, boxes, risks = [], [], [], [], []
    for i, (n, offset) in enumerate(zip(a.rows, offsets)):
        x = near + i * (d + gap)
        width = project(x, w, h)[0] - project(x, 0, h)[0]
        rim = project(x, 0, h)[1]
        lid = rim - project(x + d, 0, h)[1]
        wall = project(x, 0, 0)[1] - rim
        projections.append({
            "前沿占画宽百分比": pct(width),
            "前沿宽_px": round(width * a.frame[0], 1),
            "顶面进深_px": round(lid * a.frame[1], 1),
            "直壁外框高_px": round(wall * a.frame[1], 1),
        })
        if i:
            # Actual occlusion also requires horizontal overlap.
            clearance = project(x-gap, 0, h)[1] - project(x, 0, 0)[1]
            projections[-1]["与前排纵向净空_px"] = round(clearance*a.frame[1], 1)
        for j in range(n):
            y = offset + (j - (n - 1) / 2) * (w + side)
            edges = (y - w / 2, y + w / 2)
            footprints.extend(edges)
            all_points.extend(project(xx, yy, zz) for xx in (x, x+d)
                              for yy in edges for zz in (0., h))
            # Project each nearer box onto the rear front plane. The minimum
            # clearance is exact in side view for aligned, vertical-walled boxes.
            for ni, rear, left, right in boxes:
                if ni == i:
                    continue
                needed = h * rear / (height - h)
                if x - rear >= needed - 1e-8:
                    continue
                # Horizontal overlap at some height of the rear front face.
                # For each lateral coordinate, check the full ray segment through
                # the nearer box, not just its centre.
                front = rear - d
                start = max(front, x * (height - h) / height)
                span = [v * x / t for t in (start, rear) for v in (left, right)]
                if min(max(span), edges[1]) > max(min(span), edges[0]) + 1e-8:
                    risks.append((ni + 1, i + 1, round(x - rear, 2), round(needed, 2)))
            boxes.append((i, x+d, *edges))
    u0, v0, u1, v1 = bounds(all_points)
    result = {
        "件数":sum(a.rows),
        "摆放宽深_cm":[round(max(footprints)-min(footprints), 2), round(depth, 2)],
        "各排单件投影_从近到远":projections,
        "画面留边百分比_左上右下":[pct(v) for v in (u0, v0, 1-u1, 1-v1)],
        "外接框可能裁切":min(u0, v0, 1-u1, 1-v1) < -1e-8,
        "前壁可能被挡_前排号后排号实际间距建议间距cm":sorted(set(risks)),
    }
    if a.surface:
        result["居中台面余量cm_左前右后"] = [round(v,2) for v in
            (a.surface[0]/2 + min(footprints), (a.surface[1]-depth)/2,
             a.surface[0]/2 - max(footprints), (a.surface[1]-depth)/2)]
    if a.background:
        x, z = a.background
        v = project(x, 0., z)[1]
        result["背景中线点距画顶百分比"] = pct(v)
        result["背景点纵向入画_未计遮挡"] = 0 <= v <= 1
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="预估单机位、同高横排商品的摆放和取景。长度用厘米，角度用度。")
    p.add_argument("--item", nargs=3, type=finite, required=True, metavar=("WIDTH","DEPTH","HEIGHT"))
    p.add_argument("--rows", nargs="+", type=int, required=True, help="每排件数，从近到远")
    p.add_argument("--gaps", nargs=2, type=finite, required=True, metavar=("SIDE","ROW"))
    p.add_argument("--camera", nargs=3, type=finite, required=True, metavar=("HEIGHT","DISTANCE","DOWN"))
    p.add_argument("--vfov", type=finite, required=True, help="最终画幅的垂直视场角")
    p.add_argument("--frame", nargs=2, type=int, default=[950,1188], metavar=("WIDTH","HEIGHT"))
    p.add_argument("--offsets", nargs="+", type=finite, help="每排中心的横向偏移，向右为正")
    p.add_argument("--surface", nargs=2, type=finite, metavar=("WIDTH","DEPTH"))
    p.add_argument("--background", nargs=2, type=finite, metavar=("DISTANCE","HEIGHT"))
    args = p.parse_args()
    try:
        print(json.dumps(plan(args), ensure_ascii=False))
    except ValueError as e:
        p.error(str(e))
