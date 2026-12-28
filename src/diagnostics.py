from pathlib import Path
from datetime import datetime
from os import getpid, fsync


def create_log_directory(result_path):
    directory = Path(__file__).resolve().parent.parent / "logs" / result_path.stem
    directory.mkdir(parents=True, exist_ok=False)
    return directory


def log_event(path, message):
    timestamp = datetime.now().isoformat(timespec="milliseconds")

    with open(path, "a", encoding="utf-8") as file:
        file.write(f"{timestamp} PID={getpid()} {message}\n")
        file.flush()
        fsync(file.fileno())