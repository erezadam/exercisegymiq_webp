#!/usr/bin/env python3
"""
GymIQ · Step 2 — frame generation (OpenAI gpt-image-2, LOCKED provider).

Reads the per-exercise prompts.md (the source of truth for this step) and:
  start.png : client.images.generate  (START POSITIVE + NEGATIVE-as-avoidance)
  mid.png   : client.images.edit(image=start.png, prompt=MID POSITIVE + NEGATIVE)
  end.png   : byte copy of start.png   (perfect bottom seam — no new generation)

Then STOPS. No video. Prints token usage for cost reporting.

Iron rules honored:
  - images = gpt-image-2 only. On API failure: raise & stop. NEVER switch provider.
  - end.png is a byte copy of start.png (asserted byte-equal before exit).
  - existing frames are backed up (moved), never silently destroyed.
"""
from __future__ import annotations

import base64
import os
import re
import shutil
import sys
from pathlib import Path

SLUG = sys.argv[1] if len(sys.argv) > 1 else "barbell_hip_thrust"
APP = Path(__file__).resolve().parents[1]
EXDIR = APP / "assets" / "exercises" / SLUG
PROMPTS = EXDIR / "prompts.md"
ENV = APP.parent / ".env"
MODEL = "gpt-image-2"
QUALITY = "high"


def load_env(path: Path) -> None:
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def fenced_after(text: str, header: str) -> str:
    idx = text.find(header)
    if idx == -1:
        raise ValueError(f"prompts.md missing header: {header!r}")
    m = re.search(r"```[a-zA-Z0-9]*\n(.*?)\n```", text[idx:], re.DOTALL)
    if not m:
        raise ValueError(f"no fenced block after: {header!r}")
    return m.group(1).strip()


def fmt_usage(u) -> str:
    if u is None:
        return "  (no usage object returned)"
    d = u.model_dump() if hasattr(u, "model_dump") else dict(u)
    return "  usage: " + ", ".join(f"{k}={v}" for k, v in d.items() if not isinstance(v, dict))


def usage_tokens(u) -> dict:
    if u is None:
        return {}
    d = u.model_dump() if hasattr(u, "model_dump") else dict(u)
    det = d.get("input_tokens_details") or {}
    return {
        "input_total": d.get("input_tokens", 0),
        "input_text": det.get("text_tokens", 0),
        "input_image": det.get("image_tokens", 0),
        "output": d.get("output_tokens", 0),
        "total": d.get("total_tokens", 0),
    }


def main() -> None:
    load_env(ENV)
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY missing after loading .env")

    from openai import OpenAI
    client = OpenAI()

    tpl = PROMPTS.read_text(encoding="utf-8")
    start_pos = fenced_after(tpl, "### POSITIVE — START")
    mid_pos = fenced_after(tpl, "### POSITIVE — MID")
    negative = fenced_after(tpl, "### NEGATIVE")
    avoid = "\n\nDo NOT include any of the following: " + " ".join(negative.split())

    # match existing frame size if present, else portrait default
    size = "1024x1536"
    existing = EXDIR / "start.png"
    if existing.exists():
        try:
            from PIL import Image  # optional
            with Image.open(existing) as im:
                size = f"{im.width}x{im.height}"
        except Exception:
            pass
    print(f"== gpt-image-2 · slug={SLUG} · quality={QUALITY} · size={size} ==")

    # backup existing frames (move, never destroy)
    bak = EXDIR / "_prev_run"
    for name in ("start.png", "mid.png", "end.png"):
        src = EXDIR / name
        if src.exists():
            bak.mkdir(exist_ok=True)
            shutil.copy2(src, bak / name)
    if bak.exists():
        print(f"   backed up existing frames -> {bak.relative_to(APP)}")

    tok = []

    # 1) START — generate
    print("\n[1/3] start.png  client.images.generate …")
    r1 = client.images.generate(
        model=MODEL, prompt=start_pos + avoid, size=size, quality=QUALITY, n=1,
    )
    (EXDIR / "start.png").write_bytes(base64.b64decode(r1.data[0].b64_json))
    print(fmt_usage(getattr(r1, "usage", None)))
    tok.append(usage_tokens(getattr(r1, "usage", None)))

    # 2) MID — edit on START
    print("\n[2/3] mid.png    client.images.edit(image=start.png) …")
    with (EXDIR / "start.png").open("rb") as base_img:
        r2 = client.images.edit(
            model=MODEL, image=base_img, prompt=mid_pos + avoid, size=size, n=1,
        )
    (EXDIR / "mid.png").write_bytes(base64.b64decode(r2.data[0].b64_json))
    print(fmt_usage(getattr(r2, "usage", None)))
    tok.append(usage_tokens(getattr(r2, "usage", None)))

    # 3) END — byte copy of START
    print("\n[3/3] end.png    byte copy of start.png …")
    shutil.copyfile(EXDIR / "start.png", EXDIR / "end.png")
    assert (EXDIR / "end.png").read_bytes() == (EXDIR / "start.png").read_bytes(), \
        "SEAM INVARIANT BROKEN: end.png != start.png"
    print("   ok · end.png is byte-identical to start.png (seam invariant holds)")

    # cost (gpt-image-1 token rates ASSUMED for gpt-image-2 — flag as unverified)
    R_TEXT, R_IMG_IN, R_IMG_OUT = 5 / 1e6, 10 / 1e6, 40 / 1e6
    out_tok = sum(t.get("output", 0) for t in tok)
    in_txt = sum(t.get("input_text", 0) for t in tok)
    in_img = sum(t.get("input_image", 0) for t in tok)
    cost = out_tok * R_IMG_OUT + in_txt * R_TEXT + in_img * R_IMG_IN
    print("\n== USAGE TOTAL (2 billed generations; end.png free) ==")
    print(f"   output(image) tokens : {out_tok}")
    print(f"   input  text   tokens : {in_txt}")
    print(f"   input  image  tokens : {in_img}")
    print(f"   est. USD (gpt-image-1 rates, UNVERIFIED for gpt-image-2): ${cost:.4f}")


if __name__ == "__main__":
    main()
