# Documentation

`adt.py finish` builds two documents from the same evidence (for the training video see [training.md](training.md)):

- **Manual**: to follow step by step. Cover, contents, summary, film, how the project is built, how the test was done, every step with its picture, checks, findings, changes, what was learned and what was not tested.
- **Presentation**: to show to people. One idea per slide, large pictures, arrow keys to move.

Both are HTML files that open anywhere, with a PDF version when Edge or Chrome is installed. The film shows a PC with the Python window and the app inside it. The app pictures are the real screenshots of the session. The desktop around them is drawn.

## notes.json

```json
{
 "title": "Orders: discount above 10%",
 "app": "Sample Orders 1.0",
 "goal": "Prove that the discount is applied to the total.",
 "summary": ["The total is right up to 10%.", "Above 10% the discount was ignored. Fixed and tested again."],
 "project": "Windows Forms, rules inside the form.",
 "technical": [{"title": "1. Reads the project", "text": "...", "code": "python adt.py scan PROJECT"}],
 "findings": [{"title": "Discount ignored", "text": "15% on 30.00 gave 30.00, expected 25.50.", "image": "C:/path/008_check.png"}],
 "changes": [{"title": "SampleOrders.cs", "text": "Removed the limit that set the discount to zero."}],
 "learned": ["..."],
 "not_tested": ["Printing"],
 "profile_text": {"arch": "Rules inside the form", "ui": "Windows Forms"}
}
```

Only `title` is required. `sections` adds your own subjects: `[{"title": "How to ask for a test", "items": [...]}]`. Each field accepts a text, a list of texts or a list of objects with `title`, `text`, `code` and `image`. `profile_text` replaces the technical text of the profile table; its keys are `lang`, `ui`, `arch`, `code`, `enc`, `read` and `build`.

## Writing

- Write in the language of the reader (`--lang pt-BR` or `en`) and for someone who did not follow the test.
- Titles of steps say what the person does: "Click Save", not "click TButton".
- One short sentence per idea. Explain a technical word the first time.
- A finding has what happened, what was expected and where.
- Always fill in `not_tested`. An empty list tells the reader that everything was covered.

## Film

`--wallpaper current` uses the wallpaper of this PC, without its icons or open windows. `--wallpaper picture.png` uses another picture. Without the option the background is drawn. `--no-film` skips it. MP4 needs ffmpeg on the PATH or in the variable `ADT_FFMPEG`.

## Before you deliver

Open both documents and look at every page: cut text, a picture taken too early, personal data. Fix the cause and run `finish` again.
