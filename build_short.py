from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from pipeline.generate_audio import generate_scene_audio
from pipeline.prep_media import prep_media
from pipeline.utils import ROOT_DIR, is_image_file


def build_short(episode_path: Path, out_mp4: Path, engine: str = "edge") -> None:
    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    fps = int(episode.get("fps", 30))
    width = int(episode.get("width", 1080))
    height = int(episode.get("height", 1920))
    characters = episode.get("characters", {})

    build_dir = ROOT_DIR / "build"
    public_dir = ROOT_DIR / "remotion" / "public"
    media_out_dir = public_dir / "media"
    audio_out_dir = public_dir / "audio"
    sfx_out_dir = public_dir / "sfx"
    for d in (build_dir, media_out_dir, audio_out_dir, sfx_out_dir):
        d.mkdir(parents=True, exist_ok=True)

    manifest_scenes: list[dict[str, Any]] = []
    captions_export: dict[str, Any] = {}
    cursor_frame = 0

    for scene in episode["scenes"]:
        scene_id = scene["id"]
        char_id = scene.get("character", "narrator")
        char_cfg = characters.get(char_id, {})

        # 1. Audio + word-level captions
        print(f"[{scene_id}] Generating audio ({scene.get('audio_mode', 'tts')}, engine={engine})...")
        audio_path, tokens, duration_sec = generate_scene_audio(
            scene, char_cfg, audio_out_dir, engine=engine
        )
        duration_frames = max(15, int(math.ceil((duration_sec + 0.15) * fps)))
        start_ms = int(round((cursor_frame / fps) * 1000))
        end_ms = int(round(((cursor_frame + duration_frames) / fps) * 1000))

        # 2. Primary media prep
        src_clip = ROOT_DIR / scene["clip_path"]
        if not src_clip.exists():
            raise FileNotFoundError(f"Missing media file for {scene_id}: {src_clip}")
        is_img = is_image_file(src_clip)
        dst_name = f"{scene_id}{'.png' if is_img else '.mp4'}"
        dst_media = media_out_dir / dst_name
        print(f"[{scene_id}] Prepping media -> {width}x{height}...")
        prep_media(src_clip, dst_media, width=width, height=height, fps=fps)

        # 3. Optional secondary media for vs_split layout
        secondary_rel: str | None = None
        secondary_type: str | None = None
        if scene.get("layout") == "vs_split" and scene.get("secondary_clip_path"):
            sec_src = ROOT_DIR / scene["secondary_clip_path"]
            if sec_src.exists():
                sec_img = is_image_file(sec_src)
                sec_name = f"{scene_id}_sec{'.png' if sec_img else '.mp4'}"
                prep_media(sec_src, media_out_dir / sec_name, width=width, height=height, fps=fps)
                secondary_rel = f"media/{sec_name}"
                secondary_type = "image" if sec_img else "video"

        # 4. Optional SFX
        sfx_rel: str | None = None
        if scene.get("sfx"):
            sfx_src = ROOT_DIR / scene["sfx"]
            if sfx_src.exists():
                sfx_dst = sfx_out_dir / sfx_src.name
                shutil.copy2(sfx_src, sfx_dst)
                sfx_rel = f"sfx/{sfx_src.name}"

        manifest_scenes.append(
            {
                "id": scene_id,
                "mediaPath": f"media/{dst_name}",
                "mediaType": "image" if is_img else "video",
                "secondaryMediaPath": secondary_rel,
                "secondaryMediaType": secondary_type,
                "layout": scene.get("layout", "fullscreen"),
                "character": char_id,
                "characterColor": char_cfg.get("color", "#39E508"),
                "audioPath": f"audio/{audio_path.name}",
                "audioMode": scene.get("audio_mode", "tts"),
                "sfxPath": sfx_rel,
                "transition": scene.get("transition", "cut"),
                "durationInFrames": duration_frames,
                "startFrame": cursor_frame,
                "startMs": start_ms,
                "endMs": end_ms,
                "captions": tokens,
            }
        )
        captions_export[scene_id] = {
            "durationSec": duration_sec,
            "tokens": tokens,
        }
        cursor_frame += duration_frames

    # Optional background music
    music_rel: str | None = None
    music_vol = 0.12
    if episode.get("music") and episode["music"].get("path"):
        music_src = ROOT_DIR / episode["music"]["path"]
        music_vol = float(episode["music"].get("volume", 0.12))
        if music_src.exists():
            music_dst = audio_out_dir / music_src.name
            shutil.copy2(music_src, music_dst)
            music_rel = f"audio/{music_src.name}"

    manifest = {
        "title": episode.get("title", "Untitled Short"),
        "fps": fps,
        "width": width,
        "height": height,
        "totalDurationInFrames": cursor_frame,
        "musicPath": music_rel,
        "musicVolume": music_vol,
        "scenes": manifest_scenes,
    }

    manifest_path = build_dir / "manifest.json"
    captions_path = build_dir / "captions.json"
    props_path = build_dir / "remotion_props.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    captions_path.write_text(json.dumps(captions_export, indent=2), encoding="utf-8")
    props_path.write_text(json.dumps({"manifest": manifest}, indent=2), encoding="utf-8")

    # 5. Render via Remotion CLI
    out_mp4_abs = out_mp4.resolve()
    out_mp4_abs.parent.mkdir(parents=True, exist_ok=True)
    remotion_dir = ROOT_DIR / "remotion"
    npx_cmd = "npx.cmd" if sys.platform == "win32" else "npx"
    cmd = [
        npx_cmd,
        "remotion",
        "render",
        "ShortVideo",
        str(out_mp4_abs),
        f"--props={props_path.resolve()}",
        "--codec=h264",
    ]
    print(f"Rendering final video -> {out_mp4_abs}...")
    subprocess.run(cmd, cwd=remotion_dir, check=True)
    print(f"Done! Output saved to {out_mp4_abs}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a vertical 1080x1920 Short end-to-end.")
    parser.add_argument("--episode", required=True, type=Path, help="Path to episode JSON")
    parser.add_argument("--out", default=Path("output/final.mp4"), type=Path, help="Output MP4 path")
    parser.add_argument("--engine", choices=["edge", "kokoro"], default="edge")
    args = parser.parse_args()
    build_short(args.episode, args.out, engine=args.engine)


if __name__ == "__main__":
    main()
