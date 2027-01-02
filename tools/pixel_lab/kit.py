"""在忽略的构建目录中加入网格导出和独立采样入口。"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".forge"
BIN = CACHE / "target/release/pixel-game-kit"

HOOK = """
    if std::env::var_os("LAB_POST").is_some() {
        postprocess::run(rgba_img, &config).save("out.png")?;
        std::process::exit(0);
    }
    if std::env::var_os("LAB_QUANTIZE").is_some() {
        quantize::quantize(&rgba_img, &config)?.save("out.png")?;
        std::process::exit(0);
    }
    if std::env::var_os("LAB_SAMPLE").is_some() {
        let cuts = std::fs::read_to_string("cuts").unwrap();
        let mut axes = cuts.lines().map(|s| s.split_whitespace()
            .map(|v| v.parse::<usize>().unwrap()).collect::<Vec<_>>());
        let raw = resample::resample(&rgba_img, &axes.next().unwrap(), &axes.next().unwrap(), &config)?;
        raw.save("out.png")?;
        std::process::exit(0);
    }
"""
TRACE = """
    if std::env::var_os("LAB_GRID").is_some() {
        source.save("source.png")?;
        std::fs::write("grid.json", format!("[{:?},{:?}]", col_cuts, row_cuts)).unwrap();
        return Ok(ProcessedImage {
            output_bytes: Vec::new(), pixel_size: chosen.step,
            pixel_size_override: config.pixel_size_override.is_some(),
            output_width: col_cuts.len() as u32 - 1,
            output_height: row_cuts.len() as u32 - 1,
            selected_detector, candidates,
        });
    }
"""


def build() -> None:
    """按相邻项目锁文件编译，接口变化时停止。"""
    src = ROOT.parent / "pixel-game-kit"
    dst = CACHE / "kit"
    shutil.copytree(src / "src", dst / "src", dirs_exist_ok=True)
    for name in ("Cargo.toml", "Cargo.lock", "LICENSE"):
        shutil.copy2(src / name, dst)
    lib = dst / "src/lib.rs"
    code = lib.read_text()
    for marker, hook in (("    let analysis_img = quantize::quantize(&rgba_img, &config)?;", HOOK),
                         ("    let corrected_analysis;", TRACE)):
        if code.count(marker) != 1:
            raise RuntimeError("Pixel Game Kit 接口已变更，请核对调试入口")
        code = code.replace(marker, hook + marker)
    lib.write_text(code)
    cargo = shutil.which("cargo") or Path.home() / ".cargo/bin/cargo"
    subprocess.run([cargo, "build", "--locked", "--release", "--target-dir", CACHE / "target"], cwd=dst, check=True)


def run(pixels: np.ndarray, colors: int, *args: str, mode: str = "", cuts: tuple = ()) -> tuple:
    """调用调试版，返回图像和检测信息。"""
    if not BIN.exists():
        raise ValueError("请先运行 .venv/bin/python tools/pixel_lab/kit.py")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)
        Image.fromarray(pixels).save(path / "in.png")
        if cuts:
            (path / "cuts").write_text("\n".join(" ".join(map(str, axis)) for axis in cuts))
        env = dict(os.environ, RAYON_NUM_THREADS="4")
        if mode:
            env["LAB_" + mode] = "1"
        proc = subprocess.run([BIN, "in.png", "out.png", str(colors), "--json", *args],
                              cwd=path, env=env, capture_output=True, text=True, timeout=90)
        if proc.returncode:
            raise ValueError(proc.stderr[:500])
        if mode == "GRID":
            return (np.array(Image.open(path / "source.png")), json.loads(proc.stdout),
                    tuple(json.loads((path / "grid.json").read_text())))
        return np.array(Image.open(path / "out.png").convert("RGBA")), None


if __name__ == "__main__":
    build()
