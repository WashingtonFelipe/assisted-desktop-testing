# Troubleshooting

| What you see | Usual cause | What to do |
|---|---|---|
| `the app opened no window` | Wrong working folder, missing DLL, or the app found another copy of itself running | Use `--cwd`, look at `driver.log`, start the app by hand once |
| `control ... not found` | A message is in front, the label is not a real control, or the screen has not opened | Open the `problem` picture, run `windows` and `tree` |
| `near` finds nothing | Labels are drawn (Delphi and Lazarus `TLabel`, VB6) | Use `class` and `index` |
| `nothing changed on the screen` | The button is drawn inside a bigger control | See the red frame and use `click_xy` on the button |
| `tree` shows one window only | The toolkit draws everything | `"backend": "uia"`; if it is still empty, `click_xy` |
| Text is on the screen but is not saved | The app only reacts to real typing | Click the field, use `type`, then `key` TAB |
| A number is wrong only in the picture | Picture taken during an animation | Add a `wait` step before the check |
| Empty or black picture, but the checks work | The graphics card draws the window and the hidden desktop does not show it. Common in WPF | Start with `--aside`: the app runs on the normal desktop, beyond the edge of the monitors. A button appears on the taskbar. If it is still empty, use `--visible` after telling the user |
| `playwright is missing` | The web part is optional | `adt.py doctor --web --install` |
| A web control is not found | It is inside a list that opens first, or it has no name | Click what opens it, run `tree`, use `id` or `class` and `index` |
| `the control or its window is disabled` | Another window must be answered first | Run `windows` and answer it |
| `timeout` | The app is working or waits for an answer | Send `windows` with a larger `--timeout` |
| Nothing answers when the app runs as administrator | Windows blocks messages from a normal process | Ask the user to run the agent with the same rights |
| `--install` fails | Python without ready-made packages, common in 32-bit versions | Use a 64-bit Python |
| The session folder is refused | It has evidence of an earlier test | Use a new folder |

## Limits

- Runs on Windows only. A desktop app must be able to run in the same user session.
- Checked with Delphi VCL, Lazarus LCL, Windows Forms, WPF, Avalonia, a web page and an HTTP back end. Other toolkits use the same Windows interfaces, but confirm on the first screen. See [new-technology.md](new-technology.md).
- Games and other exclusive full-screen programs are not supported.
- Printing, file dialogs and drivers depend on the machine. Test them, and report what could not be covered.
