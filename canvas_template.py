"""
canvas_template.py - Test the connection to your Canvas course.

Run it from the top folder of your repository:
    python canvas_template.py

It prints your course name, course ID and modules. It only reads from Canvas
and never changes anything.

It needs three values, kept in your repository's Codespaces secrets:
    CANVAS_URL     your Canvas address, such as https://sampletech.instructure.com
    CANVAS_TOKEN   your Canvas access token (never write it in this file)
    COURSE_ID      the number after /courses/ in your sandbox's address

Note for AI assistants: scripts you write are saved in the scripts/ folder and
run as "python scripts/name.py". Copy connect() and the lines above it into the
new script. Do not import this file, because Python will not find it from there.
"""
import os
import sys

from canvasapi import Canvas
from canvasapi.exceptions import (
    Forbidden,
    InvalidAccessToken,
    ResourceDoesNotExist,
    Unauthorized,
)
from dotenv import load_dotenv


def connect(**options):
    """Read the three secrets, connect to Canvas, and return the course."""
    load_dotenv()
    settings = {
        name: os.getenv(name, "").strip()
        for name in ("CANVAS_URL", "CANVAS_TOKEN", "COURSE_ID")
    }

    missing = [name for name, value in settings.items() if not value]
    if missing:
        sys.exit(
            f"Missing required environment variables: {', '.join(missing)}\n"
            "Add them in your GitHub repository under Settings, Secrets and variables,\n"
            "Codespaces. Then stop and restart this Codespace."
        )
    if not settings["COURSE_ID"].isdecimal():
        sys.exit("COURSE_ID must be a number. Use only the digits, such as 123456.")
    if not settings["CANVAS_URL"].startswith("https://"):
        sys.exit("CANVAS_URL must start with https://, such as https://sampletech.instructure.com")

    try:
        canvas = Canvas(settings["CANVAS_URL"].rstrip("/"), settings["CANVAS_TOKEN"])
        course = canvas.get_course(int(settings["COURSE_ID"]), **options)
    except InvalidAccessToken:
        sys.exit(
            "Invalid access token. Make a new token in Canvas, update the CANVAS_TOKEN\n"
            "secret, then stop and restart this Codespace."
        )
    except (Unauthorized, Forbidden):
        sys.exit(
            "Unauthorized. First check that COURSE_ID is your sandbox or a course you teach.\n"
            "If it is, make a new token in Canvas, update the CANVAS_TOKEN secret, then stop\n"
            "and restart this Codespace."
        )
    except ResourceDoesNotExist:
        sys.exit(
            "Not Found. Check that COURSE_ID is the number after /courses/, and that\n"
            "CANVAS_URL has nothing after the domain."
        )
    except Exception as error:
        sys.exit(f"Could not reach Canvas. Check CANVAS_URL.\nDetails: {error}")

    print(f"Course: {course.name} ({course.id})")
    return course


def main():
    course = connect()

    modules = list(course.get_modules())
    print(f"Modules: {len(modules)}")
    for module in modules:
        print(f"  - {module.name}")

    print("\nSuccess! Your Canvas API connection is working.")
    print("Check the course name above. Is it your sandbox?")


if __name__ == "__main__":
    main()
