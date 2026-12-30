import json
import random
from pathlib import Path

OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)

COUNTRIES = ["Japan", "Pakistan", "India", "China", "South Korea"]
GENRES = ["Adventure", "Romance", "Fantasy", "Mystery", "Motivation", "Comedy", "Emotional", "Peaceful"]

SETTINGS = {
    "Japan": "a Japanese mountain town with cedar forests, lantern-lit streets and a quiet train station",
    "Pakistan": "a northern Pakistani valley with stone paths, mountain homes and a clear river",
    "India": "a lively Indian town with old courtyards, colorful markets and a festival street",
    "China": "a riverside Chinese town with tiled rooftops, bamboo gardens and distant mountains",
    "South Korea": "a Korean town with a traditional hanok lane, a small market and a modern city skyline"
}

# Each beat advances the same original story instead of repeating a generic description.
BEATS = [
    ("A quiet beginning", "The protagonist notices something unusual while going about an ordinary day.", "A small detail suggests that this day will not remain ordinary."),
    ("An unexpected meeting", "A stranger arrives carrying a worry they cannot explain.", "The protagonist chooses to listen instead of walking away."),
    ("The first clue", "A forgotten object reveals a clue connected to the town's past.", "The clue points toward a place everyone has stopped visiting."),
    ("A difficult choice", "The protagonist must decide whether to protect their comfortable routine or help the stranger.", "They choose to help, even though the outcome is uncertain."),
    ("The journey", "The pair travel through a changing landscape and face a setback.", "A moment of honesty turns them from strangers into companions."),
    ("A hidden truth", "They discover that the mystery is tied to a promise made long ago.", "The truth is more personal than either expected."),
    ("The setback", "A misunderstanding separates the companions just when they need each other.", "The protagonist realizes that courage also means admitting a mistake."),
    ("A new plan", "The protagonist returns with a thoughtful plan built around what they have learned.", "Small acts of help bring the community together."),
    ("The final challenge", "The plan meets one last obstacle, testing the companions' trust.", "They solve it by working together rather than trying to be heroes alone."),
    ("The turning point", "The hidden place or forgotten keepsake finally reveals its meaning.", "The stranger can now make peace with the past."),
    ("A promise kept", "The companions fulfil the promise that began the journey.", "The town sees that even a quiet act can change many lives."),
    ("A hopeful tomorrow", "The day ends in a familiar place that now feels different.", "The protagonist carries the lesson into a new beginning.")
]

DIALOGUE = [
    ("Hero", "I thought today would be just like every other day."),
    ("Visitor", "I came here because I ran out of places to ask for help."),
    ("Hero", "Then let's follow the clue together. We don't have to understand it all at once."),
    ("Visitor", "You barely know me. Why would you take this risk?"),
    ("Hero", "Because someone once helped me when I had no answer."),
    ("Visitor", "I was afraid the truth would be worse than the mystery."),
    ("Hero", "I should have listened before deciding what happened."),
    ("Visitor", "You came back. That matters more than a perfect plan."),
    ("Hero", "We can face the last step if we trust each other."),
    ("Visitor", "Now I understand why this place was important."),
    ("Hero", "A promise is not old-fashioned if someone still needs it."),
    ("Visitor", "Tomorrow may be different, but we won't face it alone.")
]

SHOT_TYPES = [
    "wide establishing shot showing the environment and character scale",
    "medium two-character shot focused on body language and interaction",
    "close-up focused on facial emotion and an important story detail"
]

def create_story():
    country = random.choice(COUNTRIES)
    genre = random.choice(GENRES)
    hero = random.choice(["A brave young woman", "A thoughtful young man", "A curious young traveler"])
    companion = random.choice(["a quiet visitor", "a childhood friend", "a mysterious messenger"])
    setting = SETTINGS[country]

    title_choices = [
        "The Promise Beyond the River",
        "The Lantern That Remembered",
        "A Map for Tomorrow",
        "The Secret of the Quiet Valley",
        "Where the Last Train Waits"
    ]

    story = {
        "title": random.choice(title_choices),
        "country": country,
        "genre": genre,
        "main_character": hero,
        "supporting_character": companion,
        "setting": setting,
        "story_summary": (
            f"An original {genre.lower()} story about {hero.lower()} and {companion}, "
            f"whose unexpected meeting leads them to uncover a forgotten promise in {setting}."
        ),
        "scenes": []
    }

    for index, (chapter, action, turn) in enumerate(BEATS):
        speaker, line = DIALOGUE[index]
        for shot_index, shot in enumerate(SHOT_TYPES):
            scene_number = index * 3 + shot_index + 1
            scene_action = action if shot_index == 0 else (
                "The moment continues as the characters react to what has just happened."
                if shot_index == 1 else
                "A quiet emotional detail makes the meaning of the moment clear."
            )
            scene = {
                "scene_number": scene_number,
                "chapter": chapter,
                "story_beat": scene_action,
                "narration": turn if shot_index == 2 else "",
                "dialogue": [
                    {
                        "character": speaker if shot_index != 1 else ("Visitor" if speaker == "Hero" else "Hero"),
                        "text": line if shot_index != 1 else "I understand. Let's take the next step together.",
                        "delivery": "natural, expressive, emotionally clear"
                    }
                ],
                "visual_type": shot,
                "description": (
                    f"{chapter}: {scene_action} {turn} "
                    f"The scene takes place in {setting}."
                ),
                "image_prompt": (
                    f"Detailed cinematic anime film frame, {hero} and {companion}, "
                    f"{setting}, {genre.lower()} mood, {scene_action} "
                    f"{shot}, expressive natural faces, consistent character designs, "
                    f"rich detailed environment, carefully rendered clothing, "
                    f"cinematic composition and lighting, no text, 16:9 widescreen."
                )
            }
            story["scenes"].append(scene)

    with open(OUTPUT / "story.json", "w", encoding="utf-8") as file:
        json.dump(story, file, ensure_ascii=False, indent=2)

    with open(OUTPUT / "image_prompts.txt", "w", encoding="utf-8") as file:
        for scene in story["scenes"]:
            file.write(f"\nSCENE {scene['scene_number']} — {scene['chapter']}\n{scene['image_prompt']}\n")

    with open(OUTPUT / "dialogue_script.txt", "w", encoding="utf-8") as file:
        for scene in story["scenes"]:
            file.write(f"\nSCENE {scene['scene_number']} — {scene['chapter']}\n")
            for line in scene["dialogue"]:
                file.write(f"{line['character']}: {line['text']}\n")
            if scene["narration"]:
                file.write(f"NARRATOR: {scene['narration']}\n")

    print("Story created:", story["title"])
    print("Country:", country, "| Genre:", genre)
    print("Scenes:", len(story["scenes"]))
    print("Saved story.json, image_prompts.txt and dialogue_script.txt")
    return story


if __name__ == "__main__":
    create_story()
