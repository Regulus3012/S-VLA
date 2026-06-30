"""Điểm vào: mở giao diện Gradio text.

    python app.py        # mở UI tại http://127.0.0.1:7860
"""
import threading
from ui.gradio_app import launch, _CSS


def _warmup():
    """Gọi LLM + embedding 1 lần ngay khi khởi động để tránh cold-start lần đầu."""
    try:
        import requests as _req
        from rag_agent.tools import get_registry
        from rag_agent.nodes import llm
        from langchain_core.messages import HumanMessage, SystemMessage

        print("[warmup] loading embedding model + registry...")
        get_registry()  # build index embedding

        print("[warmup] warming up LLM (first call cold-start)...")
        llm.invoke([
            SystemMessage(content="Reply with valid JSON only."),
            HumanMessage(content='{"ping": true}'),
        ])
        print("[warmup] done — system ready.")
    except Exception as e:
        print(f"[warmup] warning: {e}")


if __name__ == "__main__":
    threading.Thread(target=_warmup, daemon=True).start()
    demo = launch()
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        show_error=True,
        css=_CSS,
    )
