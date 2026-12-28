"""
Save the valley as video frames (no window needed).
    python render.py                    -> valley.mp4   (1080 x 1350)
    python render.py 2.0 7.5 19.0       -> stills
crafted by @arpita_techai
"""
import sys, subprocess, time as _t
import moderngl
from PIL import Image
from valley import Valley, DURATION

W, H, FPS = 1080, 1350, 30
try:
    ctx = moderngl.create_standalone_context(backend="egl")
except Exception:
    ctx = moderngl.create_standalone_context()
t0 = _t.time()
world = Valley(ctx, W, H)
print("built world in %.1fs" % (_t.time() - t0), flush=True)
out_tex = ctx.texture((W, H), 3); out_fbo = ctx.framebuffer(color_attachments=[out_tex])


def frame(t):
    world.render(t, out_fbo)
    return Image.frombytes("RGB", (W, H), out_fbo.read(components=3)).transpose(Image.FLIP_TOP_BOTTOM)


args = sys.argv[1:]
if args and args[0] != "--part":
    for a in args:
        s = _t.time(); frame(float(a)).save(f"still_{a}.png"); print("still", a, "%.2fs" % (_t.time() - s), flush=True)
    sys.exit()

start, end, path = 0, int(DURATION * FPS), "valley.mp4"
if args and args[0] == "--part":
    start, end, path = int(args[1]), int(args[2]), args[3]
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
for f in range(start, end):
    ff.stdin.write(frame(f / FPS).tobytes())
    if f % 30 == 0: print("frame", f, flush=True)
ff.stdin.close(); ff.wait(); print("saved", path)
