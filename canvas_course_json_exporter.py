"""
canvas_course_json_exporter.py - Save your course content as one JSON file.

Run it from the top folder of your repository:
    python canvas_course_json_exporter.py                 the whole course
    python canvas_course_json_exporter.py --modules 1,2   only the 1st and 2nd modules
    python canvas_course_json_exporter.py --modules "Week 3"
                                          only modules with "Week 3" in the name

The file goes in the canvas_exports/ folder. This script only reads from Canvas
and never changes anything.

Only the fields listed in FIELDS are saved. The script never asks Canvas for
grades, submissions, class lists or discussion replies, and it leaves out the
names of authors and editors, quiz access codes and file download links. Text
that people typed into a page or discussion is saved as it is, so look the file
over before you give it to an AI assistant.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from canvas_template import connect

DATES = ["due_at", "unlock_at", "lock_at"]

FIELDS = {
    "course": ["id", "name", "course_code", "workflow_state", "start_at", "end_at",
               "time_zone", "default_view", "apply_assignment_group_weights",
               "syllabus_body"],
    "module": ["id", "name", "position", "published", "unlock_at",
               "require_sequential_progress", "prerequisite_module_ids"],
    "module item": ["id", "title", "type", "position", "indent", "published",
                    "content_id", "page_url", "external_url", "html_url",
                    "completion_requirement"],
    "page": ["page_id", "url", "title", "published", "front_page", "todo_date",
             "created_at", "updated_at", "html_url", "body"],
    "assignment": ["id", "name", "published", "points_possible", "grading_type",
                   "submission_types", "allowed_extensions", "allowed_attempts",
                   "assignment_group_id", "position", "omit_from_final_grade",
                   "peer_reviews", "is_quiz_assignment", "is_quiz_lti_assignment",
                   "quiz_id", "html_url", "rubric", "rubric_settings",
                   "description"] + DATES,
    "assignment group": ["id", "name", "position", "group_weight", "rules"],
    "discussion": ["id", "title", "published", "pinned", "locked", "discussion_type",
                   "require_initial_post", "assignment_id", "todo_date", "posted_at",
                   "delayed_post_at", "lock_at", "html_url", "message"],
    "quiz": ["id", "title", "published", "quiz_type", "points_possible",
             "question_count", "time_limit", "allowed_attempts", "scoring_policy",
             "shuffle_answers", "assignment_id", "assignment_group_id", "html_url",
             "description"] + DATES,
    "quiz question": ["id", "position", "question_name", "question_type",
                      "question_text", "points_possible", "answers",
                      "correct_comments", "incorrect_comments", "neutral_comments"],
    "new quiz": ["id", "title", "published", "points_possible", "assignment_group_id",
                 "grading_type", "instructions"] + DATES,
    "new quiz question": ["id", "position", "points_possible", "entry_type", "entry"],
    "file": ["id", "display_name", "content-type", "size", "folder_id", "locked",
             "hidden", "updated_at"],
}

problems = []


def pick(kind, item):
    """Keep only the listed fields of one Canvas item."""
    data = item if isinstance(item, dict) else vars(item)
    return {field: data[field] for field in FIELDS[kind] if field in data}


def read(label, get_items):
    """Read one kind of content. If Canvas refuses, note it and carry on."""
    try:
        items = list(get_items())
    except Exception as error:
        problems.append(f"{label}: {error}")
        print(f"  {label}: could not be read ({error})")
        return []
    print(f"  {label}: {len(items)}")
    return items


def choose_modules(modules, wanted):
    """Return the modules named by --modules, by position or by part of the name."""
    chosen = []
    for position, module in enumerate(modules, start=1):
        for entry in wanted:
            if entry.isdecimal():
                match = int(entry) == position
            else:
                match = entry.casefold() in module.name.casefold()
            if match:
                chosen.append(module)
                break
    return chosen


def full_page(course, page):
    """Return a page with its body. Some Canvas sites leave it out of the page list."""
    if getattr(page, "body", None) is not None:
        return page
    try:
        return course.get_page(page.url)
    except Exception as error:
        problems.append(f"Page {page.title}: {error}")
        return page


def read_new_quizzes(course, path):
    """Read every result from the New Quizzes part of Canvas, one screenful at a time."""
    results = []
    address = "new_quizzes"
    while address:
        response = course._requester.request("GET", f"courses/{course.id}/{path}", _url=address)
        results.extend(response.json())
        address = response.links.get("next", {}).get("url")
    return results


def export(course, wanted):
    """Collect the course content into one dictionary."""
    print("Reading the course. Nothing in Canvas is changed.")

    all_modules = read("Modules", course.get_modules)
    modules = choose_modules(all_modules, wanted) if wanted else all_modules
    if wanted and not modules:
        sys.exit("No module matches --modules. Check the module names and try again.")

    module_data = []
    linked = set()
    for module in modules:
        items = read(f"Items in {module.name}", module.get_module_items)
        module_data.append(pick("module", module) | {
            "items": [pick("module item", item) for item in items]
        })
        for item in items:
            key = "page_url" if item.type == "Page" else "content_id"
            linked.add((item.type, str(getattr(item, key, None))))

    def included(kind, key):
        return not wanted or (kind, str(key)) in linked

    pages = [p for p in read("Pages", lambda: course.get_pages(include=["body"]))
             if included("Page", p.url)]

    # A graded discussion or classic quiz sits in a module under its own type,
    # so its assignment is included through that item.
    def assignment_included(a):
        topic = getattr(a, "discussion_topic", None) or {}
        return (included("Assignment", a.id)
                or included("Quiz", getattr(a, "quiz_id", None))
                or included("Discussion", topic.get("id")))

    assignments = [a for a in read("Assignments", course.get_assignments) if assignment_included(a)]
    groups = read("Assignment groups", course.get_assignment_groups)
    discussions = [d for d in read("Discussions", course.get_discussion_topics)
                   if included("Discussion", d.id)]
    announcements = read("Announcements",
                         lambda: course.get_discussion_topics(only_announcements=True))

    quizzes = []
    for quiz in read("Classic quizzes", course.get_quizzes):
        if included("Quiz", quiz.id):
            questions = read(f"Questions in {quiz.title}", quiz.get_questions)
            quizzes.append(pick("quiz", quiz) | {
                "questions": [pick("quiz question", q) for q in questions]
            })

    new_quizzes = []
    for quiz in read("New Quizzes", lambda: read_new_quizzes(course, "quizzes")):
        # A New Quiz has the same ID as its assignment.
        if included("Assignment", quiz["id"]):
            questions = read(f"Questions in {quiz['title']}",
                             lambda: read_new_quizzes(course, f"quizzes/{quiz['id']}/items"))
            new_quizzes.append(pick("new quiz", quiz) | {
                "questions": [pick("new quiz question", q) for q in questions]
            })

    files = [f for f in read("Files", course.get_files) if included("File", f.id)]

    return {
        "export_information": {
            "exported_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "modules_included": wanted or "all",
            "notes": [
                "Course content only: no grades, submissions, class list, discussion "
                "replies, or names of authors and editors.",
                "Announcements are included in full, even when only some modules are chosen.",
                "Files are listed by name. Their contents are not included.",
            ],
            "could_not_read": problems,
        },
        "course": pick("course", course),
        "modules": module_data,
        "pages": [pick("page", full_page(course, p)) for p in pages],
        "assignments": [pick("assignment", a) for a in assignments],
        "assignment_groups": [pick("assignment group", g) for g in groups],
        "discussions": [pick("discussion", d) for d in discussions],
        "announcements": [pick("discussion", a) for a in announcements],
        "quizzes": quizzes,
        "new_quizzes": new_quizzes,
        "files": [pick("file", f) for f in files],
    }


def main():
    parser = argparse.ArgumentParser(description="Save a Canvas course as JSON. Read-only.")
    parser.add_argument("--modules", default="",
                        help='module positions or names, separated by commas, such as 1,2 or "Week 3"')
    wanted = [part.strip() for part in parser.parse_args().modules.split(",") if part.strip()]

    course = connect(include=["syllabus_body"])
    data = export(course, wanted)

    folder = Path("canvas_exports")
    folder.mkdir(exist_ok=True)
    name = re.sub(r"[^\w-]+", "_", course.name).strip("_")
    part = "_some-modules" if wanted else ""
    path = folder / f"{name}_{course.id}{part}_{datetime.now():%Y-%m-%d_%H-%M-%S}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    if problems:
        print(f"\nCourse export complete, but {len(problems)} part(s) could not be read:")
        for problem in problems:
            print(f"  - {problem}")
    else:
        print("\nCourse export complete.")
    print(f"Saved to {path}")
    print("To use it, right-click the file in the Explorer and choose Download.")


if __name__ == "__main__":
    main()
