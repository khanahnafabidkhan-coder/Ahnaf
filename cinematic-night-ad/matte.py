"""Run RobustVideoMatting over the source video; write 8-bit alpha frames to a raw file."""
import os, subprocess, sys, numpy as np, torch
sys.path.insert(0, os.environ.get("RVM_DIR", "rvm"))
from model import MattingNetwork

src, out, variant, ckpt = sys.argv[1:5]
W, H = 720, 1280
torch.set_num_threads(18)
net = MattingNetwork(variant).eval()
net.load_state_dict(torch.load(ckpt, map_location="cpu"))
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", "fps=30,scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
rec, n = [None] * 4, 0
with open(out, "wb") as f, torch.inference_mode():
    while buf := dec.stdout.read(W * H * 3):
        x = torch.from_numpy(np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()).permute(2, 0, 1)[None].float() / 255
        _, pha, *rec = net(x, *rec, downsample_ratio=0.375)
        f.write((pha[0, 0] * 255).round().byte().numpy().tobytes())
        n += 1
        if n % 100 == 0: print(n, flush=True)
print("done", n)
