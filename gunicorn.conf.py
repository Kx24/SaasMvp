"""#OPS-07: gunicorn lo carga solo desde la raíz (Procfile/render.yaml sin tocar)."""
import os

worker_class = 'gthread'
workers = int(os.environ.get('WEB_CONCURRENCY', 1))
threads = int(os.environ.get('GUNICORN_THREADS', 4))
timeout = 60
