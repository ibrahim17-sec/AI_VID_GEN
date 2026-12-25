from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from pipeline.utils import find_binary, is_image_file


def prep_media(
    src: Path,
    dst: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> Path:
    """Scale and center-crop any video or image cleanly to WxH without distortion."""
    ffmpeg = find_binary("ffmpeg")
    dst.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1"
    )
    if is_image_file(src):
        cmd = [
            ffmpeg,
            "-y",
            "-i",
            str(src),
            "-vf",
            vf,
            str(dst),
        ]
    else:
        cmd = [
            ffmpeg,
            "-y",
            "-i",
            str(src),
            "-vf",
            f"{vf},fps={fps}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            str(dst),
        ]
    subprocess.run(cmd, check=True)
    return dst


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale/crop media to 1080x1920.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()
    prep_media(args.input, args.output, args.width, args.height, args.fps)


if __name__ == "__main__":
    main()
