from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def find_binary(name: str) -> str:
    """Return executable path from PATH or workspace tools/ folder."""
    in_path = shutil.which(name)
    if in_path:
        return in_path
    exe_name = f"{name}.exe" if shutil.os.name == "nt" else name
    local = ROOT_DIR / "tools" / exe_name
    if local.exists():
        return str(local)
    raise FileNotFoundError(
        f"'{name}' not found on PATH or in {ROOT_DIR / 'tools'}."
    )


def get_media_duration(path: Path) -> float:
    """Return duration in seconds using ffprobe."""
    ffprobe = find_binary("ffprobe")
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    return float(data["format"]["duration"])


def is_image_file(path: Path) -> bool:
    return path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
