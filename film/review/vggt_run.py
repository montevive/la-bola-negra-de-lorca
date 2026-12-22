#!/usr/bin/env python
"""VGGT spatial-consistency check for a set of film frames of the same room.

Usage:
    CUDA_VISIBLE_DEVICES=1 python vggt_run.py <outdir> img1 img2 ... \\
        [--mark NAME:IMAGE_BASENAME:x,y ...] [--conf-pct 50] [--title TEXT]

    --mark  places a labeled 3D marker at a pixel (normalized 0..1 coords of
            the ORIGINAL image) so e.g. a character can be located in the plan
            from every frame he appears in. Marks for images not in the set are
            ignored. Example: --mark Lorenzo:P04-i.png:0.49,0.58

Outputs in <outdir>:
    plan.png         top-down view onto the floor plane (points by source image
                     + RGB), cameras with viewing direction and FOV wedge, marks
    cloud_rgb.ply    confidence-filtered point cloud, true colors
    cloud_src.ply    same points colored by source image
    report.json      cameras, consistency metrics, implausibility flags
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np
import torch
from PIL import Image

from vggt.models.vggt import VGGT
from vggt.utils.load_fn import load_and_preprocess_images
from vggt.utils.pose_enc import pose_encoding_to_extri_intri
from vggt.utils.geometry import unproject_depth_map_to_point_map

PALETTE = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd",
           "#8c564b", "#e377c2", "#17becf", "#bcbd22", "#7f7f7f"]


def hex2rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.uint8)


def write_ply(path, xyz, rgb):
    n = len(xyz)
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {n}\n"
              "property float x\nproperty float y\nproperty float z\n"
              "property uchar red\nproperty uchar green\nproperty uchar blue\n"
              "end_header\n")
    rec = np.empty(n, dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
                             ("r", "u1"), ("g", "u1"), ("b", "u1")])
    rec["x"], rec["y"], rec["z"] = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    rec["r"], rec["g"], rec["b"] = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    with open(path, "wb") as f:
        f.write(header.encode())
        f.write(rec.tobytes())


PATCH = 14


def mark_pixel(size, mark, W, H):
    """Pixel of a mark (0..1 of the original image) in the W x H input of the model.

    Every image fills the width, has a whole number of patches in height, and is
    centered: the taller ones lose rows at both ends, the shorter ones get a margin.
    """
    w, h = size
    rows = PATCH * round(W / PATCH * h / w)
    u = round(mark[0] * W)
    v = round(mark[1] * rows) + (H - rows) // 2
    return min(max(u, 0), W - 1), min(max(v, 0), H - 1)


def fit_floor(points, up0, rng):
    """Robust floor plane: RANSAC on the lowest points along up0."""
    h = points @ up0
    low = points[h < np.percentile(h, 15)]
    if len(low) < 100:
        return up0, np.percentile(h, 2)
    if len(low) > 20000:
        low = low[rng.choice(len(low), 20000, replace=False)]
    scale = np.percentile(h, 95) - np.percentile(h, 5) + 1e-9
    best, best_n = None, 0
    for _ in range(300):
        s = low[rng.choice(len(low), 3, replace=False)]
        n = np.cross(s[1] - s[0], s[2] - s[0])
        if np.linalg.norm(n) < 1e-12:
            continue
        n /= np.linalg.norm(n)
        if n @ up0 < 0:
            n = -n
        if n @ up0 < np.cos(np.radians(30)):
            continue
        d = np.abs((low - s[0]) @ n)
        inl = d < 0.01 * scale
        if inl.sum() > best_n:
            best_n, best = inl.sum(), inl
    if best is None or best_n < 0.2 * len(low):
        return up0, np.percentile(h, 2)
    pts = low[best]
    c = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - c)
    n = vt[2] / np.linalg.norm(vt[2])
    if n @ up0 < 0:
        n = -n
    return n, float(c @ n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("images", nargs="+")
    ap.add_argument("--mark", action="append", default=[])
    ap.add_argument("--conf-pct", type=float, default=50.0,
                    help="drop points below this percentile of depth confidence")
    ap.add_argument("--title", default=None)
    ap.add_argument("--cam-height-m", type=float, default=1.5,
                    help="assumed median camera height for the approx meter scale")
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    rng = np.random.default_rng(0)
    names = [os.path.splitext(os.path.basename(p))[0] for p in args.images]
    S = len(names)

    device = "cuda"
    dtype = torch.bfloat16 if torch.cuda.get_device_capability()[0] >= 8 else torch.float16
    t0 = time.time()
    model = VGGT.from_pretrained("facebook/VGGT-1B").to(device).eval()
    t_load = time.time() - t0

    images = load_and_preprocess_images(args.images).to(device)
    H, W = images.shape[-2:]
    torch.cuda.reset_peak_memory_stats()
    torch.cuda.synchronize()
    t1 = time.time()
    with torch.no_grad(), torch.cuda.amp.autocast(dtype=dtype):
        pred = model(images)
    torch.cuda.synchronize()
    t_inf = time.time() - t1
    peak_gb = torch.cuda.max_memory_allocated() / 1e9
    peak_reserved_gb = torch.cuda.max_memory_reserved() / 1e9

    extr, intr = pose_encoding_to_extri_intri(pred["pose_enc"], images.shape[-2:])
    extr = extr[0].float().cpu().numpy()            # S,3,4  cam_from_world (OpenCV)
    intr = intr[0].float().cpu().numpy()            # S,3,3
    depth = pred["depth"][0].float().cpu().numpy()  # S,H,W,1
    dconf = pred["depth_conf"][0].float().cpu().numpy()
    wpts_head = pred["world_points"][0].float().cpu().numpy()
    wconf = pred["world_points_conf"][0].float().cpu().numpy()
    rgb = (images.permute(0, 2, 3, 1).cpu().numpy() * 255).clip(0, 255).astype(np.uint8)
    wpts = unproject_depth_map_to_point_map(depth, extr, intr)  # S,H,W,3 (depth+camera branch)
    D = depth[..., 0]

    R = extr[:, :, :3]
    t = extr[:, :, 3]
    centers = np.einsum("sji,sj->si", R, -t)        # C = -R^T t
    fwd = R[:, 2, :]                                 # camera +z in world
    upc = -R[:, 1, :]                                # camera -y in world
    rightc = R[:, 0, :]

    thr = max(np.percentile(dconf, args.conf_pct), 1.0 + 1e-5)
    mask = (dconf >= thr) & (D > 0)
    scene_scale = float(np.median(D[mask]))

    # ---------- floor plane / plan basis ----------
    up0 = upc.mean(0)
    up0 /= np.linalg.norm(up0)
    allpts = wpts[mask]
    up, floor_h = fit_floor(allpts, up0, rng)
    e_fwd = fwd[0] - (fwd[0] @ up) * up
    e_fwd /= np.linalg.norm(e_fwd)
    e_right = np.cross(e_fwd, up)  # right-handed: x right, y forward on screen

    def plan(p):
        return np.stack([p @ e_right, p @ e_fwd], -1)

    def height(p):
        return p @ up - floor_h

    cam_h = height(centers)
    med_cam_h = float(np.median(cam_h))
    m_per_unit = args.cam_height_m / med_cam_h if med_cam_h > 1e-6 else None
    pts_h = height(allpts)
    ceil_h = float(np.percentile(pts_h, 99))

    # ---------- per-image metrics ----------
    per_image = []
    for i in range(S):
        m = mask[i]
        head_vs_depth = np.linalg.norm(wpts_head[i] - wpts[i], axis=-1)
        per_image.append({
            "median_depth_conf": float(np.median(dconf[i])),
            "median_points_conf": float(np.median(wconf[i])),
            "frac_pixels_kept": float(m.mean()),
            "head_vs_depth_rel_err": float(np.median(head_vs_depth[m]) / scene_scale) if m.any() else None,
        })

    # ---------- pairwise cross-view depth agreement ----------
    pair = {}
    agree_list, viol_list = [], []
    for i, j in itertools.permutations(range(S), 2):
        P = wpts[i][mask[i]]
        if len(P) == 0:
            continue
        if len(P) > 40000:
            P = P[rng.choice(len(P), 40000, replace=False)]
        pc = P @ R[j].T + t[j]
        z = pc[:, 2]
        ok = z > 1e-6
        u = intr[j, 0, 0] * pc[:, 0] / np.where(ok, z, 1) + intr[j, 0, 2]
        v = intr[j, 1, 1] * pc[:, 1] / np.where(ok, z, 1) + intr[j, 1, 2]
        ok &= (u >= 0) & (u < W - 1) & (v >= 0) & (v < H - 1)
        overlap = float(ok.mean())
        rec = {"overlap": overlap}
        if ok.sum() > 200:
            ui, vi = np.round(u[ok]).astype(int), np.round(v[ok]).astype(int)
            dj = D[j][vi, ui]
            cj = mask[j][vi, ui]
            zz = z[ok][cj]
            dj = dj[cj]
            if len(zz) > 200:
                rel = (zz - dj) / dj
                rec["agree_5pct"] = float((np.abs(rel) < 0.05).mean())
                rec["freespace_violation_10pct"] = float((rel < -0.10).mean())
                rec["median_abs_rel"] = float(np.median(np.abs(rel)))
                if overlap > 0.10:
                    agree_list.append(rec["agree_5pct"])
                    viol_list.append(rec["freespace_violation_10pct"])
        pair[f"{names[i]} -> {names[j]}"] = rec

    # ---------- camera plausibility ----------
    plan_pts = plan(allpts)
    lo, hi = np.percentile(plan_pts, 1, 0), np.percentile(plan_pts, 99, 0)
    ext = hi - lo
    cams = []
    for c in range(S):
        flags = []
        behind = []
        for j in range(S):
            if j == c:
                continue
            pc = R[j] @ centers[c] + t[j]
            if pc[2] <= 1e-6:
                continue
            u = intr[j, 0, 0] * pc[0] / pc[2] + intr[j, 0, 2]
            v = intr[j, 1, 1] * pc[1] / pc[2] + intr[j, 1, 2]
            if 0 <= u < W - 1 and 0 <= v < H - 1:
                ui, vi = int(round(u)), int(round(v))
                # median depth in a 9x9 window to avoid edge noise
                win = D[j][max(0, vi - 4):vi + 5, max(0, ui - 4):ui + 5]
                wm = mask[j][max(0, vi - 4):vi + 5, max(0, ui - 4):ui + 5]
                if wm.sum() >= 10:
                    dj = float(np.median(win[wm]))
                    if pc[2] > dj * 1.10:
                        behind.append({"seen_by": names[j], "cam_depth": float(pc[2]),
                                       "surface_depth": dj})
        if behind:
            flags.append("behind_surface_seen_by_" + "+".join(b["seen_by"] for b in behind))
        p2 = plan(centers[c][None])[0]
        out = (p2 < lo - 0.05 * ext) | (p2 > hi + 0.05 * ext)
        info = []
        if out[0]:
            flags.append("outside_side_walls_of_point_cloud")
        if out[1]:
            # normal for a wide shot taken from the open end of the set
            info.append("in_front_of_or_beyond_point_cloud_footprint")
        if cam_h[c] < 0:
            flags.append("below_floor")
        if cam_h[c] > ceil_h:
            flags.append("above_ceiling")
        fx = intr[c, 0, 0]
        cams.append({
            "name": names[c],
            "position_world": centers[c].round(4).tolist(),
            "viewing_dir_world": fwd[c].round(4).tolist(),
            "plan_xy": p2.round(4).tolist(),
            "plan_xy_approx_m": (p2 * m_per_unit).round(2).tolist() if m_per_unit else None,
            "height_above_floor": round(float(cam_h[c]), 4),
            "height_approx_m": round(float(cam_h[c] * m_per_unit), 2) if m_per_unit else None,
            "yaw_deg_in_plan": round(float(np.degrees(np.arctan2(fwd[c] @ e_right, fwd[c] @ e_fwd))), 1),
            "pitch_deg": round(float(np.degrees(np.arcsin(np.clip(fwd[c] @ up, -1, 1)))), 1),
            "hfov_deg": round(float(np.degrees(2 * np.arctan(W / 2 / fx))), 1),
            "behind_surface": behind,
            "flags": flags,
            "info": info,
            **per_image[c],
        })

    # ---------- marks ----------
    marks = []
    for spec in args.mark:
        try:
            label, img, xy = spec.split(":")
            xn, yn = [float(v) for v in xy.split(",")]
        except ValueError:
            print("bad --mark", spec, file=sys.stderr)
            continue
        idx = [k for k, p in enumerate(args.images) if os.path.basename(p) == img]
        if not idx:
            continue
        k = idx[0]
        u, v = mark_pixel(Image.open(args.images[k]).size, (xn, yn), W, H)
        # 11x11 window, foreground-biased (nearest 30% by depth) so a mark on a
        # person does not snap to the wall behind when it sits near a silhouette
        sl = (slice(max(0, v - 5), v + 6), slice(max(0, u - 5), u + 6))
        win = wpts[k][sl].reshape(-1, 3)
        dw = D[k][sl].reshape(-1)
        p = np.median(win[dw <= np.percentile(dw, 30)], 0)
        marks.append({"label": label, "image": names[k], "pixel": [u, v],
                      "world": p.round(4).tolist(), "plan_xy": plan(p[None])[0].round(4).tolist(),
                      "height_above_floor": round(float(height(p)), 4),
                      "conf": float(dconf[k][v, u])})
    mark_spread = {}
    for label in sorted({m["label"] for m in marks}):
        ps = np.array([m["plan_xy"] for m in marks if m["label"] == label])
        if len(ps) >= 2:
            dmax = max(np.linalg.norm(a - b) for a, b in itertools.combinations(ps, 2))
            mark_spread[label] = {
                "n": len(ps), "max_plan_dist": round(float(dmax), 4),
                "max_plan_dist_approx_m": round(float(dmax * m_per_unit), 2) if m_per_unit else None,
                "max_plan_dist_rel_room": round(float(dmax / np.linalg.norm(ext)), 3)}

    # ---------- point clouds ----------
    src_rgb = np.concatenate([np.repeat(hex2rgb(PALETTE[i % 10])[None], mask[i].sum(), 0) for i in range(S)])
    col = rgb[mask]
    write_ply(os.path.join(args.outdir, "cloud_rgb.ply"), allpts.astype(np.float32), col)
    write_ply(os.path.join(args.outdir, "cloud_src.ply"), allpts.astype(np.float32), src_rgb)

    # ---------- plan figure ----------
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    src_idx = np.concatenate([np.full(mask[i].sum(), i) for i in range(S)])
    # drop ceiling points so the floor plan is readable (keep below 90% of height range)
    keep = pts_h < np.percentile(pts_h, 92)
    sel = np.flatnonzero(keep)
    if len(sel) > 80000:
        sel = rng.choice(sel, 80000, replace=False)
    pp = plan_pts[sel]
    fig, axes = plt.subplots(1, 2, figsize=(18, 9))
    blo, bhi = np.percentile(pp, 0.5, 0), np.percentile(pp, 99.5, 0)
    blo = np.minimum(blo, plan(centers).min(0)) - 0.08 * ext
    bhi = np.maximum(bhi, plan(centers).max(0)) + 0.08 * ext
    arrow_len = 0.12 * float(np.linalg.norm(ext))
    for ax_i, ax in enumerate(axes):
        if ax_i == 0:
            ax.scatter(pp[:, 0], pp[:, 1], s=0.4, c=[PALETTE[k % 10] for k in src_idx[sel]],
                       alpha=0.35, linewidths=0, rasterized=True)
            ax.set_title("points coloured by source image")
        else:
            ax.scatter(pp[:, 0], pp[:, 1], s=0.4, c=col[sel] / 255.0, alpha=0.6,
                       linewidths=0, rasterized=True)
            ax.set_title("points in true colour")
        for c in range(S):
            x, y = plan(centers[c][None])[0]
            d = np.array([fwd[c] @ e_right, fwd[c] @ e_fwd])
            dn = d / (np.linalg.norm(d) + 1e-9)
            half = np.arctan(W / 2 / intr[c, 0, 0])
            for sgn in (-1, 1):
                a = np.arctan2(dn[0], dn[1]) + sgn * half
                ax.plot([x, x + 1.4 * arrow_len * np.sin(a)], [y, y + 1.4 * arrow_len * np.cos(a)],
                        color=PALETTE[c % 10], lw=0.8, ls="--", alpha=0.8)
            ax.annotate("", xy=(x + arrow_len * dn[0], y + arrow_len * dn[1]), xytext=(x, y),
                        arrowprops=dict(arrowstyle="-|>", color=PALETTE[c % 10], lw=2.2))
            ax.plot(x, y, marker="o", ms=10, mec="black", mfc=PALETTE[c % 10], zorder=5)
            lbl = names[c] + (" (!)" if cams[c]["flags"] else "")
            # stack labels of cameras that sit on top of each other
            near = sum(1 for q in range(c) if np.linalg.norm(plan(centers[q][None])[0] - [x, y]) < 0.04 * np.linalg.norm(ext))
            ax.text(x, y - 0.025 * ext[1] - near * 0.035 * ext[1], lbl, fontsize=9, ha="center", va="top", zorder=6,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=PALETTE[c % 10], alpha=0.85))
        mk = ["*", "P", "X", "D", "^", "s", "v"]
        mlabels = sorted({m["label"] for m in marks})
        for m in marks:
            k = names.index(m["image"])
            x, y = m["plan_xy"]
            ax.plot(x, y, marker=mk[mlabels.index(m["label"]) % len(mk)], ms=15, mfc=PALETTE[k % 10],
                    mec="black", mew=1.2, zorder=7)
            ax.text(x + 0.012 * ext[0], y + 0.012 * ext[1], f"{m['label']}", fontsize=8, zorder=8,
                    color="black", bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.7))
        ax.set_xlim(blo[0], bhi[0])
        ax.set_ylim(blo[1], bhi[1])
        ax.set_aspect("equal")
        ax.grid(alpha=0.2)
        ax.set_xlabel("plan x (VGGT units, camera-0 right)")
        ax.set_ylabel("plan y (VGGT units, camera-0 forward)")
    handles = [Line2D([0], [0], marker="o", color="w", mfc=PALETTE[i % 10], mec="black", ms=9,
                      label=names[i]) for i in range(S)]
    if marks:
        handles += [Line2D([0], [0], marker=mk[i % len(mk)], color="w", mfc="lightgrey", mec="black",
                           ms=11, label=f"mark: {l}") for i, l in enumerate(mlabels)]
    axes[0].legend(handles=handles, loc="best", fontsize=8, framealpha=0.85)
    score_txt = (f"mean cross-view depth agreement (|rel|<5%): {np.mean(agree_list):.2f}   "
                 f"mean free-space violation: {np.mean(viol_list):.2f}" if agree_list else "no overlapping pairs")
    sc = f"   ~1 unit = {m_per_unit:.2f} m (assumes cam height {args.cam_height_m} m)" if m_per_unit else ""
    fig.suptitle((args.title or os.path.basename(os.path.normpath(args.outdir))) +
                 f" - top-down plan (VGGT-1B)\n{score_txt}{sc}", fontsize=12)
    fig.tight_layout()
    fig.savefig(os.path.join(args.outdir, "plan.png"), dpi=110)

    report = {
        "images": args.images,
        "processed_size_hw": [int(H), int(W)],
        "timing_s": {"model_load": round(t_load, 2), "inference": round(t_inf, 2),
                     "total": round(time.time() - t0, 2)},
        "gpu_peak_allocated_gb": round(peak_gb, 2),
        "gpu_peak_reserved_gb": round(peak_reserved_gb, 2),
        "conf_threshold": float(thr),
        "scene_scale_median_depth": scene_scale,
        "approx_m_per_unit": m_per_unit,
        "approx_scale_assumption": f"median camera height above fitted floor = {args.cam_height_m} m",
        "floor_normal_world": up.round(4).tolist(),
        "plan_axes_world": {"x": e_right.round(4).tolist(), "y": e_fwd.round(4).tolist()},
        "room_footprint_plan_p1_p99": {"min": lo.round(4).tolist(), "max": hi.round(4).tolist()},
        "consistency": {
            "mean_cross_view_depth_agreement_5pct": float(np.mean(agree_list)) if agree_list else None,
            "mean_freespace_violation_10pct": float(np.mean(viol_list)) if viol_list else None,
            "n_overlapping_pairs": len(agree_list),
            "median_depth_conf_per_image": {names[i]: per_image[i]["median_depth_conf"] for i in range(S)},
            "head_vs_depth_rel_err_per_image": {names[i]: per_image[i]["head_vs_depth_rel_err"] for i in range(S)},
            "implausible_cameras": {c["name"]: c["flags"] for c in cams if c["flags"]},
            "mark_spread": mark_spread,
        },
        "cameras": cams,
        "marks": marks,
        "pairs": pair,
        "notes": ("World frame = first image's camera (OpenCV: x right, y down, z forward). "
                  "agreement: points of image i (depth+camera) reprojected into j, compared with j's depth; "
                  "free-space violation: point of i lies >10% in front of j's observed surface (should "
                  "have occluded it) - high values mean the views disagree about the room."),
    }
    with open(os.path.join(args.outdir, "report.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps({"timing": report["timing_s"], "gpu_gb": report["gpu_peak_allocated_gb"],
                      "consistency": report["consistency"]}, indent=1))


if __name__ == "__main__":
    main()
