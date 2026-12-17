# Discovery: learn how this project works

`adt.py scan PROJECT` reads the files and writes `.assisted-testing/project-profile.json`. It reports facts and suggests a reading. Confirm the reading in the code before you rely on it.

## From one sentence to the right screen

"Test the order process" does not say where it is. Search the source, in this order: captions of menus and buttons, titles of windows, routes of the web app, names of tables. Use the words of the user, their singular and plural, and the language of the screens. Confirm by opening the screen. If two screens match, tell the user which two, and ask.

For the program, prefer the executable that the build command writes. Compare its date with the last change of the source: an old executable tests an old version.

## Read in this order

1. The files in `conventions.read_first` (AGENTS.md, CLAUDE.md, README and others). They are the rules of the team.
2. The entry point: where the program starts and which screen opens first.
3. The screen under test and one similar screen that was changed recently.
4. The place where that screen saves data.

## Decide where code belongs

| What the scan shows | What to do |
|---|---|
| Most code beside the forms, SQL inside them | Code-behind project. Make the change in the form unit, near similar code |
| Folders or units for services, repositories, models | Layered project. Put the rule in its layer and keep the form thin |
| Mixed | Open the last commits and copy what the team does today |

Do not "improve" the architecture during a test. A small change that looks like the rest of the project is easier to review.

## Encoding and line endings

`conventions.encoding` shows what the sources use. Old Delphi, VB6 and C++ projects are often ANSI. Open and save in the same encoding, and check the accents after the edit.

## Build

Use the script or command of the project (`build` in the profile). When several versions of a compiler are installed, find which one owns the project before building: the wrong one produces errors that look like broken code.

## Find out what the app touches

Before the first start, look for connection strings, configuration files and server names. Say which environment the app will use. If it is production or unknown, ask the user. Do not copy passwords from the files to your answers or documents.
