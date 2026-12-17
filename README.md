# assisted-desktop-testing

An agent skill that runs an application and tests it live from one sentence, proves the result and writes the manual, the presentation and the training video. It covers Windows desktop apps, web pages and back ends.

Checked with Delphi 2010 (VCL), Lazarus 4.8 (LCL), C# Windows Forms, WPF and Avalonia, a web page and an HTTP back end. Qt, Electron, MFC, Java and VB6 use the same Windows interfaces and were not checked one by one.

Author: Washington Felipe Espírito Santo, OraSystems. Version 1.4.0. License: [MIT](LICENSE).

![Live test of a desktop app: the steps at the left, the app at the right](examples/desktop-delphi/live-test.gif)

## Watch it working

[![Training video: click to play](examples/desktop-delphi/training-poster.jpg)](https://cdn.jsdelivr.net/gh/WashingtonFelipe/assisted-desktop-testing@main/examples/desktop-delphi/training.mp4)

Click the image to play the narrated video (5 min 30 s, in Portuguese): from the request to the finished manual, including a failed test that is fixed and tested again. The skill made this video.

See the [examples](examples/README.md): steps, manual, presentation and training video made by the skill.

[Português](#português)

## Requirements

- Windows 10 or 11 and Python 3.9 or newer.
- Python packages: run `python scripts/adt.py doctor --install`.
- Web pages: `python scripts/adt.py doctor --web --install`. It uses the Edge or Chrome you already have.
- Optional: Edge or Chrome (PDF) and ffmpeg (MP4 and training video).

## Install: ask your AI

Paste this into the AI tool you use (Claude Code, Codex, Cursor, Gemini CLI or another that runs commands on your PC). Change the last line to your system:

```
Install the skill from https://github.com/WashingtonFelipe/assisted-desktop-testing
Clone it, read the README and run install.py for the tool you are.
Then use the skill: run the system in C:\MyProject and test the order process.
Give me the manual and the training video.
```

The AI reads `SKILL.md` right after the install, so the first test works without opening it again. It may stop once to ask if it can install the Python packages: answer yes, or add "you may install the Python packages it needs" to the request. From then on one sentence is enough: "Run the system and test the order process".

## Install by hand

```
git clone https://github.com/WashingtonFelipe/assisted-desktop-testing
cd assisted-desktop-testing
python install.py
```

`python install.py` copies the skill to the folder each tool reads. Use `--tool NAME` for one tool, `--project FOLDER` to share it with a team, or `--dest FOLDER` for any other tool.

| Tool | Inside a project | For the user | Source |
|---|---|---|---|
| Claude Code | `.claude/skills` | `~/.claude/skills` | [docs](https://code.claude.com/docs/en/skills) |
| Cursor | `.cursor/skills` | `~/.cursor/skills` | [docs](https://cursor.com/docs/skills.md) |
| OpenAI Codex | `.agents/skills` | `~/.agents/skills` | [docs](https://developers.openai.com/codex/skills) |
| Gemini CLI | `.gemini/skills` | `~/.gemini/skills` | [docs](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md) |
| Google Antigravity | `.agents/skills` | `~/.gemini/config/skills` | [docs](https://antigravity.google/docs/customization-discovery/) |
| GitHub Copilot, VS Code | `.github/skills` | `~/.copilot/skills` | [docs](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference) |
| Grok Build | use `--dest` | use `--dest` | [changelog](https://x.ai/build/changelog) |

Grok Build reads skills, but we did not find its folder in the official documentation. Check it with the `/skills` command and use `--dest`.

The format is the open [Agent Skills specification](https://agentskills.io/specification): one `SKILL.md`, with `scripts`, `references` and `assets` read only when needed.

## Use

Ask your agent: "Run the system and test the order process", "Test this page and check if the back end refuses the same things", or "Make a training video of how to register a customer, narrated".

It asks before creating or changing anything in your project. After a test it can suggest what would make the project easier to test, and it waits for your answer.

See [how each suggestion looks in code](examples/improvements/README.md).

To try it without a project of your own, compile `assets/sample-app/SampleOrders.cs` (C#) or `assets/sample-lazarus/products.lpi` (Lazarus), or run `python assets/sample-web/app.py`. Each has one bug on purpose.

## It continues until it passes

Every round returns what passed and what failed, with the expected value, the value found and the picture. The agent starts the next round from that answer:

1. `adt.py result` returns the round and the next action.
2. The agent finds the cause. It changes the source only if you allowed it: "test and fix until it works" is a yes, "test" is not.
3. `adt.py retest` repeats the same steps on the new build and compares: fixed, broken, still failing.
4. It stops when everything passed, or when the same check failed in three rounds. Then it shows what was tried.

The manual and the presentation include the table of the rounds. Details in [rounds.md](references/rounds.md).

## Another technology? Just ask

"Test this app made with X" is enough. The skill tries it first, proves it on a small screen and records what was different. If something is missing, it shows what it would change in itself and waits for your yes. See [new-technology.md](references/new-technology.md).

## Privacy

Everything runs on your PC. The skill uses the network only for the app you test, for the Python packages when you ask for them, and for ElevenLabs if you choose that voice: then the sentences of the narrator go to that service. Look at the pictures before you share a document.

---

## Português

Skill que executa o sistema e testa ao vivo a partir de uma frase, prova o resultado e entrega manual, apresentação e vídeo de treinamento. Cobre sistemas desktop do Windows, páginas web e backend.

Conferida com Delphi 2010 (VCL), Lazarus 4.8 (LCL), C# Windows Forms, WPF e Avalonia, uma página web e um backend HTTP. Qt, Electron, MFC, Java e VB6 usam as mesmas interfaces do Windows e não foram conferidos um a um.

Autor: Washington Felipe Espírito Santo, OraSystems. Versão 1.4.0. Licença: [MIT](LICENSE). Veja os [exemplos](examples/README.md).

**Vídeo:** [assista ao teste funcionando](https://cdn.jsdelivr.net/gh/WashingtonFelipe/assisted-desktop-testing@main/examples/desktop-delphi/training.mp4) (5 min 30 s, narrado em português).

**Precisa de:** Windows 10 ou 11 e Python 3.9 ou mais novo. Os pacotes são instalados com `python scripts/adt.py doctor --install`. Para páginas web, acrescente `--web`. Edge ou Chrome geram o PDF, e o ffmpeg gera o MP4 e o vídeo de treinamento.

**Instalar: peça à sua IA.** Cole isto na ferramenta que você usa (Claude Code, Codex, Cursor, Gemini CLI ou outra que execute comandos no seu computador) e troque a terceira linha pelo seu sistema:

```
Instale a skill de https://github.com/WashingtonFelipe/assisted-desktop-testing
Clone, leia o README e execute o install.py para a ferramenta que você é.
Depois use a skill: execute o sistema em C:\MeuProjeto e teste o processo de pedido.
Quero o manual e o vídeo de treinamento.
```

Ela pode parar uma vez para perguntar se pode instalar os pacotes do Python: responda que sim. Daí em diante basta uma frase: "Execute o sistema e teste o processo de pedido".

**Instalar à mão:** `python install.py` copia a skill para a pasta que cada ferramenta lê (tabela acima). Use `--tool NOME` para uma ferramenta, `--project PASTA` para dividir com a equipe e `--dest PASTA` para qualquer outra. No Grok Build, confirme a pasta com o comando `/skills`, porque não a encontramos na documentação oficial.

**Usar:** peça ao seu agente, por exemplo: "Execute o sistema e teste o processo de pedido", "Teste essa página e veja se o backend recusa as mesmas coisas", ou "Faça um vídeo de treinamento de como cadastrar um cliente, narrado".

**Vídeo de treinamento:** o padrão é só legendado. Se quiser narração, a própria skill narra com uma voz do Windows, sem internet e sem conta, com uma voz natural pela sua conta da ElevenLabs, ou com a sua gravação.

**Autorização:** ela pergunta antes de criar ou alterar qualquer coisa no projeto. Depois do teste, pode sugerir o que deixaria o projeto mais fácil de testar, e espera a sua resposta. Veja [como cada sugestão fica no código](examples/improvements/README.md).

**Continua até dar certo:** cada rodada devolve o que passou e o que falhou, com o esperado, o encontrado e o print. A IA parte dessa resposta: acha a causa, corrige se você autorizou, testa de novo os mesmos passos e compara com a rodada anterior (o que foi corrigido, o que quebrou, o que continua falhando). "Teste e corrija até funcionar" autoriza a correção. "Teste" não autoriza: ela devolve a causa e a proposta, e espera. Para quando tudo passa ou quando a mesma conferência falha em três rodadas. Detalhes em [rounds.md](references/rounds.md).

**Outra tecnologia? É só pedir:** "Teste este sistema feito em X". A skill tenta primeiro, prova em uma tela pequena e anota o que foi diferente. Se faltar algo, mostra o que mudaria nela mesma e espera o seu sim. Passo a passo em [new-technology.md](references/new-technology.md).

**Privacidade:** tudo roda no seu computador. A skill só usa a rede para falar com o sistema testado, para baixar os pacotes do Python, quando você pede, e para a ElevenLabs, se você escolher essa voz: aí as falas vão para esse serviço. Olhe os prints antes de enviar um documento a alguém.
