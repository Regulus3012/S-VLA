"""Quản lý checkpoint đang nạp trên GPU. Mỗi lệnh = 1 checkpoint -> phải đổi khi cần.
Laptop điều khiển GPU qua control_server.py (HTTP) trong LAN, hoàn toàn offline.
"""
import time
import requests

import config


class PolicyManager:
    def __init__(self, host: str = config.GPU_HOST, ctrl_port: int = config.GPU_CONTROL_PORT):
        self.base = f"http://{host}:{ctrl_port}"
        self.active_checkpoint: str | None = None

    def ensure(self, skill: dict) -> None:
        """Đảm bảo PolicyServer đang chạy đúng checkpoint của skill. Lazy: trùng thì bỏ qua."""
        ckpt = skill["checkpoint"]
        if self.active_checkpoint == ckpt and self._healthy(skill["policy_port"]):
            return  # warm
        self._load(skill)
        self._wait_healthy(skill["policy_port"])
        self.active_checkpoint = ckpt

    def needs_switch(self, skill: dict) -> bool:
        return self.active_checkpoint != skill["checkpoint"]

    # ---- HTTP tới control_server trên GPU ----
    def _load(self, skill: dict):
        r = requests.post(
            f"{self.base}/load",
            json={
                "checkpoint": skill["checkpoint"],
                "embodiment_tag": skill["embodiment_tag"],
                "port": skill["policy_port"],
            },
            timeout=30,
        )
        r.raise_for_status()

    def _healthy(self, port: int) -> bool:
        try:
            r = requests.get(f"{self.base}/health", params={"port": port}, timeout=5)
            return r.ok and r.json().get("ready", False)
        except requests.RequestException:
            return False

    def _wait_healthy(self, port: int):
        deadline = time.time() + config.POLICY_LOAD_TIMEOUT
        while time.time() < deadline:
            if self._healthy(port):
                return
            time.sleep(2)
        raise TimeoutError(f"PolicyServer port {port} không sẵn sàng sau {config.POLICY_LOAD_TIMEOUT}s")