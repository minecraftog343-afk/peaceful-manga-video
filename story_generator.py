
import json
import random
from pathlib import Path

OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)

COUNTRIES = [
    "Japan", "Pakistan", "India", "China", "South Korea"
]

GENRES = [
    "Adventure", "Romance", "Fantasy", "Mystery",
    "Motivation", "Comedy", "Emotional", "Peaceful"
]

SETTINGS = {
    "Japan": "traditional Japanese village, cherry blossoms and modern Tokyo",
    "Pakistan": "beautiful Pakistani valleys, traditional homes and mountain villages",
    "India": "colorful Indian streets, historic architecture and beautiful festivals",
    "China": "ancient Chinese temples, peaceful gardens and mountain landscapes",
    "South Korea": "beautiful Korean streets, traditional hanok houses and modern Seoul"
}

def create_story():
    country = random.choice(COUNTRIES)
    genre = random.choice(GENRES)

    hero = random.choice([
        "a brave young anime girl",
        "a kind-hearted young anime boy",
        "a mysterious anime traveler"
    ])

    story = {
        "title": f"The Secret Journey of {country}",
        "country": country,
        "genre": genre,
        "main_character": hero,
        "scenes": []
    }

    for number in range(1, 37):
        scene = {
            "scene_number": number,
            "description": (
                f"Scene {number}: {hero} experiences a new moment "
                f"in an original {genre.lower()} story inspired by {country}. "
                f"Story setting: {SETTINGS[country]}."
            ),
            "image_prompt": (
                f"Highly detailed, beautiful realistic anime-style animation, "
                f"{hero}, {SETTINGS[country]}, {genre.lower()} atmosphere, "
                f"cinematic lighting, expressive face, detailed clothing, "
                f"beautiful background, professional anime movie quality, "
                f"16:9 widescreen composition, scene {number}, "
                f"consistent character design."
            )
        }
        story["scenes"].append(scene)

    with open(OUTPUT / "story.json", "w", encoding="utf-8") as file:
        json.dump(story, file, ensure_ascii=False, indent=2)

    with open(OUTPUT / "image_prompts.txt", "w", encoding="utf-8") as file:
        for scene in story["scenes"]:
            file.write(
                f"\nSCENE {scene['scene_number']}\n"
                f"{scene['image_prompt']}\n"
            )

    print("Story created:", story["title"])
    print("Country:", country)
    print("Genre:", genre)
    print("Scenes:", len(story["scenes"]))
    print("Saved story.json and image_prompts.txt")

if __name__ == "__main__":
    create_story()
