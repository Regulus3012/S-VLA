"""Chạy trên MÁY GPU. Nhận lệnh từ laptop để nạp đúng checkpoint vào PolicyServer.
    uv run python gpu/control_server.py        # cổng mặc định 5599

Endpoint:
  POST /load   {checkpoint, embodiment_tag, port}  -> kill server cũ, chạy run_gr00t_server.py mới
  GET  /health?port=...                            -> {ready: bool}
"""
import os
import socket
import subprocess
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

ISAAC_GROOT_DIR = os.environ.get("ISAAC_GROOT_DIR", ".")  # repo Isaac-GR00T
CONTROL_PORT = int(os.environ.get("GPU_CONTROL_PORT", "5599"))
DEVICE = os.environ.get("GR00T_DEVICE", "cuda:0")

app = FastAPI()
_proc: subprocess.Popen | None = None
_active = {"checkpoint": None, "port": None}


class LoadReq(BaseModel):
    checkpoint: str
    embodiment_tag: str
    port: int


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(("127.0.0.1", port)) == 0


@app.post("/load")
def load(req: LoadReq):
    global _proc, _active
    if _proc and _proc.poll() is None:
        _proc.terminate()
        try:
            _proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            _proc.kill()
    cmd = [
        "uv", "run", "python", "gr00t/eval/run_gr00t_server.py",
        "--model-path", req.checkpoint,
        "--embodiment-tag", req.embodiment_tag,
        "--device", DEVICE,
        "--port", str(req.port),
    ]
    print("[control] launch:", " ".join(cmd))
    _proc = subprocess.Popen(cmd, cwd=ISAAC_GROOT_DIR)
    _active = {"checkpoint": req.checkpoint, "port": req.port}
    return {"ok": True}


@app.get("/health")
def health(port: int):
    ready = _proc is not None and _proc.poll() is None and _port_open(port)
    return {"ready": ready, "active": _active}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=CONTROL_PORT)