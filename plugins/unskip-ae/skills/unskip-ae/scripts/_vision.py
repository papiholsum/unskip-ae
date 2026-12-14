"""Shared vision models for moment scoring (CLIP ViT-L/14 + LAION aesthetic head + YuNet faces + sharpness).
Models live in $UNSK_AE_HOME/models (see setup notes in references/best-of.md). Runs on Apple-silicon MPS when available."""
import os, subprocess, numpy as np
HOME = os.environ.get("UNSKIP_AE_HOME", os.path.expanduser("~/.cache/unskip-ae"))
MODELS = os.path.join(HOME, "models")
FF = os.environ.get("FFMPEG") or next((p for p in ("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg") if os.path.exists(p)), "ffmpeg")
W, H = 448, 252
# Rough Canon Log 2 / D-Log -> display look so CLIP and the eye judge content, not flatness (NOT a grade).
LOG_LOOK = "curves=all='0/0 0.18/0.06 0.5/0.48 0.82/0.94 1/1',eq=saturation=1.55"

# Signature shots of the house (house-style.md "Signature shots") + generic quality anchors, as CLIP text prompts.
PROMPTS = {
    "hug": "two people hugging each other emotionally",
    "tears": "a person crying with emotion, wiping tears",
    "joy": "a person laughing with pure joy, big smile",
    "arms_up": "a crowd of people with their arms raised in the air cheering",
    "ovation": "an audience giving a standing ovation and clapping",
    "listening_cu": "close-up of a person listening intently in colorful stage light",
    "notes": "close-up of hands writing notes in a notebook",
    "speaker_back": "a speaker on stage seen from behind facing a large audience",
    "host_energy": "a motivational speaker on stage with arms wide open under stage lights",
    "dance": "people dancing at a party",
    "sunset_aerial": "aerial drone shot of the ocean and coastline at sunset",
    "silhouette": "silhouettes of people against a sunset",
    "group_photo": "a big group photo of people celebrating outdoors",
    "arrival": "people walking through doors arriving at an event",
    "brand": "a branded sign or banner at a conference",
    "performer": "a live performer on stage, musicians or hula dancer",
    "connection": "two people in a heartfelt conversation holding hands",
}
NEUTRAL = "a photo of people at an event"

_m = {}


def device():
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"


def clip():
    if "clip" not in _m:
        import torch, open_clip
        model, _, pre = open_clip.create_model_and_transforms("ViT-L-14-quickgelu", pretrained="openai")
        model = model.to(device()).eval()
        tok = open_clip.get_tokenizer("ViT-L-14-quickgelu")
        with torch.no_grad():
            t = model.encode_text(tok([NEUTRAL] + list(PROMPTS.values())).to(device())).float()
            t = t / t.norm(dim=-1, keepdim=True)
        # LAION improved aesthetic predictor (MLP on normalised CLIP L/14 image embeddings)
        sd = torch.load(os.path.join(MODELS, "laion_aesthetic_l14_linearMSE.pth"), map_location="cpu")
        mlp = torch.nn.Sequential(torch.nn.Linear(768, 1024), torch.nn.Dropout(0.2), torch.nn.Linear(1024, 128), torch.nn.Dropout(0.2),
                                  torch.nn.Linear(128, 64), torch.nn.Dropout(0.1), torch.nn.Linear(64, 16), torch.nn.Linear(16, 1))
        mlp.load_state_dict({k.replace("layers.", ""): v for k, v in sd.items()}); mlp = mlp.to(device()).eval()
        _m["clip"] = (model, pre, t.cpu().numpy(), mlp)
    return _m["clip"]


def embed(frames, batch=32):
    """frames: list of HxWx3 uint8 RGB -> (normalised CLIP embeddings Nx768, aesthetic scores N)."""
    import torch
    from PIL import Image
    model, pre, _, mlp = clip()
    embs, aes = [], []
    with torch.no_grad():
        for i in range(0, len(frames), batch):
            x = torch.stack([pre(Image.fromarray(f)) for f in frames[i:i + batch]]).to(device())
            e = model.encode_image(x).float(); e = e / e.norm(dim=-1, keepdim=True)
            embs.append(e.cpu().numpy()); aes.append(mlp(e).squeeze(-1).cpu().numpy())
    if not embs:
        return np.zeros((0, 768), np.float32), np.zeros(0, np.float32)
    return np.concatenate(embs), np.concatenate(aes)


def prompt_scores(embs):
    """cosine to each prompt minus cosine to the neutral prompt (positive = more like the signature shot)."""
    t = clip()[2]
    sims = embs @ t.T
    return sims[:, 1:] - sims[:, :1]


def faces(frame):
    import cv2
    if "yunet" not in _m:
        _m["yunet"] = cv2.FaceDetectorYN.create(os.path.join(MODELS, "face_detection_yunet_2023mar.onnx"), "", (W, H), 0.7)
    d = _m["yunet"]; h, w = frame.shape[:2]; d.setInputSize((w, h))
    _, f = d.detect(frame[:, :, ::-1].copy())
    if f is None:
        return 0, 0.0
    areas = [(r[2] * r[3]) / (w * h) for r in f]
    return len(f), float(max(areas))


def sharpness(frame):
    import cv2
    g = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY); h, w = g.shape
    c = g[h // 5: h - h // 5, w // 5: w - w // 5]
    return float(cv2.Laplacian(c, cv2.CV_64F).var())


def shift(a, b):
    """global translation between consecutive frames (pixels at W width) via phase correlation."""
    import cv2
    ga = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32); gb = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY).astype(np.float32)
    (dx, dy), _ = cv2.phaseCorrelate(ga, gb)
    return float(np.hypot(dx, dy))


def decode(path, t0, dur, fps=None, keyframes=False, look=True, width=W):
    """Decode [t0, t0+dur) -> (times, frames). keyframes=True grabs only keyframes (fast scan)."""
    vf = []
    if fps:
        vf.append(f"fps={fps}")
    vf.append(f"scale={width}:-2:flags=bilinear")
    if look:
        vf.append(LOG_LOOK)
    vf.append("showinfo")
    cmd = [FF, "-v", "info", "-nostdin"] + (["-skip_frame", "nokey"] if keyframes else []) + \
          ["-ss", f"{max(0, t0):.3f}", "-t", f"{dur:.3f}", "-i", path, "-an", "-vf", ",".join(vf),
           "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.run(cmd, capture_output=True)
    raw = p.stdout
    times = [float(x) for x in __import__("re").findall(r"pts_time:\s*([0-9.]+)", p.stderr.decode("utf-8", "ignore"))]
    hgt = None
    import re
    m = re.search(r"Stream #0:0.*?Video:.*?, (\d+)x(\d+)", p.stderr.decode("utf-8", "ignore").split("Output")[-1])
    hgt = int(m.group(2)) if m else int(round(width * 9 / 16 / 2) * 2)
    fsz = width * hgt * 3
    n = len(raw) // fsz
    frames = [np.frombuffer(raw[i * fsz:(i + 1) * fsz], np.uint8).reshape(hgt, width, 3) for i in range(n)]
    times = [max(0, t0) + t for t in times[:n]] if len(times) >= n else [max(0, t0) + i / (fps or 1) for i in range(n)]
    return times, frames
