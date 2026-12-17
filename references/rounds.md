# Rounds: what the test returns and how it continues

A test is a loop, not one shot. Each round returns what was proved in a form the agent can read, and the next round starts from that answer.

```
run the steps -> result -> all passed? -> document
                   |
                   no -> cause -> fix (if the user allowed it) -> build -> retest -> result ...
```

## What comes back

Each `step` answers at once with what happened to every step. At the end of the round, ask for the whole:

```
adt.py result --session PROJECT/.assisted-testing/sessions/01
```

| Field | Meaning | What you do with it |
|---|---|---|
| `verdict` | `passed`, `failed` or `no verdict` | `no verdict` means that nothing was checked: add checks |
| `passed` | Checks that were right | Tell the user exactly these, not "everything works" |
| `failed` | For each one: `expected`, `observed` or `error`, the `picture` and the `steps_before` | It is the starting point to find the cause |
| `fixed` | Failed in the round before, right now | The fix worked |
| `broken` | Right in the round before, failed now | The fix broke something, or the data of the last round was left behind |
| `still_failing`, `rounds_failing` | Failed again, and how many times in a row | The cause is another one |
| `not_run_this_time` | Checked before and not now | Run it before saying that it passed |
| `next` | The next action | Follow it |

The same answer is kept in `result.json`, in the session folder. Another agent, or you in another conversation, can continue from there.

## The next round

1. **Cause.** Open the `picture`, read `expected` and `observed`, and look in the source for what produces that value. Say the cause in one sentence before changing anything.
2. **Permission.** "Test and fix until it works" allows the fixes of that process. "Test" alone does not: return the result with the cause and the proposed change, and wait.
3. **One fix**, in the style of the project. Build.
4. **Same starting point.** Remove or restore the test data of the round before, only what the test itself created. Otherwise a count or a duplicate fails for a reason that is not the app.
5. **Retest.** It opens the app again, repeats the recorded steps in a new session and compares:

   ```
   adt.py retest --from PROJECT/.assisted-testing/sessions/01 --session PROJECT/.assisted-testing/sessions/02
   ```

   Use `--exe` when the new build is in another place. Use `--steps steps.json` when the steps changed, when the first round stopped in the middle, or when there is a password, which is never recorded.
6. Read the new result and repeat.

## When to stop

- **Passed**: every check of the round before ran again and is right. Then `finish`. The manual and the presentation show the table of the rounds: when, what failed, the result.
- **The same check failed in three rounds**: stop. The cause is not understood. Show what was tried, what was seen and what is missing.
- **The fix needs a decision** (a rule of the business, a database change, another system): stop and ask.

Never change a check so that it passes. If the check was wrong, say so and say why.

## Example, with the Lazarus sample

| Round | Returned | What was done |
|---|---|---|
| 1 | `failed`: a negative price was accepted | Cause: the code only asked if it was a number. Added the refusal and compiled |
| 2 | `fixed`: the negative price. `broken`: the bar shows 3 products, expected 1 | Cause: the products of round 1 were still in the file. Removed the test file |
| 3 | `passed`: 4 of 4 | Documented |
