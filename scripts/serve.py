#!/usr/bin/env python3
"""Launch the AUREUM backend server (FastAPI + WebSocket + engine background task).

Run: .venv/bin/python3 scripts/serve.py
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import uvicorn

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

if __name__ == "__main__":
    uvicorn.run(
        "backend.api.server:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info",
    )
