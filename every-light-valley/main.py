"""
Every Light Was Waiting For You  —  open the window and watch it
crafted by @arpita_techai

    pip install -r requirements.txt
    python main.py

Keys:  Space = pause / play    R = start again    F = fullscreen    ← → = jump 2 seconds    Esc = close
"""
import array
import pygame
import moderngl
from valley import Valley, DURATION

W, H = 600, 750          # window size (the world is drawn at 1080 x 1350 inside it)
LOOP = True

pygame.init()
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_FORWARD_COMPATIBLE_FLAG, True)
pygame.display.set_mode((W, H), pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE)
pygame.display.set_caption("Every Light Was Waiting For You  ·  @arpita_techai")

ctx = moderngl.create_context()
world = Valley(ctx, 1080, 1350)

canvas = ctx.texture((1080, 1350), 3); canvas.filter = (moderngl.LINEAR, moderngl.LINEAR)
canvas_fbo = ctx.framebuffer(color_attachments=[canvas])
show = ctx.program(
    vertex_shader="#version 330\nin vec2 p; out vec2 uv; void main(){ uv = p*0.5+0.5; gl_Position = vec4(p,0,1); }",
    fragment_shader="#version 330\nin vec2 uv; uniform sampler2D img; out vec4 f; void main(){ f = texture(img, uv); }")
quad = ctx.vertex_array(show, [(ctx.buffer(array.array('f', [-1, -1, 1, -1, -1, 1, 1, 1]).tobytes()), "2f", "p")])

clock = pygame.time.Clock()
t, paused, running = 0.0, False, True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE): running = False
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_SPACE: paused = not paused
            elif e.key == pygame.K_r: t = 0.0
            elif e.key == pygame.K_f: pygame.display.toggle_fullscreen()
            elif e.key == pygame.K_RIGHT: t = min(DURATION, t + 2)
            elif e.key == pygame.K_LEFT: t = max(0.0, t - 2)
    dt = clock.tick(60) / 1000.0
    if not paused:
        t += dt
        if t > DURATION: t = 0.0 if LOOP else DURATION

    world.render(t, canvas_fbo)

    ww, wh = pygame.display.get_surface().get_size()
    s = min(ww / 1080, wh / 1350); vw, vh = int(1080 * s), int(1350 * s)
    ctx.screen.use(); ctx.screen.clear(0, 0, 0)
    ctx.viewport = ((ww - vw) // 2, (wh - vh) // 2, vw, vh)
    canvas.use(0); quad.render(moderngl.TRIANGLE_STRIP)
    ctx.viewport = (0, 0, ww, wh)
    pygame.display.flip()

pygame.quit()
