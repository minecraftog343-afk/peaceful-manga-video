import json
import re
from pathlib import Path

import streamlit as st

from media_pipeline import generate_voice_track, render_video
from story_generator import create_story

st.set_page_config(page_title="Peaceful Manga AI Studio", page_icon="🎬", layout="wide")
st.title("🎬 Peaceful Manga AI Studio")
st.caption("Story → character voices → scene artwork → dialogue-timed video")

OUTPUT = Path("output")
IMAGE_DIR = Path("images")
OUTPUT.mkdir(exist_ok=True)
IMAGE_DIR.mkdir(exist_ok=True)

st.info(
    "Create a 36-shot story, generate character dialogue and narration audio, "
    "add one anime image per scene, then render a 1080p video. Voice generation "
    "uses Microsoft's online Edge TTS endpoint and needs internet. Anime artwork "
    "is not generated automatically in this version: upload your own scene images."
)

if "story" not in st.session_state:
    saved = OUTPUT / "story.json"
    st.session_state.story = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else None

if st.button("✨ Generate a new random story", type="primary"):
    st.session_state.story = create_story()

story = st.session_state.story
if story:
    st.subheader(story.get("title", "Untitled story"))
    c1, c2, c3 = st.columns(3)
    c1.metric("Country inspiration", story.get("country", "—"))
    c2.metric("Genre", story.get("genre", "—"))
    c3.metric("Visual shots", len(story.get("scenes", [])))
    st.markdown("**Story summary**")
    st.write(story.get("story_summary", ""))
    st.markdown("**Characters**")
    st.write(f"Hero: {story.get('main_character', 'Hero')}")
    st.write(f"Visitor: {story.get('supporting_character', 'Visitor')}")

    with st.expander("View all scenes, dialogue and image prompts"):
        for scene in story.get("scenes", []):
            st.markdown(f"**Scene {scene['scene_number']} — {scene['chapter']}**")
            st.write(scene.get("description", ""))
            for line in scene.get("dialogue", []):
                st.write(f"{line.get('character', 'Character')}: {line.get('text', '')}")
            if scene.get("narration"):
                st.write(f"Narrator: {scene['narration']}")
            st.caption("Anime image prompt")
            st.write(scene.get("image_prompt", ""))

    st.subheader("1. Character voices")
    st.caption("Choose English neural voices. Each dialogue speaker receives a separate voice.")
    hero_voice = st.selectbox("Hero voice", ["en-US-GuyNeural", "en-US-JennyNeural", "en-US-AriaNeural", "en-GB-RyanNeural"])
    visitor_voice = st.selectbox("Visitor voice", ["en-US-JennyNeural", "en-US-AriaNeural", "en-US-GuyNeural", "en-GB-SoniaNeural"])
    narrator_voice = st.selectbox("Narrator voice", ["en-US-AriaNeural", "en-US-GuyNeural", "en-GB-SoniaNeural"])
    if st.button("🎙️ Generate character audio"):
        try:
            with st.spinner("Generating dialogue and narration audio..."):
                voice = generate_voice_track(
                    story, {"Hero": hero_voice, "Visitor": visitor_voice, "Narrator": narrator_voice}
                )
            st.success("Voice track generated.")
            st.audio(str(voice))
        except Exception as exc:
            st.error(f"Voice generation failed: {exc}")

    st.subheader("2. Add anime artwork")
    st.write(
        "Upload scene images named scene_001.png, scene_002.png ... scene_036.png. "
        "You can upload PNG or JPG. Each image stays on its matching scene."
    )
    uploads = st.file_uploader(
        "Upload scene images", type=["png", "jpg", "jpeg"], accept_multiple_files=True
    )
    if uploads and st.button("💾 Save uploaded scene images"):
        saved_count = 0
        for upload in uploads:
            if re.fullmatch(r"scene_\\d{3}\\.(png|jpg|jpeg)", upload.name.lower()):
                (IMAGE_DIR / upload.name.lower()).write_bytes(upload.getbuffer())
                saved_count += 1
        st.success(f"Saved {saved_count} correctly named scene images.")
        if saved_count != len(uploads):
            st.warning("Some files were skipped. Use names such as scene_001.png.")

    present = sum(
        any((IMAGE_DIR / f"scene_{int(s['scene_number']):03d}{ext}").exists()
            for ext in (".png", ".jpg", ".jpeg"))
        for s in story.get("scenes", [])
    )
    st.progress(present / max(len(story.get("scenes", [])), 1))
    st.caption(f"Artwork ready: {present}/{len(story.get('scenes', []))} scenes")

    st.subheader("3. Render final video")
    music = st.file_uploader("Optional background music (MP3/WAV)", type=["mp3", "wav"])
    if st.button("🎬 Render 1080p manga video", type="primary"):
        try:
            if music:
                music_path = OUTPUT / "background_music" + Path(music.name).suffix
                music_path = Path(str(music_path))
                music_path.write_bytes(music.getbuffer())
            else:
                music_path = None
            with st.spinner("Rendering video. This may take a while..."):
                video = render_video(story, IMAGE_DIR, music_path)
            st.success("Video rendered successfully. Review it before publishing.")
            st.video(str(video))
            st.download_button(
                "⬇️ Download final MP4", data=video.read_bytes(),
                file_name="peaceful_manga_video.mp4", mime="video/mp4"
            )
        except Exception as exc:
            st.error(f"Video rendering failed: {exc}")

    st.subheader("Download story files")
    st.download_button(
        "⬇️ Download story.json",
        data=json.dumps(story, ensure_ascii=False, indent=2),
        file_name="story.json", mime="application/json"
    )
    prompts = "\\n\\n".join(
        f"SCENE {s['scene_number']} — {s['chapter']}\\n{s.get('image_prompt', '')}"
        for s in story.get("scenes", [])
    )
    st.download_button("⬇️ Download anime image prompts", prompts, "image_prompts.txt", "text/plain")
else:
    st.write("Press the button above to create your first story.")
