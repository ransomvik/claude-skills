#!/usr/bin/env python3
"""Run the morning digest and send it to derek@minnesotazone.com via the email skill."""

import subprocess
import sys
from pathlib import Path

LIFE_SKILL = Path(__file__).parent
EMAIL_SKILL = Path("/Users/ransomvik/dev/email-skill")


def main():
    result = subprocess.run(
        [sys.executable, str(LIFE_SKILL / "life.py"), "morning"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"life.py morning failed:\n{result.stderr}", file=sys.stderr)
        sys.exit(1)

    digest = result.stdout.strip()
    if not digest:
        print("Empty digest, skipping email.")
        return

    subject_line = digest.splitlines()[0]  # "Life digest — Monday, April 27"

    subprocess.run(
        [
            "node", "scripts/smtp.js", "send",
            "--to", "derek@minnesotazone.com",
            "--subject", subject_line,
            "--body", digest,
        ],
        cwd=str(EMAIL_SKILL),
        check=True,
    )
    print("Morning digest sent.")


if __name__ == "__main__":
    main()
