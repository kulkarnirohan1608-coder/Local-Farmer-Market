"""Vercel serverless entry point for the Flask application."""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLASK_APP_DIR = os.path.join(PROJECT_ROOT, "flask_starter")
if FLASK_APP_DIR not in sys.path:
    sys.path.insert(0, FLASK_APP_DIR)

from lfmis_app import app  # noqa: E402

# Vercel's Python runtime discovers the WSGI application named `app`.
