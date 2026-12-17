# Use it with another technology

The user only has to ask: "Test this app made with X" or "Make the skill work with X". The rest is your job.

## Steps

1. **Try first.** Start the app and run `tree`. Most Windows toolkits need nothing new. If `tree` shows too little, repeat the step with `"backend": "uia"`.
2. **Prove it on something small.** Use the app of the user, or propose a sample with one field, one list, one button, one warning, one saved file and one bug on purpose. Creating the sample needs a yes.
3. **Run six things:** fill in a field, choose an item, click, read a warning, use the menu, check the saved file. The bug must be found.
4. **Write down what was different** with `adt.py learn --scope tool`.
5. **Something does not work?** Find out what the toolkit exposes: native windows, UI Automation, the page or the back end. Show the user what you would change in `scripts`, and wait for the answer. With the yes, make the smallest change, run `tests/smoke.py` and repeat the sample.
6. **Update the documents.** Add the technology to the list of the checked ones only after the run. Say what was not tested.

## Where each thing lives

| To support | File |
|---|---|
| Recognizing the project (extensions, frameworks, build command) | `scripts/adt_scan.py` |
| Finding and using controls of a desktop app | `scripts/adt_driver.py` |
| Pages in a browser | `scripts/adt_web.py` |
| A complete sample with its steps | `assets/sample-*` and `examples/*/steps.json` |

## A real case

Lazarus worked on the first try, except for one thing: the text of a warning could not be read, only its OK button. Windows draws that kind of warning itself. UI Automation could read it, so the driver now changes to it alone when it meets such a warning. It was one condition in `controls()`, and it also serves Delphi and C# programs that use the same kind of warning.

Not covered: systems other than Windows, and phone apps. A page can be tested at the size of a phone with `--size 390x844`.
