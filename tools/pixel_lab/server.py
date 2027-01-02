"""本地单用户像素工作台。"""
import base64
import io
import json
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import numpy as np
from PIL import Image

from pipeline import DEFAULTS, LIMITS, STEPS, Session, kit


def png(image: np.ndarray) -> str:
    """将快照编码为可下载的 PNG。"""
    buf = io.BytesIO()
    Image.fromarray(image).save(buf, "PNG", compress_level=1)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def validate(cfg: dict, end: int) -> None:
    """校验浏览器传入的选项。"""
    if type(end) != int or not 0 <= end < len(STEPS) or cfg.keys() != DEFAULTS.keys():
        raise ValueError("无效的阶段或配置")
    for _, opts in STEPS:
        for k, values in opts.items():
            v = cfg[k]
            if k in LIMITS:
                lo, hi = LIMITS[k]
                if type(v) not in (int, float) or not lo <= v <= hi or (k != "周期" and type(v) != int):
                    raise ValueError(f"{k} 范围为 {lo} 至 {hi}")
            elif v not in values:
                raise ValueError(f"{k} 选项不存在")


class Handler(BaseHTTPRequestHandler):
    """单用户会话，上传的图片只驻留内存和算法临时目录。"""

    def send(self, result: dict, status: int = 200) -> None:
        """发送计算结果。"""
        data = json.dumps(result, default=lambda v: v.tolist(), ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        """只提供工作台资源。"""
        if self.path == "/config":
            self.send(dict(steps=STEPS, defaults=DEFAULTS, limits=LIMITS, kit=kit.BIN.exists()))
            return
        files = {"/": ("index.html", "text/html"), "/lab.js": ("lab.js", "text/javascript"),
                 "/lab.css": ("lab.css", "text/css")}
        if self.path not in files:
            self.send_error(404)
            return
        name, kind = files[self.path]
        data = Path(__file__).with_name(name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        """加载样例、上传或者执行指定步骤。"""
        try:
            if self.headers.get("X-Pixel-Lab") != "1":
                raise ValueError("请使用本地工作台")
            size = int(self.headers.get("Content-Length", 0))
            if not 0 <= size <= 24*1024**2:
                raise ValueError("文件最大 24 MB")
            body = self.rfile.read(size)
            if self.path in ("/upload", "/demo"):
                src = kit.ROOT / "ranger/source.png" if self.path == "/demo" else io.BytesIO(body)
                with Image.open(src, formats=["PNG", "JPEG", "WEBP"]) as im:
                    if min(im.size) < 8 or im.width * im.height > 4096**2:
                        raise ValueError("短边至少 8 像素，最多 16777216 像素")
                    self.server.lab = Session(np.array(im.convert("RGBA")))
                done, i = [], 0
            elif self.path == "/run":
                req = json.loads(body)
                i, cfg = req["end"], req["cfg"]
                validate(cfg, i)
                done = self.server.lab.run(i, cfg)
            else:
                self.send_error(404)
                return
            states = self.server.lab.states
            cur = states[i]
            self.send(dict(image=png(cur["image"]), before=png(states[i-1]["image"]) if i else None,
                           info=cur["info"], done=done, times=[s["ms"] for s in states]))
        except Exception as exc:
            traceback.print_exc()
            self.send({"error": str(exc)}, 400)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8765), Handler)
    print("像素实验室 http://127.0.0.1:8765", flush=True)
    server.serve_forever()
