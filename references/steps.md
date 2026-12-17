# Steps

A step is a JSON object. Send a list with `adt.py step --session DIR --file steps.json`, or one JSON text as the argument. A list stops at the first step that fails, because later steps would act on an unexpected screen. A failed `check` does not stop the list. Add `"optional": true` to continue after a failure.

## Contents

- Finding a control
- Actions
- Checks
- Options for any step
- Which backend

## Finding a control

`target` accepts one or more of these keys:

| Key | Meaning |
|---|---|
| `text` | Caption of the control. Upper and lower case and `&` are ignored. Start with `re:` for a regular expression |
| `near` | Caption of a label. Takes the field beside or below it |
| `class` | Window class (`TEdit`, `Button`) or UI Automation type (`Edit`, `Button`) |
| `id` | Control id or automation id |
| `index` | Position among the matches, in reading order, from 0. `tree` shows the index of each control within its class |

`window` chooses the window by title or class. Without it, the step uses the front window that is enabled, which is normally the open dialog.

In Delphi, Lazarus, VB6 and other toolkits a label may not be a real control. Then `near` finds nothing: use `class` and `index`.

## Actions

| Action | Fields | What it does |
|---|---|---|
| `windows` | | Lists the open windows |
| `tree` | `window`, `all` | Lists controls with text, class, index, id and position |
| `get_text` | `target` | Reads one control |
| `click` | `target` | Presses a button, checkbox or link |
| `set_text` | `target`, `value`, `secret` | Fills in a field and reads it back |
| `select` | `target`, `value` | Chooses an item in a list |
| `click_xy` | `x`, `y`, `reason` | Clicks a point of the newest picture. Only for what is drawn and has no control |
| `key` | `value` | ENTER, ESC, TAB, F1 to F12, arrows, PGUP, PGDN, HOME, END, DELETE, BACKSPACE, SPACE |
| `type` | `value` | Types into the control that has the focus |
| `menu` | `path` | Runs an item of a native menu, for example `["File", "Open"]` |
| `wait_window` | `window`, `wait` | Waits for a window |
| `wait` | `seconds` | Waits. Prefer `wait_window` |
| `close` | `window` | Closes a window |
| `screenshot` | `window` | Takes a picture |

After each action the driver waits until the windows stop changing and the picture stops moving.

## Checks

| Check | Example |
|---|---|
| Text of a control | `{"action": "check", "target": {"near": "Total"}, "text": "27.00"}` |
| A window or control exists | `{"action": "check", "window": "re:warning"}` |
| It must not exist | `{"action": "check", "target": {"text": "Delete"}, "exists": false, "wait": 1}` |
| A line in a file the app wrote | `{"action": "check", "file": "data/people.csv", "text": "Mary Example"}`. The path starts at the working folder of the app |
| A line must not be in the file | The same, with `"exists": false`. A file that does not exist still fails, because the path may be wrong |
| An answer of the back end | `{"action": "check", "http": {"url": "/api/orders/1"}, "status": 200, "json": {"total": 27.0}}`. See [web-and-api.md](web-and-api.md) |
| A value that is drawn | `{"action": "check", "text": "11", "seen": "11"}`. Take a screenshot first, read it, and write in `seen` what is really there. The documents show that it was read in the picture |

For a database, run a read-only query with the project's own tool and write the result in `findings` or `summary`.

## Options for any step

| Field | Use |
|---|---|
| `note` | Title of the step in the documents |
| `slide` | `true` puts the step in the presentation. `"after"` shows the result of the click instead of the place of the click |
| `say` | What the training video says in this step. One short sentence |
| `training` | `false` leaves the step out of the training video |
| `record` | Seconds of movement to film after a `click`, `click_xy`, `key` or `menu` (up to 10). Use it when the screen moves: a chart, a counter, a panel that opens |
| `confirm` | Allows a click that looks irreversible |
| `wait` | Seconds to wait for the control (default 5) |
| `settle` | Seconds to wait for the screen to stop (default 8) |
| `optional` | A failure does not stop the list |
| `backend` | `win32` or `uia` |

## Which backend

`auto` uses window messages when the app has native controls (VCL, LCL, Windows Forms, MFC, VB6) and UI Automation when one window draws everything (WPF, Qt, Electron, JavaFX). Use `"backend": "uia"` in a step when `tree` shows too little.
