# Canvas workshop starter

This is the starting point for the workshop *Build & Check Your Canvas Course with AI*. Use it to make your own private repository, then open that repository in a Codespace. There is nothing to install.

## Set up once

1. Select **Use this template**, then **Create a new repository**. Name it after your course, such as `MATH-010`, and choose **Private**.
2. In your new repository, open **Settings**, then **Secrets and variables**, then **Codespaces**. Add three repository secrets:

   | Secret | What to enter |
   |---|---|
   | `CANVAS_URL` | Your Canvas address, such as `https://sampletech.instructure.com`, with nothing after the domain |
   | `CANVAS_TOKEN` | Your Canvas access token |
   | `COURSE_ID` | The number after `/courses/` in your sandbox's address |

3. On the **Code** tab, select the green **Code** button, then **Codespaces**, then **Create codespace on main**. Wait until the terminal stops installing.
4. In the terminal, type `python canvas_template.py`. You should see your sandbox's name, its modules and "Success!"

If you change a secret while your Codespace is open, stop and restart the Codespace.

## What is in here

| File or folder | What it is for |
|---|---|
| `canvas_template.py` | Tests your connection. You also attach it when you ask an AI assistant for a new script. |
| `canvas_course_json_exporter.py` | Saves your course content as one file in `canvas_exports/`. It never changes your course. |
| `scripts/` | Scripts your AI assistant writes for you |
| `pages/` | HTML for the pages you build |
| `run_outputs/` | A log of each script you run |
| `requirements.txt`, `.devcontainer/`, `.gitignore` | Setup for the Codespace. You don't need to open these. |

Type every command from the top folder of the repository, for example `python scripts/rename_page.py`.

## Keep it safe

- Your token can do anything in Canvas that you can do. Keep it in Codespaces secrets, never in a file, an AI chat or a screenshot.
- Run every script without `--confirm` first, and read what it would do.
- Work in your sandbox, and check the course name each time a script prints it.
- Commit and push your work before you close the Codespace. Course exports are not sent to GitHub, so download the ones you want to keep.

## Credit

The workshop is adapted from [Course Vibing](https://github.com/grcc-resendiz/course-vibing) by Jonnathan Resendiz, Grand Rapids Community College, shared under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). That work is supported by the U.S. National Science Foundation under Grant No. 2500623. The two scripts here were written for this workshop and follow the same approach as his [canvas-api-template](https://github.com/grcc-resendiz/canvas-api-template).
