# Peaceful Manga AI Studio

A Streamlit production workspace for original anime/manga picture-story videos.

## Pipeline

1. **AI story:** Gemini writes an original 36-scene story with characters, dialogue, narration and visual prompts.
2. **Character reference:** Gemini creates a character sheet used as a visual reference for all scenes.
3. **Scene artwork:** Gemini generates a separate 16:9 anime image for each scene and skips images that already exist.
4. **AI motion:** Optional Veo 3.1 image-to-video generation animates each scene into a short clip. Existing clips are skipped and the renderer loops each clip to match the scene's dialogue duration.\n5. **Voices:** ElevenLabs can generate character-specific dialogue and narrator audio using your voice IDs. Edge TTS is available as an online fallback.
6. **Sound effects:** Optional ElevenLabs scene sound effects.
7. **Music:** Optional original instrumental soundtrack generation through Eleven Music.
8. **Video:** FFmpeg assembles the scene artwork to match each scene's speech duration, adds subtle camera motion, mixes music, and exports 1080p MP4.
9. **Review and publish:** Watch/download the result. YouTube upload is available only after the user checks the explicit approval box and supplies a valid OAuth token. The default visibility is private.

## Setup

- Python 3.10+
- Install: `pip install -r requirements.txt`
- Start: `streamlit run studio_app.py`

## API credentials

Set these as environment variables or Streamlit secrets; do not commit keys to GitHub:

- `GEMINI_API_KEY` — Google AI Studio / Gemini API key. Used for text story generation and Gemini image generation.
- `ELEVENLABS_API_KEY` — optional ElevenLabs API key for premium voices, sound effects and music.
- `ELEVENLABS_HERO_VOICE_ID`, `ELEVENLABS_VISITOR_VOICE_ID`, `ELEVENLABS_NARRATOR_VOICE_ID` — optional voice IDs.

The app also accepts keys in its sidebar for the current session. Generating 36 images and audio/music may consume significant paid credits or quota. Review provider pricing and terms before running a full production.

## YouTube OAuth

YouTube upload requires OAuth 2.0, not just an API key. Create a Google Cloud OAuth client, enable YouTube Data API v3, authorize the account with the `youtube.upload` scope, and provide the resulting authorized token JSON in the app. The upload action is gated by a separate approval checkbox and defaults to private visibility. Never upload OAuth tokens or API keys to the repository.

## Important limitations

- Veo animation is optional and may incur substantial API charges/quota. Without Veo clips, the renderer uses still images with subtle camera movement. Veo clips are short generated shots, not a continuous long-form animation.
- SFX are optional and consume additional ElevenLabs usage. Music API availability is limited to eligible paid ElevenLabs plans.
- The current YouTube integration expects an already-authorized OAuth token JSON; it does not yet provide an in-app Google OAuth sign-in flow.
- Generated AI content must be reviewed for quality, safety, copyright and platform policy compliance before publication.
- GitHub Actions validates syntax and creates story artifacts; it does not run the full image/audio/video production workload.
