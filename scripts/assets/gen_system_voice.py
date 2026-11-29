"""Voice 天枢's lines in the main story (system_alert title + text, system_choice prompt) with Seed-TTS 3.0 via
OpenRouter, add a light "system" treatment with ffmpeg, and tag each node with  "voice": "/assets/voice/tianshu/<hash>.mp3".

File names hash voice + spoken text, so re-running only renders new or edited lines (and drops tags whose
text no longer matches). Needs ffmpeg.
usage: python3 scripts/assets/gen_system_voice.py [--dry]
"""
import concurrent.futures as cf
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
STORY = ROOT / 'content/stories/stories.json'
OUT = ROOT / 'client/public/assets/voice/tianshu'
URL = '/assets/voice/tianshu'

VOICE = 'multi_female_zhixingnv_v3_uranus_bigtts'  # 知性女: cool, articulate — 天枢's voice
INSTRUCTIONS = '冷静、克制、略带金属感的系统播报，像高级人工智能，字字清晰，语速适中偏快'
# band-limit + faint digital chorus + short slap echo, then loudness-normalise
FX = 'highpass=f=140,lowpass=f=8500,chorus=0.7:0.85:22:0.25:0.3:2,aecho=0.85:0.5:45:0.18,loudnorm=I=-16:TP=-1.5'
MAX_CHARS = 170  # very long data dumps are cut at a sentence end; the panel still shows everything


def speech_text(node):
    if node['type'] == 'system_alert':
        raw = f"{node.get('title') or ''}。{node.get('text') or ''}"
    else:
        raw = node.get('title') or node.get('text') or ''
    t = raw.replace('**', '').replace('`', '')
    t = re.sub(r'】(?=[^\s，。！？；：、）])', '，', t)
    t = re.sub(r'[【】「」『』]', '', t)
    t = re.sub(r'(\d)\s*[–~-]\s*(\d)', r'\1到\2', t)
    t = re.sub(r'(\d)\s*[×xX](?![a-zA-Z])', r'\1倍', t)
    t = re.sub(r'\s*[·•→|]\s*', '，', t)
    t = re.sub(r'\s*\n+\s*', '。', t)
    t = re.sub(r'([。！？；，])[。，]+', r'\1', t).strip('。， ')
    if len(t) > MAX_CHARS:
        cut = max(t.rfind(p, 0, MAX_CHARS) for p in '。！？；')
        t = t[:cut + 1] if cut > 40 else t[:MAX_CHARS]
    return t


def walk(nodes):
    for n in nodes or []:
        yield n
        for o in n.get('options') or []:
            yield from walk(o.get('branchNodes'))
        yield from walk(n.get('winNodes'))
        yield from walk(n.get('loseNodes'))


def render(text, dst):
    body = {'model': 'bytedance-seed/seed-tts-3-0', 'input': text, 'voice': VOICE,
            'response_format': 'mp3', 'instructions': INSTRUCTIONS}
    req = urllib.request.Request('https://openrouter.ai/api/v1/audio/speech', data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json',
                                          'Authorization': 'Bearer ' + os.environ.get('OPENROUTER_API_KEY', 'sk-or-dummy')})
    last = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            break
        except Exception as e:  # noqa: BLE001
            last = e
    else:
        return f'FAILED {last}'
    with tempfile.NamedTemporaryFile(suffix='.mp3') as raw:
        raw.write(data)
        raw.flush()
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', raw.name, '-af', FX,
                            '-ar', '24000', '-ac', '1', '-b:a', '48k', str(dst)], capture_output=True, text=True)
    return 'OK' if r.returncode == 0 else 'FFMPEG ' + r.stderr[-200:]


def main():
    dry = '--dry' in sys.argv
    d = json.loads(STORY.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    jobs, tagged, chars = {}, 0, 0
    for v in d['volumes']:
        for e in v['episodes']:
            top = e['nodes']
            if e['episodeId'] == 'ep_001':
                # 序章: 天枢 is still dormant until its first alert — no voice before that
                first = next(i for i, n in enumerate(top) if n.get('type') == 'system_alert')
                for n in walk(top[:first]):
                    n.pop('voice', None)
                top = top[first:]
            for n in walk(top):
                if n.get('type') not in ('system_alert', 'system_choice'):
                    continue
                text = speech_text(n)
                if not text:
                    n.pop('voice', None)
                    continue
                name = hashlib.sha1(f'{VOICE}|{INSTRUCTIONS}|{FX}|{text}'.encode()).hexdigest()[:12] + '.mp3'
                n['voice'] = f'{URL}/{name}'
                tagged += 1
                if not (OUT / name).exists() and name not in jobs:
                    jobs[name] = text
                    chars += len(text)
    print(f'{tagged} lines, {len(jobs)} to render ({chars} chars)')
    if dry:
        for name, text in list(jobs.items())[:5]:
            print(name, text)
        return
    with cf.ThreadPoolExecutor(6) as ex:
        res = dict(zip(jobs, ex.map(lambda kv: render(kv[1], OUT / kv[0]), jobs.items())))
    bad = {k: v for k, v in res.items() if v != 'OK'}
    for k, v in bad.items():
        print(k, v)
    # only keep tags whose file exists, so the client never requests a missing line
    for v in d['volumes']:
        for e in v['episodes']:
            for n in walk(e['nodes']):
                if n.get('voice') and not (OUT / n['voice'].rsplit('/', 1)[1]).exists():
                    n.pop('voice')
    STORY.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('rendered', len(jobs) - len(bad), 'failed', len(bad))


if __name__ == '__main__':
    main()
