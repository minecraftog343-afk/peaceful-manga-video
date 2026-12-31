"""AI providers for Peaceful Manga AI Studio.

Gemini creates original scripts and scene artwork. ElevenLabs is an optional
higher-quality voice provider; Edge TTS remains the no-key fallback.
API keys are read from environment variables or passed in memory by Streamlit.
"""
import json
import os
import re
from pathlib import Path

import requests
from google import genai
from google.genai import types
from PIL import Image

OUTPUT = Path("output")
IMAGE_DIR = Path("images")
GEMINI_TEXT_MODEL = os.getenv("GEMINI_TEXT_MODEL", "gemini-2.5-flash")
GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
ELEVEN_MODEL = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")


def _gemini(key):
    key = key or os.getenv("GEMINI_API_KEY")
    if not key:
        raise ValueError("Gemini API key missing. Add GEMINI_API_KEY in app secrets.")
    return genai.Client(api_key=key)


def generate_ai_story(api_key, country="Random", genre="Random", language="English"):
    """Generate a complete structured 36-scene original story."""
    client = _gemini(api_key)
    prompt = """
Create an original, emotionally engaging anime/manga picture-story for a YouTube
audience. Country inspiration: COUNTRY_PLACEHOLDER. Genre: GENRE_PLACEHOLDER.
Language: LANGUAGE_PLACEHOLDER.
Make exactly 36 scenes, grouped into a coherent beginning, middle and ending.
Use consistent named characters and give every scene a visual prompt suitable
for cinematic 16:9 anime artwork. Each scene needs 1-3 short dialogue lines
with speaker names, optional narration, a sound_effect_prompt, and a clear
visual_description. Avoid copyrighted characters, franchises, plots, or styles
that imitate a living artist. Keep dialogue natural and concise. Make each scene
advance the story; do not repeat filler shots. The story should be suitable for
general audiences unless the genre itself calls for mild suspense/horror.

Return ONLY valid JSON with this schema:
{
"title":"...", "country":"...", "genre":"...", "language":"...",
"story_summary":"...", "main_character":"...", "supporting_character":"...",
"character_descriptions":{"Hero":"...", "Visitor":"..."},
"scenes":[{"scene_number":1,"chapter":"...","description":"...",
"visual_description":"...","image_prompt":"...","narration":"...",
"dialogue":[{"character":"Hero","text":"...","delivery":"..."}],
"sound_effect_prompt":"..."}]
}
Exactly 36 scenes. Dialogue speakers must match character names Hero, Visitor,
or Narrator. Return a JSON object only.
"""
    prompt = (prompt.replace("COUNTRY_PLACEHOLDER", str(country))
                    .replace("GENRE_PLACEHOLDER", str(genre))
                    .replace("LANGUAGE_PLACEHOLDER", str(language)))
    response = client.models.generate_content(
        model=GEMINI_TEXT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.9),
    )
    raw = response.text or ""
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise RuntimeError("Gemini did not return valid story JSON.")
    story = json.loads(match.group(0))
    scenes = story.get("scenes", [])
    if len(scenes) != 36:
        raise ValueError(f"AI returned {len(scenes)} scenes; exactly 36 are required. Generate again.")
    for i, scene in enumerate(scenes, 1):
        scene["scene_number"] = i
        scene.setdefault("dialogue", [])
        scene.setdefault("narration", "")
        scene.setdefault("sound_effect_prompt", "subtle cinematic ambience")
        scene.setdefault("image_prompt", scene.get("visual_description", scene.get("description", "")))
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
    return story


def generate_character_reference(story, api_key):
    """Create a single character reference sheet used to guide every scene."""
    client = _gemini(api_key)
    descriptions = story.get("character_descriptions", {})
    prompt = (
        "Create a polished anime character reference sheet on a plain neutral "
        "background. Show the two original characters full-body side by side, "
        "front three-quarter view, clear faces, consistent clothing and colors. "
        "No text, labels, logos or watermark. Character details: "
        + json.dumps(descriptions, ensure_ascii=False)
        + ". Art direction: detailed cinematic anime, attractive readable design."
    )
    response = client.models.generate_content(
        model=GEMINI_IMAGE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
    )
    for part in response.parts:
        if getattr(part, "inline_data", None):
            image = part.as_image()
            path = IMAGE_DIR / "character_reference.png"
            IMAGE_DIR.mkdir(exist_ok=True)
            image.save(path)
            return path
    raise RuntimeError("Gemini did not return a character reference image.")


def generate_scene_images(story, api_key, progress=None):
    """Generate all scene images and condition each on the shared character sheet."""
    client = _gemini(api_key)
    IMAGE_DIR.mkdir(exist_ok=True)
    ref_path = IMAGE_DIR / "character_reference.png"
    if not ref_path.exists():
        generate_character_reference(story, api_key)
    reference = Image.open(ref_path)
    scenes = story.get("scenes", [])
    for index, scene in enumerate(scenes, 1):
        target = IMAGE_DIR / f"scene_{index:03d}.png"
        if target.exists():
            if progress:
                progress(index, len(scenes), f"Scene {index}: already exists")
            continue
        prompt = (
            "Generate one finished 16:9 cinematic anime film frame, not a collage "
            "or storyboard. Preserve the exact character identities, faces, hair, "
            "body proportions, outfits and colors from the attached reference sheet. "
            "Scene details: " + str(scene.get("image_prompt") or scene.get("description"))
            + ". Beautiful detailed background, expressive acting, coherent lighting, "
            "professional composition. No captions, text, speech bubbles, logos or watermark."
        )
        response = client.models.generate_content(
            model=GEMINI_IMAGE_MODEL,
            contents=[prompt, reference],
            config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
        )
        saved = False
        for part in response.parts:
            if getattr(part, "inline_data", None):
                part.as_image().save(target)
                saved = True
                break
        if not saved:
            raise RuntimeError(f"Gemini returned no image for scene {index}.")
        if progress:
            progress(index, len(scenes), f"Generated scene {index}/{len(scenes)}")
    return len(scenes)


def elevenlabs_synthesize(text, voice_id, api_key, destination):
    """Generate one MP3 speech clip using the configured ElevenLabs voice ID."""
    if not api_key:
        raise ValueError("ElevenLabs API key missing.")
    if not voice_id:
        raise ValueError("Add an ElevenLabs voice ID for this character.")
    response = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        headers={"xi-api-key": api_key, "Content-Type": "application/json",
                 "Accept": "audio/mpeg"},
        json={"text": text, "model_id": ELEVEN_MODEL,
              "voice_settings": {"stability": 0.48, "similarity_boost": 0.78,
                                 "style": 0.35, "use_speaker_boost": True}},
        params={"output_format": "mp3_44100_128"},
        timeout=180,
    )
    if not response.ok:
        raise RuntimeError(f"ElevenLabs TTS error {response.status_code}: {response.text[:1000]}")
    Path(destination).write_bytes(response.content)


def generate_sound_effect(prompt, api_key, destination, duration=5):
    """Generate a short scene sound effect with ElevenLabs Sound Generation."""
    if not api_key:
        raise ValueError("ElevenLabs API key missing.")
    response = requests.post(
        "https://api.elevenlabs.io/v1/sound-generation",
        headers={"xi-api-key": api_key, "Content-Type": "application/json",
                 "Accept": "audio/mpeg"},
        json={"text": prompt or "subtle cinematic ambience", "duration_seconds": duration,
              "prompt_influence": 0.3},
        timeout=180,
    )
    if not response.ok:
        raise RuntimeError(f"ElevenLabs sound generation error {response.status_code}: {response.text[:1000]}")
    Path(destination).write_bytes(response.content)


def generate_background_music(prompt, api_key, destination, duration_seconds=240):
    """Generate an original instrumental background score with Eleven Music v2.5."""
    if not api_key:
        raise ValueError("ElevenLabs API key missing.")
    duration_ms = max(3000, min(600000, int(duration_seconds * 1000)))
    response = requests.post(
        "https://api.elevenlabs.io/v1/music",
        headers={"xi-api-key": api_key, "Content-Type": "application/json",
                 "Accept": "audio/mpeg"},
        params={"output_format": "mp3_44100_128"},
        json={"prompt": prompt + " Instrumental only, no vocals, no lyrics, original composition.",
              "music_length_ms": duration_ms, "model_id": "music_v2_5"},
        timeout=600,
    )
    if not response.ok:
        raise RuntimeError(f"ElevenLabs music error {response.status_code}: {response.text[:1000]}")
    Path(destination).write_bytes(response.content)
    return Path(destination)


def generate_scene_videos(story, api_key, progress=None, model="veo-3.1-fast-generate-preview"):
    """Animate each still scene image into a short Veo image-to-video clip."""
    import time
    from google.genai import types

    client = _gemini(api_key)
    video_dir = Path("videos")
    video_dir.mkdir(exist_ok=True)
    scenes = story.get("scenes", [])
    for index, scene in enumerate(scenes, 1):
        image_path = IMAGE_DIR / f"scene_{index:03d}.png"
        if not image_path.exists():
            for ext in (".jpg", ".jpeg"):
                candidate = IMAGE_DIR / f"scene_{index:03d}{ext}"
                if candidate.exists():
                    image_path = candidate
                    break
        if not image_path.exists():
            raise FileNotFoundError(f"Generate scene image {index} before animating it.")
        target = video_dir / f"scene_{index:03d}.mp4"
        if target.exists():
            if progress:
                progress(index, len(scenes), f"Scene {index}: animation already exists")
            continue
        prompt = (
            "Animate this exact anime scene image into a cinematic 5-second shot. "
            "Preserve character identity, face, outfit, background and composition. "
            "Use natural subtle character movement, blinking, hair and clothing motion, "
            "camera movement and environmental motion appropriate to this scene. "
            "Do not add text, subtitles, logos, new characters or scene cuts. "
            + str(scene.get("visual_description") or scene.get("description") or "")
        )
        operation = client.models.generate_videos(
            model=model,
            prompt=prompt,
            image=types.Image.from_file(location=str(image_path)),
            config=types.GenerateVideosConfig(
                duration_seconds=5,
                aspect_ratio="16:9",
                resolution="720p",
                number_of_videos=1,
            ),
        )
        while not operation.done:
            time.sleep(15)
            operation = client.operations.get(operation)
            if progress:
                progress(index, len(scenes), f"Generating Veo animation {index}/{len(scenes)}...")
        if not operation.response or not operation.response.generated_videos:
            raise RuntimeError(f"Veo did not return a video for scene {index}.")
        generated = operation.response.generated_videos[0]
        client.files.download(file=generated.video)
        generated.video.save(str(target))
        if progress:
            progress(index, len(scenes), f"Animated scene {index}/{len(scenes)}")
    return len(scenes)
