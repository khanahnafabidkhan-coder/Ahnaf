"""Composite the matted speaker over an animated night-city plate and apply a cinematic teal/orange grade.

usage: comp.py SRC ALPHA PLATE START END OUT.rgb [--stills t1,t2,...]
Writes raw rgb24 720x1280@30 frames to OUT (or '-' for stdout); with --stills writes PNGs instead.
"""
import subprocess, sys, numpy as np, cv2

W, H, FPS = 720, 1280, 30
src, alpha_path, plate_path, t0, t1, out = sys.argv[1:7]
t0, t1 = float(t0), float(t1)
stills = [float(s) for s in sys.argv[8].split(",")] if len(sys.argv) > 8 else None
rng = np.random.default_rng(7)

def blur(x, s): return cv2.GaussianBlur(x, (0, 0), s)
def smooth(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def lum(x): return x @ np.float32([0.2126, 0.7152, 0.0722])

# --- background plate: pre-blurred for depth of field, oversized for a slow push-in
plate = cv2.cvtColor(cv2.imread(plate_path), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
plate = cv2.resize(plate, (W * 2, int(W * 2 * plate.shape[0] / plate.shape[1])), interpolation=cv2.INTER_LANCZOS4)
plate = blur(plate, 5.0) ** 1.08 * 0.9   # slightly deeper blacks, softer focus
PH, PW = plate.shape[:2]

# drifting bokeh orbs (street lights out of focus)
orbs = [dict(x=rng.uniform(0, W), y=rng.uniform(H * 0.35, H * 0.8), r=rng.uniform(10, 34),
             c=np.float32([1.0, 0.55, 0.18]) if rng.random() < 0.7 else np.float32([0.25, 0.85, 0.8]),
             a=rng.uniform(0.08, 0.22), vx=rng.uniform(-6, 6), ph=rng.uniform(0, 6.3)) for _ in range(22)]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def background(t, T):
    k = 1.0 + 0.07 * (t / T)                       # push-in
    cw, ch = PW / k, PW / k * H / W
    cx, cy = PW / 2 + 14 * np.sin(t * 0.15), PH * 0.52  # gentle float
    m = cv2.getAffineTransform(np.float32([[cx - cw/2, cy - ch/2], [cx + cw/2, cy - ch/2], [cx - cw/2, cy + ch/2]]),
                               np.float32([[0, 0], [W, 0], [0, H]]))
    bg = cv2.warpAffine(plate, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    glow = np.zeros((H, W, 3), np.float32)
    for o in orbs:
        x = (o["x"] + o["vx"] * t) % W
        a = o["a"] * (0.75 + 0.25 * np.sin(t * 0.8 + o["ph"]))
        cv2.circle(glow, (int(x), int(o["y"])), int(o["r"]), (o["c"] * a).tolist(), -1, cv2.LINE_AA)
    return 1 - (1 - bg) * (1 - blur(glow, 3))     # screen

# --- foreground placement: scale up from the top edge so the desk drops out of frame
S = 1.07
FG_M = np.float32([[S, 0, -(W * S - W) / 2], [0, S, 0]])
side = smooth(xx / W, 0.0, 1.0)[..., None]   # 0 left .. 1 right
key = (1 - side) * np.float32([0.72, 0.86, 0.95]) + side * np.float32([1.12, 0.92, 0.72])  # cool left, sodium-lamp right

def grade_fg(fg, a, bg):
    l = lum(fg)[..., None]
    fg = fg * 0.78                                         # night exposure
    fg = fg * key * (1 - 0.32 * smooth(yy / H, 0.55, 1.0))[..., None]   # light falls off down the body
    sh = 1 - smooth(l, 0.05, 0.6)                          # teal into shadows
    fg = fg + (np.float32([0.05, 0.22, 0.24]) - fg) * sh * 0.22
    fg = fg * (1.25 / (1 + 0.25 * 4 * fg)) ** 0.5 * 0.9 + fg * 0.1     # roll off the white shirt
    # rim/light wrap: the plate right behind the subject spills over its edge
    rim = smooth(a * (1 - blur(a, 4)), 0.03, 0.35) * smooth(yy / H, 0.95, 0.35)
    return fg + rim[..., None] * blur(bg, 18) * 1.1

vign = (1 - 0.62 * smooth(np.hypot((xx - W / 2) / (W * 0.75), (yy - H * 0.47) / (H * 0.62)), 0.35, 1.05))
vign = (vign * (1 - 0.3 * smooth(yy / H, 0.32, 0.0)))[..., None]   # darker top band keeps titles legible

def grade_global(x):
    # halation: bright areas bleed orange
    hi = np.clip(x - 0.62, 0, None)
    x = x + blur(hi, 14) * np.float32([1.0, 0.45, 0.2]) * 0.9
    l = lum(x)[..., None]
    x = x + (np.float32([0.0, 0.12, 0.14]) - x) * (1 - smooth(l, 0.0, 0.45)) * 0.18   # teal shadows
    x = x + (np.float32([1.0, 0.62, 0.32]) - x) * smooth(l, 0.55, 1.0) * 0.12         # amber highlights
    x = np.clip(x, 0, 1)
    x = x + 0.6 * x * (1 - x) * (2 * x - 1)                                            # S-curve
    x = x * 0.97 + 0.018                                                               # filmic lifted blacks
    x = x * vign
    g = blur(rng.standard_normal((H, W)).astype(np.float32), 0.7)[..., None] * 0.05     # grain
    return np.clip(x + g * (0.4 + 0.6 * (1 - lum(x)[..., None])), 0, 1)

def frames():
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", "fps=30,scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    with open(alpha_path, "rb") as af:
        i = 0
        while (buf := dec.stdout.read(W * H * 3)) and (ab := af.read(W * H)):
            yield i / FPS, buf, ab
            i += 1
        dec.kill()

T = t1 - t0
sink = None if stills else (sys.stdout.buffer if out == "-" else open(out, "wb"))
want = sorted(stills or [])
for t, buf, ab in frames():
    if t < t0: continue
    if t >= t1: break
    if stills and not any(abs(t - s) < 0.5 / FPS for s in want): continue
    fg = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
    a = np.frombuffer(ab, np.uint8).reshape(H, W).astype(np.float32) / 255
    fg = cv2.warpAffine(fg, FG_M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.warpAffine(a, FG_M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a = smooth(a, 0.08, 0.95)
    bg = background(t - t0, T)
    fg = grade_fg(fg, a, bg)
    a3 = a[..., None]
    img = grade_global(fg * a3 + bg * (1 - a3))
    o = (img * 255 + 0.5).astype(np.uint8)
    if stills:
        cv2.imwrite(f"{out}_{t:05.1f}.png", cv2.cvtColor(o, cv2.COLOR_RGB2BGR))
    else:
        sink.write(o.tobytes())
