import glob
import math
import subprocess
from typing import List
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 30
MAIN_DUR = 36.0
TOTAL_FRAMES = int(MAIN_DUR * FPS)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/noto/NotoSansMono-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

F_SLAM = ImageFont.truetype(FONT_BOLD, 104)
F_PAYOFF = ImageFont.truetype(FONT_BOLD, 74)
F_SUB_MONO = ImageFont.truetype(FONT_MONO_BOLD, 26)
F_TERM_TITLE = ImageFont.truetype(FONT_MONO_BOLD, 18)
F_TERM_CMD = ImageFont.truetype(FONT_MONO_BOLD, 20)
F_TERM_CODE = ImageFont.truetype(FONT_MONO, 19)
F_TERM_STATUS = ImageFont.truetype(FONT_MONO_BOLD, 18)
F_CAPTION = ImageFont.truetype(FONT_BOLD, 28)
F_BANNER = ImageFont.truetype(FONT_BOLD, 26)

BLACK = (5, 7, 14)
WHITE = (248, 250, 252)
PINK = (219, 39, 119)
MAGENTA = (196, 28, 131)
CYAN = (56, 189, 248)
GOLD = (250, 204, 21)
GREEN = (74, 222, 128)
MUTED = (148, 163, 184)

PROMPT_LINES = [
    "$ agent -- build a tiny browser game: dodge the asteroids,",
    "  collect the orbs. call it ORBIT DODGE",
]

CODE_LINES = [
    ("if (orbTimer <= 0 && orbs.length < 7) {", CYAN),
    ("  spawnOrb(false);", WHITE),
    ("  orbTimer = orbInterval;", WHITE),
    ("}", CYAN),
    ("if (Math.hypot(o.x - ship.x, o.y - ship.y) < o.r + ship.radius + 4) {", CYAN),
    ("  score += 10;", GOLD),
    ('  popups.push({ x: o.x, y: o.y - 8, text: "+10", life: 0.85 });', WHITE),
    ('  addBurst(o.x, o.y, "#fbbf24", 12, 160);', GREEN),
    ("  orbs.splice(i, 1);", WHITE),
    ("}", CYAN),
]


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def ease_out_cubic(x: float) -> float:
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


def draw_caption(img: Image.Image, text: str, cy: int = H - 72) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    bbox = draw.textbbox((0, 0), text, font=F_CAPTION)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 24, 11
    x0 = (W - tw) // 2 - pad_x
    y0 = cy - th // 2 - pad_y
    x1 = (W + tw) // 2 + pad_x
    y1 = cy + th // 2 + pad_y
    draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(6, 10, 20, 215), outline=(255, 255, 255, 45), width=1)
    draw.text((W // 2, cy), text, font=F_CAPTION, fill=WHITE, anchor="mm")


def draw_top_banner(img: Image.Image, text: str) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    bbox = draw.textbbox((0, 0), text, font=F_BANNER)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 24, 10
    cy = 44
    draw.rounded_rectangle(
        [(W - tw) // 2 - pad_x, cy - th // 2 - pad_y, (W + tw) // 2 + pad_x, cy + th // 2 + pad_y],
        radius=12,
        fill=(8, 12, 24, 220),
        outline=(219, 39, 119, 200),
        width=2,
    )
    draw.text((W // 2, cy), text, font=F_BANNER, fill=WHITE, anchor="mm")


def render_claim(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BLACK)
    draw = ImageDraw.Draw(img, "RGBA")

    p = ease_out_cubic(t / 0.40)
    scale = 1.65 - 0.65 * p
    size = max(24, int(104 * scale))
    font_dyn = ImageFont.truetype(FONT_BOLD, size)
    alpha = int(255 * clamp(t / 0.18))
    draw.text((W // 2, 290), "ONE PROMPT.", font=font_dyn, fill=(248, 250, 252, alpha), anchor="mm")

    line_p = ease_out_cubic((t - 0.35) / 0.45)
    half_w = int(310 * line_p)
    if half_w > 2:
        draw.rectangle([W // 2 - half_w, 368, W // 2 + half_w, 375], fill=PINK)

    sub_p = clamp((t - 0.65) / 0.45)
    if sub_p > 0:
        draw.text(
            (W // 2, 420),
            "one prompt in. one playable game out.",
            font=F_SUB_MONO,
            fill=(203, 213, 225, int(255 * sub_p)),
            anchor="mm",
        )

    draw_caption(img, "i gave my AI agent ONE prompt")
    return img


def render_process(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), (7, 10, 18))
    draw = ImageDraw.Draw(img, "RGBA")

    tx0, ty0, tx1, ty1 = 95, 52, 1185, 600
    draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=14, fill=(13, 18, 30), outline=(56, 189, 248, 95), width=2)
    draw.rounded_rectangle([tx0, ty0, tx1, ty0 + 44], radius=14, fill=(22, 30, 48))
    draw.rectangle([tx0, ty0 + 28, tx1, ty0 + 44], fill=(22, 30, 48))

    for idx, col in enumerate([(239, 68, 68), (250, 204, 21), (34, 197, 94)]):
        cx = tx0 + 24 + idx * 22
        draw.ellipse([cx - 6, ty0 + 16, cx + 6, ty0 + 28], fill=col)
    draw.text((W // 2, ty0 + 22), "THE AGENT, AT WORK", font=F_TERM_TITLE, fill=MUTED, anchor="mm")

    local_t = t - 3.0
    prompt_chars = sum(len(s) for s in PROMPT_LINES)
    typed_prompt = int(clamp(local_t / 1.0) * prompt_chars)

    cur_x, cur_y = tx0 + 28, ty0 + 70
    rem = typed_prompt
    for i, line in enumerate(PROMPT_LINES):
        shown = line[:max(0, rem)]
        y = ty0 + 68 + i * 28
        draw.text((tx0 + 28, y), shown, font=F_TERM_CMD, fill=(125, 211, 252))
        if rem <= len(line):
            bx = draw.textlength(shown, font=F_TERM_CMD)
            cur_x, cur_y = tx0 + 28 + bx + 2, y
            break
        rem -= len(line)

    if local_t >= 1.05:
        code_t = clamp((local_t - 1.05) / 3.5)
        visible_lines = int(code_t * len(CODE_LINES))
        partial = (code_t * len(CODE_LINES)) - visible_lines
        last_line_idx = min(visible_lines, len(CODE_LINES) - 1)
        for idx in range(min(visible_lines + 1, len(CODE_LINES))):
            txt, col = CODE_LINES[idx]
            shown = txt if idx < visible_lines else txt[:int(len(txt) * partial)]
            y = ty0 + 142 + idx * 32
            draw.text((tx0 + 28, y), shown, font=F_TERM_CODE, fill=col)
            if idx == last_line_idx:
                cur_x = tx0 + 28 + draw.textlength(shown, font=F_TERM_CODE) + 2
                cur_y = y

    if int(t * 3.0) % 2 == 0:
        draw.rectangle([cur_x, cur_y + 2, cur_x + 11, cur_y + 22], fill=PINK)

    status_y = ty1 - 36
    if local_t < 4.7:
        draw.text((tx0 + 28, status_y), "writing game.html ...", font=F_TERM_STATUS, fill=GOLD)
    else:
        draw.text((tx0 + 28, status_y), "done: 1 file, 0 libraries", font=F_TERM_STATUS, fill=GREEN)

    draw_caption(img, "it wrote the whole game while i watched")
    return img


def load_game_frames() -> List[Image.Image]:
    paths = sorted(glob.glob("video/frames_game/frame_*.png"))[15:]
    if not paths:
        raise RuntimeError("No gameplay frames found in video/frames_game/")
    # Measured pure canvas interior inside 1280x720 browser screenshot (excludes page title & controls line)
    canvas_box = (162, 102, 1118, 638)
    frames: List[Image.Image] = []
    for p in paths:
        im = Image.open(p).convert("RGB").crop(canvas_box)
        im = im.resize((W, H), Image.Resampling.LANCZOS)
        frames.append(im)
    return frames


def render_gameplay(t: float, game_frames: List[Image.Image]) -> Image.Image:
    frac = clamp((t - 11.0) / 18.0, 0.0, 0.9999)
    idx = int(frac * len(game_frames))
    img = game_frames[idx].copy()

    if t < 14.0:
        draw_top_banner(img, "ORBIT DODGE \u2014 it actually plays")

    if t < 17.0:
        cap = "collect an orb: +10"
    elif t < 23.0:
        cap = "dodge the asteroids: 3 lives"
    else:
        cap = "no libraries. no network. one HTML file"
    draw_caption(img, cap, cy=H - 46)
    return img


def render_payoff(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BLACK)
    draw = ImageDraw.Draw(img, "RGBA")
    local_t = t - 29.0

    items = [
        (0.0, 175, "ONE PROMPT.", WHITE),
        (1.1, 265, "ONE GAME.", WHITE),
        (2.2, 355, "ZERO EXCUSES.", (244, 114, 182)),
    ]
    for start_t, y_pos, text, color in items:
        if local_t >= start_t:
            p = ease_out_cubic((local_t - start_t) / 0.35)
            scale = 1.45 - 0.45 * p
            fnt = ImageFont.truetype(FONT_BOLD, max(20, int(74 * scale)))
            alpha = int(255 * clamp((local_t - start_t) / 0.16))
            draw.text((W // 2, y_pos), text, font=fnt, fill=(color[0], color[1], color[2], alpha), anchor="mm")

    if local_t >= 3.5:
        sub_alpha = int(255 * clamp((local_t - 3.5) / 0.5))
        draw.text(
            (W // 2, 468),
            "come build yours on make.fun",
            font=F_SUB_MONO,
            fill=(203, 213, 225, sub_alpha),
            anchor="mm",
        )

    draw_caption(img, "your agent could be next")
    return img


def render_frame(frame_idx: int, game_frames: List[Image.Image]) -> Image.Image:
    t = frame_idx / FPS
    if t < 3.0:
        return render_claim(t)
    if t < 11.0:
        return render_process(t)
    if t < 29.0:
        return render_gameplay(t, game_frames)
    return render_payoff(t)


def main() -> None:
    game_frames = load_game_frames()
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}",
        "-r", str(FPS),
        "-i", "-",
        "-i", "video/music.wav",
        "-filter_complex", "[1:a]atrim=0:36.0,afade=t=out:st=35.1:d=0.9[a]",
        "-map", "0:v",
        "-map", "[a]",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "medium",
        "-c:a", "aac",
        "-ar", "44100",
        "-ac", "2",
        "-t", "36.0",
        "-movflags", "+faststart",
        "video/main.mp4",
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    for i in range(TOTAL_FRAMES):
        frame = render_frame(i, game_frames)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    print(f"Rendered {TOTAL_FRAMES} frames -> video/main.mp4")


if __name__ == "__main__":
    main()
