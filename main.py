import csv
import re
import subprocess
import sys
from pathlib import Path

import static_ffmpeg
from pydub import AudioSegment
from pydub.effects import normalize

FFMPEG, FFPROBE = static_ffmpeg.run.get_or_fetch_platform_executables_else_raise()

AudioSegment.converter = FFMPEG
AudioSegment.ffmpeg = FFMPEG

# pydub uses this function to locate ffprobe.
import pydub.utils

pydub.utils.get_prober_name = lambda: FFPROBE

# -----------------------
# Configuration
# -----------------------

INPUT_FILE = Path("input.csv")
OUTPUT_DIR = Path("output")
CLIPS_DIR = OUTPUT_DIR / "clips"
JINGLE_FILE = Path("JINGLE.mp3")
DOWNLOADS_DIR = OUTPUT_DIR / "downloads"
OUTPUT_QUIZ_MP3 = OUTPUT_DIR / "new-years-voice-guessing.mp3"
OUTPUT_QUIZ_ANSWERS = OUTPUT_DIR / "new-years-voice-guessing-answers.txt"

JINGLE_SILENT_PADDING_MS = 1000
AUDIO_BITRATE = "192k"


# -----------------------
# Helper functions
# -----------------------


def safe_filename(name: str) -> str:
    """Convert a name into a safe filename."""
    name = re.sub(r'[<>:"/\\|?*]', "", name)
    return name.strip()


def run_command(command: list[str]) -> None:
    """Run a command and raise an error if it fails."""
    subprocess.run(command, check=True)


def download_audio(url: str, clip_number: int) -> Path:
    """Download audio from a URL using yt-dlp."""

    output_template = str(DOWNLOADS_DIR / f"source_{clip_number:02d}.%(ext)s")

    run_command(
        [
            sys.executable,
            "-m",
            "yt_dlp",
            "--no-playlist",
            "-q",
            "-f",
            "bestaudio/best",
            "-o",
            output_template,
            url,
        ]
    )

    downloaded_files = list(DOWNLOADS_DIR.glob(f"source_{clip_number:02d}.*"))

    downloaded_files = [
        file for file in downloaded_files if file.suffix not in {".part", ".ytdl"}
    ]

    if not downloaded_files:
        raise FileNotFoundError(
            f"Could not find downloaded audio for clip {clip_number}"
        )

    return downloaded_files[0]


def extract_clip(
    source: Path,
    output: Path,
    start: float,
    duration: float,
) -> None:
    """Extract a specific section of audio using FFmpeg."""

    run_command(
        [
            FFMPEG,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source),
            "-ss",
            str(start),
            "-t",
            str(duration),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "44100",
            "-b:a",
            AUDIO_BITRATE,
            str(output),
        ]
    )


def create_individual_clips() -> list[tuple[str, Path]]:
    """Download and extract all clips defined in the CSV."""

    clips = []

    with INPUT_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        reader = csv.DictReader(csv_file)

        required_columns = {"name", "url", "start", "duration"}

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                f"CSV must contain columns: {', '.join(sorted(required_columns))}"
            )

        for index, row in enumerate(reader, start=1):
            name = row["name"].strip()
            url = row["url"].strip()
            start = float(row["start"])
            duration = float(row["duration"])

            if not name or not url:
                raise ValueError(f"Missing name or URL on row {index + 1}")

            if start < 0 or duration <= 0:
                raise ValueError(f"Invalid timestamp or duration for {name}")

            print(f"\nProcessing {name}...")

            source = download_audio(url, index)

            filename = f"{index:02d} - {safe_filename(name)}.mp3"

            output = CLIPS_DIR / filename

            extract_clip(source, output, start, duration)

            clips.append((name, output))

            print(f"Created: {output}")

    return clips


def create_quiz(clips: list[tuple[str, Path]]) -> None:
    """Combine clips into a randomized quiz and create an answer key."""
    quiz = AudioSegment.empty()
    answer_key = []
    JINGLE_AUDIO = normalize(AudioSegment.from_file(JINGLE_FILE))
    SILENT_BREAK = AudioSegment.silent(duration=JINGLE_SILENT_PADDING_MS)

    # Intro
    quiz += JINGLE_AUDIO
    quiz += SILENT_BREAK

    for index, (name, clip_path) in enumerate(clips, start=1):
        print(f"Adding clip {index}: {name}")

        # Add clip
        quiz += normalize(AudioSegment.from_file(clip_path))

        # Record answer
        answer_key.append(f"{index}. {name}")

        if index < len(clips):
            # Pause, then run jingle to prepare listeners for next
            quiz += SILENT_BREAK
            quiz += JINGLE_AUDIO
            quiz += SILENT_BREAK

    quiz.export(
        OUTPUT_QUIZ_MP3,
        format="mp3",
        bitrate=AUDIO_BITRATE,
    )

    OUTPUT_QUIZ_ANSWERS.write_text(
        "\n".join(answer_key),
        encoding="utf-8",
    )


# -----------------------
# Main
# -----------------------


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    CLIPS_DIR.mkdir(exist_ok=True)
    DOWNLOADS_DIR.mkdir(exist_ok=True)

    print("Downloading and extracting clips...")

    clips = create_individual_clips()

    if not clips:
        raise ValueError("No clips found in CSV.")

    print("\nGenerating quiz...")

    create_quiz(clips)

    print("\nQuiz successfully created!")
    print(f"Audio file: {OUTPUT_QUIZ_MP3}")
    print(f"Answers located in: {OUTPUT_QUIZ_ANSWERS}")


if __name__ == "__main__":
    main()
