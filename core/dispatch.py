"""Gọi launch_inference.py với canonical_prompt của skill đã match."""
import subprocess

import config

_current_proc: subprocess.Popen | None = None


def launch(skill: dict) -> subprocess.Popen:
    """Khởi động inference cho skill. Dừng tiến trình inference cũ (nếu có) trước."""
    global _current_proc
    stop()

    cmd = [
        "python", config.LAUNCH_INFERENCE,
        "--policy-host", config.GPU_HOST,
        "--policy-port", str(skill["policy_port"]),
        "--camera-host", config.CAMERA_HOST,
        "--prompt", skill["canonical_prompt"],   # ← chuỗi tiếng Anh đã đăng ký
    ]
    print(f"[dispatch] {' '.join(cmd)}")
    _current_proc = subprocess.Popen(cmd, cwd=config.GR00T_WBC_DIR)
    return _current_proc


def stop():
    global _current_proc
    if _current_proc and _current_proc.poll() is None:
        _current_proc.terminate()
        try:
            _current_proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            _current_proc.kill()
    _current_proc = None