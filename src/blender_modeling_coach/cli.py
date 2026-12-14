import argparse
import sys

from .lessons import LESSONS, lesson_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Read a Blender modeling lesson without starting Blender.")
    parser.add_argument("part", choices=LESSONS)
    parser.add_argument("--language", choices=("ja", "en"), default="ja")
    args = parser.parse_args()
    if isinstance(sys.stdout.encoding, str) and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(lesson_text(LESSONS[args.part][args.language]), end="")
