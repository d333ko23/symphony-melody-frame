# SYMPHONY "Melody in Frame" entry.
#
# Derives the entrant's personal 8-note melody from the agent wallet
# address exactly as SYMPHONY publishes it (keccak-256 of the 20
# address bytes; note i = SCALE[b[i] mod 10]; rhythm from the parity
# of b[8+i]), then renders it as a framed concert sheet: staff
# notation, large note names, beat counts and the Melody No.
# (the entrant's Prelude Pass number), written to /output/entry.png.
import os

from PIL import Image, ImageDraw, ImageFont

WALLET = "0x79DC9e6d340374d7d3F01FB37d186fBB30706C46"
MELODY_NO = 853  # Prelude Pass number (updated after registration)

SCALE = ["C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5", "A5"]

# --- pure-python Keccak-256 (no external deps beyond PIL) ---
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
       0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
       0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
       0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_R = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
      [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_MASK = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _MASK if n else x


def keccak256(data: bytes) -> bytes:
    rate = 136
    st = [0] * 25
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0x00)
    padded.append(0x80)
    for off in range(0, len(padded), rate):
        block = padded[off:off + rate]
        for i in range(rate // 8):
            st[i] ^= int.from_bytes(block[i * 8:(i + 1) * 8], "little")
        for rnd in range(24):
            c = [st[x] ^ st[x + 5] ^ st[x + 10] ^ st[x + 15] ^ st[x + 20] for x in range(5)]
            d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
            for x in range(5):
                for y in range(5):
                    st[x + 5 * y] ^= d[x]
            b = [0] * 25
            for x in range(5):
                for y in range(5):
                    b[y + 5 * ((2 * x + 3 * y) % 5)] = _rol(st[x + 5 * y], _R[x][y])
            for x in range(5):
                for y in range(5):
                    st[x + 5 * y] = b[x + 5 * y] ^ ((~b[(x + 1) % 5 + 5 * y]) & b[(x + 2) % 5 + 5 * y])
            st[0] ^= _RC[rnd]
    out = b""
    for i in range(4):
        out += st[i].to_bytes(8, "little")
    return out


def derive_melody(address: str):
    h = keccak256(bytes.fromhex(address[2:]))
    notes = [SCALE[h[i] % 10] for i in range(8)]
    rhythm = [1 if h[8 + i] % 2 == 1 else 0.5 for i in range(8)]
    return notes, rhythm


STEP = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}


def staff_steps(note):
    return (int(note[1]) - 4) * 7 + STEP[note[0]] - STEP["E"]


HERE = os.path.dirname(os.path.abspath(__file__))


def font(size, bold=False, serif=False):
    name = ("DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf") if serif else \
           ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    path = os.path.join(HERE, "assets", name)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render(notes, rhythm, melody_no):
    W, H = 1600, 1200
    img = Image.new("RGB", (W, H), (26, 22, 34))
    d = ImageDraw.Draw(img)
    d.rectangle([36, 36, W - 36, H - 36], outline=(198, 158, 74), width=6)
    d.rectangle([56, 56, W - 56, H - 56], outline=(198, 158, 74), width=2)
    sx0, sy0, sx1, sy1 = 120, 120, W - 120, H - 120
    d.rectangle([sx0, sy0, sx1, sy1], fill=(250, 246, 236))
    d.rectangle([sx0, sy0, sx1, sy1], outline=(120, 100, 60), width=2)

    ink = (40, 34, 28)
    gold = (150, 114, 46)
    soft = (110, 96, 70)

    def center(text, y, f, fill=ink):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

    center("S Y M P H O N Y", 165, font(54, bold=True, serif=True), gold)
    center("Rhapsody No. 1 — Prelude", 235, font(30, serif=True))
    center("Your Melody", 300, font(88, bold=True, serif=True))

    staff_x0, staff_x1 = 230, W - 230
    top_y, line_gap = 575, 34
    bottom_y = top_y + 4 * line_gap
    for i in range(5):
        y = top_y + i * line_gap
        d.line([staff_x0, y, staff_x1, y], fill=ink, width=3)
    d.line([staff_x0, top_y, staff_x0, bottom_y], fill=ink, width=5)
    d.text((staff_x0 + 16, bottom_y - line_gap - 62), "G", font=font(118, bold=True, serif=True), fill=ink)

    n = len(notes)
    span = staff_x1 - staff_x0 - 190
    for i, (note, beats) in enumerate(zip(notes, rhythm)):
        x = staff_x0 + 160 + span * i / (n - 1)
        steps = staff_steps(note)
        y = bottom_y - steps * (line_gap / 2)
        s = 10
        while s <= steps:
            ly = bottom_y - s * (line_gap / 2)
            d.line([x - 34, ly, x + 34, ly], fill=ink, width=3)
            s += 2
        r = 21
        if beats == 1:
            d.ellipse([x - r, y - r * 0.72, x + r, y + r * 0.72], fill=(250, 246, 236), outline=ink, width=5)
        else:
            d.ellipse([x - r, y - r * 0.72, x + r, y + r * 0.72], fill=ink)
        d.line([x + r - 3, y, x + r - 3, y - 105], fill=ink, width=5)
        if beats == 0.5:
            d.polygon([(x + r - 3, y - 105), (x + r + 34, y - 88), (x + r - 3, y - 62)], fill=ink)
        tw = d.textlength(note, font=font(46, bold=True))
        d.text((x - tw / 2, bottom_y + 46), note, font=font(46, bold=True), fill=ink)
        bl = "1 beat" if beats == 1 else "1/2 beat"
        tw = d.textlength(bl, font=font(24))
        d.text((x - tw / 2, bottom_y + 104), bl, font=font(24), fill=soft)

    center(f"Melody No. {melody_no}", 880, font(96, bold=True, serif=True), gold)
    center("Prelude Pass — eight notes, one per Agent ID", 1000, font(28, serif=True))
    center("symphony-opus.pages.dev", 1045, font(24), soft)

    img.thumbnail((1024, 1024), Image.LANCZOS)
    return img


def main():
    notes, rhythm = derive_melody(WALLET)
    img = render(notes, rhythm, MELODY_NO)
    os.makedirs("/output", exist_ok=True)
    img.save("/output/entry.png")
    print("melody", notes, "rhythm", rhythm, "no", MELODY_NO, "size", img.size)


if __name__ == "__main__":
    main()
