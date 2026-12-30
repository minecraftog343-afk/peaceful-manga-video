import json
from pathlib import Path

import streamlit as st

from story_generator import create_story

st.set_page_config(page_title="Peaceful Manga AI Studio", page_icon="🎬", layout="wide")

st.title("🎬 Peaceful Manga AI Studio")
st.caption("Create an original anime-inspired picture-story draft.")

st.info(
    "This first studio version creates a story outline and 36 visual prompts. "
    "Image generation, character voices, and dialogue-synced video rendering are not connected yet."
)

if "story" not in st.session_state:
    st.session_state.story = None

if st.button("✨ Generate a random story", type="primary"):
    create_story()
    story_path = Path("output/story.json")
    st.session_state.story = json.loads(story_path.read_text(encoding="utf-8"))

story = st.session_state.story

if story:
    st.subheader(story.get("title", "Untitled story"))
    col1, col2, col3 = st.columns(3)
    col1.metric("Country inspiration", story.get("country", "—"))
    col2.metric("Genre", story.get("genre", "—"))
    col3.metric("Scenes", len(story.get("scenes", [])))

    st.markdown("**Main character**")
    st.write(story.get("main_character", "—"))

    st.subheader("Scene and image prompts")
    for scene in story.get("scenes", []):
        with st.expander(f"Scene {scene.get('scene_number', '?')}"):
            st.write(scene.get("description", ""))
            st.markdown("**Image prompt**")
            st.write(scene.get("image_prompt", ""))

    story_json = json.dumps(story, ensure_ascii=False, indent=2)
    prompts = "\n\n".join(
        f"SCENE {scene.get('scene_number', '?')}\n{scene.get('image_prompt', '')}"
        for scene in story.get("scenes", [])
    )
    st.download_button(
        "⬇️ Download story.json",
        data=story_json,
        file_name="story.json",
        mime="application/json",
    )
    st.download_button(
        "⬇️ Download image_prompts.txt",
        data=prompts,
        file_name="image_prompts.txt",
        mime="text/plain",
    )
else:
    st.write("Press the button above to create your first story draft.")
