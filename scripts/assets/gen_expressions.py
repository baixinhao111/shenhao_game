"""Generate expression variants of character sprites with Seedream (the sprite itself is the reference),
then cut them out with rembg into <sprite>_<expression>.png, pixel-aligned with the original.

usage: python3 scripts/assets/gen_expressions.py OUT_RAW_DIR sprite[:expr,expr,...] ...
       e.g. su_qingwan  zhao_tianyu:smug,angry,panic  lin_wanxing_gala
"""
import concurrent.futures as cf
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHAR = ROOT / 'client/public/assets/characters'
DESC = {
    'smile': 'a gentle, warm, natural smile',
    'cold': 'a cold, stern, guarded expression with slightly narrowed eyes',
    'moved': 'a moved expression, eyes glistening with held-back tears, lips slightly parted',
    'smug': 'a smug, arrogant sneer with one corner of the mouth raised',
    'angry': 'a furious expression, brows knitted hard, teeth slightly clenched',
    'panic': 'a panicked, pale, wide-eyed expression, sweating',
}


def padded_ref(raw_dir, sprite):
    """Seedream draws on a 2:3 canvas: centre narrower sprites on a transparent 2:3 canvas so nothing gets stretched"""
    from PIL import Image
    base = Image.open(CHAR / f'{sprite}.png').convert('RGBA')
    w, h = base.size
    if abs(w / h - 2 / 3) < 0.01:
        return CHAR / f'{sprite}.png'
    ref = pathlib.Path(raw_dir) / f'{sprite}__ref.png'
    if not ref.exists():
        W, H = max(w, round(h * 2 / 3)), max(h, round(w * 3 / 2))
        canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        canvas.paste(base, ((W - w) // 2, H - h))
        canvas.save(ref)
    return ref


def gen(raw_dir, sprite, expr):
    out = pathlib.Path(raw_dir) / f'{sprite}_{expr}.png'
    if out.exists():
        return str(out), 'cached'
    prompt = (
        f'Edit this character illustration: keep exactly the same person, same face shape, hairstyle, accessories, outfit, pose, '
        f'framing, art style and colors. Only change the facial expression to {DESC[expr]}. Plain pure white background, '
        f'full figure exactly as in the reference, no text.'
    )
    r = subprocess.run([sys.executable, str(ROOT / 'scripts/assets/gen_image_ref.py'), str(out), '2:3', prompt, str(padded_ref(raw_dir, sprite))], capture_output=True, text=True)
    return str(out), (r.stdout + r.stderr).strip()[-160:]


def cut(raw, sprite, expr):  # back to the sprite's own size and position (undo padded_ref)
    from PIL import Image
    from rembg import remove, new_session
    base = Image.open(CHAR / f'{sprite}.png')
    w, h = base.size
    W, H = max(w, round(h * 2 / 3)), max(h, round(w * 3 / 2))
    im = Image.open(raw).convert('RGB').resize((W, H), Image.LANCZOS).crop(((W - w) // 2, H - h, (W - w) // 2 + w, H))
    c = remove(im, session=new_session('isnet-general-use'))
    c.putalpha(c.getchannel('A').point(lambda v: 0 if v < 10 else v))
    c.save(CHAR / f'{sprite}_{expr}.png', optimize=True)


if __name__ == '__main__':
    raw_dir = sys.argv[1]
    os.makedirs(raw_dir, exist_ok=True)
    jobs = []
    for arg in sys.argv[2:]:
        sprite, _, exprs = arg.partition(':')
        for e in (exprs.split(',') if exprs else ['smile', 'cold', 'moved']):
            jobs.append((sprite, e))
    with cf.ThreadPoolExecutor(5) as ex:
        results = list(ex.map(lambda j: (j, gen(raw_dir, *j)), jobs))
    for (sprite, e), (path, log) in results:
        ok = os.path.exists(path)
        print(sprite, e, 'OK' if ok else 'FAIL', log if not ok else '')
        if ok:
            cut(path, sprite, e)
