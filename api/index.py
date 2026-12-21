import os, sys
ROOT = os.path.dirname(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.main import app  # FastAPI ASGI app

# Vercel Python runtime looks for `app` or `handler`
handler = app
