import json
from pathlib import Path

import streamlit as st

from story_generator import create_story

st.set_page_config(page_title="Peaceful Manga AI Studio", page_icon="🎬", layout="wide")

st.title("🎬 Peaceful Manga AI Studio")
st.caption("Create an original anime-inspired picture-story draft.")

st.info(
    "This version creates a 36-shot story draft with a story arc, character dialogue, "
    "narration beats and individual anime visual prompts. Actual image generation, "
    "voice audio and dialogue-synced video rendering are the next stages."
)

if "story" not in st.session_state:
    st.session_state.story = None

if st.button("✨ Generate a random story", type="primary"):
    st.session_state.story = create_story()

story = st.session_state.story

if story:
    st.subheader(story.get("title", "Untitled story"))
    col1, col2, col3 = st.columns(3)
    col1.metric("Country inspiration", story.get("country", "—"))
    col2.metric("Genre", story.get("genre", "—"))
    col3.metric("Visual shots", len(story.get("scenes", [])))

    st.markdown("**Story summary**")
    st.write(story.get("story_summary", ""))
    st.markdown("**Main character**")
    st.write(story.get("main_character", "—"))
    st.markdown("**Supporting character**")
    st.write(story.get("supporting_character", "—"))

    st.subheader("Story scenes")
    for scene in story.get("scenes", []):
        with st.expander(f"Scene {scene.get('scene_number', '?')} · {scene.get('chapter', '')}"):
            st.write(scene.get("description", ""))
            for line in scene.get("dialogue", []):
                st.markdown(f"**{line.get('character', 'Character')}:** {line.get('text', '')}")
            if scene.get("narration"):
                st.markdown(f"**Narrator:** {scene['narration']}")
            st.markdown("**Anime visual prompt**")
            st.write(scene.get("image_prompt", ""))

    story_json = json.dumps(story, ensure_ascii=False, indent=2)
    prompts = "\n\n".join(
        f"SCENE {scene.get('scene_number', '?')} — {scene.get('chapter', '')}\n{scene.get('image_prompt', '')}"
        for scene in story.get("scenes", [])
    )
    dialogue = "\n\n".join(
        f"SCENE {scene.get('scene_number', '?')} — {scene.get('chapter', '')}\n"
        + "\n".join(f"{line.get('character', 'Character')}: {line.get('text', '')}" for line in scene.get("dialogue", []))
        + (f"\nNARRATOR: {scene['narration']}" if scene.get("narration") else "")
        for scene in story.get("scenes", [])
    )
    st.download_button("⬇️ Download story.json", data=story_json, file_name="story.json", mime="application/json")
    st.download_button("⬇️ Download image_prompts.txt", data=prompts, file_name="image_prompts.txt", mime="text/plain")
    st.download_button("⬇️ Download dialogue_script.txt", data=dialogue, file_name="dialogue_script.txt", mime="text/plain")
else:
    st.write("Press the button above to create your first story draft.")
