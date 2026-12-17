# Web pages and back ends

The steps, the evidence, the documents and the training video are the same as for a desktop app. Only `start` changes.

## Web page

```
adt.py doctor --web --install
adt.py start --url http://localhost:5173 --session DIR [--size 1280x720]
```

It uses the Edge or Chrome of this PC, without a window and with an empty profile. No login or cookie of the user is used. `--size 390x844` tests the page as a phone.

- `target` works as on the desktop: `text` (the name a person reads), `near` (the label), `class` (`button`, `textbox`, `combobox`, `checkbox`, `link`, `text`), `id` (the `id` or `data-testid`) and `index`.
- `window` chooses the tab by title or address.
- The address bar in the pictures is drawn, and hides what comes after `?`. The page below it is real.

| Action | Fields | What it does |
|---|---|---|
| `goto` | `url` | Opens another address of the app |
| `upload` | `target`, `value` | Chooses a file |
| `click` with `"dialog": "accept"` | | Answers yes to a confirmation of the browser. Without it the answer is no |

Every step also returns `problems`: script errors, failed requests and messages of the browser during that step. A page that looks right with a `500` behind it is a finding.

## Back end

`http` sends a request. Inside a `check` it compares the answer. Both work in any session, desktop included, so a screen and its server can be proved together. For a back end without a screen use `adt.py start --api http://localhost:5000 --session DIR`.

```json
[{"action": "http", "http": {"url": "/api/login", "json": {"user": "test", "password": "test"}}, "save": {"token": "data.token"}, "secret": true},
 {"action": "check", "http": {"url": "/api/orders/1", "headers": {"Authorization": "Bearer ${token}"}}, "status": 200, "json": {"total": 27.0, "items.0.product": "Coffee"}, "note": "The order is in the back end"},
 {"action": "check", "http": {"url": "/api/orders", "json": {"customer": "", "price": 1, "quantity": 1}}, "status": 400, "note": "The back end refuses an empty customer"}]
```

- `json` beside `http` holds the expected fields, by path. `json` inside `http` is what is sent.
- `save` keeps a field of the answer, used later as `${name}`. The answer of that step is hidden from the evidence.
- `method` is POST when there is something to send and GET otherwise.
- A request that deletes, or that changes data on a server that is not this PC, needs `"confirm": true`.

## What to look for

1. The normal path on the page, then the same record in the back end.
2. Each refusal of the page, sent straight to the back end. Validation that exists only on the page is a common and serious finding.
3. No login, expired login, and the login of a user without permission: expect 401 or 403.
4. A record that does not exist (404) and a body that is wrong (400), never 500.
5. The phone size, for pages the public uses.

Test only an environment the user pointed out as a test one. Do not load-test, and do not look for security flaws in a system the user does not own.

If the project already has its own test command, run it too and report its result. Do not rewrite its tests in another tool.
