# Examples

Everything here was made by the skill. People, values and passwords are sample data.

## [desktop-delphi](desktop-delphi): a desktop app written in Delphi 2010

| File | What it is |
|---|---|
| [live-test.gif](desktop-delphi/live-test.gif), [mp4](desktop-delphi/live-test.mp4) | The test running |
| [manual.pdf](desktop-delphi/manual.pdf) | How to test with the skill, with the result of the test |
| [presentation.pdf](desktop-delphi/presentation.pdf) | The same subject for a meeting |
| [Play the training video](https://cdn.jsdelivr.net/gh/WashingtonFelipe/assisted-desktop-testing@main/examples/desktop-delphi/training.mp4), [file](desktop-delphi/training.mp4), [srt](desktop-delphi/training.srt) | Training video, narrated in Portuguese, with captions |
| [training_script.md](desktop-delphi/training_script.md) | Script for a narrator |
| [steps.json](desktop-delphi/steps.json), [notes.json](desktop-delphi/notes.json) | What the agent wrote to get there |

The documents are in Portuguese. The skill writes them in the language you ask for. The app itself is not part of this repository, so these steps are for reading.

## [improvements](improvements/README.md): suggestions shown in code

Before and after, in Delphi, Lazarus, C# and a back end.

## [csharp](csharp/steps.json), [lazarus](lazarus/steps.json) and [web-and-api](web-and-api/steps.json): run them yourself

`python tests/smoke.py`, in the root of the repository, compiles the C# sample (and the Lazarus one, if Lazarus is installed), starts the sample back end and runs the steps. Each app has one bug on purpose: the desktop app ignores discounts above 10%, the Lazarus app accepts a negative price, and the back end accepts an order with quantity zero.

## Português

Tudo aqui foi feito pela skill, com dados de exemplo. O manual e a apresentação ensinam a testar com ela. O [vídeo de treinamento](https://cdn.jsdelivr.net/gh/WashingtonFelipe/assisted-desktop-testing@main/examples/desktop-delphi/training.mp4) é narrado e legendado, e o roteiro de fala vai junto. Para rodar você mesmo, use `python tests/smoke.py`.
