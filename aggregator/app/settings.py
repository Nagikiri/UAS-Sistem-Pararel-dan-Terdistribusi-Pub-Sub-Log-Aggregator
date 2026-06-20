import os

DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL    = os.environ.get("REDIS_URL", "redis://broker:6379")
STREAM_KEY   = os.environ.get("STREAM_KEY", "log_stream")
NUM_WORKERS  = int(os.environ.get("NUM_WORKERS", "4"))