"""Vercel entrypoint: exposes the FastAPI app as a serverless function.

Vercel routes /api/* here (see vercel.json); the static React build in
frontend/dist is served by Vercel's CDN directly.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from server import app  # noqa: E402,F401
