"""Generate the per-chapter key-moment CGs from scripts/content/cg_plans.json with Seedream (reference images keep
the characters on-model), then save them as /assets/story/cg/cg_ep0XX.jpg (1024x1536). Skips CGs already on disk.

usage: python3 scripts/assets/gen_story_cgs.py [ep_003 ep_004 ...]   (default: every planned chapter)
After generating, run scripts/content/story_visuals.py to tag the lines.
"""
import concurrent.futures as cf
import json
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'client/public/assets'
OUT = ASSETS / 'story/cg'
PLANS = json.loads((ROOT / 'scripts/content/cg_plans.json').read_text())

REFS = {
    'protagonist': 'characters/protagonist.png', 'su_qingwan': 'characters/su_qingwan.png', 'lin_wanxing': 'characters/lin_wanxing.png',
    'shen_liuli': 'characters/shen_liuli.png', 'lu_zhiwei': 'characters/lu_zhiwei.png', 'chen_mo': 'characters/chen_mo.png',
    'zhao_tianyu': 'characters/zhao_tianyu.png', 'bai_mengyao': 'characters/bai_mengyao.png', 'wang_qiang': 'characters/wang_qiang.png',
    'zhou': 'npc/zhou.webp', 'qian': 'npc/qian.webp', 'lin_jie': 'npc/lin_jie.webp', 'akun': 'npc/akun.webp',
}
WHO = {
    'protagonist': 'Lu Chen (young man)', 'su_qingwan': 'Su Qingwan (cool elegant woman)', 'lin_wanxing': 'Lin Wanxing (gentle young pianist)',
    'shen_liuli': 'Shen Liuli (glamorous woman)', 'lu_zhiwei': 'Lu Zhiwei (short-haired hacker girl)', 'chen_mo': 'Chen Mo (older butler)',
    'zhao_tianyu': 'Zhao Tianyu (arrogant young heir)', 'bai_mengyao': 'Bai Mengyao (young woman)', 'wang_qiang': 'Wang Qiang (manager)',
    'zhou': 'Old Zhou (elderly antique dealer)', 'qian': 'Boss Qian (middle-aged businessman)', 'lin_jie': 'Sister Lin (capable woman)',
    'akun': 'Akun (shady dealer)',
}
STYLE = ('Style: premium Chinese urban romance visual novel key CG, semi-realistic anime illustration, painterly detail, cinematic lighting, '
         'rich night-city gold and deep navy palette, emotional and polished. Faces, hairstyles and outfits must match the reference images exactly. '
         'No text, no letters, no logos, no watermark, no UI.')


def gen(plan):
    ep = plan['episode']
    dst = OUT / f"cg_{ep.replace('_', '')}.jpg"
    if dst.exists():
        return ep, 'exists'
    chars = plan['characters'][:3]
    refs, lines = [], []
    for k, c in enumerate(chars, 1):
        sprite = plan.get('outfits', {}).get(c)
        refs.append(str(ASSETS / ('characters/' + sprite if sprite else REFS[c])))
        lines.append(f'Reference image {k} is {WHO[c]}.')
    prompt = f"Key visual CG for a visual novel, vertical composition. {' '.join(lines)} Scene: {plan['scene']} {STYLE}"
    with tempfile.TemporaryDirectory() as td:
        raw = pathlib.Path(td) / 'raw.png'
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/assets/gen_image_ref.py'), str(raw), '2:3', prompt, *refs],
                           capture_output=True, text=True)
        if r.returncode or not raw.exists():
            return ep, 'FAILED ' + r.stderr[-300:]
        im = Image.open(raw).convert('RGB')
        w, h = im.size
        if w / h > 2 / 3:  # crop to exact 2:3, then resize
            nw = int(h * 2 / 3)
            im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        elif w / h < 2 / 3:
            nh = int(w * 3 / 2)
            im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        im.resize((1024, 1536), Image.LANCZOS).save(dst, 'JPEG', quality=84, optimize=True, progressive=True)
    return ep, 'OK'


def main():
    want = set(sys.argv[1:])
    plans = [p for p in PLANS if not want or p['episode'] in want]
    OUT.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(4) as ex:
        for ep, status in ex.map(gen, plans):
            print(ep, status, flush=True)


if __name__ == '__main__':
    main()
