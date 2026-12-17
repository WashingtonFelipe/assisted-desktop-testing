# Training video

A training video teaches one process. It is made from a session that already ran, so there is nothing to record again: each step is a scene, with the app on a PC desktop, the step number, a title, one sentence and a progress bar.

```
adt.py training --session DIR --notes notes.json --lang pt-BR --out FOLDER
```

It writes `training.mp4`, `training.srt` (subtitles) and `training_script.md` (the narration script, one line per scene). It needs ffmpeg on the PATH or in `ADT_FFMPEG`.

## Captions or narrator

| Wanted | Option | What happens |
|---|---|---|
| Captions only | none (default) | Each scene stays long enough to be read |
| Narrated by the skill | `--voice auto` | A voice of Windows in the language of the video. Offline, no account, no cost |
| One specific voice | `--voice Daniel` | Any part of the name. A wrong name lists the voices of this PC |
| A natural voice of ElevenLabs | `--voice elevenlabs:VOICE_ID` | Needs the account of the user. The sentences are sent to that service and spend its credits |
| The voice of a person or of another program | `--audio FOLDER` | One file per scene, named as in the script: `001.mp3`, `002.wav` |

With a narrator, each scene lasts as long as its sentence. The captions stay on the screen in both cases.

Windows voices are clear but plain. For a public video, offer the natural voice or a person.

With ElevenLabs:
- The key is read only from the environment variable `ELEVEN_KEY`, set by the user in their own terminal. Never ask for it in the chat, never write it to a file and never print it.
- Run first with `--count`: it tells how many characters will be sent (`to_send`). Show the number and wait for a yes.
- Each sentence is kept in `voice_cache` inside the output folder. Running again sends only what changed.
- The model comes after a second colon: `elevenlabs:VOICE_ID:MODEL`.
- The expressive models (not `eleven_multilingual_v2`) follow a tone. Put `"tone": "friendly, confident"` in the notes, and another one in a scene or step that asks for it, such as `"serious"` for an error. It never appears in the captions.

## Write the scenes

1. Run the process once, with the `note` and `say` of each step:

   ```json
   {"action": "click", "target": {"text": "Save"}, "note": "Click Save", "say": "When everything is filled in, click Save."}
   ```

2. Leave out what teaches nothing with `"training": false`. Failed steps are left out automatically. After the run, you may still edit `say`, `note` and `training` in `steps.jsonl` of the session. Never edit the results.
3. Where the screen moves, add `"record": 3` to the step.
4. In `notes.json`, `title` and `goal` make the first card and `closing` (a list) makes the last one. `say` and `closing_say` are what the narrator says there.
5. To show something before or after the app, add scenes to `opening` and `ending`. A scene has a picture or a terminal:

   ```json
   {"title": "Ask in your own words", "code": "> Test the orders screen", "say": "Start by asking for the test."}
   ```

   `"motion": ["p1.png", "p2.png"]` shows pictures in sequence between `image` and `after`, ten per second: for example, the pages of the manual being turned.

Pictures taken by another tool also work, without a session: `adt.py training --scenes scenes.json --out FOLDER`, with `{"title": "...", "goal": "...", "closing": ["..."], "scenes": [{"image": "a.png", "title": "...", "say": "...", "mark": [x, y, width, height]}]}`.

## Make it good

- One video, one process. Say at the start what the person will be able to do.
- One sentence per step, and say what to do: "Click Save".
- Show what the app refuses too, with the message on the screen.
- Use sample data only.
- If the narrator reads an acronym badly, put the right sound in `voice` of an `opening` or `ending` scene, or in the step. For the first and the last screen, use `voice` and `closing_voice` in the notes. The caption keeps the text of `say`.
- Watch and listen to the whole video before you deliver it. If you cannot listen, tell the user that nobody has listened to it yet.
