"""使用同一输入和同一网格进行可复现的采样实验。"""
import sys
import numpy as np
from PIL import Image

from pipeline import DEFAULTS, STEPS, Session, kit

sys.path.insert(0, str(kit.ROOT / "tests"))
from forge_pixel_fixtures import fake_picture, toy_sprite


def compare() -> None:
    """对合成图做严格 RGBA 比较，真实素材只报告观测值。"""
    truth = toy_sprite()
    rows = []
    for name, base, spread, soft in [("规整", 12, 0, False), ("软边", 12, 0, True), ("不等宽", 12, 1, True)]:
        img = fake_picture(truth, base, spread, soften=soft)
        lab = Session(np.array(Image.fromarray(img).convert("RGBA")))
        cfg = dict(DEFAULTS, 检测="固定", 周期=base)
        lab.run(3, cfg)
        grid = lab.states[3]
        for axis, length in zip(grid["cuts"], img.shape[1::-1]):
            assert axis == np.linspace(0, length, round(length/base)+1).round().astype(int).tolist()
        for method in STEPS[4][1]["采样"]:
            assert lab.run(4, dict(cfg, 采样=method)) == [4]
            assert lab.states[3] is grid
            result = lab.states[4]["image"]
            score = str(np.any(result != truth, axis=2).sum()) if result.shape == truth.shape else "尺寸不同"
            rows.append(f"| {name} | {method} | {result.shape[1]}×{result.shape[0]} | {score} |")
            if method == "Forge" and not spread:
                assert score == "0"
        for detector in ("Forge", "FFT", "自相关", "auto", "runs", "elastic", "lattice", "tiled", "native"):
            lab.run(3, dict(DEFAULTS, 检测=detector))
        for key, value in [("背景", "泛洪"), ("清理", "形态学"), ("量化", "合并"), ("量化", "OKLab"),
                           ("布网", "Lattice"), ("轮廓", "drawn"), ("比例", "blocks")]:
            lab.run(8, dict(DEFAULTS, **{key:value}))
        assert lab.run(8, dict(DEFAULTS, 比例="blocks", 色数=8)) == [7, 8]
        assert lab.run(8, dict(DEFAULTS, 比例="blocks", 色数=8)) == []
        assert len(lab.states) == len(STEPS)
    print("## 固定网格采样\n\n| 输入 | 采样 | 输出 | 不同像素数 / 384 |\n|---|---|---|---:|")
    print("\n".join(rows))
    print("\n## Ranger 实图\n\n| 检测 | 采样 | 格宽高 | 成品 | 可见色数 | 阶段合计 ms |\n|---|---|---|---|---:|---:|")
    src = np.array(Image.open(kit.ROOT / "ranger/source.png").convert("RGBA"))
    for mode, sampler in [("Forge", "Forge"), ("auto", "Forge"), ("auto", "detail"), ("auto", "two-stage")]:
        lab = Session(src)
        lab.run(8, dict(DEFAULTS, 检测=mode, 采样=sampler))
        out = lab.states[-1]["image"]
        cells = lab.states[3]["info"]["格宽高"]
        total = sum(s["ms"] for s in lab.states)
        print(f"| {mode} | {sampler} | {cells} | {out.shape[1]}×{out.shape[0]} | "
              f"{lab.states[7]['info']['可见颜色']} | {total:.1f} |")


if __name__ == "__main__":
    compare()
