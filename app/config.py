from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]


def load_env():
    file = ROOT / ".env"
    if file.is_file():
        for raw in file.read_text("utf-8-sig").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                if key.strip().isidentifier():
                    os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


load_env()
DATA = (ROOT / (os.environ.get("REELFORGE_DATA_DIR") or "data")).resolve()
os.environ["REELFORGE_DATA_DIR"] = str(DATA)
UPLOAD_LIMIT = 128 * 1024 * 1024
ARCHIVE_LIMIT = 512 * 1024 * 1024
PUBLIC_FILES = {
    "video.mp4", "thumbnail.jpg", "narration.wav", "music.wav", "captions.srt",
    "captions.vtt", "captions.ass", "words.json", "quality.json", "social.json", "source.wav",
    "cost.json", "timeline.json", "preview.mp4", "sfx.wav", "licenses.json", "creative-review.json",
}
