import os
from moviepy.editor import ImageClip, concatenate_videoclips

IMAGE_FOLDER = "images"
OUTPUT_FOLDER = "output"
IMAGE_DURATION = 10

def create_video():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    images = sorted([
        f for f in os.listdir(IMAGE_FOLDER)
        if f.lower().endswith((".png", ".jpg", ".jpeg"))
    ])

    if len(images) < 30:
        print("Error: Please add at least 30 images.")
        return

    clips = []

    for image in images[:36]:
        path = os.path.join(IMAGE_FOLDER, image)
        clip = ImageClip(path).set_duration(IMAGE_DURATION)
        clips.append(clip)

    video = concatenate_videoclips(clips, method="compose")

    video.write_videofile(
        os.path.join(OUTPUT_FOLDER, "peaceful_manga_video.mp4"),
        fps=24,
        codec="libx264",
        audio=False
    )

    print("Video created successfully!")

if __name__ == "__main__":
    create_video()
