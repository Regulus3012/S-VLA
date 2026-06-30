"""Central configuration. Sửa file này để đổi model / ngưỡng / địa chỉ GPU."""
import os
from pathlib import Path

# ---- Paths ----
BASE_DIR = Path(__file__).resolve().parent
REGISTRY_PATH = BASE_DIR / "registry.yaml"

# ---- Embedding (offline, đa ngữ) ----
EMBED_MODEL = os.environ.get("EMBED_MODEL", "Qwen/Qwen3-Embedding-0.6B")
RETRIEVE_K = 3                       # số ứng viên đưa cho LLM

# ---- LLM reasoning (Ollama, offline) ----
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:4b-instruct-2507-q4_K_M")
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
SELF_CONSISTENCY_N = 1               # >1: chạy adjudicate nhiều lần, đòi đa số mới execute

# ---- Cổng quyết định (khóa false positive) ----
TAU_HIGH = 0.75   # LLM confidence phải ≥ ngưỡng này mới được execute
TAU_LOW  = 0.72   # giữ lại để UI hiển thị, không còn dùng làm hard gate

# ---- GPU / robot ----
GPU_HOST = os.environ.get("GPU_HOST", "192.168.123.100")   # máy chạy PolicyServer
GPU_CONTROL_PORT = int(os.environ.get("GPU_CONTROL_PORT", "5599"))  # control_server.py
CAMERA_HOST = os.environ.get("CAMERA_HOST", "192.168.123.164")
POLICY_LOAD_TIMEOUT = 180            # giây chờ checkpoint nạp xong

# Đường dẫn launch_inference.py trên laptop (inference machine)
LAUNCH_INFERENCE = os.environ.get(
    "LAUNCH_INFERENCE",
    "gear_sonic/scripts/launch_inference.py",
)
GR00T_WBC_DIR = os.environ.get("GR00T_WBC_DIR", ".")  # cwd để chạy launch_inference

GRAPH_RECURSION_LIMIT = 50