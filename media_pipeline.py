"""Free voice generation and dialogue-timed video assembly.

Voice audio uses the already-declared edge-tts package (internet required).
The video renderer uses the FFmpeg binary bundled by imageio-ffmpeg.
Anime artwork is supplied as scene images; this module never pretends text
prompts are generated artwork.
"""
import asyncio
import json
import shutil
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

OUTPUT = Path("output")
IMAGE_DIR = Path("images")
AUDIO_DIR = OUTPUT / "audio"

DEFAULT_VOICES = {
    "Hero": "en-US-GuyNeural",
    "Visitor": "en-US-JennyNeural",
    "Narrator": "en-US-AriaNeural",
}


def _run(command):
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-3000:] or "FFmpeg command failed.")
    return result


async def _synthesize(text, voice, destination):
    await edge_tts.Communicate(text=text, voice=voice).save(str(destination))


def generate_voice_track(story, voices=None):
    """Create one audio file per scene and a combined narration track."""
    voices = {**DEFAULT_VOICES, **(voices or {})}
    OUTPUT.mkdir(exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    scene_audio = []

    async def build():
        for scene in story.get("scenes", []):
            number = int(scene["scene_number"])
            parts = []
            for index, line in enumerate(scene.get("dialogue", [])):
                text = (line.get("text") or "").strip()
                if not text:
                    continue
                speaker = line.get("character", "Hero")
                voice = voices.get(speaker, voices["Hero"])
                target = AUDIO_DIR / f"scene_{number:03d}_line_{index:02d}.mp3"
                await _synthesize(text, voice, target)
                parts.append(target)
            narration = (scene.get("narration") or "").strip()
            if narration:
                target = AUDIO_DIR / f"scene_{number:03d}_narration.mp3"
                await _synthesize(narration, voices["Narrator"], target)
                parts.append(target)
            if parts:
                listing = AUDIO_DIR / f"scene_{number:03d}_list.txt"
                listing.write_text(
                    "".join(f"file '{p.resolve().as_posix()}'\n" for p in parts),
                    encoding="utf-8",
                )
                combined = AUDIO_DIR / f"scene_{number:03d}.mp3"
                _run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i",
                      str(listing), "-c", "copy", str(combined)])
                scene_audio.append((number, combined))

    asyncio.run(build())
    if not scene_audio:
        raise ValueError("The story has no dialogue or narration to speak.")

    master_list = AUDIO_DIR / "all_scenes.txt"
    master_list.write_text(
        "".join(f"file '{p.resolve().as_posix()}'\n" for _, p in scene_audio),
        encoding="utf-8",
    )
    master = OUTPUT / "voice_track.mp3"
    _run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i",
          str(master_list), "-c", "copy", str(master)])
    return master


def render_video(story, image_dir=IMAGE_DIR, music_path=None):
    """Render scene images for exactly the duration of their spoken audio."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    image_dir = Path(image_dir)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    entries = []
    for scene in story.get("scenes", []):
        number = int(scene["scene_number"])
        image = next((image_dir / f"scene_{number:03d}{ext}"
                      for ext in (".png", ".jpg", ".jpeg")
                      if (image_dir / f"scene_{number:03d}{ext}").exists()), None)
        audio = AUDIO_DIR / f"scene_{number:03d}.mp3"
        if image is None:
            raise FileNotFoundError(
                f"Missing artwork for scene {number}. Add images/scene_{number:03d}.png "
                "(or .jpg/.jpeg) and render again."
            )
        if not audio.exists():
            continue
        probe = _run([ffmpeg, "-i", str(audio), "-f", "null", "-"])
        # FFmpeg reports duration on stderr; use ffprobe from the same bundled build.
        duration = _audio_duration(ffmpeg, audio)
        entries.append((image.resolve(), duration))
    if not entries:
        raise ValueError("Generate voice audio before rendering the video.")

    concat_file = OUTPUT / "video_images.txt"
    lines = []
    for image, duration in entries:
        safe = str(image).replace("'", "'\\''")
        lines.extend([f"file '{safe}'", f"duration {duration:.3f}"])
    lines.append(f"file '{str(entries[-1][0])}'")
    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    silent_video = OUTPUT / "silent_video.mp4"
    _run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
          "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,"
                 "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
          "-r", "24", "-vsync", "vfr", "-an", "-c:v", "libx264",
          "-preset", "medium", str(silent_video)])

    voice = OUTPUT / "voice_track.mp3"
    final = OUTPUT / "peaceful_manga_video.mp4"
    command = [ffmpeg, "-y", "-i", str(silent_video), "-i", str(voice)]
    if music_path:
        command += ["-stream_loop", "-1", "-i", str(music_path),
                    "-filter_complex",
                    "[1:a]volume=1.0[voice];[2:a]volume=0.12[music];"
                    "[voice][music]amix=inputs=2:duration=first[aout]",
                    "-map", "0:v", "-map", "[aout]"]
    else:
        command += ["-map", "0:v", "-map", "1:a"]
    command += ["-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags",
                "+faststart", str(final)]
    _run(command)
    return final


def _audio_duration(ffmpeg, path):
    # imageio-ffmpeg ships ffmpeg; its -i diagnostic contains the media duration.
    result = subprocess.run([ffmpeg, "-i", str(path), "-f", "null", "-"],
                            capture_output=True, text=True)
    import re
    match = re.search(r"Duration: (\\d+):(\\d+):(\\d+(?:\\.\\d+)?)",
                      result.stderr)
    if not match:
        raise RuntimeError(f"Could not read audio duration for {path.name}.")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
