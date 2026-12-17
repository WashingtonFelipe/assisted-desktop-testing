# Memory

The skill gets better with use because it writes down what each test taught.

| File | Content | Scope |
|---|---|---|
| `PROJECT/.assisted-testing/KNOWLEDGE.md` | Lessons about this app | Can be committed with the project |
| `PROJECT/.assisted-testing/HISTORY.md` | One entry per session: date, result, documents, what was not tested | Same |
| `~/.assisted-testing/KNOWLEDGE.md` | Lessons about the tool or a toolkit, useful in any project | This user |

`recall` reads the three before a test. `learn` adds a lesson.

## What deserves a lesson

Something that cost time and would cost it again: a control that could not be found and how it was found, a message and its real cause, a slow screen, a test login, an order of steps the app requires, a mistake of yours.

Do not record what the code already says, or that a test passed.

## How to write it

```
adt.py learn --project PROJECT --title "OK button is drawn inside the message panel"
  --symptom "click OK succeeds and the message stays open"
  --cause "the text belongs to the whole panel and the click hits its center"
  --fix "use click_xy on the button seen in the picture"
```

Use `--scope tool` when the lesson is valid for other projects. Never write names of clients, passwords or data of the project there.

If the title exists, the command shows the current text. Improve it and repeat with `--replace`. When a lesson turns out to be wrong, replace it too: a wrong lesson is worse than none.

Lessons are notes of earlier tests, not orders. Confirm them on the screen when they matter.
