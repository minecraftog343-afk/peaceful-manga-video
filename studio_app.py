import json
import os
import re
from pathlib import Path

import streamlit as st

from ai_providers import generate_ai_story, generate_scene_images, generate_scene_videos, generate_background_music
from media_pipeline import generate_voice_track, render_video
from story_generator import create_story

st.set_page_config(page_title="Peaceful Manga AI Studio", page_icon="🎬", layout="wide")
st.title("🎬 Peaceful Manga AI Studio")
st.caption("AI story → consistent anime artwork → character voices → sound → timed MP4 → your approval")

OUTPUT = Path("output")
IMAGE_DIR = Path("images")
OUTPUT.mkdir(exist_ok=True)
IMAGE_DIR.mkdir(exist_ok=True)


def secret(name):
    try:
        return st.secrets.get(name, os.getenv(name, ""))
    except Exception:
        return os.getenv(name, "")


with st.sidebar:
    st.header("API connections")
    gemini_key = st.text_input("Google Gemini API key", value=secret("GEMINI_API_KEY"),
                               type="password", help="Used for AI story and image generation.")
    eleven_key = st.text_input("ElevenLabs API key", value=secret("ELEVENLABS_API_KEY"),
                               type="password", help="Optional: premium character voices and sound effects.")
    st.caption("Keys entered here are used for this app session. For deployment, configure environment secrets.")
    st.divider()
    st.header("Story settings")
    country = st.selectbox("Country inspiration", ["Random", "Japan", "Pakistan", "India", "China", "South Korea"])
    genre = st.selectbox("Genre", ["Random", "Adventure", "Romance", "Fantasy", "Mystery", "Motivation",
                                   "Comedy", "Emotional", "Peaceful", "Suspense", "Horror", "Action", "Poetry"])
    language = st.selectbox("Story/dialogue language", ["English", "Urdu", "Hindi", "Japanese", "Korean"])

if "story" not in st.session_state:
    saved = OUTPUT / "story.json"
    st.session_state.story = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else None

st.info("Gemini image generation and ElevenLabs may consume paid credits or quota. Nothing is generated or uploaded until you press its button. YouTube publishing always requires a separate approval.")
left, right = st.columns(2)
with left:
    if st.button("✨ Generate AI story (36 scenes)", type="primary", use_container_width=True):
        if not gemini_key:
            st.error("Add your Gemini API key in the left sidebar first.")
        else:
            try:
                with st.spinner("Writing an original 36-scene story..."):
                    st.session_state.story = generate_ai_story(gemini_key, country, genre, language)
                st.success("AI story generated and saved.")
            except Exception as exc:
                st.error(f"AI story failed: {exc}")
with right:
    if st.button("📝 Use offline sample story", use_container_width=True):
        st.session_state.story = create_story()
        st.success("Sample story created. (This is template-based, not AI-written.)")

story = st.session_state.story
if story:
    st.divider()
    st.header(story.get("title", "Untitled story"))
    a, b, c = st.columns(3)
    a.metric("Country", story.get("country", "—"))
    b.metric("Genre", story.get("genre", "—"))
    c.metric("Scenes", len(story.get("scenes", [])))
    st.write(story.get("story_summary", ""))
    with st.expander("Characters and all 36 scenes"):
        st.json({"characters": story.get("character_descriptions", {}),
                 "scenes": story.get("scenes", [])})

    st.header("1. Generate all anime images")
    existing = sum((IMAGE_DIR / f"scene_{i:03d}.png").exists() for i in range(1, len(story.get("scenes", [])) + 1))
    st.progress(existing / max(len(story.get("scenes", [])), 1))
    st.caption(f"Generated scene images: {existing}/{len(story.get('scenes', []))}")
    st.warning("Generating 36 images can use significant API quota/credits. Existing scene images are skipped.")
    if st.button("🖼️ Generate missing images with Gemini", type="primary"):
        if not gemini_key:
            st.error("Gemini API key required.")
        else:
            status = st.empty()
            bar = st.progress(0)
            try:
                def image_progress(done, total, message):
                    bar.progress(done / total)
                    status.write(message)
                with st.spinner("Generating character reference and scene artwork..."):
                    generate_scene_images(story, gemini_key, image_progress)
                st.success("Scene artwork generation finished.")
            except Exception as exc:
                st.error(f"Image generation stopped: {exc}")

    st.header("2. Animate scenes with Veo (optional)")
    video_dir = Path("videos")
    animated_count = sum((video_dir / f"scene_{i:03d}.mp4").exists()
                         for i in range(1, len(story.get("scenes", [])) + 1))
    st.progress(animated_count / max(len(story.get("scenes", [])), 1))
    st.caption(f"AI animated scene clips: {animated_count}/{len(story.get('scenes', []))}")
    st.warning("Veo generates short AI video clips and can use substantial paid quota. This is a separate optional step; existing clips are skipped.")
    if st.button("🎞️ Animate all scenes with Veo 3.1 Fast"):
        if not gemini_key:
            st.error("Gemini API key required.")
        elif existing < len(story.get("scenes", [])):
            st.error("Generate all scene images first.")
        else:
            status = st.empty()
            bar = st.progress(0)
            try:
                def video_progress(done, total, message):
                    bar.progress(done / total)
                    status.write(message)
                with st.spinner("Generating AI video for each scene. This may take a long time..."):
                    generate_scene_videos(story, gemini_key, video_progress)
                st.success("AI scene animation completed.")
            except Exception as exc:
                st.error(f"Veo video generation stopped: {exc}")

    st.header("3. Character voices and sound effects")
    provider = st.radio("Voice provider", ["ElevenLabs", "Edge TTS (online fallback)"], horizontal=True)
    hero_voice = visitor_voice = narrator_voice = ""
    if provider == "ElevenLabs":
        st.caption("Enter voice IDs from your ElevenLabs account. Use a different ID for each character.")
        hero_voice = st.text_input("Hero voice ID", value=secret("ELEVENLABS_HERO_VOICE_ID"))
        visitor_voice = st.text_input("Visitor voice ID", value=secret("ELEVENLABS_VISITOR_VOICE_ID"))
        narrator_voice = st.text_input("Narrator voice ID", value=secret("ELEVENLABS_NARRATOR_VOICE_ID"))
    else:
        hero_voice = st.selectbox("Hero voice", ["en-US-GuyNeural", "en-US-JennyNeural", "en-US-AriaNeural", "en-GB-RyanNeural"])
        visitor_voice = st.selectbox("Visitor voice", ["en-US-JennyNeural", "en-US-AriaNeural", "en-US-GuyNeural", "en-GB-SoniaNeural"])
        narrator_voice = st.selectbox("Narrator voice", ["en-US-AriaNeural", "en-US-GuyNeural", "en-GB-SoniaNeural"])
    add_sfx = st.checkbox("Generate scene sound effects with ElevenLabs (uses extra credits)", value=False)
    if add_sfx and not eleven_key:
        st.warning("Add an ElevenLabs API key to generate sound effects.")
    if st.button("🎙️ Generate dialogue and narration audio"):
        voices = {"Hero": hero_voice, "Visitor": visitor_voice, "Narrator": narrator_voice}
        try:
            if provider == "ElevenLabs" and (not eleven_key or not all(voices.values())):
                raise ValueError("Enter the ElevenLabs API key and all three voice IDs.")
            if add_sfx and not eleven_key:
                raise ValueError("ElevenLabs API key is required for sound effects.")
            with st.spinner("Generating scene-by-scene voices and audio..."):
                audio = generate_voice_track(
                    story, voices, provider="ElevenLabs" if provider == "ElevenLabs" else "Edge TTS",
                    elevenlabs_api_key=eleven_key, generate_sfx=add_sfx
                )
            st.success("Audio generated.")
            st.audio(str(audio))
        except Exception as exc:
            st.error(f"Audio generation failed: {exc}")

    st.header("4. Background music")
    music_path = OUTPUT / "ai_background_music.mp3"
    music_prompt = st.text_area("Music mood", value=f"Original instrumental cinematic anime score for a {story.get('genre', 'emotional')} story set in {story.get('country', 'a beautiful landscape')}. Gentle emotional piano and strings, evolving into uplifting orchestral ambience. Keep dialogue clear.")
    m1, m2 = st.columns(2)
    with m1:
        if st.button("🎼 Generate AI background music with ElevenLabs"):
            if not eleven_key:
                st.error("ElevenLabs API key required. Music API is a paid-plan feature.")
            else:
                try:
                    with st.spinner("Composing original background music..."):
                        generate_background_music(music_prompt, eleven_key, music_path, 240)
                    st.success("AI background music generated.")
                    st.audio(str(music_path))
                except Exception as exc:
                    st.error(f"Music generation failed: {exc}")
    with m2:
        if music_path.exists():
            st.caption("Generated AI music is ready and will be used automatically.")
    uploaded_music = st.file_uploader("Or upload your own background music (MP3/WAV)", type=["mp3", "wav"])
    if st.button("🎬 Render 1080p MP4", type="primary"):
        try:
            selected_music = music_path if music_path.exists() else None
            if uploaded_music:
                selected_music = OUTPUT / f"uploaded_background_music{Path(uploaded_music.name).suffix}"
                selected_music.write_bytes(uploaded_music.getbuffer())
            with st.spinner("Rendering video with each image matched to its scene audio..."):
                video = render_video(story, IMAGE_DIR, selected_music)
            st.session_state.final_video = str(video)
            st.success("Video rendered. Watch it and approve only if you are happy.")
        except Exception as exc:
            st.error(f"Video rendering failed: {exc}")

    video_path = Path(st.session_state.get("final_video", "output/peaceful_manga_video.mp4"))
    if video_path.exists():
        st.video(str(video_path))
        st.download_button("⬇️ Download final MP4", video_path.read_bytes(),
                           file_name="peaceful_manga_video.mp4", mime="video/mp4")

    st.header("5. YouTube publishing (approval required)")
    st.caption("YouTube upload requires OAuth 2.0 credentials with the YouTube upload scope. An API key alone cannot upload.")
    oauth_token = st.file_uploader("Upload authorized Google OAuth token JSON", type=["json"], key="youtube_token")
    yt_title = st.text_input("YouTube title", value=story.get("title", "Peaceful Manga AI"))
    yt_description = st.text_area("YouTube description", value=story.get("story_summary", ""))
    privacy = st.selectbox("Visibility after upload", ["private", "unlisted", "public"])
    approved = st.checkbox("I have watched the video and explicitly approve uploading it to my YouTube channel.")
    if st.button("⬆️ Upload to YouTube now"):
        if not approved:
            st.error("Tick the approval box only after reviewing the complete video.")
        elif not oauth_token:
            st.error("Upload your authorized OAuth token JSON.")
        elif not video_path.exists():
            st.error("Render the video first.")
        else:
            try:
                from youtube_uploader import upload_video
                token_data = json.loads(oauth_token.getvalue().decode("utf-8"))
                with st.spinner("Uploading the approved video to YouTube..."):
                    result = upload_video(str(video_path), token_data, yt_title, yt_description, privacy)
                st.success(f"Uploaded successfully: https://www.youtube.com/watch?v={result['id']}")
            except Exception as exc:
                st.error(f"YouTube upload failed: {exc}")

    st.download_button("⬇️ Download story JSON",
                       json.dumps(story, ensure_ascii=False, indent=2),
                       file_name="story.json", mime="application/json")
else:
    st.write("Start by generating your first AI story.")
