import argparse

from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/SFNSRounded.ttf"
PAPER = (251, 248, 242, 255)
INK = (35, 38, 43, 255)
INK_SOFT = (91, 97, 112, 255)
YELLOW = (242, 183, 5, 255)
SS = 4


def font(size, weight):
    f = ImageFont.truetype(FONT, size * SS)
    f.set_variation_by_axes([400, weight])
    return f


def mark(px):
    s = px * SS
    u = s / 32
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    tile = Image.new("RGBA", (s, s), YELLOW)
    d = ImageDraw.Draw(tile)
    for (x0, y0), (x1, y1) in (((10, 31), (31, 10)), ((19, 31), (31, 19)), ((1, 22), (22, 1))):
        d.line([(x0 * u, y0 * u), (x1 * u, y1 * u)], fill=INK, width=round(4 * u))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([u, u, 31 * u, 31 * u], radius=8 * u, fill=255)
    img.paste(tile, (0, 0), mask)
    ImageDraw.Draw(img).rounded_rectangle([u, u, 31 * u, 31 * u], radius=8 * u, outline=INK, width=round(2 * u))
    return img


def spaced(d, xy, text, f, fill, track):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + track


def spaced_width(d, text, f, track):
    return sum(d.textlength(ch, font=f) for ch in text) + track * (len(text) - 1)


def card(tagline, out, w=1920, h=1080):
    W, H = w * SS, h * SS
    img = Image.new("RGBA", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    word = font(104, 900)
    track = 0.06 * 104 * SS
    m = mark(132)
    tw = spaced_width(d, "ROCKING RIGS", word, track)
    gap = 44 * SS
    total = m.width + gap + tw
    asc, desc = word.getmetrics()
    cy = H * (0.42 if tagline else 0.46)
    x0 = (W - total) / 2
    img.paste(m, (round(x0), round(cy - m.height / 2)), m)
    bb = d.textbbox((0, 0), "R", font=word)
    spaced(d, (x0 + m.width + gap, cy - (bb[1] + bb[3]) / 2), "ROCKING RIGS", word, INK, track)
    y = cy + m.height / 2 + 70 * SS
    if tagline:
        tf = font(56, 600)
        tl = d.textlength(tagline, font=tf)
        d.text(((W - tl) / 2, y), tagline, font=tf, fill=INK_SOFT)
        y += 112 * SS
    uf = font(44, 800)
    url = "rockingrigs.com"
    ul = d.textlength(url, font=uf)
    pad_x, pad_y = 34 * SS, 16 * SS
    ub = d.textbbox((0, 0), url, font=uf)
    d.rounded_rectangle([(W - ul) / 2 - pad_x, y - pad_y + ub[1], (W + ul) / 2 + pad_x, y + ub[3] + pad_y], radius=(ub[3] - ub[1]) / 2 + pad_y, fill=YELLOW)
    d.text(((W - ul) / 2, y), url, font=uf, fill=INK)
    img.resize((w, h), Image.LANCZOS).save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tagline", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    card(a.tagline, a.out)


if __name__ == "__main__":
    main()
