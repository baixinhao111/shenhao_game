"""Generate one image with Seedream 5.5 via OpenRouter, guided by reference images (character likeness / edits).

usage: python3 scripts/assets/gen_image_ref.py OUT.png ASPECT "prompt" ref1.png [ref2.png ...]
References are flattened onto a neutral grey background and sent as JPEG data URLs.
"""
import base64
import io
import json
import os
import sys
import time
import urllib.request

from PIL import Image

out, aspect, prompt, refs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]


def data_url(path):
    im = Image.open(path)
    if im.mode in ('RGBA', 'LA'):
        bg = Image.new('RGB', im.size, (128, 128, 132))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    im = im.convert('RGB')
    im.thumbnail((1024, 1024))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=88)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


content = [{'type': 'text', 'text': prompt}] + [{'type': 'image_url', 'image_url': {'url': data_url(r)}} for r in refs]
body = {
    'model': 'bytedance-seed/seedream-5-5',
    'messages': [{'role': 'user', 'content': content}],
    'modalities': ['image'],
    'image_config': {'aspect_ratio': aspect},
}
req = urllib.request.Request(
    'https://openrouter.ai/api/v1/chat/completions',
    data=json.dumps(body).encode(),
    headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('OPENROUTER_API_KEY', 'sk-or-dummy')},
)
for attempt in range(3):
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            d = json.load(r)
        break
    except Exception as e:
        print('ERR', attempt, e, getattr(e, 'read', lambda: b'')()[:400], file=sys.stderr)
        time.sleep(5)
else:
    sys.exit(1)
imgs = d['choices'][0]['message'].get('images') or []
if not imgs:
    print('NO IMAGE', json.dumps(d)[:600], file=sys.stderr)
    sys.exit(1)
url = imgs[0]['image_url']['url']
data = base64.b64decode(url.split(',', 1)[1]) if url.startswith('data:') else urllib.request.urlopen(url, timeout=120).read()
open(out, 'wb').write(data)
print('OK', out, len(data))
