from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
from pathlib import Path
from typing import Any

from pipeline.utils import find_binary, get_media_duration


def normalize_and_trim_audio(src: Path, dst: Path) -> Path:
    """Trim leading/trailing silence and normalize loudness to -14 LUFS."""
    ffmpeg = find_binary("ffmpeg")
    dst.parent.mkdir(parents=True, exist_ok=True)
    af = (
        "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,"
        "loudnorm=I=-14:TP=-1.5:LRA=11"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(src),
        "-af",
        af,
        "-ar",
        "44100",
        "-ac",
        "2",
        str(dst),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return dst


def transcribe_word_timestamps(audio_path: Path, model_size: str = "tiny.en") -> list[dict[str, Any]]:
    """Extract word-level timestamps using faster-whisper."""
    import numpy as np
    from faster_whisper import WhisperModel

    ffmpeg = find_binary("ffmpeg")
    raw_pcm = subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-i",
            str(audio_path),
            "-f",
            "s16le",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    audio_np = np.frombuffer(raw_pcm, dtype=np.int16).astype(np.float32) / 32768.0

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_np, word_timestamps=True)
    tokens: list[dict[str, Any]] = []
    for seg in segments:
        if not seg.words:
            continue
        for w in seg.words:
            word = w.word.strip()
            if not word:
                continue
            tokens.append(
                {
                    "text": word,
                    "startMs": int(round(w.start * 1000)),
                    "endMs": int(round(w.end * 1000)),
                }
            )
    return tokens


async def synthesize_edge_tts(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_mp3: Path,
    retries: int = 3,
) -> list[dict[str, Any]]:
    """Synthesize speech via edge-tts and collect word boundary timestamps."""
    import edge_tts

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    last_err: Exception | None = None

    for attempt in range(1, retries + 1):
        try:
            communicate = edge_tts.Communicate(
                text=text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary"
            )
            tokens: list[dict[str, Any]] = []
            with open(out_mp3, "wb") as f:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        start_ms = int(round(chunk["offset"] / 10_000))
                        dur_ms = int(round(chunk["duration"] / 10_000))
                        tokens.append(
                            {
                                "text": chunk["text"],
                                "startMs": start_ms,
                                "endMs": start_ms + max(80, dur_ms),
                            }
                        )
            return tokens
        except Exception as err:
            last_err = err
            if attempt < retries:
                await asyncio.sleep(1.5 * attempt)

    raise RuntimeError(f"edge-tts failed after {retries} attempts: {last_err}")


def generate_scene_audio(
    scene: dict[str, Any],
    character_cfg: dict[str, Any],
    out_dir: Path,
    engine: str = "edge",
) -> tuple[Path, list[dict[str, Any]], float]:
    """Generate/extract normalized audio and word-level captions for a single scene."""
    scene_id = scene["id"]
    raw_audio = out_dir / f"{scene_id}_raw.mp3"
    norm_audio = out_dir / f"{scene_id}.wav"
    audio_mode = scene.get("audio_mode", "tts")

    tokens: list[dict[str, Any]] = []
    if audio_mode == "clip_native":
        ffmpeg = find_binary("ffmpeg")
        subprocess.run(
            [ffmpeg, "-y", "-i", str(scene["clip_path"]), "-vn", str(raw_audio)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        normalize_and_trim_audio(raw_audio, norm_audio)
        tokens = transcribe_word_timestamps(norm_audio)
    elif engine == "kokoro":
        raise RuntimeError(
            "Kokoro backend requires espeak-ng and kokoro>=0.9.4 installed. "
            "Use --engine edge (default)."
        )
    else:
        voice = character_cfg.get("voice", "en-US-AndrewNeural")
        rate = character_cfg.get("rate", "+0%")
        pitch = character_cfg.get("pitch", "+0Hz")
        tokens = asyncio.run(
            synthesize_edge_tts(
                text=scene["dialogue"],
                voice=voice,
                rate=rate,
                pitch=pitch,
                out_mp3=raw_audio,
            )
        )
        normalize_and_trim_audio(raw_audio, norm_audio)
        if not tokens:
            # Fallback if edge-tts did not emit WordBoundary events
            tokens = transcribe_word_timestamps(norm_audio)

    duration = get_media_duration(norm_audio)
    if raw_audio.exists():
        raw_audio.unlink()
    return norm_audio, tokens, duration


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate audio and captions.json for an episode.")
    parser.add_argument("--episode", required=True, type=Path)
    parser.add_argument("--out-dir", default=Path("build/audio"), type=Path)
    parser.add_argument("--engine", choices=["edge", "kokoro"], default="edge")
    args = parser.parse_args()

    episode = json.loads(args.episode.read_text(encoding="utf-8"))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    characters = episode.get("characters", {})
    all_captions: dict[str, Any] = {}

    for scene in episode["scenes"]:
        char_id = scene.get("character", "narrator")
        char_cfg = characters.get(char_id, {})
        audio_path, tokens, duration = generate_scene_audio(
            scene, char_cfg, args.out_dir, engine=args.engine
        )
        all_captions[scene["id"]] = {
            "audio_path": str(audio_path),
            "duration_sec": duration,
            "tokens": tokens,
        }

    captions_file = args.out_dir.parent / "captions.json"
    captions_file.write_text(json.dumps(all_captions, indent=2), encoding="utf-8")
    print(f"Wrote {captions_file}")


if __name__ == "__main__":
    main()
