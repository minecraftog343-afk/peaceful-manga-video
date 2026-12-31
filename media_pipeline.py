"""Speech, optional sound effects, and dialogue-timed MP4 assembly."""
import asyncio
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

from ai_providers import elevenlabs_synthesize, generate_sound_effect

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


async def _edge_synthesize(text, voice, destination):
    await edge_tts.Communicate(text=text, voice=voice).save(str(destination))


def _concat_audio(ffmpeg, files, destination):
    listing = destination.with_suffix(".concat.txt")
    listing.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in files), encoding="utf-8")
    _run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(destination)])


def generate_voice_track(story, voices=None, provider="Edge TTS",
                         elevenlabs_api_key=None, generate_sfx=False):
    """Generate per-scene dialogue/narration audio, optionally ElevenLabs SFX."""
    voices = {**DEFAULT_VOICES, **(voices or {})}
    OUTPUT.mkdir(exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    scene_audio = []

    async def build_edge():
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
                await _edge_synthesize(text, voice, target)
                parts.append(target)
            narration = (scene.get("narration") or "").strip()
            if narration:
                target = AUDIO_DIR / f"scene_{number:03d}_narration.mp3"
                await _edge_synthesize(narration, voices["Narrator"], target)
                parts.append(target)
            if parts:
                scene_audio.append((number, parts))

    for scene in story.get("scenes", []):
        number = int(scene["scene_number"])
        if provider == "ElevenLabs":
            if not elevenlabs_api_key:
                raise ValueError("ElevenLabs API key is required for ElevenLabs voices.")
            parts = []
            for index, line in enumerate(scene.get("dialogue", [])):
                text = (line.get("text") or "").strip()
                if text:
                    speaker = line.get("character", "Hero")
                    target = AUDIO_DIR / f"scene_{number:03d}_line_{index:02d}.mp3"
                    elevenlabs_synthesize(text, voices.get(speaker), elevenlabs_api_key, target)
                    parts.append(target)
            narration = (scene.get("narration") or "").strip()
            if narration:
                target = AUDIO_DIR / f"scene_{number:03d}_narration.mp3"
                elevenlabs_synthesize(narration, voices.get("Narrator"), elevenlabs_api_key, target)
                parts.append(target)
            if parts:
                scene_audio.append((number, parts))
    if provider == "Edge TTS":
        asyncio.run(build_edge())

    if not scene_audio:
        raise ValueError("The story has no dialogue or narration to speak.")

    finalized = []
    for number, parts in scene_audio:
        spoken = AUDIO_DIR / f"scene_{number:03d}_speech.mp3"
        _concat_audio(ffmpeg, parts, spoken)
        if generate_sfx:
            prompt = next((s.get("sound_effect_prompt", "") for s in story["scenes"]
                           if int(s["scene_number"]) == number), "")
            if prompt.strip():
                effect = AUDIO_DIR / f"scene_{number:03d}_sfx.mp3"
                generate_sound_effect(prompt, elevenlabs_api_key, effect, duration=4)
                mixed = AUDIO_DIR / f"scene_{number:03d}.mp3"
                _run([ffmpeg, "-y", "-i", str(spoken), "-i", str(effect),
                      "-filter_complex", "[1:a]volume=0.22[sfx];[0:a][sfx]amix=inputs=2:duration=first[a]",
                      "-map", "[a]", "-c:a", "libmp3lame", str(mixed)])
            else:
                mixed = AUDIO_DIR / f"scene_{number:03d}.mp3"
                mixed.write_bytes(spoken.read_bytes())
        else:
            mixed = AUDIO_DIR / f"scene_{number:03d}.mp3"
            mixed.write_bytes(spoken.read_bytes())
        finalized.append(mixed)

    master = OUTPUT / "voice_track.mp3"
    _concat_audio(ffmpeg, finalized, master)
    return master


def render_video(story, image_dir=IMAGE_DIR, music_path=None):
    """Render each image for the exact duration of its corresponding scene audio."""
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
        if audio.exists() and image is None:
            raise FileNotFoundError(f"Missing image for scene {number}: images/scene_{number:03d}.png")
        if image is not None and audio.exists():
            entries.append((image.resolve(), audio, _audio_duration(ffmpeg, audio)))
    if not entries:
        raise ValueError("Generate scene voices and scene images before rendering.")

    concat_file = OUTPUT / "video_images.txt"
    lines = []
    for image, _, duration in entries:
        safe = str(image).replace("'", "'\\''")
        lines.extend([f"file '{safe}'", f"duration {duration:.3f}"])
    lines.append(f"file '{str(entries[-1][0])}'")
    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    silent_video = OUTPUT / "silent_video.mp4"
    _run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
          "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,"
                 "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.00015,1.06)':d=1:s=1920x1080:fps=24,format=yuv420p",
          "-r", "24", "-vsync", "vfr", "-an", "-c:v", "libx264",
          "-preset", "medium", str(silent_video)])

    voice_list = OUTPUT / "voice_for_video.txt"
    _concat_audio(ffmpeg, [a for _, a, _ in entries], OUTPUT / "voice_for_video.mp3")
    voice = OUTPUT / "voice_for_video.mp3"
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
    result = subprocess.run([ffmpeg, "-i", str(path), "-f", "null", "-"],
                            capture_output=True, text=True)
    import re
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", result.stderr)
    if not match:
        raise RuntimeError(f"Could not read audio duration for {path.name}.")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
