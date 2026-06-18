from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.ai_service import chat_with_market_data


if __name__ == "__main__":
    result = chat_with_market_data(
        message="اختبر الاتصال وحلل أقوى 3 أسهم عندك باختصار",
        exchange="ALL",
    )
    print(result["answer"])
    print("used_ollama=", result["used_ollama"])
    if result.get("ollama_error"):
        print("ollama_error=", result["ollama_error"])
