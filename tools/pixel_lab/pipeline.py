"""单图分阶段实验。只缓存当前输入及未失效的中间结果。"""
import sys
from time import perf_counter
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

import kit

sys.path.insert(0, str(kit.ROOT / "skills/generate2dsprite/scripts"))
import pixel_look as look

pg = look.pg
STEPS = [
    ("原图", {}),
    ("背景分离", {"背景": ["自动", "色键", "泛洪", "保留"], "容差": 70}),
    ("边缘分析", {}),
    ("网格定位", {"检测": ["Forge", "FFT", "自相关", "固定", "auto", "native", "runs", "tiled", "elastic", "lattice"],
              "布网": ["自动", "Walk", "Lattice"], "周期": 12, "检测色数": 32}),
    ("像素采样", {"采样": ["Forge", "two-stage", "detail", "majority", "median", "dominant", "mode", "qvote"]}),
    ("边缘清理", {"清理": ["Forge", "形态学", "跳过"]}),
    ("轮廓修复", {"轮廓": ["rule", "drawn"]}),
    ("颜色压缩", {"量化": ["Forge", "合并", "OKLab", "跳过"], "色数": 48}),
    ("比例修正", {"比例": ["picture", "blocks"]}),
]
DEFAULTS = {k: v[0] if isinstance(v, list) else v for _, opts in STEPS for k, v in opts.items()}
LIMITS = {"容差": (0, 255), "周期": (1, 1024), "色数": (2, 256), "检测色数": (2, 256)}


def background(state: dict, cfg: dict) -> dict:
    """透明图默认使用原始透明度，实色图使用边缘色键。"""
    src = state["image"]
    key = pg.measure_key(src)
    mode = cfg["背景"]
    if mode == "自动":
        mode = "保留" if src[..., 3].min() == 0 else "色键"
    out = src.copy()
    if mode == "色键":
        out[np.linalg.norm(src[..., :3] - key, axis=2) < cfg["容差"], 3] = 0
    elif mode == "泛洪":
        mask, _ = kit.run(src, 256, "--bg-remove", "--bg-tolerance", str(cfg["容差"]), mode="POST")
        out[..., 3] = mask[..., 3]
    y, x = np.nonzero(out[..., 3])
    if not x.size:
        raise ValueError("未找到前景，请调整背景模式或容差")
    return dict(image=out, key=key, box=(x.min(), x.max()+1, y.min(), y.max()+1),
                info={"方式": mode, "背景 RGB": key.tolist(), "前景像素": int(x.size)})


def edges(state: dict, cfg: dict) -> dict:
    """显示横纵方向边缘强度，保存两种周期估计。"""
    x, r, y, b = state["box"]
    a = state["image"][..., :3].astype(np.float32)
    px, py = pg.edge_profile(a, 1, y, b), pg.edge_profile(a, 0, x, r)
    sx, sy = slice(max(0, x-2), r+2), slice(max(0, y-2), b+2)
    fft = pg.find_cells(pg.change_profile(a, 1, y, b)[sx], pg.change_profile(a, 0, x, r)[sy])
    spans = (px[sx], py[sy])
    ac = [float(pg.find_period(p)[0]) for p in spans]
    coarse = [float(pg.find_period_coarse(p)) for p in spans]
    heat = np.zeros_like(a)
    heat[:, 1:, 1] = px * (255 / max(1, px.max()))
    heat[1:, :, 0] = py[:, None] * (255 / max(1, py.max()))
    return dict(image=heat.astype(np.uint8), source=state["image"], profiles=(px, py), fft=fft, ac=ac, coarse=coarse,
                info={"绿色": "列边缘", "红色": "行边缘", **fft, "自相关": np.round(ac, 3).tolist()})


def forge_grid(state: dict, cfg: dict) -> tuple:
    """在原函数进入采样前截取浮点边界，退出后立即恢复。服务串行执行。"""
    fft, mode = state["fft"], cfg["检测"]
    if mode == "Forge":
        mode = "FFT" if min(fft["cell"]) > 0 and min(fft["strength"]) >= pg.FFT_SURE else "自相关"
    period = fft["cell"] if mode == "FFT" else state["ac"]
    if min(period) <= 0:
        raise ValueError("未检测到网格，请尝试固定周期或 native")
    method = cfg["布网"]
    if method == "自动":
        method = "Walk" if min(period) >= pg.WALK_MIN else "Lattice"
    src = state["source"]
    args = (src[..., :3].astype(np.float32), src[..., 3] == 0)
    with patch.object(pg, "_sample_cells", return_value=(None, None, None)) as capture:
        if method == "Walk":
            if mode == "自相关":
                period = [c or p for c, p in zip(state["coarse"], period)]
            data = pg._walk_cells(*args, *state["profiles"], *period, state["box"])
        else:
            data = pg._lattice_cells(*args, *period, state["box"])
    if data is None:
        raise ValueError("切线不足，请切换布网方式")
    return capture.call_args.args[2:], data["cell"], {"检测": mode, "布网": method}


def grid(state: dict, cfg: dict) -> dict:
    """绘制真实采样边界，局部校正时在校正图上绘制。"""
    src, mode = state["source"], cfg["检测"]
    cuts, bounds = (), ()
    if mode in ("Forge", "FFT", "自相关"):
        bounds, cell, info = forge_grid(state, cfg)
        rows, cols = bounds[0].shape
    else:
        opts = ("--pixel-size", str(cfg["周期"])) if mode == "固定" else ("--detect", mode)
        src, meta, cuts = kit.run(src, cfg["检测色数"], *opts, mode="GRID")
        cols, rows = (len(axis)-1 for axis in cuts)
        cell = [src.shape[1]/cols, src.shape[0]/rows]
        info = {"检测": next(c["detector"] for c in meta["candidates"] if c["selected"]),
                "候选": meta["candidates"]}
    overlay = Image.fromarray(src)
    draw = ImageDraw.Draw(overlay)
    if cuts:
        for x in cuts[0]:
            draw.line((x, 0, x, overlay.height), "#5bf6d1")
        for y in cuts[1]:
            draw.line((0, y, overlay.width, y), "#5bf6d1")
    else:
        for l, r, t, b in zip(*(v.flat for v in bounds)):
            draw.rectangle((l, t, r, b), outline="#5bf6d1")
    return dict(image=np.array(overlay), source=src, cuts=cuts, bounds=bounds, cell=cell,
                info={"列 × 行": f"{cols} × {rows}", "格宽高": np.round(cell, 3).tolist(), **info})


def sample(state: dict, cfg: dict) -> dict:
    """两个引擎共用同一张源图，采样后统一裁剪透明边距。"""
    src, cuts, method = state["source"], state["cuts"], cfg["采样"]
    info = {"采样": method}
    if not cuts and method != "Forge":
        raise ValueError("Rust 采样需要全局切线，请将检测设为固定或 Pixel Game Kit 的检测器")
    if method != "Forge":
        out, _ = kit.run(src, 32, "--resample", method, mode="SAMPLE", cuts=cuts)
    elif cuts and len(cuts[0]) == src.shape[1]+1 and len(cuts[1]) == src.shape[0]+1:
        out = src.copy()
        info["采样"] = "原生尺寸直通"
    else:
        bounds = state["bounds"]
        if cuts:
            x, y = map(np.array, cuts)
            l, t = np.meshgrid(x[:-1], y[:-1])
            r, b = np.meshgrid(x[1:], y[1:])
            bounds = l, r, t, b
        rgb, alpha, purity = pg._sample_cells(src[..., :3].astype(np.float32), src[..., 3] == 0, *bounds)
        out = np.dstack((rgb, alpha))
        if alpha.any():
            info["纯度"] = round(float(purity[alpha > 0].mean()), 4)
    if not out[..., 3].any():
        raise ValueError("采样结果为空")
    out[out[..., 3] == 0] = 0
    return dict(image=pg.crop_to_figure(out), info=info)


def clean(state: dict, cfg: dict) -> dict:
    """清理色键边缘或使用 PGK 形态学处理。"""
    out = state["image"].copy()
    mode = cfg["清理"]
    if mode == "Forge":
        look.clean_edge(out, state["key"], cfg["轮廓"])
    elif mode == "形态学":
        out, _ = kit.run(out, 256, "--morph", mode="POST")
    if not out[..., 3].any():
        raise ValueError("清理后为空，请跳过清理")
    return dict(image=pg.crop_to_figure(out), info={"清理": mode})


def outline(state: dict, cfg: dict) -> dict:
    """保留轮廓颜色供后续步骤使用。"""
    out, report = look.close_outline(state["image"].copy(), None, cfg["轮廓"])
    return dict(image=out, line=report["line"], info=report)


def palette(state: dict, cfg: dict) -> dict:
    """比较角色调色、最近色合并与 PGK 原生尺寸量化。"""
    out, mode, count = state["image"].copy(), cfg["量化"], cfg["色数"]
    if mode == "Forge":
        look.finish_colours(out, count, state["line"])
    elif mode == "合并":
        op = out[..., 3] > 0
        colors, idx = pg.merge_palette(out[op, :3], count)
        out[op, :3] = colors[idx]
    elif mode == "OKLab":
        out, _ = kit.run(out, count, mode="QUANTIZE")
    return dict(image=out, info={"量化": mode, "可见颜色": len(pg.palette_of(out))})


def shape(state: dict, cfg: dict) -> dict:
    """按实测格宽高修正角色。"""
    out, report = look.keep_proportions(state["image"], state["cell"], cfg["比例"], state["line"])
    return dict(image=out, info=report)


class Session:
    """保存单张图片的阶段快照，参数变化后从最早受影响的步骤重算。"""

    def __init__(self, src: np.ndarray) -> None:
        self.states = [dict(image=src, info={}, ms=0)]
        self.cfg = DEFAULTS.copy()

    def run(self, end: int, cfg: dict) -> list:
        """执行到目标阶段，返回本次计算的阶段编号。"""
        done = []
        for i, fn in enumerate((background, edges, grid, sample, clean, outline, palette, shape), 1):
            keys = list(STEPS[i][1]) + (["轮廓"] if i == 5 else [])
            if any(cfg[k] != self.cfg[k] for k in keys):
                del self.states[i:]
            if i <= end and i >= len(self.states):
                start = perf_counter()
                prev = self.states[-1]
                result = fn(prev, cfg)
                self.states.append({**prev, **result, "ms": round((perf_counter()-start)*1000, 2)})
                done.append(i)
            self.cfg.update({k: cfg[k] for k in keys})
        return done
