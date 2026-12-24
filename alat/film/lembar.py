# lembar.py : susun char0..4 + judul jadi pria1-lembar.png di $K
import os
from PIL import Image, ImageDraw, ImageFont

K = os.environ.get('K', '/var/tmp/k/')
if not K.endswith('/'):
    K += '/'
CW, CH, BAR = 640, 980, 150
lebar, tinggi = CW * 3, CH * 2 + BAR
r = Image.new('RGB', (lebar, tinggi), (16, 15, 14))
d = ImageDraw.Draw(r)

def font(sz):
    for p in (os.environ.get('KERJA', '') + '/Federo-Regular.ttf',
              os.environ.get('KERJA', '') + '/Italiana-Regular.ttf'):
        if p and os.path.exists(p):
            return ImageFont.truetype(p, sz)
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf', sz)
    except Exception:
        return ImageFont.load_default()

d.text((lebar // 2, BAR // 2), 'PRIA 1 — jas ekor, topi tinggi, tongkat', fill=(228, 214, 190),
       font=font(58), anchor='mm')
pos = [(0, BAR), (CW, BAR), (CW * 2, BAR), (0, BAR + CH), (CW, BAR + CH)]
for i, (x, y) in enumerate(pos):
    p = K + f'char{i}.png'
    if not os.path.exists(p):
        d.rectangle([x, y, x + CW - 4, y + CH - 4], fill=(60, 30, 30))
        d.text((x + CW // 2, y + CH // 2), f'char{i} hilang', fill=(255, 120, 120), font=font(36), anchor='mm')
        continue
    im = Image.open(p).convert('RGB')
    im.thumbnail((CW - 8, CH - 8))
    r.paste(im, (x + (CW - im.width) // 2, y + (CH - im.height) // 2))
# panel kanan bawah: teks
x, y = CW * 2, BAR + CH
d.rectangle([x, y, x + CW - 4, y + CH - 4], fill=(24, 22, 20))
d.text((x + CW // 2, y + 70), 'pria1', fill=(228, 214, 190), font=font(72), anchor='mm')
d.text((x + CW // 2, y + 160), 'Busana Belle Époque', fill=(170, 158, 140), font=font(34), anchor='mm')
d.text((x + CW // 2, y + 220), 'jas ekor hitam · rompi emas', fill=(170, 158, 140), font=font(30), anchor='mm')
d.text((x + CW // 2, y + 275), 'topi tinggi · bow tie · tongkat', fill=(170, 158, 140), font=font(30), anchor='mm')
r.save(K + 'pria1-lembar.png')
print('lembar', K + 'pria1-lembar.png', r.size)
