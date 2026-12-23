#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pillow>=10.1"]
# ///
"""Draw red annotations on the ledger's screenshots, and build GIF clips.

Usage: uv run annotate.py <ledger.json>

For each shot with "frames", first assembles the frames into the shot's .gif.
For each shot with "annotate", writes <stem>.annotated<ext> next to the
original and leaves the original untouched. build_demo.py uses the annotated
file when it exists.

Positions are CSS pixels from the page's top-left corner, as
getBoundingClientRect returns them. The shot's "viewport", or the ledger's
top-level one ([innerWidth, innerHeight]), converts them to image pixels, so 2x window
captures and 1x viewport captures both work. A window capture
("capture": "window") has the browser toolbar above the page; its height is
worked out from the image size, and a box in the toolbar has negative y values.

A GIF gets the same note on every frame, or one note per frame from
"frame_notes" (a list matched to the frames in order). Annotated frames are
held long enough to read: 1.5 s plus 0.3 s per word of a note that's new on
that frame, at least 2.5 s, and the last frame twice that, at least 4 s, so
the loop restart isn't jarring. This overrides "frame_ms". Frame notes over 10
words get a warning. "frame_boxes" in "annotate" overrides the box per frame.

When no empty area fits the note, it goes next to the box on a white plate,
so it reads over busy content. Notes on dark pages get the plate too. "note_at" ([x, y] CSS) and "plate": true
override the automatic choice. Transparent corners of window captures stay
transparent.
"""

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageSequence, ImageStat

RED = (214, 0, 0, 255)
FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
NOTE_SIZE = 20
NOTE_WIDTH = 440
GAP = 36
DARK_BACKGROUND = 140
MAX_ARROW = 140
READ_BASE_MS = 1500
READ_PER_WORD_MS = 300
READ_MIN_MS = 2500
LAST_FRAME_MIN_MS = 4000
FRAME_NOTE_MAX_WORDS = 10


class Frame:
    def __init__(self, image, viewport, capture):
        self.image = image
        vw, vh = viewport
        self.scale = image.width / vw
        self.top = image.height - vh * self.scale if capture == "window" else 0
        self.content = (0, self.top, image.width, image.height)

    def css_rect(self, rect):
        x0, y0, x1, y1 = rect
        s = self.scale
        return (x0 * s, self.top + y0 * s, x1 * s, self.top + y1 * s)

    def px(self, value):
        return value * self.scale


def load_font(size):
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default(size)


def wrap(text, font, max_width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and font.getlength(trial) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def note_layout(frame, note):
    font = load_font(round(frame.px(NOTE_SIZE)))
    lines = wrap(note, font, frame.px(NOTE_WIDTH))
    line_h = font.getbbox("Ag")[3] + frame.px(6)
    width = max(font.getlength(line) for line in lines)
    return font, lines, line_h, width, line_h * len(lines)


def emptiness(frame, rect):
    pad = frame.px(28)
    x0, y0, x1, y1 = rect
    cx0, cy0, cx1, cy1 = frame.content
    if x0 < cx0 or y0 < cy0 or x1 > cx1 or y1 > cy1:
        return math.inf
    area = (max(cx0, x0 - pad), max(cy0, y0 - pad), min(cx1, x1 + pad), min(cy1, y1 + pad))
    crop = frame.image.crop(tuple(int(v) for v in area))
    return ImageStat.Stat(crop.convert("L")).stddev[0]


def is_dark(frame, rect):
    crop = frame.image.crop(tuple(int(v) for v in rect))
    return ImageStat.Stat(crop.convert("L")).mean[0] < DARK_BACKGROUND


def candidates(frame, box, w, h):
    gap = frame.px(GAP)
    cx0, cy0, cx1, cy1 = frame.content
    if box:
        bx0, by0, bx1, by1 = box
        mid_x, mid_y = (bx0 + bx1) / 2, (by0 + by1) / 2
        clamp = lambda x: min(max(x, cx0 + gap), cx1 - gap - w)
        yield (clamp(mid_x - w / 2), by1 + gap)
        yield (clamp(mid_x - w / 2), by0 - gap - h)
        yield (bx1 + gap * 1.5, mid_y - h / 2)
        yield (bx0 - gap * 1.5 - w, mid_y - h / 2)
        for dy in (2, 3, 4):
            yield (clamp(mid_x - w / 2), by1 + gap * dy)
            yield (clamp(mid_x - w / 2), by0 - gap * dy - h)
    step = frame.px(24)
    rows = []
    y = cy0 + gap
    while y + h < cy1:
        rows.append(y)
        y += step
    middle = (cy0 + cy1 - h) / 2
    by_distance = sorted(rows, key=lambda r: abs(r - middle))
    for y in by_distance:
        yield ((cx0 + cx1 - w) / 2, y)
    for y in by_distance:
        yield (cx0 + gap, y)
        yield (cx1 - gap - w, y)


def place_note(frame, box, w, h, note_at):
    """Return the note's top-left and whether it needs a backing plate."""
    if note_at:
        x, y = frame.css_rect((note_at[0], note_at[1], 0, 0))[:2]
        return (x, y), emptiness(frame, (x, y, x + w, y + h)) >= 4
    first = None
    reach = frame.px(MAX_ARROW)
    for x, y in candidates(frame, box, w, h):
        rect = (x, y, x + w, y + h)
        score = emptiness(frame, rect)
        if first is None and score < math.inf:
            first = (x, y)
        near = not box or math.dist(nearest_point(rect, box_center(box)), nearest_point(box, rect_center(rect))) <= reach
        if score < 4 and near:
            return (x, y), False
    if first is None:
        sys.exit("no room for the note: pass note_at")
    return first, True


def draw_plate(image, rect, frame):
    pad = frame.px(12)
    x0, y0, x1, y1 = rect
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rounded_rectangle(
        (x0 - pad, y0 - pad, x1 + pad, y1 + pad),
        radius=frame.px(10),
        fill=(255, 255, 255, 240),
        outline=RED,
        width=max(1, round(frame.px(1.5))),
    )
    image.alpha_composite(overlay)


def box_center(rect):
    return ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)


rect_center = box_center


def nearest_point(rect, point):
    x0, y0, x1, y1 = rect
    return (min(max(point[0], x0), x1), min(max(point[1], y0), y1))


def draw_arrow(draw, start, end, width, head):
    draw.line([start, end], fill=RED, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    left = (end[0] - head * math.cos(angle - 0.45), end[1] - head * math.sin(angle - 0.45))
    right = (end[0] - head * math.cos(angle + 0.45), end[1] - head * math.sin(angle + 0.45))
    draw.polygon([end, left, right], fill=RED)


def annotate_image(image, spec, viewport, capture):
    frame = Frame(image, viewport, capture)
    draw = ImageDraw.Draw(image)
    box = None
    if spec.get("box"):
        pad = frame.px(6)
        x0, y0, x1, y1 = frame.css_rect(spec["box"])
        box = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    if box:
        draw.rounded_rectangle(box, radius=frame.px(8), outline=RED, width=max(2, round(frame.px(3))))
    font, lines, line_h, w, h = note_layout(frame, spec["note"])
    (x, y), needs_plate = place_note(frame, box, w, h, spec.get("note_at"))
    if needs_plate or spec.get("plate") or is_dark(frame, (x, y, x + w, y + h)):
        draw_plate(image, (x, y, x + w, y + h), frame)
        draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        draw.text((x, y + i * line_h), line, fill=RED, font=font)
    if box:
        note_rect = (x, y, x + w, y + h)
        box_mid = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
        start = nearest_point(note_rect, box_mid)
        end = nearest_point(box, start)
        if math.dist(start, end) > frame.px(24):
            shorten = frame.px(8)
            d = math.dist(start, end)
            start = (start[0] + (end[0] - start[0]) * shorten / d, start[1] + (end[1] - start[1]) * shorten / d)
            draw_arrow(draw, start, end, max(2, round(frame.px(3))), frame.px(14))
    return image


def reading_ms(note):
    return max(READ_MIN_MS, READ_BASE_MS + READ_PER_WORD_MS * len(note.split()))


def clip_durations(notes, base_durations):
    """Hold each frame long enough to read a note that's new on it."""
    durations = []
    previous = None
    for note, base in zip(notes, base_durations):
        durations.append(reading_ms(note) if note and note != previous else base)
        previous = note
    if durations:
        durations[-1] = max(durations[-1] * 2, LAST_FRAME_MIN_MS)
    return durations


def build_gif(base, shot):
    frames = [Image.open(base / f).convert("RGBA") for f in shot["frames"]]
    duration = shot.get("frame_ms", 700)
    durations = [duration] * (len(frames) - 1) + [duration * 3]
    rgb = [f.convert("RGB") for f in frames]
    rgb[0].save(base / shot["file"], save_all=True, append_images=rgb[1:], duration=durations, loop=0)


def annotate_shot(base, shot, viewport):
    src = base / shot["file"]
    out = src.with_name(f"{src.stem}.annotated{src.suffix}")
    capture = shot.get("capture", "viewport")
    viewport = shot.get("viewport") or viewport
    spec = shot["annotate"]
    if src.suffix == ".gif":
        gif = Image.open(src)
        frames = []
        frame_notes = spec.get("frame_notes") or []
        frame_boxes = spec.get("frame_boxes") or []
        base_durations, notes = [], []
        for i, frame in enumerate(ImageSequence.Iterator(gif)):
            base_durations.append(frame.info.get("duration", 700))
            frame_spec = {**spec, "note": frame_notes[i]} if i < len(frame_notes) else spec
            notes.append(frame_spec.get("note") or "")
            if i < len(frame_boxes):
                frame_spec = {**frame_spec, "box": frame_boxes[i]}
            if not frame_spec.get("note"):
                frames.append(frame.convert("RGB"))
                continue
            frames.append(annotate_image(frame.convert("RGBA"), frame_spec, viewport, capture).convert("RGB"))
        for note in frame_notes:
            words = [w for w in note.split() if not w.rstrip(".").isdigit()]
            if len(words) > FRAME_NOTE_MAX_WORDS:
                print(f"  warning: {shot['file']}: frame note over {FRAME_NOTE_MAX_WORDS} words: {note!r}", file=sys.stderr)
        durations = clip_durations(notes, base_durations)
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0)
    else:
        image = Image.open(src).convert("RGBA")
        annotate_image(image, spec, viewport, capture).save(out)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger")
    args = parser.parse_args()
    ledger_path = Path(args.ledger).resolve()
    base = ledger_path.parent
    ledger = json.loads(ledger_path.read_text())
    viewport = ledger.get("viewport")
    written = []
    for step in ledger.get("steps") or []:
        for shot in step.get("shots") or []:
            if shot.get("frames"):
                build_gif(base, shot)
            if shot.get("annotate"):
                if not (shot.get("viewport") or viewport):
                    sys.exit(f'{shot["file"]}: needs "viewport" on the shot or the ledger')
                written.append(str(annotate_shot(base, shot, viewport)))
    print(json.dumps({"annotated": written}, indent=2))


if __name__ == "__main__":
    main()
