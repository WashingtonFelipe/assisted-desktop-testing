"""Training video of a process: the app on a PC desktop, one caption per step, narration script, subtitles and optional narrator.

Scenes come from a session (the steps already recorded) or from a scenes file, so pictures taken by any other tool also work:

    {"title": "...", "goal": "...", "app": "...", "closing": ["..."],
     "scenes": [{"image": "a.png", "after": "b.png", "title": "Click Save", "say": "What the voice says", "mark": [x, y, width, height]},
                {"code": "python adt.py scan PROJECT", "title": "...", "say": "..."}]}

A scene shows a picture or, with "code", a terminal. "motion" is a list of pictures shown between "image" and "after", ten per second. "voice" replaces "say" for the narrator only, to spell what reads badly.
In notes.json, "opening" and "ending" are lists of scenes shown before and after the steps of the session.

Narrator: without an option the video has captions only. --voice auto uses a voice of Windows in the language of the video, offline and free.
--voice NAME chooses one. --voice elevenlabs:VOICE_ID[:MODEL] uses that service; its key is read only from ELEVEN_KEY, and what was
already generated is kept in OUT/voice_cache and not paid again. --audio DIR uses your own files, one per scene: 001.mp3, 002.wav... as numbered in the narration script.
"""
import glob, hashlib, json, os, shutil, subprocess, tempfile, textwrap, urllib.error, urllib.request
from PIL import Image, ImageDraw
import adt_film as F

SIZE, FPS, RATE = (1920, 1080), 10, 44100
TXT = {'en': dict(kind='TRAINING', end='Summary', script='Narration script', scene='Scene', time='Time', shows='On screen', say='Voice', how='Record one file per scene, named with the scene number (001.mp3), and run again with --audio FOLDER.'),
       'pt-BR': dict(kind='TREINAMENTO', end='Resumo', script='Roteiro de fala', scene='Cena', time='Tempo', shows='Na tela', say='Fala',
                     how='Grave um arquivo por cena, com o número da cena no nome (001.mp3), e rode de novo com --audio PASTA.')}


def from_session(session, notes, lang):
    t, N = F.TXT.get(lang, F.TXT['en']), {}
    if notes:
        with open(notes, encoding='utf-8-sig') as f:
            N = json.load(f)
    path, scenes = lambda n: os.path.join(session, 'shots', n), []
    for r in F.records(session):
        s = r['step']
        if not r['ok'] or s.get('training') is False or not r.get('shot'):      # a training shows how to do it, not what went wrong
            continue
        scenes.append({'image': path(r.get('before') or r['shot']), 'after': path(r['shot']) if r.get('before') else None, 'motion': [path(p) for p, _ in F.motion(r, FPS)], 'title': F.name(s, t), 'say': s.get('say', ''), 'voice': s.get('voice'), 'tone': s.get('tone')})
    folder = os.path.dirname(os.path.abspath(notes)) if notes else ''
    extra = lambda k: [{**s, **{f: os.path.join(folder, s[f]) for f in ('image', 'after') if s.get(f)}, **({'motion': [os.path.join(folder, p) for p in s['motion']]} if s.get('motion') else {})} for s in N.get(k, [])]
    closing = N.get('closing') or N.get('summary') or []
    return {'title': N.get('title') or os.path.basename(session), 'goal': N.get('goal', ''), 'app': N.get('app', ''), 'closing': [closing] if isinstance(closing, str) else closing,
            'say': N.get('say'), 'voice': N.get('voice'), 'tone': N.get('tone'), 'closing_voice': N.get('closing_voice'), 'closing_say': N.get('closing_say'), 'scenes': extra('opening') + scenes + extra('ending')}


def wrap(d, text, font, width):
    """wraps by real width, not by number of letters"""
    lines = ['']
    for word in str(text).split():
        new = (lines[-1] + ' ' + word).strip()
        if d.textlength(new, font=font) <= width or not lines[-1]:
            lines[-1] = new
        else:
            lines.append(word)
    return lines


def screen(wall, app_name, image, mark, number, total, title, say, code=None):
    im = wall.copy()
    W, H = SIZE
    if code:
        a = F.terminal(code)
    else:
        with Image.open(image) as a:
            a = a.convert('RGB')
    if mark:
        x, y, w, h = mark
        ImageDraw.Draw(a).rectangle((x - 3, y - 3, x + w + 3, y + h + 3), outline=(220, 38, 38), width=3)
    k = min(1640 / a.width, 800 / a.height, 1.25)
    if k != 1:
        a = a.resize((int(a.width * k), int(a.height * k)), Image.LANCZOS)
    F.window(im, a, (W - a.width) // 2, 28 + (800 - a.height) // 2)
    box = Image.new('RGB', (1500, 168), (14, 42, 92))
    d = ImageDraw.Draw(box)
    d.rounded_rectangle((28, 30, 92, 94), 12, fill=(251, 191, 36))
    d.text((60, 62), str(number), font=F.font(32, 'segoeuib.ttf'), fill=(14, 42, 92), anchor='mm')
    size = next((s for s in (34, 30, 26) if d.textlength(title, font=F.font(s, 'segoeuib.ttf')) < 1340), 24)
    if say:
        d.text((116, 22), title, font=F.font(size, 'segoeuib.ttf'), fill='white')
        f = next((F.font(s) for s in (24, 21, 18) if len(wrap(d, say, F.font(s), 1340)) <= 2), F.font(18))
        for i, line in enumerate(wrap(d, say, f, 1340)[:3]):
            d.text((116, 74 + i * int(f.size * 1.35)), line, font=f, fill=(205, 218, 242))
    else:
        d.text((116, 62), title, font=F.font(size, 'segoeuib.ttf'), fill='white', anchor='lm')
    d.rectangle((0, 160, 1500, 168), fill=(38, 72, 136))
    d.rectangle((0, 160, 1500 * number // total, 168), fill=(251, 191, 36))
    F.window(im, box, (W - 1500) // 2, 848)
    F.taskbar(im, app_name)
    return im


def card(kicker, title, lines, big=True):
    """opening and closing, in the look of the presentation"""
    im = Image.new('RGB', SIZE, (14, 42, 92))
    d = ImageDraw.Draw(im)
    d.ellipse((1180, -280, 2120, 660), fill=(23, 57, 122))
    d.text((120, 250), kicker, font=F.font(26, 'segoeuib.ttf'), fill=(251, 191, 36))
    y = 300
    for line in wrap(d, title, F.font(76 if big else 60, 'segoeuib.ttf'), 1400)[:3]:
        d.text((120, y), line, font=F.font(76 if big else 60, 'segoeuib.ttf'), fill='white')
        y += 92
    y += 34
    for x in lines[:5]:
        if not big:
            d.rounded_rectangle((122, y + 14, 138, y + 30), 4, fill=(251, 191, 36))
        for line in wrap(d, x, F.font(34), 1380)[:3]:
            d.text((120 if big else 166, y), line, font=F.font(34), fill=(205, 218, 242))
            y += 46
        y += 14
    return im


def stamp(s, sep=','):
    ms = int(round(s * 1000))
    return '%02d:%02d:%02d%s%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, sep, ms % 1000)


def voice(exe, folder, count):
    """scene number -> sound, as raw mono 16 bit"""
    r = {}
    for n in range(1, count + 1):
        hit = [f for f in glob.glob(os.path.join(folder, '%03d.*' % n)) if f.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg'))]
        if hit:
            r[n] = subprocess.run([exe, '-loglevel', 'error', '-i', hit[0], '-f', 's16le', '-ac', '1', '-ar', str(RATE), '-'], capture_output=True, check=True).stdout
    return r


SPEAK = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime]
[void][Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType=WindowsRuntime]
$task = [System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | select -First 1
function Wait-Op($op, $type) { $t = $task.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(); $t.Result }
$job = [IO.File]::ReadAllText($env:ADT_SPEAK) | ConvertFrom-Json
$all = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices
$v = if ($job.voice -eq 'auto') { @($all | ? { $_.Language -eq $job.lang }) + @($all | ? { $_.Language.Split('-')[0] -eq $job.lang.Split('-')[0] }) } else { @($all | ? { $_.DisplayName -like ('*' + $job.voice + '*') }) }
if (-not $v) { [Console]::Error.Write('voices of this PC: ' + (($all | % { $_.DisplayName + ' (' + $_.Language + ')' }) -join ', ')); exit 3 }
$s = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$s.Voice = @($v)[0]
$n = 0
foreach ($text in $job.texts) {
  $n++
  $r = Wait-Op ($s.SynthesizeTextToStreamAsync($text)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
  $d = New-Object Windows.Storage.Streams.DataReader($r.GetInputStreamAt(0))
  [void](Wait-Op ($d.LoadAsync([uint32]$r.Size)) ([uint32]))
  $b = New-Object byte[] ([int]$r.Size)
  $d.ReadBytes($b)
  [IO.File]::WriteAllBytes((Join-Path $job.out ('{0:d3}.wav' -f $n)), $b)
}
$s.Voice.DisplayName
"""


def eleven(chosen):
    """elevenlabs:VOICE_ID[:MODEL] -> voice, model, settings"""
    part = chosen.split(':') + ['']
    if not part[1].isalnum():
        raise ValueError('use --voice elevenlabs:VOICE_ID')
    model = part[2] or 'eleven_multilingual_v2'
    return part[1], model, {'stability': .4, 'similarity_boost': .8, **({'style': .35, 'use_speaker_boost': True} if model.endswith('_v2') else {})}


def cached(text, cache, chosen):
    key = json.dumps([*eleven(chosen), text], ensure_ascii=False, sort_keys=True)
    return os.path.join(cache, hashlib.sha256(key.encode('utf-8')).hexdigest()[:24] + '.mp3')


def narrate_eleven(texts, folder, cache, chosen):
    """natural voice: the sentences leave the PC; the key is never written or shown"""
    voice_id, model, settings = eleven(chosen)
    os.makedirs(cache, exist_ok=True)
    for n, text in enumerate(texts, 1):
        path = cached(text, cache, chosen)
        if not os.path.exists(path):
            key = os.environ.get('ELEVEN_KEY', '').strip()
            if not key:
                raise ValueError('ELEVEN_KEY is empty: the user sets it in the terminal, and never sends it in the chat')
            req = urllib.request.Request('https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_128' % voice_id, headers={'xi-api-key': key, 'Content-Type': 'application/json'},
                                         data=json.dumps({'text': text, 'model_id': model, 'voice_settings': settings}).encode('utf-8'))
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    sound = r.read()
            except urllib.error.HTTPError as e:
                raise ValueError('ElevenLabs refused scene %d (HTTP %d): %s' % (n, e.code, e.read().decode('utf-8', 'replace')[:300].replace(key, '***')))
            with open(path + '.part', 'wb') as f:
                f.write(sound)
            os.replace(path + '.part', path)
        shutil.copy(path, os.path.join(folder, '%03d.mp3' % n))
    return 'ElevenLabs ' + model


def narrate(texts, folder, lang, chosen):
    """one WAV per scene with a voice of Windows; nothing leaves the PC"""
    job = os.path.join(folder, 'job.json')
    with open(job, 'w', encoding='utf-8') as f:
        json.dump({'texts': texts, 'out': folder, 'lang': {'en': 'en-US'}.get(lang, lang), 'voice': chosen}, f, ensure_ascii=False)
    r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', SPEAK], capture_output=True, text=True, errors='replace', env={**os.environ, 'ADT_SPEAK': job})
    if r.returncode:
        raise ValueError('no voice for "%s". %s. Another one can be added in the speech settings of Windows' % (chosen, r.stderr.strip()[:400]) if r.returncode == 3 else 'the voice of Windows failed: ' + r.stderr.strip()[:400])
    return r.stdout.strip()


def build(data, out, lang='en', wallpaper=None, audio=None, speaker=None, count=False):
    t, exe = TXT.get(lang, TXT['en']), F.ffmpeg()
    if not data['scenes']:
        raise ValueError('no scenes to show')
    if not exe:
        raise ValueError('the training video needs ffmpeg: put it on the PATH or in ADT_FFMPEG')
    os.makedirs(out, exist_ok=True)
    wall, total = F.wallpaper(wallpaper, SIZE), len(data['scenes'])
    L = [dict(title=data['title'], say=data.get('say') or data['goal'], voice=data.get('voice'), show=[card(t['kind'] + (' · ' + data['app'] if data.get('app') else ''), data['title'], [data['goal']])])]
    for i, s in enumerate(data['scenes'], 1):
        make = lambda p, mark=None, i=i, s=s: screen(wall, data.get('app') or 'A', p, mark, i, total, s['title'], s.get('say', ''), s.get('code'))
        L.append(dict(title=s['title'], say=s.get('say') or s['title'], voice=s.get('voice'), tone=s.get('tone'), show=[make(s.get('image'), s.get('mark'))] + ([make(s['after'])] if s.get('after') else []), motion=[(make, p) for p in s.get('motion', [])]))
    if data.get('closing'):
        L.append(dict(title=t['end'], say=data.get('closing_say') or ' '.join(data['closing']), voice=data.get('closing_voice'), show=[card(t['kind'], t['end'], data['closing'], False)]))
    who, cache = None, os.path.join(out, 'voice_cache')
    texts = [x.get('voice') or x['say'] for x in L]
    service = bool(speaker) and speaker.startswith('elevenlabs:')
    if service and not eleven(speaker)[1].endswith('_v2'):                  # these models follow a tone written in brackets; the caption does not show it
        texts = ['[%s] %s' % (tone, x) if tone else x for x, tone in zip(texts, [y.get('tone') or data.get('tone') for y in L])]
    if count:
        new = [x for x in texts if not (service and os.path.exists(cached(x, cache, speaker)))]
        return {'ok': True, 'scenes': len(texts), 'characters': sum(map(len, texts)), 'to_send': sum(map(len, new)) if service else 0}
    if speaker and not audio:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            who = narrate_eleven(texts, folder, cache, speaker) if service else narrate(texts, folder, lang, speaker)
            sound = voice(exe, folder, len(L))
    else:
        sound = voice(exe, audio, len(L)) if audio else {}
    if audio and not sound:
        raise ValueError('no sound found in %s: expected 001.mp3, 002.mp3...' % audio)
    video, pcm, clock, srt, rows = os.path.join(out, 'training.mp4'), os.path.join(out, 'voice.raw'), 0.0, [], []
    p = subprocess.Popen([exe, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % SIZE, '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                          '-crf', '20', '-movflags', '+faststart', video], stdin=subprocess.PIPE)
    with open(pcm, 'wb') as raw:
        for n, x in enumerate(L, 1):
            spoken = len(sound.get(n, b'')) / 2 / RATE
            moving = x.get('motion') or []
            secs = max(spoken + .6, 2.0) if spoken else max(2.4, len(x['say'].split()) / 2.4 + .8)      # time to read, or the length of the voice
            count = max(round(secs * FPS), len(moving) + 2 * FPS if moving else 0)
            after = min(round(1.4 * FPS), count // 2) if len(x['show']) > 1 else 0
            last = None, b''
            first = FPS if moving else count - after                          # the click, then the movement, then the result
            for im, k in [(x['show'][0], first)] + [(m, 1) for m in moving] + [(x['show'][-1], count - first - len(moving))]:
                if isinstance(im, tuple):                                      # movement is drawn one picture at a time, to spare memory
                    if im[1] != last[0]:
                        last = im[1], im[0](im[1]).tobytes()
                    b = last[1]
                else:
                    b = im.tobytes()
                for _ in range(k):
                    p.stdin.write(b)
            secs = count / FPS
            b = sound.get(n, b'')
            raw.write(b + b'\0' * (int(secs * RATE) * 2 - len(b)))
            srt.append('%d\n%s --> %s\n%s\n' % (n, stamp(clock), stamp(clock + secs - .1), '\n'.join(textwrap.wrap(x['say'], 84))))
            rows.append('| %03d | %s | %s | %s |' % (n, stamp(clock, '.')[3:8], x['title'].replace('|', '/'), x['say'].replace('|', '/')))
            clock += secs
    p.stdin.close()
    if p.wait():
        raise ValueError('ffmpeg could not write the video')
    if sound:
        mixed = os.path.join(out, 'training_voice.mp4')
        subprocess.run([exe, '-y', '-loglevel', 'error', '-i', video, '-f', 's16le', '-ac', '1', '-ar', str(RATE), '-i', pcm, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', mixed], check=True)
        os.replace(mixed, video)
    os.remove(pcm)
    r = {'ok': True, 'video': video, 'seconds': round(clock, 1), 'scenes': len(L), 'voice_scenes': len(sound), 'narrator': who or ('files' if sound else None), 'subtitles': os.path.join(out, 'training.srt'), 'script': os.path.join(out, 'training_script.md')}
    with open(r['subtitles'], 'w', encoding='utf-8') as f:
        f.write('\n'.join(srt))
    with open(r['script'], 'w', encoding='utf-8') as f:
        f.write('# %s: %s\n\n%s\n\n| %s | %s | %s | %s |\n|---|---|---|---|\n%s\n' % (t['script'], data['title'], t['how'], t['scene'], t['time'], t['shows'], t['say'], '\n'.join(rows)))
    missing = [n for n in range(1, len(L) + 1) if sound and n not in sound]
    return {**r, **({'without_voice': missing} if missing else {})}
