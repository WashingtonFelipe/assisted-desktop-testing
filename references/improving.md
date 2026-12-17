# Make the project easier to test

`adt.py suggest --project PROJECT` reads the profile and the sessions that already ran, and returns suggestions with `evidence`, `benefit` and `what_would_change`. It changes nothing. Run it after at least one test, because most of the evidence comes from the steps.

## How to present

1. Choose the two or three with the best benefit for this project. Do not paste the whole list.
2. For each one say what you saw, what improves, and exactly what would be created or changed, with paths.
3. Show the code, before and after, in the style of the project. Short: only the lines that matter.
4. Say which one you would do first, and why.
5. End with one question and stop.

Add your own suggestions from what you read in the project, with the same three parts. Without evidence it is an opinion: leave it out.

## After the answer

| The user says | Do |
|---|---|
| Yes to one item | Only that item, in the way the project does it. Prove it, and show the difference |
| Always do this | Do it, and record it with `adt.py allow`, with the words of the user |
| Not now | Nothing. Do not repeat the same suggestion in the next test, unless the evidence got worse |
| Stop doing it | `adt.py allow --rule "..." --revoke` |

## What usually pays off

- **Desktop:** names for fields and for what is drawn, one line in a log when something is saved, a command line option to open with a test database.
- **Web page:** `data-testid` on the main controls, labels linked to their fields.
- **Back end:** the same refusals as the screen, an address that says the version and the environment, a way to create and remove a test record.
- **All:** one automatic test for each bug already fixed, and the approved steps kept as a regression test.

## In code

| Suggestion | What it looks like |
|---|---|
| Delphi, Lazarus: fixed number for a field | `SetWindowLong(EdName.Handle, GWL_ID, 101);` and the step uses `{"id": "101"}` |
| Delphi: total that can be read | `PnlList.Caption := Format('People: %d', [Count]);`, in a panel that does not draw its caption |
| C#: rule outside the click | `CustomerRules.Validate(name)`, with a test that needs no screen |
| Web page: name for a control | `<button data-testid="save">` |
| Back end: same refusal as the screen | answer 400 when the quantity is not greater than zero |

The author keeps the full examples, before and after, in `examples/improvements` of the repository. They show the form. Write yours with the names and the style of the project.

Start small. One test that runs every day is worth more than a framework nobody uses.
