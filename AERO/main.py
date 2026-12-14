# AERO v0.12 - first-person arena shooter for Thumby Color
# Raycast walls rendered straight into the engine framebuffer, sprite
# opponent, projectile shooting, title / countdown / pause / win flow,
# tone-based sound effects, saved win record. Modes: VS BOT duel,
# link play, and ZOMBIE HORDE survival waves (v0.12).
#
# Controls (mapping set by Matt 2026-12-03):
#   Title:  A = start match, MENU = exit to launcher
#   Play:   D-pad move/turn, LB (hold) = aim down sights, RB = shoot,
#           B tap = jump, B hold = run, A tap = crouch toggle,
#           A hold = next gun (6-gun arsenal), MENU = pause
#   Pause:  A = resume, B = quit to title, MENU = exit to game select
#   Win:    A = rematch, B = title
#
# Rendering pattern (direct back-buffer + @micropython.viper column fill)
# follows the shipped Clouds demo in the official games repo.
# Sound uses ToneSoundResource exactly as in the official PitchDemo:
# tone.frequency = Hz, engine_audio.play(tone, channel, loop), stop(channel).
# Rumble is a LATCH on this engine: rumble(x) stays on until rumble(0),
# so all rumble here is short counted pulses, with rumble(0) in a finally.

import engine_main
import engine
import engine_io
import engine_draw
import engine_audio
import engine_save
import engine_link
from engine_resources import ToneSoundResource
import math
from random import randint

# ---------------------------------------------------------------- map
MAP_DEFS = (
    ("ARENA", (
        (1,1,1,1,1,1,1,1,1,1,1,1),
        (1,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,0,1,0,0,0,0,2,0,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,0,0,2,2,0,0,0,0,0,1),
        (1,0,0,0,2,2,0,0,0,0,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,3,0,0,0,0,0,0,2,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,1),
        (1,1,1,1,1,1,1,1,1,1,1,1),
    ), None),
    ("WAREHOUSE", (
        (1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1),
        (1,0,0,0,0,0,1,0,0,0,0,0,0,0,0,1),
        (1,0,0,0,0,0,1,0,0,0,2,2,2,0,0,1),
        (1,0,0,0,0,0,0,0,0,0,1,0,0,0,0,1),
        (1,0,2,2,2,0,1,1,1,0,1,0,1,1,0,1),
        (1,0,0,0,1,0,0,0,0,0,1,0,0,1,0,1),
        (1,0,0,0,1,0,0,3,3,0,0,0,0,1,0,1),
        (1,0,0,0,0,0,0,1,0,0,1,1,0,0,0,1),
        (1,1,1,0,1,0,0,1,0,0,0,0,1,0,1,1),
        (1,0,0,0,1,0,0,0,0,1,1,0,1,0,0,1),
        (1,0,0,0,1,0,1,1,0,0,0,0,1,0,0,1),
        (1,0,0,0,0,0,0,1,0,0,0,0,0,0,0,1),
        (1,0,1,1,1,0,0,1,0,1,1,1,0,1,0,1),
        (1,0,0,0,0,0,0,0,0,1,0,0,0,1,0,1),
        (1,0,0,0,0,0,1,1,0,0,0,0,0,0,0,1),
        (1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1),
    ), ((0x82C6, 0x6245, 0x49A4, 0x3123), (0x6B0A, 0x5268, 0x39C6, 0x2924), 0x2103, 0x5A47, 0x41A5, False, (2.5, 5.0, 8.0))),
    ("MAZE", (
        (1,1,1,1,1,1,1,1,1,1,1,1),
        (1,0,0,1,0,0,0,0,0,1,0,1),
        (1,0,3,1,0,1,1,1,0,1,0,1),
        (1,0,1,0,0,0,0,1,0,1,0,1),
        (1,0,1,0,1,1,0,1,0,0,0,1),
        (1,0,0,0,1,0,0,1,3,1,0,1),
        (1,1,1,0,1,0,0,0,0,1,0,1),
        (1,0,0,0,1,0,1,1,0,1,0,1),
        (1,0,3,1,1,0,0,1,0,0,0,1),
        (1,0,0,0,0,0,0,1,1,1,0,1),
        (1,0,1,0,0,0,0,0,0,0,0,1),
        (1,1,1,1,1,1,1,1,1,1,1,1),
    ), ((0x3BA7, 0x2AE5, 0x2224, 0x1162), (0x42CF, 0x3A4C, 0x29C9, 0x1926), 0x10C2, 0x3205, 0x2184, False, (2.5, 5.0, 8.0))),
    ("TRAINYARD", (
        (1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1),
        (1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,2,2,0,0,0,0,0,0,1,1,0,1,0,1),
        (1,0,2,2,0,0,0,0,0,0,1,1,0,1,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1),
        (1,1,1,1,0,1,1,1,1,0,1,1,1,1,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,0,1,1,0,0,0,0,0,0,1,1,0,0,1),
        (1,0,0,1,1,0,0,0,0,0,0,1,1,0,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,2,2,2,0,1,1,1,1,0,1,1,1,1,1),
        (1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1),
        (1,0,2,2,0,0,0,0,0,0,1,1,0,1,0,1),
        (1,0,2,2,0,0,0,0,0,0,1,1,0,1,0,1),
        (1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1),
        (1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1),
    ), ((0xCEBD, 0x9559, 0x6BF4, 0x428D), (0x89E6, 0x6964, 0x4903, 0x28A2), 0xADD9, 0xE73E, 0xB5F9, True, (1.8, 3.5, 5.5))),
)
# all maps flood-fill verified: every floor cell reachable, all four
# corner spawns on floor in every map.
# theme: None = default, else (wallA shades, wallB shades, ceiling raw,
# floor raw, floor-dark raw, snowfall on, shade distance breaks)
map_idx = 0
MAP = MAP_DEFS[0][1]
MAP_W = 12
MAP_H = 12
CEIL_RAW = 0x18C6
FLOOR_RAW = 0x3985
FLOOR_DARK_RAW = 0x2945
SHADE_DISTS = (2.5, 5.0, 8.0)
SNOW_ON = False
snow_x = []
snow_y = []
snow_s = []
for _i in range(36):
    from random import randint as _ri
    snow_x.append(_ri(0, 127))
    snow_y.append(_ri(0, 127))
    snow_s.append(_ri(1, 3))

def select_map(i):
    global MAP, MAP_W, MAP_H, map_idx, WALL_A, WALL_B
    global CEIL_RAW, FLOOR_RAW, FLOOR_DARK_RAW, SHADE_DISTS, SNOW_ON
    map_idx = i % len(MAP_DEFS)
    MAP = MAP_DEFS[map_idx][1]
    MAP_H = len(MAP)
    MAP_W = len(MAP[0])
    theme = MAP_DEFS[map_idx][2]
    if theme is None:
        WALL_A = WALL_A_DEF
        WALL_B = WALL_B_DEF
        CEIL_RAW = 0x18C6
        FLOOR_RAW = 0x3985
        FLOOR_DARK_RAW = 0x2945
        SHADE_DISTS = (2.5, 5.0, 8.0)
        SNOW_ON = False
    else:
        WALL_A = theme[0]
        WALL_B = theme[1]
        CEIL_RAW = theme[2]
        FLOOR_RAW = theme[3]
        FLOOR_DARK_RAW = theme[4]
        SNOW_ON = theme[5]
        SHADE_DISTS = theme[6]

def draw_map_preview(top_y):
    cell = 64 // max(MAP_W, MAP_H)
    if cell < 3:
        cell = 3
    ox = (128 - MAP_W * cell) // 2
    for my in range(MAP_H):
        for mx in range(MAP_W):
            if MAP[my][mx] == 1:
                fill_rect(ox + mx * cell, top_y + my * cell, cell, cell, GREY)
            elif MAP[my][mx] == 2:
                fill_rect(ox + mx * cell, top_y + my * cell, cell, cell, c565(176, 128, 66))
            elif MAP[my][mx] == 3:
                fill_rect(ox + mx * cell, top_y + my * cell, cell, cell, c565(120, 128, 140))
    for (sx, sy, _a) in SPAWNS:
        fill_rect(ox + int(sx) * cell, top_y + int(sy) * cell, cell, cell, YELLOW)

def solid(x, y):
    mx = int(x)
    my = int(y)
    if mx < 0 or my < 0 or mx >= MAP_W or my >= MAP_H:
        return True
    return MAP[my][mx] != 0

# ---------------------------------------------------------------- colours (RGB565)
def c565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)

CEIL    = c565(24, 24, 48)
FLOOR   = c565(56, 48, 40)
WALL_A  = (c565(150, 60, 50), c565(110, 44, 38), c565(74, 30, 26), c565(44, 18, 16))
WALL_B  = (c565(120, 48, 40), c565(88, 36, 30), c565(58, 24, 20), c565(34, 14, 12))
WALL_A_DEF = WALL_A   # default theme snapshot; select_map restores these
WALL_B_DEF = WALL_B
# prop palettes (map cells 2 and 3): wooden crates and metal barrels
CRATE = (c565(176, 128, 66), c565(140, 100, 50), c565(102, 72, 36), c565(66, 46, 22))
BARREL = (c565(120, 128, 140), c565(94, 100, 112), c565(66, 72, 82), c565(40, 44, 52))
TEAL    = c565(40, 220, 160)
TEAL_D  = c565(18, 110, 82)
GREY    = c565(150, 150, 160)
GREY_D  = c565(70, 70, 80)
WHITE   = c565(255, 255, 255)
RED     = c565(255, 50, 40)
YELLOW  = c565(255, 210, 60)
BLACK   = c565(0, 0, 0)
HP_GOOD = c565(60, 220, 90)
HP_BAD  = c565(230, 60, 50)
PANEL   = c565(10, 10, 20)

# ---------------------------------------------------------------- framebuffer helpers
@micropython.viper
def fill_rect(x: int, y: int, w: int, h: int, col: int):
    scr = ptr16(engine_draw.back_fb_data())
    yy: int = y
    while yy < y + h:
        if 0 <= yy < 128:
            xx: int = x
            while xx < x + w:
                if 0 <= xx < 128:
                    scr[yy * 128 + xx] = col
                xx += 1
        yy += 1

@micropython.viper
def draw_column(x: int, top: int, height: int, col: int, ceil_c: int, floor_c: int, floor_d: int, style: int):
    # one 2px-wide wall column, ceiling above, floor below. style:
    # 0 brick (mortar lines), 1 crate (plank lines + frame), 2 barrel
    # (two dark metal bands) - props, feedback round 4
    scr = ptr16(engine_draw.back_fb_data())
    dark: int = (col >> 1) & 0x7BEF
    band: int = height // 4
    if band < 3:
        band = 3
    plank: int = height // 3
    if plank < 2:
        plank = 2
    y: int = 0
    while y < 128:
        c: int = 0
        if y < top:
            c = ceil_c
        elif y < top + height:
            yy: int = y - top
            if style == 1:
                if yy % plank == 0 or yy < 2 or yy >= height - 2:
                    c = dark
                else:
                    c = col
            elif style == 2:
                if (height // 4 <= yy < height // 4 + 2) or \
                   (3 * height // 4 <= yy < 3 * height // 4 + 2) or \
                   yy < 2 or yy >= height - 2:
                    c = dark
                else:
                    c = col
            elif yy % band == 0:
                c = dark
            else:
                c = col
        else:
            if y % 16 == 0:
                c = floor_d
            else:
                c = floor_c
        if 0 <= x < 128:
            scr[y * 128 + x] = c
        if 0 <= x + 1 < 128:
            scr[y * 128 + x + 1] = c
        y += 1

# ---------------------------------------------------------------- tiny 3x5 font
FONT = {
    "A": ("###", "#.#", "###", "#.#", "#.#"), "B": ("##.", "#.#", "##.", "#.#", "##."),
    "C": (".##", "#..", "#..", "#..", ".##"), "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"), "F": ("###", "#..", "##.", "#..", "#.."),
    "G": (".##", "#..", "#.#", "#.#", ".#."), "H": ("#.#", "#.#", "###", "#.#", "#.#"),
    "I": ("###", ".#.", ".#.", ".#.", "###"), "J": ("..#", "..#", "..#", "#.#", ".#."),
    "K": ("#.#", "#.#", "##.", "#.#", "#.#"),
    "L": ("#..", "#..", "#..", "#..", "###"), "M": ("#.#", "###", "###", "#.#", "#.#"),
    "N": ("#.#", "###", "###", "###", "#.#"), "O": (".#.", "#.#", "#.#", "#.#", ".#."),
    "P": ("##.", "#.#", "##.", "#.#", "#.#"), "R": ("##.", "#.#", "##.", "#.#", "#.#"),
    "S": (".##", "#..", ".#.", "..#", "##."), "T": ("###", ".#.", ".#.", ".#.", ".#."),
    "Q": (".#.", "#.#", "#.#", "##.", ".##"),
    "U": ("#.#", "#.#", "#.#", "#.#", "###"), "V": ("#.#", "#.#", "#.#", "#.#", ".#."),
    "W": ("#.#", "#.#", "###", "###", "#.#"), "X": ("#.#", "#.#", ".#.", "#.#", "#.#"),
    "Y": ("#.#", "#.#", ".#.", ".#.", ".#."), "Z": ("###", "..#", ".#.", "#..", "###"),
    "0": ("###", "#.#", "#.#", "#.#", "###"), "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("##.", "..#", ".#.", "#..", "###"), "3": ("##.", "..#", ".#.", "..#", "##."),
    "4": ("#.#", "#.#", "###", "..#", "..#"), "5": ("###", "#..", "##.", "..#", "##."),
    "6": (".##", "#..", "##.", "#.#", ".#."), "7": ("###", "..#", ".#.", ".#.", ".#."),
    "8": (".#.", "#.#", ".#.", "#.#", ".#."), "9": (".#.", "#.#", ".##", "..#", "##."),
    " ": ("...", "...", "...", "...", "..."), "-": ("...", "...", "###", "...", "..."),
    ":": ("...", ".#.", "...", ".#.", "..."), "!": (".#.", ".#.", ".#.", "...", ".#."),
    ".": ("...", "...", "...", "...", ".#."), "/": ("..#", "..#", ".#.", "#..", "#.."),
}

def text_w(s, scale):
    return len(s) * 4 * scale - scale

def draw_text(s, x, y, scale, col):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for gy in range(5):
            row = glyph[gy]
            for gx in range(3):
                if row[gx] == "#":
                    fill_rect(cx + gx * scale, y + gy * scale, scale, scale, col)
        cx += 4 * scale

def draw_text_centered(s, y, scale, col):
    draw_text(s, (128 - text_w(s, scale)) // 2, y, scale, col)

def panel(y, h):
    fill_rect(0, y, 128, h, PANEL)

# ---------------------------------------------------------------- opponent sprite (16x20)
# . transparent, T teal, D dark teal, G grey, E eye/core (yellow), W white
SPRITE = (
    "................",
    ".....HHHHHH.....",
    "....HHHHHHHH....",
    "...HHHHHHHHHH...",
    "....FFFFFFFF....",
    "....FEEFFEEF....",
    "....FFFFFFFF....",
    ".....FFFFFF.....",
    "...JJJJJJJJJJ...",
    "..JJJJJJJJJJJJ..",
    "..JJJJJJJJJJJJ..",
    "..JJJGGGGJJJJ...",
    "...JJJJJJJJJJ...",
    "....JJJJJJJJ....",
    "....PPPPPPPP....",
    "....PPP..PPP....",
    "....PPP..PPP....",
    "....PPP..PPP....",
    "...BBB....BBB...",
    "...BBB....BBB...",
)
SPRITE_COLORS = {"H": c565(96, 104, 64), "F": c565(232, 184, 144),
                 "J": c565(74, 84, 62), "P": c565(58, 58, 72),
                 "B": c565(44, 36, 28), "G": GREY_D, "E": c565(30, 24, 20)}
# right-side shading: fakes a 3D form on the flat sprite (note round 3)
SPRITE_SHADE = {"H": c565(64, 70, 42), "F": c565(190, 148, 114),
                "J": c565(50, 56, 42), "P": c565(40, 40, 50),
                "B": c565(28, 22, 16), "G": c565(50, 50, 58),
                "E": c565(30, 24, 20)}

# zombie sprite for horde mode (v0.12): arms reaching forward, glowing
# eyes, gore patches. A = arms (skin), G = gore.
ZSPRITE = (
    "................",
    ".....HHHHHH.....",
    "....HHHHHHHH....",
    "....HFFFFFFH....",
    "....FEEFFEEF....",
    "....FFFFFFFF....",
    ".....FFFFFF.....",
    "..AAJJJJJJJJAA..",
    "..AAJJJJJJJJAA..",
    "...AJJJGGJJJA...",
    "....JJJJJJJJ....",
    "....JJJGGJJJ....",
    "....JJJJJJJJ....",
    "....PPPPPPPP....",
    "....PPP..PPP....",
    "....PPP..PPP....",
    "....PPP...PPP...",
    "....PPP....PPP..",
    "...BBB.....BBB..",
    "...BBB.....BBB..",
)
ZOMBIE_COLS = {"H": c565(52, 60, 44), "F": c565(140, 190, 110),
               "A": c565(130, 178, 100), "J": c565(110, 84, 58),
               "P": c565(70, 66, 60), "B": c565(40, 34, 28),
               "G": c565(160, 30, 30), "E": c565(230, 255, 90)}
ZOMBIE_SHADE = {"H": c565(36, 42, 30), "F": c565(104, 148, 82),
                "A": c565(96, 138, 74), "J": c565(80, 60, 40),
                "P": c565(50, 47, 42), "B": c565(28, 24, 20),
                "G": c565(116, 22, 22), "E": c565(230, 255, 90)}
RUNNER_COLS = {"H": c565(40, 36, 34), "F": c565(215, 220, 200),
               "A": c565(200, 205, 185), "J": c565(170, 40, 40),
               "P": c565(60, 58, 66), "B": c565(36, 32, 30),
               "G": c565(140, 24, 24), "E": c565(255, 70, 50)}
RUNNER_SHADE = {"H": c565(28, 25, 24), "F": c565(168, 173, 154),
                "A": c565(154, 158, 140), "J": c565(124, 30, 30),
                "P": c565(43, 41, 47), "B": c565(25, 22, 21),
                "G": c565(100, 18, 18), "E": c565(255, 70, 50)}
TANK_COLS = {"H": c565(24, 26, 22), "F": c565(90, 140, 80),
             "A": c565(82, 128, 72), "J": c565(90, 90, 100),
             "P": c565(52, 50, 56), "B": c565(30, 28, 26),
             "G": c565(150, 28, 28), "E": c565(255, 160, 40)}
TANK_SHADE = {"H": c565(16, 18, 15), "F": c565(66, 106, 58),
              "A": c565(60, 96, 52), "J": c565(64, 64, 72),
              "P": c565(38, 36, 40), "B": c565(21, 20, 18),
              "G": c565(108, 20, 20), "E": c565(255, 160, 40)}
ZOMBIE_PALS = ((ZOMBIE_COLS, ZOMBIE_SHADE), (RUNNER_COLS, RUNNER_SHADE),
               (TANK_COLS, TANK_SHADE))

def draw_sprite(cx, base_y, size, hit, dist=-1.0, sprite=None, cols=None, shade=None):
    if sprite is None:
        sprite = SPRITE
        cols = SPRITE_COLORS
        shade = SPRITE_SHADE
    # size = sprite width in px; height follows the 16:20 aspect.
    # dist >= 0 enables per-column wall clipping against zbuf, so the
    # opponent shows partially around cover instead of popping in and
    # out whole. Below 16 px the grid is sampled down so the opponent
    # stays visible at any range (feedback 2026-12-05: the AI used to
    # vanish past ~7 units because size dropped under the draw gate).
    if size >= 16:
        block = size // 16
        w = block * 16
        h = block * 20
        x0 = cx - w // 2
        y0 = base_y - h
        fill_rect(x0 + 2, base_y - 2, w - 4, 3, c565(18, 20, 22))
        for sx in range(16):
            px = x0 + sx * block
            if dist >= 0.0:
                r = px // 2
                if r < 0:
                    r = 0
                elif r > RAYS - 1:
                    r = RAYS - 1
                if dist >= zbuf[r]:
                    continue
            for sy in range(20):
                ch = sprite[sy][sx]
                if ch == ".":
                    continue
                col = RED if hit else cols[ch]
                if sx >= 11 and not hit:
                    col = shade[ch]
                fill_rect(px, y0 + sy * block, block, block, col)
        return x0, y0, w, h
    w = size
    h = size * 20 // 16
    if h < 2:
        h = 2
    x0 = cx - w // 2
    y0 = base_y - h
    for dxp in range(w):
        px = x0 + dxp
        if dist >= 0.0:
            r = px // 2
            if r < 0:
                r = 0
            elif r > RAYS - 1:
                r = RAYS - 1
            if dist >= zbuf[r]:
                continue
        sx = dxp * 16 // w
        for dyp in range(h):
            ch = sprite[dyp * 20 // h][sx]
            if ch == ".":
                continue
            col = RED if hit else cols[ch]
            if sx >= 11 and not hit:
                col = shade[ch]
            fill_rect(px, y0 + dyp, 1, 1, col)
    return x0, y0, w, h

# ---------------------------------------------------------------- sound (tones, PitchDemo pattern)
tones = [None, None, None]
sfx_timer = [0, 0, 0]
jingle_queue = []
audio_ok = True

def init_audio():
    global audio_ok
    try:
        for i in range(3):
            tones[i] = ToneSoundResource()
    except Exception:
        audio_ok = False

def sfx(channel, freq, frames):
    if not audio_ok or tones[channel] is None or set_vol == 0:
        return
    try:
        tones[channel].frequency = freq
        chan = engine_audio.play(tones[channel], channel, True)
        chan.gain = 0.35 * VOL_MULTS[set_vol]
        sfx_timer[channel] = frames
    except Exception:
        pass

def jingle(notes):
    # notes: list of (freq, frames) played in sequence on channel 2
    global jingle_queue
    jingle_queue = list(notes)

def audio_tick():
    for i in range(3):
        if sfx_timer[i] > 0:
            sfx_timer[i] -= 1
            if sfx_timer[i] <= 0:
                try:
                    engine_audio.stop(i)
                except Exception:
                    pass
    if jingle_queue and sfx_timer[2] <= 0:
        freq, frames = jingle_queue.pop(0)
        sfx(2, freq, frames)

def audio_stop_all():
    for i in range(3):
        sfx_timer[i] = 0
        try:
            engine_audio.stop(i)
        except Exception:
            pass

# ---------------------------------------------------------------- saves
wins = 0
losses = 0
try:
    engine_save.set_location("save.data")
    wins = engine_save.load("wins", 0)
    losses = engine_save.load("losses", 0)
except Exception:
    wins = 0
    losses = 0

def save_record():
    try:
        engine_save.save("wins", wins)
        engine_save.save("losses", losses)
    except Exception:
        pass

# settings (feedback note round 2): opened from the title with RB,
# saved alongside the win/loss record
set_cross = 0     # 0 cross, 1 dot + ticks, 2 brackets
set_sens = 1      # index into SENS_MULTS
set_vol = 2       # index into VOL_MULTS
set_haptics = 1
set_row = 0
SENS_MULTS = (0.7, 1.0, 1.4)
VOL_MULTS = (0.0, 0.5, 1.0)
try:
    set_cross = engine_save.load("cx", 0)
    set_sens = engine_save.load("sens", 1)
    set_vol = engine_save.load("vol", 2)
    set_haptics = engine_save.load("hap", 1)
except Exception:
    pass

def save_settings():
    try:
        engine_save.save("cx", set_cross)
        engine_save.save("sens", set_sens)
        engine_save.save("vol", set_vol)
        engine_save.save("hap", set_haptics)
    except Exception:
        pass

# ---------------------------------------------------------------- raycasting
RAYS = 64
FOV = 1.05
FOV_CUR = 1.05      # live FOV, narrows when aiming down sights
VIEW_SHIFT = 0      # horizon shift in px from jumping / crouching
zbuf = [99.0] * RAYS

def cast_ray(px, py, ra):
    dx = math.cos(ra)
    dy = math.sin(ra)
    mx = int(px)
    my = int(py)
    ddx = abs(1.0 / dx) if dx != 0 else 1e9
    ddy = abs(1.0 / dy) if dy != 0 else 1e9
    if dx < 0:
        step_x = -1
        sdx = (px - mx) * ddx
    else:
        step_x = 1
        sdx = (mx + 1.0 - px) * ddx
    if dy < 0:
        step_y = -1
        sdy = (py - my) * ddy
    else:
        step_y = 1
        sdy = (my + 1.0 - py) * ddy
    side = 0
    cell = 1
    # 48 steps: a diagonal across a 16x16 map can cross ~30 cells, and
    # the old 24-step cap stopped rays early in open floor, which drew
    # phantom walls at the wrong depth (the "invisible wall" report,
    # feedback round 4) and corrupted the sprite-clipping z-buffer
    for _ in range(48):
        if sdx < sdy:
            sdx += ddx
            mx += step_x
            side = 0
        else:
            sdy += ddy
            my += step_y
            side = 1
        if mx < 0 or my < 0 or mx >= MAP_W or my >= MAP_H:
            cell = 1
            break
        if MAP[my][mx] != 0:
            cell = MAP[my][mx]
            break
    if side == 0:
        return ((mx - px + (1 - step_x) / 2) / dx if dx != 0 else 20.0), side, cell
    return ((my - py + (1 - step_y) / 2) / dy if dy != 0 else 20.0), side, cell

# ---------------------------------------------------------------- actors
class Actor:
    def __init__(self, x, y, a):
        self.x = x
        self.y = y
        self.a = a
        self.hp = 100
        self.score = 0
        self.cool = 0
        self.flash = 0    # hit flash
        self.muzzle = 0   # muzzle flash (kept separate from hit flash)
        self.dead = 0     # respawn timer frames, >0 = dead
        self.shock = 0    # SHOCK gun slow timer (bot only)

    def try_move(self, nx, ny):
        # leading-edge checks only: testing both sides wedges an actor
        # that ends up within 0.2 of a wall (found by horde sim: maze
        # zombies froze forever against walls they could not leave)
        if nx > self.x:
            if not solid(nx + 0.2, self.y):
                self.x = nx
        elif nx < self.x:
            if not solid(nx - 0.2, self.y):
                self.x = nx
        if ny > self.y:
            if not solid(self.x, ny + 0.2):
                self.y = ny
        elif ny < self.y:
            if not solid(self.x, ny - 0.2):
                self.y = ny

    def respawn(self, x, y, a):
        self.x = x
        self.y = y
        self.a = a
        self.hp = 100
        self.dead = 0
        self.flash = 0
        self.muzzle = 0
        self.shock = 0

player = Actor(3.5, 6.5, 0.0)   # title-screen attract viewpoint
bot = Actor(8.5, 6.5, math.pi)
bot_wander = 0

SPAWNS = ((1.5, 1.5, 0.0), (10.5, 10.5, math.pi),
          (1.5, 10.5, -0.8), (10.5, 1.5, 2.4))
WIN_SCORE = 5

# player-only mechanics (Matt's control scheme)
# The arsenal (v0.3): A-hold cycles through all six guns. HEAVY from
# v0.2.1 is retired - the DMR covers its slow-and-strong slot and the
# SNIPER goes further. Each gun keeps its own magazine between swaps.
# WEAPONS fields: (name, min dmg, max dmg, cooldown frames, tone Hz,
#   rumble, pellets per shot, hip spread rad, ADS spread rad, magazine,
#   reload frames, full-auto 1/0, falloff start dist, falloff floor %,
#   ADS FOV, ADS dmg mult, move speed %)
# Guns with full-auto 0 (DMR, REM 870, SNIPER) need RB released between
# shots on top of their cooldown (semi / pump / bolt). Damage is full
# out to the falloff start distance, then fades to the floor % at max
# range (14). ADS narrows the FOV to the ADS FOV, cuts spread to the
# ADS spread and multiplies damage by the ADS mult.
WEAPONS = (
    ("PULSE",   12, 24, 16, 180,  40, 1, 0.0,   0.0,   20, 40, 1,  8.0,  45, 0.62, 1.5,  100),
    ("SMG",      7, 13,  5, 240,  30, 1, 0.055, 0.018, 32, 45, 1,  4.0,  40, 0.72, 1.25, 108),
    ("AR",      11, 19,  9, 150,  50, 1, 0.028, 0.006, 30, 50, 1,  9.0,  50, 0.60, 1.5,  100),
    ("DMR",     26, 40, 13, 110,  80, 1, 0.004, 0.0,   10, 55, 0, 12.0,  70, 0.45, 1.5,   95),
    ("REM 870",  6, 11, 32,  70, 130, 8, 0.16,  0.10,   6, 70, 0,  3.5,  30, 0.85, 1.0,   95),
    ("SNIPER",  75, 95, 55,  55, 140, 1, 0.13,  0.0,    5, 80, 0, 14.0, 100, 0.30, 1.0,   85),
    ("1887",     5,  9, 38,  90, 120, 6, 0.12,  0.12,   7, 65, 0,  4.5,  35, 1.05, 1.0,  100),
    ("RAILGUN", 55, 70, 65,  65, 150, 1, 0.02,  0.0,    4, 90, 0, 14.0, 100, 0.50, 1.2,   90),
    ("PISTOL",   8, 14, 10, 260,  25, 1, 0.03,  0.01,  12, 35, 0,  6.0,  50, 0.70, 1.3,  105),
    ("LMG",      6, 11,  7, 130,  45, 1, 0.05,  0.03,  60, 110, 1,  5.0,  40, 0.75, 1.2,   88),
    ("BR-3",     9, 15, 16, 170,  45, 1, 0.02,  0.008, 24, 55, 0,  8.0,  50, 0.62, 1.4,  100),
    ("TORCH",    2,  4,  5, 300,  15, 5, 0.20,  0.20,  40, 70, 1, 99.0, 100, 1.00, 1.0,   95),
    ("THUMPER", 30, 30, 45,  80, 130, 1, 0.0,   0.0,    4, 85, 0, 99.0, 100, 0.80, 1.0,   92),
    ("DEAGLE",  34, 48, 26, 210,  60, 1, 0.015, 0.005,  7, 50, 0,  9.0,  60, 0.66, 1.5,  100),
    ("REVOLVER", 40, 58, 34, 170,  70, 1, 0.012, 0.004,  6, 75, 0, 10.0,  60, 0.64, 1.5,   98),
    ("SAWED-OFF", 5,  9, 40,  95, 130, 8, 0.16,  0.10,   2, 45, 0,  3.5,  35, 0.85, 1.1,   96),
    ("SHOCK",   14, 20, 20, 300,  40, 1, 0.01,  0.005, 20, 55, 1, 10.0,  70, 0.70, 1.3,  100),
    ("BOUNCER", 16, 24, 24, 240,  50, 1, 0.02,  0.01,  12, 50, 0,  9.0,  60, 0.68, 1.4,   98),
    ("SEEKER",  30, 40, 55, 120,  90, 1, 0.0,   0.0,    5, 80, 0, 99.0, 100, 0.80, 1.1,   92),
)
# primary / secondary categories (feedback round 4): the loadout roll
# draws one of each, and the armory lists them grouped
PRIMARY_IDS = (0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 16, 17, 18)
SECONDARY_IDS = (8, 13, 14, 15)
ARMORY_ORDER = PRIMARY_IDS + SECONDARY_IDS
# gun view models: (body colour, accent colour, body width, extra barrel
# height, sight style: 0 = post, 1 = scope, 2 = bead + pump, 3 = handle)
GUN_VIEW = (
    (GREY_D, TEAL_D, 20, 0, 0),                          # PULSE (as v0.2)
    (GREY, YELLOW, 24, 0, 3),                            # SMG: wide, short
    (c565(44, 58, 44), c565(90, 200, 90), 22, 4, 0),     # AR: green-grey
    (c565(52, 42, 48), WHITE, 22, 8, 1),                 # DMR: scoped
    (c565(120, 74, 36), c565(200, 120, 50), 26, 2, 2),   # REM 870: wood
    (c565(38, 44, 60), c565(90, 150, 255), 18, 14, 1),   # SNIPER: longest
    (c565(110, 70, 34), c565(180, 180, 190), 24, 4, 4),  # 1887: wood + lever
    (c565(30, 34, 44), c565(60, 230, 255), 20, 10, 1),   # RAILGUN: dark + cyan
    (c565(70, 70, 78), c565(200, 200, 210), 12, 0, 0),   # PISTOL: small
    (c565(80, 76, 60), c565(255, 150, 40), 28, 2, 3),    # LMG: big box mag
    (c565(52, 56, 66), c565(150, 200, 255), 22, 4, 0),   # BR-3: burst rifle
    (c565(96, 44, 30), c565(255, 120, 30), 26, 2, 0),    # TORCH: flame tank
    (c565(88, 84, 70), c565(255, 200, 80), 26, 8, 3),    # THUMPER: fat tube
    (c565(150, 150, 158), c565(40, 40, 46), 18, 6, 0),   # DEAGLE: silver slide
    (c565(60, 62, 70), c565(190, 150, 80), 20, 4, 5),    # REVOLVER: steel + brass, cylinder
    (c565(120, 80, 44), c565(70, 70, 80), 22, 2, 6),     # SAWED-OFF: wood + twin barrels
    (c565(40, 48, 66), c565(80, 200, 255), 22, 6, 7),    # SHOCK: dark + electric blue, coils
    (c565(52, 66, 52), c565(120, 255, 140), 20, 4, 0),   # BOUNCER: green accent
    (c565(70, 60, 74), c565(255, 120, 200), 24, 6, 3),   # SEEKER: fat launcher, pink accent
)
weapon = 0
tracer_t = 0    # frames left on the shot tracer visual
tracer_w = 0    # weapon that fired it (tracer style follows the gun)
# grapple (1887 only, feedback note round 2): LB fires the grappler
# instead of aiming; it hooks the wall ahead and pulls the player in
grapple_on = False
grapple_tx = 0.0
grapple_ty = 0.0
grapple_cd = 0
# real projectiles in single player (feedback note round 3: bullets
# should look better and have physics). Each shot now travels, drops
# slightly at range, and sparks on impact; damage and falloff are
# resolved when it lands. Link play keeps the synced hitscan model so
# both devices resolve shots identically.
PROJ_SPEED = (18, 16, 20, 26, 15, 40, 15, 46, 17, 19, 21, 8, 11, 24, 25, 15, 30, 20, 12)
PROJ_COL = (TEAL, YELLOW, YELLOW, c565(200, 220, 255), c565(255, 160, 60),
            WHITE, c565(255, 160, 60), c565(60, 230, 255), WHITE,
            YELLOW, c565(220, 230, 255), c565(255, 120, 30), c565(255, 200, 80),
            c565(255, 240, 200), c565(255, 240, 200), c565(255, 160, 60),
            c565(140, 200, 255), c565(120, 255, 140), c565(255, 120, 200))
PROJ_RANGE = (16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 3.2, 16, 16, 16, 16, 16, 16, 16)
# 1 flame, 2 grenade, 3 shock (slows), 4 bouncer (ricochets), 5 seeker (homing)
PROJ_KIND = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 0, 0, 0, 3, 4, 5)
shells = []   # spent brass, screen space: [x, y, vx, vy]
BURST_GUN = 10   # BR-3 fires two extra rounds after the trigger pull
burst_left = 0
burst_timer = 0
shots = []    # [x, y, dx, dy, speed, dmg, fall0, fallmin, mult, col, travelled, maxrange, kind, extra]
# extra: bounces left for the BOUNCER (kind 4)
sparks = []   # [x, y, frames]
booms = []    # [x, y, frames] grenade explosions
# random loadout (note rounds 1+3): each match rolls a primary and a
# secondary; A-hold swaps between those two only
loadout = [0, 3]
loadout_roll = 0
disp_p = 0
disp_s = 1
armory_idx = 0
# armory finishes: per-gun accent tint, customised in the armory
TINT_NAMES = ("STOCK", "RED", "BLUE", "GOLD", "MINT", "VIOLET")
TINT_COLS = (None, c565(230, 60, 50), c565(60, 120, 255),
             c565(255, 190, 40), c565(80, 230, 120), c565(200, 90, 255))
gun_tint = [0] * len(WEAPONS)
try:
    for _i in range(len(WEAPONS)):
        gun_tint[_i] = engine_save.load("t" + str(_i), 0)
except Exception:
    pass

def save_tints():
    try:
        for i in range(len(WEAPONS)):
            engine_save.save("t" + str(i), gun_tint[i])
    except Exception:
        pass

def roll_loadout():
    global loadout
    p = PRIMARY_IDS[randint(0, len(PRIMARY_IDS) - 1)]
    s = SECONDARY_IDS[randint(0, len(SECONDARY_IDS) - 1)]
    loadout = [p, s]
# one unique pickup per map (feedback note round 2): ARENA restores
# health, WAREHOUSE refills the magazine, MAZE gives a speed boost.
# TRAINYARD's unique thing is its whiteout gusts instead (see render).
PICKUPS = {0: ("HP", 6.5, 6.5), 1: ("AMMO", 5.5, 5.5), 2: ("SPD", 5.5, 6.5)}
pickup_active = True
pickup_timer = 0
boost_timer = 0
tick_count = 0
last_count = 0
last_bx = 0.0
last_by = 0.0
bot_phase = 0
ammo = [w[9] for w in WEAPONS]
reload_timer = 0
trig_wait = False   # semi/pump/bolt guns: RB must be released to refire
swap_timer = 0
crouch = False
ads = False
sprint = False
jump_t = 0
jump_px = 0
a_hold = 0
b_hold = 0

def hitscan(shooter, target, ang=None):
    # ang: the shot's actual direction (spread / pellets). Default is the
    # shooter's facing, which is what the bot uses - its behaviour is
    # unchanged from v0.2.
    if target.dead > 0:
        return False
    dx = target.x - shooter.x
    dy = target.y - shooter.y
    dist = math.sqrt(dx * dx + dy * dy)
    if dist < 0.4 or dist > 14:
        return False
    tang = math.atan2(dy, dx)
    if ang is None:
        ang = shooter.a
    diff = (tang - ang + math.pi) % (2 * math.pi) - math.pi
    if abs(diff) > 0.09 + 0.35 / dist:
        return False
    steps = int(dist * 4)
    for i in range(1, steps):
        t = i / steps
        if solid(shooter.x + dx * t, shooter.y + dy * t):
            return False
    return True

def los_blocked(a, b):
    dx = b.x - a.x
    dy = b.y - a.y
    dist = math.sqrt(dx * dx + dy * dy)
    steps = int(dist * 4)
    for i in range(1, steps):
        t = i / steps
        if solid(a.x + dx * t, a.y + dy * t):
            return True
    return False

# rumble latch safety: pulses only, always counted down to 0
rumble_timer = 0

def pulse_rumble(intensity, frames):
    global rumble_timer
    if not set_haptics:
        return
    engine_io.rumble(intensity)
    rumble_timer = frames

def hurt(victim, dmg, attacker):
    global my_deaths
    if link_mode and victim is bot:
        return  # in link play the remote player owns their own HP
    victim.hp -= dmg
    victim.flash = 3
    if victim is player:
        pulse_rumble(120, 3)
        sfx(1, 140, 5)
    if victim.hp <= 0 and victim.dead <= 0:
        if link_mode and victim is player:
            my_deaths += 1  # my score on their screen comes from this count
        else:
            attacker.score += 1
        victim.dead = 60
        if victim is bot:
            sfx(2, 90, 10)

def bot_think(dt):
    global bot_wander
    if bot.dead > 0 or player.dead > 0:
        return
    bot_wander -= 1
    # SHOCK slow: the bot crawls and crackles while the timer runs
    slow = 1.0
    if bot.shock > 0:
        bot.shock -= 1
        slow = 0.45
        if bot.shock % 6 < 3:
            bot.flash = 1
    dx = player.x - bot.x
    dy = player.y - bot.y
    dist = math.sqrt(dx * dx + dy * dy)
    want = math.atan2(dy, dx)
    diff = (want - bot.a + math.pi) % (2 * math.pi) - math.pi
    if abs(diff) < 1.2 and not los_blocked(bot, player):
        bot.a += max(-2.4 * dt, min(2.4 * dt, diff))
        if dist > 2.2:
            bot.try_move(bot.x + math.cos(bot.a) * 1.5 * slow * dt,
                         bot.y + math.sin(bot.a) * 1.5 * slow * dt)
        if bot.cool <= 0 and hitscan(bot, player):
            bot.cool = 55
            bot.muzzle = 4
            sfx(0, 220, 3)
            hurt(player, randint(6, 14), bot)
    else:
        if bot_wander <= 0:
            bot_wander = randint(40, 110)
            bot.a += (randint(-140, 140) / 100.0)
        bot.try_move(bot.x + math.cos(bot.a) * 1.1 * slow * dt,
                     bot.y + math.sin(bot.a) * 1.1 * slow * dt)

# ---------------------------------------------------------------- zombie horde (v0.12)
# Survival waves on the duel maps. Zombies path to the player over a
# BFS distance field from the player's cell (recomputed when the
# player changes cell), so they route around crates and maze walls
# instead of grinding on them. Kinds: 0 shambler, 1 runner (fast,
# frail, from wave 3), 2 tank (slow, huge, from wave 5).
mode_horde = False
mode_sel = 0        # mode select cursor: 0 duel, 1 horde
horde_best = 0
try:
    horde_best = engine_save.load("hbest", 0)
except Exception:
    horde_best = 0
zombies = []        # [x, y, hp, kind, flash, atk_cd, slow, phase, maxhp, wob]
horde_wave = 1
horde_queue = 0     # zombies still to spawn this wave
horde_spawned = 0   # spawned so far this wave (tank pacing)
horde_kills = 0
horde_spawn_timer = 0
horde_banner = 0
horde_new_best = False
groan_timer = 120
zfield = []
zfield_cell = (-1, -1)
# kind stats: (hp mult, speed, melee dmg, sprite scale, hit radius)
ZKINDS = ((1.0, 1.15, 10, 1.0, 0.42),
          (0.55, 2.05, 7, 0.92, 0.38),
          (6.0, 0.72, 22, 1.45, 0.60))
HORDE_ALIVE_CAP = 8

def horde_wave_count(w):
    return 4 + w * 2

def horde_reset():
    global zombies, horde_wave, horde_queue, horde_spawned, horde_kills
    global horde_spawn_timer, horde_banner, horde_new_best, zfield_cell
    zombies = []
    horde_wave = 1
    horde_queue = horde_wave_count(1)
    horde_spawned = 0
    horde_kills = 0
    horde_spawn_timer = 45
    horde_banner = 90
    horde_new_best = False
    zfield_cell = (-1, -1)

def bfs_field():
    global zfield, zfield_cell
    pcx = int(player.x)
    pcy = int(player.y)
    if (pcx, pcy) == zfield_cell and len(zfield) == MAP_H:
        return
    zfield_cell = (pcx, pcy)
    zfield = [[-1] * MAP_W for _ in range(MAP_H)]
    if solid(player.x, player.y):
        return
    zfield[pcy][pcx] = 0
    queue = [(pcx, pcy)]
    head = 0
    while head < len(queue):
        cx, cy = queue[head]
        head += 1
        d = zfield[cy][cx] + 1
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < MAP_W and 0 <= ny < MAP_H \
                    and zfield[ny][nx] < 0 and MAP[ny][nx] == 0:
                zfield[ny][nx] = d
                queue.append((nx, ny))

def spawn_zombie():
    global horde_queue, horde_spawned
    # spawn at a corner spawn point well away from the player
    best = None
    best_d = -1.0
    for s in SPAWNS:
        dx = s[0] - player.x
        dy = s[1] - player.y
        d = dx * dx + dy * dy
        if d > 25 and randint(0, 1):
            best = s
            break
        if d > best_d:
            best_d = d
            best = s
    kind = 0
    if horde_wave >= 5 and horde_spawned % 7 == 6:
        kind = 2
    elif horde_wave >= 3 and randint(0, 99) < 25:
        kind = 1
    base_hp = 34 + horde_wave * 7
    hp = int(base_hp * ZKINDS[kind][0])
    zombies.append([best[0] + randint(-30, 30) / 100.0,
                    best[1] + randint(-30, 30) / 100.0,
                    hp, kind, 0, 0, 0, randint(0, 11), hp,
                    randint(-25, 25) / 100.0])
    horde_queue -= 1
    horde_spawned += 1

def hurt_zombie(z, dmg):
    global horde_kills
    if z[2] <= -9000:
        return
    z[2] -= dmg
    z[4] = 3
    if z[2] <= 0:
        z[2] = -9999
        horde_kills += 1
        sfx(2, randint(55, 80), 8)
        for _ in range(4):
            sparks.append([z[0] + randint(-4, 4) / 10.0,
                           z[1] + randint(-4, 4) / 10.0, 4])

def horde_hurt_player(dmg):
    global state, horde_best, horde_new_best
    if player.hp <= 0:
        return
    player.hp -= dmg
    player.flash = 3
    pulse_rumble(140, 3)
    sfx(1, 120, 5)
    if player.hp <= 0:
        player.hp = 0
        if horde_wave > horde_best:
            horde_best = horde_wave
            horde_new_best = True
            try:
                engine_save.save("hbest", horde_best)
            except Exception:
                pass
        jingle([(262, 10), (196, 10), (131, 18)])
        state = HORDE_OVER

def zmove(z, nx, ny):
    if nx > z[0]:
        if not solid(nx + 0.2, z[1]):
            z[0] = nx
    elif nx < z[0]:
        if not solid(nx - 0.2, z[1]):
            z[0] = nx
    if ny > z[1]:
        if not solid(z[0], ny + 0.2):
            z[1] = ny
    elif ny < z[1]:
        if not solid(z[0], ny - 0.2):
            z[1] = ny

def horde_tick(dt):
    global horde_wave, horde_queue, horde_spawned, horde_spawn_timer
    global horde_banner, groan_timer, weapon, reload_timer, burst_left
    global swap_timer
    if horde_banner > 0:
        horde_banner -= 1
    bfs_field()
    if horde_queue > 0 and len(zombies) < HORDE_ALIVE_CAP:
        horde_spawn_timer -= 1
        if horde_spawn_timer <= 0:
            horde_spawn_timer = 36
            spawn_zombie()
    groan_timer -= 1
    if groan_timer <= 0:
        groan_timer = randint(80, 200)
        if zombies:
            sfx(2, randint(65, 110), 7)
    speed_bonus = horde_wave * 0.03
    if speed_bonus > 0.5:
        speed_bonus = 0.5
    for z in zombies:
        if z[2] <= -9000:
            continue
        if z[4] > 0:
            z[4] -= 1
        if z[5] > 0:
            z[5] -= 1
        slow = 1.0
        if z[6] > 0:
            z[6] -= 1
            slow = 0.45
            if z[6] % 6 < 3:
                z[4] = 1
        dx = player.x - z[0]
        dy = player.y - z[1]
        dist = math.sqrt(dx * dx + dy * dy)
        reach = 1.2 if z[3] == 2 else 0.95
        if dist < reach and z[5] <= 0:
            if not solid((z[0] + player.x) / 2, (z[1] + player.y) / 2):
                z[5] = 32
                horde_hurt_player(ZKINDS[z[3]][2] + randint(-2, 3))
        if dist > 0.8:
            # steer downhill on the BFS field; head straight at the
            # player once sharing a cell
            tx = player.x
            ty = player.y
            cx = int(z[0])
            cy = int(z[1])
            if 0 <= cx < MAP_W and 0 <= cy < MAP_H and zfield:
                best = zfield[cy][cx]
                if best > 0:
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy),
                                   (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < MAP_W and 0 <= ny < MAP_H:
                            v = zfield[ny][nx]
                            if 0 <= v < best:
                                best = v
                                tx = nx + 0.5 + z[9]
                                ty = ny + 0.5 + z[9] * 0.7
            mx = tx - z[0]
            my = ty - z[1]
            md = math.sqrt(mx * mx + my * my)
            if md > 0.01:
                spd = (ZKINDS[z[3]][1] + speed_bonus) * slow * dt
                ox = z[0]
                oy = z[1]
                zmove(z, z[0] + mx / md * spd, z[1] + my / md * spd)
                if z[0] != ox or z[1] != oy:
                    z[7] += 1
    # separation so the horde does not stack into one sprite
    n = len(zombies)
    for i in range(n):
        zi = zombies[i]
        if zi[2] <= -9000:
            continue
        for j in range(i + 1, n):
            zj = zombies[j]
            if zj[2] <= -9000:
                continue
            dx = zj[0] - zi[0]
            dy = zj[1] - zi[1]
            d2 = dx * dx + dy * dy
            if 0 < d2 < 0.3:
                d = math.sqrt(d2)
                push = (0.55 - d) * 0.5
                zmove(zi, zi[0] - dx / d * push, zi[1] - dy / d * push)
                zmove(zj, zj[0] + dx / d * push, zj[1] + dy / d * push)
    zombies[:] = [z for z in zombies if z[2] > -9000]
    # wave clear: heal, fresh loadout roll, breather, next wave
    if horde_queue <= 0 and not zombies and player.hp > 0:
        horde_wave += 1
        horde_queue = horde_wave_count(horde_wave)
        horde_spawned = 0
        horde_spawn_timer = 80
        horde_banner = 100
        player.hp += 30
        if player.hp > 100:
            player.hp = 100
        roll_loadout()
        weapon = loadout[0]
        for i in range(len(WEAPONS)):
            ammo[i] = WEAPONS[i][9]
        reload_timer = 0
        burst_left = 0
        swap_timer = 0
        jingle([(523, 6), (659, 6), (784, 9)])

def nearest_zombie(x, y):
    best = None
    best_d = 1e9
    for z in zombies:
        if z[2] <= -9000:
            continue
        dx = z[0] - x
        dy = z[1] - y
        d = dx * dx + dy * dy
        if d < best_d:
            best_d = d
            best = z
    return best

# ---------------------------------------------------------------- link play (engine_link, WallRacerC pattern)
# Two Thumbys on a USB-C cable. Fixed 10-byte state packets at 15 Hz.
# Each player is authoritative over their OWN hp and death count:
#   - my shots are visual locally; the damage lands on the other device
#     when my muzzle flag arrives and their hitscan connects
#   - scores cross over: my score = their death count, and vice versa
# Packet: [0] kind (1 state, 2 start match), [1-2] x*64, [3-4] y*64,
# [5-6] angle*1000, [7] hp, [8] flags (bit0 firing, bit1 dead,
# bit2 crouch, bits3-5 weapon), [9] my death count
PKT = 10
link_mode = False
link_is_host = False
my_deaths = 0
remote_deaths = 0
remote_weapon = 0
rtx = 10.5
rty = 10.5
rta = math.pi
remote_muzzle_prev = False
link_send_div = 0
link_lost_timer = 0
host_start_timer = 0

def link_connected_cb():
    # mirrors the shipped WallRacerC link game: flush stale bytes on connect
    try:
        engine_link.clear_send()
        engine_link.clear_read()
    except Exception:
        pass

link_wait_frames = 0
link_got_hello = False
link_hello_timer = 0

def link_send(kind):
    buf = bytearray(PKT)
    buf[0] = kind
    xi = int(player.x * 64)
    yi = int(player.y * 64)
    ai = int((player.a % 6.28318) * 1000)
    buf[1] = (xi >> 8) & 255
    buf[2] = xi & 255
    buf[3] = (yi >> 8) & 255
    buf[4] = yi & 255
    buf[5] = (ai >> 8) & 255
    buf[6] = ai & 255
    buf[7] = max(0, min(100, player.hp))
    flags = 0
    if player.muzzle > 0:
        flags |= 1
    if player.dead > 0:
        flags |= 2
    if crouch:
        flags |= 4
    flags |= (weapon & 7) << 3
    flags |= ((weapon >> 3) & 3) << 6  # weapon ids past 7 ride bits 6-7
    buf[8] = flags
    buf[9] = my_deaths & 255
    if kind == 2:
        buf[1] = map_idx  # start packets carry the host's map choice
    if kind == 9:
        buf[1] = map_idx  # hello packets carry map + protocol version
        buf[2] = 4
    if kind == 4:
        buf[1] = state_timer & 0xFF  # host countdown value, guest adopts it
    try:
        engine_link.send(buf)
    except Exception:
        pass

def link_send_map():
    buf = bytearray(PKT)
    buf[0] = 3
    buf[1] = map_idx
    try:
        engine_link.send(buf)
    except Exception:
        pass

def remote_shoot():
    # the remote player fired: resolve their shot against me, on my device,
    # with their gun's stats (hip spread; their ADS state is not synced)
    if player.dead > 0 or bot.dead > 0:
        return
    w = WEAPONS[remote_weapon] if remote_weapon < len(WEAPONS) else WEAPONS[0]
    bot.muzzle = 4
    sfx(0, w[4], 3)
    dx = player.x - bot.x
    dy = player.y - bot.y
    dist = math.sqrt(dx * dx + dy * dy)
    for _ in range(w[6]):
        off = 0.0
        if w[7] > 0:
            off = randint(-100, 100) / 100.0 * w[7]
        if not hitscan(bot, player, bot.a + off):
            continue
        dmg = randint(w[1], w[2])
        if dist > w[12]:
            f = 1.0 - (1.0 - w[13] / 100.0) * (dist - w[12]) / (14.0 - w[12])
            dmg = int(dmg * f)
        if dmg < 1:
            dmg = 1
        hurt(player, dmg, bot)
        if player.dead > 0:
            break

pending_map = 0

def link_poll():
    # drain pending packets, apply the newest state; True if a start arrived
    global remote_deaths, remote_weapon, rtx, rty, rta, remote_muzzle_prev, pending_map
    global link_got_hello, state_timer
    started = False
    try:
        while engine_link.available() >= PKT:
            buf = bytearray(PKT)
            engine_link.read_into(buf, PKT)
            if buf[0] == 2:
                pending_map = buf[1]
                started = True
            elif buf[0] == 3:
                pending_map = buf[1]
            elif buf[0] == 9:
                pending_map = buf[1]
                link_got_hello = True
            elif buf[0] == 4:
                # host countdown sync: the guest adopts the host's timer
                # so both matches start on the same frame (feedback note)
                if state == COUNTDOWN and not link_is_host:
                    state_timer = buf[1]
            elif buf[0] == 1:
                rtx = ((buf[1] << 8) | buf[2]) / 64.0
                rty = ((buf[3] << 8) | buf[4]) / 64.0
                rta = ((buf[5] << 8) | buf[6]) / 1000.0
                bot.hp = buf[7]
                flags = buf[8]
                remote_deaths = buf[9]
                remote_weapon = ((flags >> 3) & 7) | ((flags >> 6) << 3)
                bot.dead = 2 if (flags & 2) else 0
                firing = (flags & 1) != 0
                if firing and not remote_muzzle_prev:
                    remote_shoot()
                remote_muzzle_prev = firing
    except Exception:
        pass
    return started

def link_play_tick():
    global link_send_div, link_lost_timer
    bot.x += (rtx - bot.x) * 0.5
    bot.y += (rty - bot.y) * 0.5
    bot.a = rta
    link_send_div += 1
    if link_send_div >= 2:
        link_send_div = 0
        link_send(1)
    link_poll()
    player.score = remote_deaths
    bot.score = my_deaths
    if engine_link.connected():
        link_lost_timer = 0
    else:
        link_lost_timer += 1
        if link_lost_timer > 90:
            to_title()

def link_begin_match():
    global state, state_timer
    engine.fps_limit(30)
    if not link_is_host:
        select_map(pending_map)
    roll_loadout()  # each side rolls its own primary/secondary
    reset_match()
    state = COUNTDOWN
    state_timer = 90
    jingle([(660, 6), (880, 6)])

# ---------------------------------------------------------------- rendering
def render_world():
    global bot_phase, last_bx, last_by
    # TRAINYARD's unique thing: a whiteout gust rolls through every
    # ~24 s for ~3 s and the world fades much closer in
    sd = SHADE_DISTS
    if SNOW_ON and (tick_count % 720) > 620:
        sd = (1.2, 2.4, 3.8)
    for i in range(RAYS):
        ra = player.a - FOV_CUR / 2 + FOV_CUR * i / RAYS
        dist, side, cell = cast_ray(player.x, player.y, ra)
        dist *= math.cos(ra - player.a)
        if dist < 0.05:
            dist = 0.05
        zbuf[i] = dist
        h = int(96 / dist)
        if h > 128:
            h = 128
        top = (128 - h) // 2 + VIEW_SHIFT
        shade = 0 if dist < sd[0] else 1 if dist < sd[1] else 2 if dist < sd[2] else 3
        if cell == 2:
            col = CRATE[shade]
            draw_column(i * 2, top, h, col, CEIL_RAW, FLOOR_RAW, FLOOR_DARK_RAW, 1)
        elif cell == 3:
            col = BARREL[shade]
            draw_column(i * 2, top, h, col, CEIL_RAW, FLOOR_RAW, FLOOR_DARK_RAW, 2)
        else:
            col = (WALL_A if side == 0 else WALL_B)[shade]
            draw_column(i * 2, top, h, col, CEIL_RAW, FLOOR_RAW, FLOOR_DARK_RAW, 0)

    if mode_horde:
        # zombies, far to near so nearer ones overlap correctly
        vis = []
        for z in zombies:
            dx = z[0] - player.x
            dy = z[1] - player.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist <= 0.3:
                continue
            ang = math.atan2(dy, dx)
            diff = (ang - player.a + math.pi) % (2 * math.pi) - math.pi
            if abs(diff) < FOV_CUR / 2 + 0.3:
                vis.append((dist, diff, z))
        vis.sort(key=lambda t: -t[0])
        for dist, diff, z in vis:
            screen_x = int((0.5 + diff / FOV_CUR) * 128)
            size = int(74 / dist * ZKINDS[z[3]][3])
            if size > 110:
                size = 110
            if size < 12:
                size = 12
            dcorr = dist * math.cos(diff)
            bob = (z[7] // 3) % 2
            base_y = 64 + int(48 / dcorr) + VIEW_SHIFT - bob * (2 if size >= 24 else 1 if size >= 8 else 0)
            if base_y > 126:
                base_y = 126
            cols, shade = ZOMBIE_PALS[z[3]]
            x0, y0, w, h = draw_sprite(screen_x, base_y, size,
                                       z[4] > 0, dcorr, ZSPRITE, cols, shade)
            if z[2] < z[8] and size >= 20:
                # damage bar over a hurt zombie
                bw = w // 2
                fill_rect(screen_x - bw // 2, y0 - 5, bw, 3, BLACK)
                fw = bw * z[2] // z[8]
                if fw > 0:
                    fill_rect(screen_x - bw // 2, y0 - 5, fw, 3, HP_GOOD)
    elif bot.dead <= 0:
        dx = bot.x - player.x
        dy = bot.y - player.y
        dist = math.sqrt(dx * dx + dy * dy)
        ang = math.atan2(dy, dx)
        diff = (ang - player.a + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) < FOV_CUR / 2 + 0.3 and dist > 0.3:
            screen_x = int((0.5 + diff / FOV_CUR) * 128)
            # bigger scale and a floor on size, so the opponent stays
            # readable at range (feedback round 5)
            size = int(74 / dist)
            if size > 96:
                size = 96
            if size < 12:
                size = 12
            if size >= 3:
                dcorr = dist * math.cos(diff)
                # walk bob: the sprite steps as the opponent moves
                if bot.x != last_bx or bot.y != last_by:
                    bot_phase += 1
                    last_bx = bot.x
                    last_by = bot.y
                bob = (bot_phase // 3) % 2
                # feet on the floor line for this distance (the wall
                # base), not a fixed height: the old fixed 88 left the
                # character floating at close range (feedback round 5)
                base_y = 64 + int(48 / dcorr) + VIEW_SHIFT - bob * (2 if size >= 24 else 1 if size >= 8 else 0)
                if base_y > 126:
                    base_y = 126
                x0, y0, w, h = draw_sprite(screen_x, base_y, size,
                                           bot.flash > 0, dcorr)
                if bot.muzzle > 0:
                    fill_rect(screen_x + w // 4, y0 + h * 3 // 5, 4, 4, YELLOW)

    # projectiles and impact sparks, drawn as small bright dots that
    # sink slightly the further they have travelled (the drop)
    for s in shots:
        dx = s[0] - player.x
        dy = s[1] - player.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 0.2 or dist > 16:
            continue
        ang = math.atan2(dy, dx)
        diff = (ang - player.a + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) < FOV_CUR / 2 + 0.2:
            screen_x = int((0.5 + diff / FOV_CUR) * 128)
            r = screen_x // 2
            if r < 0:
                r = 0
            elif r > RAYS - 1:
                r = RAYS - 1
            if dist * math.cos(diff) < zbuf[r]:
                drop = int(s[10] * s[10] * 0.12)
                cy = 63 + VIEW_SHIFT + drop
                if s[12] == 1:
                    # TORCH flames: a flickering blob that grows as it
                    # travels (feedback round 4)
                    bs = 3 + int(s[10] * 1.4)
                    if bs > 8:
                        bs = 8
                    if dist > 6:
                        bs = bs * 2 // 3
                    jit = (tick_count + int(s[0] * 13)) % 3 - 1
                    fill_rect(screen_x - bs // 2, cy - bs // 2 + jit, bs, bs, c565(220, 70, 20))
                    bs2 = bs * 2 // 3
                    fill_rect(screen_x - bs2 // 2, cy - bs2 // 2 - jit, bs2, bs2, c565(255, 120, 30))
                    bs3 = bs // 3
                    if bs3 < 1:
                        bs3 = 1
                    fill_rect(screen_x - bs3 // 2, cy - bs3 // 2, bs3, bs3, c565(255, 205, 70))
                elif s[12] == 2 or s[12] == 5:
                    fill_rect(screen_x - 2, cy - 2, 4, 4, s[9])
                    fill_rect(screen_x - 1, cy - 1, 2, 2, WHITE)
                else:
                    sz = 3 if dist < 4 else 2
                    fill_rect(screen_x - 1, cy, sz, sz, s[9])
    for spk in sparks:
        dx = spk[0] - player.x
        dy = spk[1] - player.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 0.2 or dist > 16:
            continue
        ang = math.atan2(dy, dx)
        diff = (ang - player.a + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) < FOV_CUR / 2 + 0.2:
            screen_x = int((0.5 + diff / FOV_CUR) * 128)
            r = screen_x // 2
            if r < 0:
                r = 0
            elif r > RAYS - 1:
                r = RAYS - 1
            if dist * math.cos(diff) < zbuf[r]:
                fill_rect(screen_x - 2, 62 + VIEW_SHIFT, 4, 4, c565(255, 170, 60))
    for bm in booms:
        dx = bm[0] - player.x
        dy = bm[1] - player.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 0.2 or dist > 16:
            continue
        ang = math.atan2(dy, dx)
        diff = (ang - player.a + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) < FOV_CUR / 2 + 0.2:
            screen_x = int((0.5 + diff / FOV_CUR) * 128)
            r = screen_x // 2
            if r < 0:
                r = 0
            elif r > RAYS - 1:
                r = RAYS - 1
            if dist * math.cos(diff) < zbuf[r]:
                # layered blast: dark red outer, orange mid, white-hot
                # core early on (feedback round 4: easier to see)
                rad = (9 - bm[2]) * 3
                if rad < 4:
                    rad = 4
                if dist > 6:
                    rad = rad * 2 // 3
                fill_rect(screen_x - rad, 64 + VIEW_SHIFT - rad, rad * 2, rad * 2, c565(190, 60, 20))
                rad2 = rad * 2 // 3
                fill_rect(screen_x - rad2, 64 + VIEW_SHIFT - rad2, rad2 * 2, rad2 * 2, c565(255, 150, 50))
                rad3 = rad // 3
                fill_rect(screen_x - rad3, 64 + VIEW_SHIFT - rad3, rad3 * 2, rad3 * 2,
                          WHITE if bm[2] > 5 else c565(255, 210, 90))

    pk = PICKUPS.get(map_idx)
    if pk is not None and pickup_active:
        dx = pk[1] - player.x
        dy = pk[2] - player.y
        dist = math.sqrt(dx * dx + dy * dy)
        ang = math.atan2(dy, dx)
        diff = (ang - player.a + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) < FOV_CUR / 2 + 0.3 and dist > 0.4:
            screen_x = int((0.5 + diff / FOV_CUR) * 128)
            size = int(34 / dist)
            if size > 30:
                size = 30
            if size >= 4:
                dcorr = dist * math.cos(diff)
                bob = 1 if (tick_count // 10) % 2 == 0 else -1
                top = 88 + VIEW_SHIFT - size + bob
                if pk[0] == "HP":
                    body = WHITE
                elif pk[0] == "AMMO":
                    body = c565(230, 130, 30)
                else:
                    body = c565(40, 220, 230)
                for sx in range(screen_x - size // 2, screen_x + size // 2):
                    r = sx // 2
                    if r < 0:
                        r = 0
                    elif r > RAYS - 1:
                        r = RAYS - 1
                    if dcorr >= zbuf[r]:
                        continue
                    fill_rect(sx, top, 1, size, body)
                # symbol on the box face
                cy = top + size // 2
                if pk[0] == "HP":
                    fill_rect(screen_x - 1, cy - size // 4, 3, size // 2, RED)
                    fill_rect(screen_x - size // 4, cy - 1, size // 2, 3, RED)
                elif pk[0] == "AMMO":
                    fill_rect(screen_x - size // 4, cy - 1, size // 2, 3, YELLOW)
                else:
                    fill_rect(screen_x - size // 4, top + 2, size // 2, 3, WHITE)

    if SNOW_ON:
        # blizzard: falling snow over the 3D view, drifts sideways slightly
        for i in range(36):
            snow_y[i] += snow_s[i]
            if snow_y[i] > 127:
                snow_y[i] = 0
                snow_x[i] = randint(0, 127)
            if i % 3 == 0:
                snow_x[i] += 1
                if snow_x[i] > 127:
                    snow_x[i] = 0
            fill_rect(snow_x[i], snow_y[i], 2, 2, WHITE)

def dash_line(x0, y0, x1, y1, col, thick=1):
    steps = 8
    for i in range(steps + 1):
        x = x0 + (x1 - x0) * i // steps
        y = y0 + (y1 - y0) * i // steps
        fill_rect(x, y, thick, thick, col)

def draw_tracer():
    # cosmetic bullet streaks, styled per gun (feedback note: bullets
    # should look different per gun - shotgun fans out, sniper is a
    # long fast streak, pulse is a short energy dash)
    global tracer_t
    if tracer_t <= 0:
        return
    tracer_t -= 1
    w = tracer_w
    if w == 5:        # SNIPER: long white streak past the crosshair
        dash_line(64, 88, 64, 34, WHITE, 2)
    elif w == 4 or w == 15:      # REM 870 / SAWED-OFF: fanned pellet streaks
        for ex in (40, 52, 64, 76, 88):
            dash_line(64, 88, ex, 52, c565(255, 160, 60))
    elif w == 3 or w == 16:      # DMR / SHOCK: pale streak to centre
        dash_line(64, 88, 64, 56, c565(200, 220, 255))
    elif w == 0:      # PULSE: short teal energy dash
        dash_line(64, 86, 64, 60, TEAL)
    else:             # SMG / AR: yellow tracer
        dash_line(64, 88, 64, 54, YELLOW)

def render_gun_and_hud():
    draw_tracer()
    if grapple_on:
        # the grapple cable, running from the gun up to the hook point
        dash_line(74, 94, 64, 62, GREY)
        fill_rect(62, 59, 5, 5, c565(180, 180, 190))
    # gun view model: raised when aiming, dipped while swapping /
    # crouching / reloading; silhouette varies per gun (GUN_VIEW)
    gy = 0
    if ads:
        gy = -24
    if crouch:
        gy += 8
    if swap_timer > 0:
        gy += 5
    # per-gun reload animation (note round 3): the gun dips on a curve
    # and each action type moves - magazines drop, bolts cycle, pumps
    # slide, the 1887's lever swings
    reload_phase = -1.0
    mag_drop = 0
    bolt_slide = 0
    pump_slide = 0
    lever_swing = 0
    if reload_timer > 0:
        reload_phase = 1.0 - reload_timer / WEAPONS[weapon][10]
        _rs = math.sin(3.14159 * reload_phase)
        # the gun stays ON screen (feedback round 5: no ducking out of
        # the bottom); the animation lives in the moving parts
        gy -= int(3 * _rs)
        mag_drop = int(16 * _rs)
        bolt_slide = int(10 * _rs)
        pump_slide = int(9 * _rs)
        lever_swing = int(8 * _rs)
    gbody, gaccent, gbw, gtall, gstyle = GUN_VIEW[weapon]
    if gun_tint[weapon]:
        gaccent = TINT_COLS[gun_tint[weapon]]
    bx = 64 - gbw // 2
    gdark = (gbody >> 1) & 0x7BEF
    fill_rect(bx, 106 + gy, gbw, 22, gbody)
    fill_rect(bx, 106 + gy, gbw, 2, gaccent)          # top highlight
    fill_rect(bx, 117 + gy, gbw, 11, gdark)           # two-tone lower body
    fill_rect(bx, 124 + gy, gbw, 4, BLACK)            # shaded underside
    fill_rect(bx + gbw - 9, 120 + gy, 7, 8, BLACK)    # grip
    if gstyle in (0, 3, 5):
        fill_rect(bx + gbw - 12, 109 + gy, 5, 4, BLACK)   # ejection port
    fill_rect(bx + 4, 98 - gtall + gy, gbw - 8, 10 + gtall, gbody)
    fill_rect(bx + 4, 98 - gtall + gy, gbw - 8, 2, gaccent)
    if reload_phase >= 0 and gstyle == 1:
        fill_rect(74 + bolt_slide, 100 - gtall + gy, 6, 4, gaccent)  # bolt
    if reload_phase >= 0 and (gstyle == 0 or gstyle == 3):
        fill_rect(58, 121 + gy + mag_drop, 12, 7, GREY_D)           # mag out
    elif gstyle == 0 or gstyle == 3:
        fill_rect(60, 124 + gy, 8, 4, GREY_D)                       # mag in
    if gstyle == 1:      # scope: dark tube with a glinting lens
        fill_rect(59, 92 - gtall + gy, 10, 7, BLACK)
        fill_rect(61, 94 - gtall + gy, 6, 3, gaccent)
    elif gstyle == 2:    # shotgun: bead sight + pump grip (slides on reload)
        fill_rect(63, 94 - gtall + gy, 2, 6, gaccent)
        fill_rect(bx + 2 + pump_slide, 101 + gy, gbw - 4, 5, gaccent)
    elif gstyle == 4:    # 1887: bead sight + lever loop (swings on reload)
        fill_rect(63, 94 - gtall + gy, 2, 6, gaccent)
        fill_rect(bx + 5, 113 + gy + lever_swing, gbw - 10, 2, gaccent)
        fill_rect(bx + 5, 113 + gy + lever_swing, 2, 6, gaccent)
        fill_rect(bx + gbw - 7, 113 + gy + lever_swing, 2, 6, gaccent)
        fill_rect(bx + 5, 117 + gy + lever_swing, gbw - 10, 2, gaccent)
    elif gstyle == 3:    # SMG: carry handle
        fill_rect(54, 96 - gtall + gy, 20, 4, gbody)
    elif gstyle == 5:    # REVOLVER: cylinder + hammer
        fill_rect(59, 100 + gy, 11, 9, GREY_D)
        fill_rect(61, 102 + gy, 3, 3, gaccent)
        fill_rect(66, 102 + gy, 3, 3, gaccent)
        fill_rect(61, 106 + gy, 3, 2, gaccent)
        fill_rect(70, 96 - gtall + gy, 3, 6, GREY_D)
    elif gstyle == 6:    # SAWED-OFF: twin barrels side by side
        fill_rect(bx + 4, 97 + gy, gbw // 2 - 5, 7, GREY_D)
        fill_rect(bx + gbw // 2 + 1, 97 + gy, gbw // 2 - 5, 7, GREY_D)
        fill_rect(63, 92 - gtall + gy, 2, 6, gaccent)
    elif gstyle == 7:    # SHOCK: three coil rings around the barrel
        for cxo in (6, 12, 18):
            fill_rect(bx + cxo, 96 - gtall + gy, 3, 12 + gtall, gaccent)
        fill_rect(61, 92 - gtall + gy, 6, 3, gaccent)
    else:                # iron post sight
        fill_rect(62, 90 - gtall + gy, 4, 10, GREY)
    # spent brass, arcing out and falling (feedback round 4)
    if shells:
        nshells = []
        for sh in shells:
            sh[0] += sh[2]
            sh[1] += sh[3]
            sh[3] += 0.55
            if sh[1] < 126:
                nshells.append(sh)
                fill_rect(int(sh[0]), int(sh[1]), 3, 2, c565(216, 178, 60))
        shells[:] = nshells
    if player.muzzle > 0:
        fill_rect(59, 76 - gtall + gy, 10, 14, YELLOW)
    # aiming: each gun gets its own sight picture (feedback note) -
    # scopes for the SNIPER and DMR, a bead ring for the 870, iron
    # sights for the rest; hip fire keeps the plain crosshair
    if ads and gstyle == 1:
        # scope: blacked-out edges, round window, fine cross lines
        fill_rect(0, 0, 128, 18, BLACK)
        fill_rect(0, 110, 128, 18, BLACK)
        fill_rect(0, 0, 18, 128, BLACK)
        fill_rect(110, 0, 18, 128, BLACK)
        fill_rect(18, 18, 10, 10, BLACK)
        fill_rect(100, 18, 10, 10, BLACK)
        fill_rect(18, 100, 10, 10, BLACK)
        fill_rect(100, 100, 10, 10, BLACK)
        fill_rect(63, 20, 1, 88, BLACK)
        fill_rect(20, 63, 88, 1, BLACK)
        fill_rect(44, 63, 2, 2, BLACK)
        fill_rect(82, 63, 2, 2, BLACK)
        fill_rect(63, 44, 2, 2, BLACK)
        fill_rect(63, 82, 2, 2, BLACK)
        # reticle ring and range ticks under the centre
        fill_rect(52, 40, 24, 1, BLACK)
        fill_rect(52, 87, 24, 1, BLACK)
        fill_rect(40, 52, 1, 24, BLACK)
        fill_rect(87, 52, 1, 24, BLACK)
        fill_rect(60, 74, 8, 1, BLACK)
        fill_rect(61, 84, 6, 1, BLACK)
        fill_rect(62, 62, 3, 3, RED)
    elif ads and gstyle == 2:
        # shotgun bead: double ring + centre bead
        fill_rect(56, 50, 16, 2, GREY)
        fill_rect(56, 76, 16, 2, GREY)
        fill_rect(56, 50, 2, 28, GREY)
        fill_rect(70, 50, 2, 28, GREY)
        fill_rect(59, 55, 10, 1, GREY)
        fill_rect(59, 72, 10, 1, GREY)
        fill_rect(59, 55, 1, 18, GREY)
        fill_rect(68, 55, 1, 18, GREY)
        fill_rect(63, 63, 2, 2, YELLOW)
    elif ads:
        # iron sights: rear aperture bar with two posts and a notch,
        # front post with a fibre tip sitting in the notch
        fill_rect(44, 68, 40, 3, BLACK)
        fill_rect(44, 56, 5, 15, BLACK)
        fill_rect(79, 56, 5, 15, BLACK)
        fill_rect(63, 52, 2, 14, BLACK)
        fill_rect(63, 52, 2, 3, YELLOW)
        fill_rect(62, 62, 4, 4, WHITE)
    else:
        # hip crosshair, style picked in settings
        if set_cross == 1:
            fill_rect(62, 62, 4, 4, WHITE)
            fill_rect(63, 56, 2, 3, WHITE)
            fill_rect(63, 69, 2, 3, WHITE)
            fill_rect(56, 63, 3, 2, WHITE)
            fill_rect(69, 63, 3, 2, WHITE)
        elif set_cross == 2:
            fill_rect(56, 56, 6, 2, WHITE)
            fill_rect(56, 56, 2, 6, WHITE)
            fill_rect(66, 56, 6, 2, WHITE)
            fill_rect(70, 56, 2, 6, WHITE)
            fill_rect(56, 70, 6, 2, WHITE)
            fill_rect(56, 66, 2, 6, WHITE)
            fill_rect(66, 70, 6, 2, WHITE)
            fill_rect(70, 66, 2, 6, WHITE)
            fill_rect(63, 63, 2, 2, WHITE)
        else:
            # plain cross with a dark outline, blooms while firing
            gap = 3 if player.muzzle > 0 else 0
            fill_rect(63, 55 - gap, 2, 8, BLACK)
            fill_rect(63, 65 + gap, 2, 8, BLACK)
            fill_rect(55 - gap, 63, 8, 2, BLACK)
            fill_rect(65 + gap, 63, 8, 2, BLACK)
            fill_rect(63, 56 - gap, 2, 6, WHITE)
            fill_rect(63, 66 + gap, 2, 6, WHITE)
            fill_rect(56 - gap, 63, 6, 2, WHITE)
            fill_rect(66 + gap, 63, 6, 2, WHITE)
    # hit flash: red screen edges (NOT the gun - that confusion was a v0.1 bug)
    if player.flash > 0:
        fill_rect(0, 0, 128, 3, RED)
        fill_rect(0, 125, 128, 3, RED)
        fill_rect(0, 0, 3, 128, RED)
        fill_rect(125, 0, 3, 128, RED)
    # HP bars: framed and segmented, the colour drops with health and
    # low health pulses (feedback note: make the health bars look cooler)
    # horde mode has no single foe: the right bar becomes wave progress
    if mode_horde:
        total = horde_wave_count(horde_wave)
        left = len(zombies) + horde_queue
        foe_hp = 100 * left // total if total else 0
        bars = ((4, player.hp), (82, foe_hp))
    else:
        bars = ((4, player.hp), (82, bot.hp))
    for (bx0, hpv) in bars:
        fill_rect(bx0, 119, 44, 7, BLACK)
        fill_rect(bx0, 119, 44, 1, GREY)
        fill_rect(bx0, 125, 44, 1, GREY)
        fill_rect(bx0, 119, 1, 7, GREY)
        fill_rect(bx0 + 43, 119, 1, 7, GREY)
        bw = 42 * hpv // 100
        if bw < 0:
            bw = 0
        if hpv > 50:
            bcol = HP_GOOD
        elif hpv > 25:
            bcol = YELLOW
        elif (tick_count // 8) % 2 == 0:
            bcol = HP_BAD
        else:
            bcol = c565(90, 20, 20)
        if bw > 0:
            fill_rect(bx0 + 1, 120, bw, 5, bcol)
        for seg in range(1, 4):
            fill_rect(bx0 + seg * 11, 120, 1, 5, BLACK)
    draw_text("YOU", 4, 112, 1, GREY)
    draw_text("HORDE" if mode_horde else "FOE", 82, 112, 1, GREY)
    if mode_horde:
        draw_text_centered("WAVE " + str(horde_wave), 4, 1, YELLOW)
        draw_text_centered("LEFT " + str(len(zombies) + horde_queue)
                           + "  KILLS " + str(horde_kills), 22, 1, TEAL)
    else:
        # score as text
        draw_text(str(player.score), 52, 4, 1, YELLOW)
        draw_text("-", 60, 4, 1, WHITE)
        draw_text(str(bot.score), 68, 4, 1, TEAL)
    # current weapon, bottom centre
    draw_text_centered(WEAPONS[weapon][0], 112, 1, GREY)
    # magazine, bottom right: red when empty, yellow when low
    mag = WEAPONS[weapon][9]
    atext = str(ammo[weapon]) + "/" + str(mag)
    acol = WHITE
    if ammo[weapon] <= 0:
        acol = RED
    elif ammo[weapon] <= mag // 4:
        acol = YELLOW
    draw_text(atext, 124 - text_w(atext, 1), 112, 1, acol)
    if reload_timer > 0 and (reload_timer // 4) % 2 == 0:
        draw_text_centered("RELOAD", 14, 1, YELLOW)

# ---------------------------------------------------------------- game flow
TITLE = 0
COUNTDOWN = 1
PLAY = 2
PAUSE = 3
WIN = 4
LINK_WAIT = 5
MAP_SELECT = 6
SETTINGS = 7
ARMORY = 8
LOADOUT = 9
MODE_SELECT = 10
HORDE_OVER = 11
state = TITLE
state_timer = 0
win_recorded = False

def reset_match():
    global win_recorded, weapon, swap_timer, crouch, ads, sprint, jump_t, a_hold, b_hold
    global shots, sparks, booms, burst_left
    global FOV_CUR, VIEW_SHIFT, reload_timer, trig_wait, my_deaths, remote_deaths
    global grapple_on, grapple_cd, pickup_active, pickup_timer, boost_timer, last_count
    player.respawn(1.5, 1.5, 0.0)
    bot.respawn(10.5, 10.5, math.pi)
    if link_mode and not link_is_host:
        # guest spawns in the far corner so the two players do not overlap
        player.respawn(10.5, 10.5, math.pi)
        bot.respawn(1.5, 1.5, 0.0)
    my_deaths = 0
    remote_deaths = 0
    player.score = 0
    bot.score = 0
    player.cool = 0
    bot.cool = 0
    win_recorded = False
    weapon = loadout[0]
    shots = []
    sparks = []
    booms = []
    burst_left = 0
    swap_timer = 0
    reload_timer = 0
    trig_wait = False
    for i in range(len(WEAPONS)):
        ammo[i] = WEAPONS[i][9]
    crouch = False
    ads = False
    sprint = False
    jump_t = 0
    a_hold = 0
    b_hold = 0
    FOV_CUR = FOV
    VIEW_SHIFT = 0
    grapple_on = False
    grapple_cd = 0
    pickup_active = True
    pickup_timer = 0
    boost_timer = 0
    last_count = 0
    if mode_horde:
        bot.dead = 9999
        bot.hp = 0
        # centre spawn: room to kite in every direction (the corner
        # spawn traps the player against two walls)
        player.respawn(MAP_W / 2 + 0.5, MAP_H / 2 + 0.5, -1.57)
        horde_reset()

def to_title():
    global state, crouch, ads, sprint, jump_t, FOV_CUR, VIEW_SHIFT, link_mode
    global mode_horde, zombies
    mode_horde = False
    zombies = []
    if link_mode:
        try:
            engine_link.stop()
        except Exception:
            pass
        link_mode = False
        engine.fps_limit(30)
    state = TITLE
    crouch = False
    ads = False
    sprint = False
    jump_t = 0
    FOV_CUR = FOV
    VIEW_SHIFT = 0
    # attract viewpoint sits on spawn points so it is valid on every map
    player.x = 1.5
    player.y = 1.5
    player.a = 0.0
    player.hp = 100
    player.dead = 0
    bot.x = 10.5
    bot.y = 10.5
    bot.a = math.pi
    bot.hp = 100
    bot.dead = 0
    audio_stop_all()

init_audio()
engine.fps_limit(30)

running = True
try:
    while running:
        if engine.tick():
            dt = engine.dt()
            if dt <= 0 or dt > 0.1:
                dt = 0.033
            audio_tick()
            tick_count += 1
            if rumble_timer > 0:
                rumble_timer -= 1
                if rumble_timer <= 0:
                    engine_io.rumble(0)

            # decay flashes / cooldowns in every state
            for act in (player, bot):
                if act.flash > 0:
                    act.flash -= 1
                if act.muzzle > 0:
                    act.muzzle -= 1
                if act.cool > 0:
                    act.cool -= 1

            if state == TITLE:
                player.a += dt * 0.25  # slow attract pan
                render_world()
                panel(14, 40)
                draw_text_centered("AERO", 19, 3, YELLOW)
                draw_text_centered("FPS SHOOTER", 40, 1, TEAL)
                panel(60, 52)
                draw_text_centered("A PLAY", 64, 1, WHITE)
                draw_text_centered("B LINK PLAY", 73, 1, TEAL)
                draw_text_centered("LB ARMORY", 82, 1, YELLOW)
                draw_text_centered("RB SETTINGS", 91, 1, WHITE)
                draw_text_centered("MENU EXIT", 100, 1, GREY)
                rec = "WINS " + str(wins) + " - " + str(losses)
                if horde_best > 0:
                    rec += "  BEST WAVE " + str(horde_best)
                draw_text_centered(rec, 118, 1, GREY)
                if engine_io.A.is_just_pressed:
                    link_mode = False
                    state = MODE_SELECT
                elif engine_io.LB.is_just_pressed:
                    state = ARMORY
                elif engine_io.RB.is_just_pressed:
                    state = SETTINGS
                elif engine_io.B.is_just_pressed:
                    link_mode = True
                    mode_horde = False
                    link_is_host = False
                    host_start_timer = 0
                    link_wait_frames = 0
                    link_got_hello = False
                    link_hello_timer = 0
                    try:
                        engine_link.set_connected_cb(link_connected_cb)
                        engine_link.start()
                        engine_link.clear_send()
                        engine_link.clear_read()
                    except Exception:
                        pass
                    engine.fps_limit(10)  # WallRacer negotiates at 10 fps
                    state = LINK_WAIT
                elif engine_io.MENU.is_just_pressed:
                    running = False

            elif state == MODE_SELECT:
                render_world()
                panel(24, 76)
                draw_text_centered("SELECT MODE", 30, 2, YELLOW)
                modes = (("VS BOT", "FIRST TO " + str(WIN_SCORE)),
                         ("ZOMBIE HORDE", "SURVIVE THE WAVES"))
                for i in range(2):
                    y = 56 + i * 20
                    if i == mode_sel:
                        draw_text(">", 12, y, 1, YELLOW)
                    draw_text(modes[i][0], 22, y, 1,
                              YELLOW if i == mode_sel else WHITE)
                    draw_text(modes[i][1], 22, y + 8, 1, GREY)
                if horde_best > 0:
                    draw_text_centered("BEST WAVE " + str(horde_best), 104, 1, TEAL)
                draw_text_centered("A PICK  B BACK", 114, 1, GREY)
                if engine_io.UP.is_just_pressed or engine_io.DOWN.is_just_pressed:
                    mode_sel = 1 - mode_sel
                    sfx(1, 500, 2)
                elif engine_io.A.is_just_pressed:
                    mode_horde = mode_sel == 1
                    state = MAP_SELECT
                    sfx(1, 660, 3)
                elif engine_io.B.is_just_pressed or engine_io.MENU.is_just_pressed:
                    state = TITLE

            elif state == MAP_SELECT:
                render_world()
                panel(4, 20)
                draw_text_centered("SELECT MAP", 8, 2, YELLOW)
                draw_map_preview(28)
                panel(98, 26)
                draw_text_centered(MAP_DEFS[map_idx][0], 101, 1, WHITE)
                draw_text_centered("A START B BACK", 111, 1, GREY)
                if engine_io.LEFT.is_just_pressed:
                    select_map(map_idx - 1)
                    sfx(1, 500, 2)
                elif engine_io.RIGHT.is_just_pressed:
                    select_map(map_idx + 1)
                    sfx(1, 500, 2)
                elif engine_io.A.is_just_pressed:
                    roll_loadout()
                    loadout_roll = 50
                    state = LOADOUT
                elif engine_io.B.is_just_pressed:
                    state = MODE_SELECT
                elif engine_io.MENU.is_just_pressed:
                    state = TITLE

            elif state == LOADOUT:
                render_world()
                panel(18, 74)
                draw_text_centered("LOADOUT", 24, 2, YELLOW)
                if loadout_roll > 0:
                    loadout_roll -= 1
                    if loadout_roll % 4 == 0:
                        disp_p = PRIMARY_IDS[randint(0, len(PRIMARY_IDS) - 1)]
                        disp_s = SECONDARY_IDS[randint(0, len(SECONDARY_IDS) - 1)]
                    draw_text_centered("ROLLING", 44, 1, GREY)
                    draw_text_centered(WEAPONS[disp_p][0], 56, 1, WHITE)
                    draw_text_centered(WEAPONS[disp_s][0], 66, 1, TEAL)
                    if loadout_roll == 0:
                        sfx(1, 880, 4)
                else:
                    draw_text_centered("PRIMARY", 42, 1, GREY)
                    draw_text_centered(WEAPONS[loadout[0]][0], 50, 2, WHITE)
                    draw_text_centered("SECONDARY", 68, 1, GREY)
                    draw_text_centered(WEAPONS[loadout[1]][0], 76, 1, TEAL)
                    draw_text_centered("A FIGHT  B BACK", 86, 1, GREY)
                    if engine_io.A.is_just_pressed:
                        reset_match()
                        state = COUNTDOWN
                        state_timer = 90
                        jingle([(660, 6), (880, 6)])
                    elif engine_io.B.is_just_pressed or engine_io.MENU.is_just_pressed:
                        state = TITLE

            elif state == ARMORY:
                render_world()
                panel(6, 118)
                draw_text_centered("ARMORY", 9, 2, YELLOW)
                agun = ARMORY_ORDER[armory_idx]
                aw = WEAPONS[agun]
                draw_text_centered(aw[0], 26, 2, WHITE)
                if agun in PRIMARY_IDS:
                    draw_text("PRIMARY", 126 - text_w("PRIMARY", 1), 12, 1, TEAL)
                else:
                    draw_text("SECONDARY", 126 - text_w("SECONDARY", 1), 12, 1, YELLOW)
                abody, aaccent, abw, atall, astyle = GUN_VIEW[agun]
                if gun_tint[agun]:
                    aaccent = TINT_COLS[gun_tint[agun]]
                fill_rect(34, 58, 60, 14, abody)
                fill_rect(44, 50 - atall, 40, 10 + atall, abody)
                fill_rect(34, 58, 60, 2, aaccent)
                if astyle == 1:
                    fill_rect(59, 44 - atall, 10, 7, BLACK)
                    fill_rect(61, 46 - atall, 6, 3, aaccent)
                elif astyle == 2 or astyle == 4:
                    fill_rect(63, 46 - atall, 2, 6, aaccent)
                elif astyle == 3:
                    fill_rect(54, 48 - atall, 20, 4, abody)
                elif astyle == 5:
                    fill_rect(59, 56, 11, 9, GREY_D)
                    fill_rect(61, 58, 3, 3, aaccent)
                    fill_rect(66, 58, 3, 3, aaccent)
                elif astyle == 6:
                    fill_rect(38, 52, 24, 6, GREY_D)
                    fill_rect(66, 52, 24, 6, GREY_D)
                elif astyle == 7:
                    for cxo in (42, 54, 66):
                        fill_rect(cxo, 46, 4, 16, aaccent)
                else:
                    fill_rect(62, 42 - atall, 4, 10, GREY)
                dmg = "DMG " + str(aw[1]) + "-" + str(aw[2])
                if aw[6] > 1:
                    dmg += " X" + str(aw[6])
                draw_text_centered(dmg, 80, 1, WHITE)
                draw_text_centered("MAG " + str(aw[9]) + "  RELOAD " + "%.1f" % (aw[10] / 30.0) + "S", 90, 1, WHITE)
                draw_text_centered(("AUTO" if aw[11] else "SEMI") + "  SPEED " + str(aw[16]) + "%", 100, 1, WHITE)
                draw_text_centered("FINISH " + TINT_NAMES[gun_tint[agun]], 110, 1, aaccent if gun_tint[agun] else GREY)
                draw_text_centered("LEFT RIGHT GUN  A FINISH", 118, 1, GREY)
                if engine_io.LEFT.is_just_pressed:
                    armory_idx = (armory_idx - 1) % len(ARMORY_ORDER)
                    sfx(1, 500, 2)
                elif engine_io.RIGHT.is_just_pressed:
                    armory_idx = (armory_idx + 1) % len(ARMORY_ORDER)
                    sfx(1, 500, 2)
                elif engine_io.A.is_just_pressed:
                    gun_tint[agun] = (gun_tint[agun] + 1) % len(TINT_NAMES)
                    save_tints()
                    sfx(1, 660, 2)
                elif engine_io.B.is_just_pressed or engine_io.MENU.is_just_pressed:
                    state = TITLE

            elif state == SETTINGS:
                render_world()
                panel(12, 108)
                draw_text_centered("SETTINGS", 18, 2, YELLOW)
                rows = (("CROSSHAIR", ("CROSS", "DOT", "CIRCLE")[set_cross]),
                        ("SENSITIVITY", ("LOW", "NORMAL", "HIGH")[set_sens]),
                        ("VOLUME", ("OFF", "MID", "HIGH")[set_vol]),
                        ("HAPTICS", "ON" if set_haptics else "OFF"))
                for i in range(4):
                    y = 44 + i * 14
                    if i == set_row:
                        draw_text(">", 8, y, 1, YELLOW)
                    draw_text(rows[i][0], 16, y, 1,
                              YELLOW if i == set_row else WHITE)
                    draw_text(rows[i][1], 124 - text_w(rows[i][1], 1), y, 1, TEAL)
                draw_text_centered("UP DOWN PICK", 102, 1, GREY)
                draw_text_centered("LEFT RIGHT CHANGE", 112, 1, GREY)
                if engine_io.UP.is_just_pressed:
                    set_row = (set_row - 1) % 4
                    sfx(1, 500, 2)
                elif engine_io.DOWN.is_just_pressed:
                    set_row = (set_row + 1) % 4
                    sfx(1, 500, 2)
                elif engine_io.LEFT.is_just_pressed or engine_io.RIGHT.is_just_pressed:
                    d = 1 if engine_io.RIGHT.is_just_pressed else -1
                    if set_row == 0:
                        set_cross = (set_cross + d) % 3
                    elif set_row == 1:
                        set_sens = (set_sens + d) % 3
                    elif set_row == 2:
                        set_vol = (set_vol + d) % 3
                    else:
                        set_haptics = 1 - set_haptics
                    save_settings()
                    sfx(1, 660, 2)
                elif engine_io.B.is_just_pressed or engine_io.MENU.is_just_pressed:
                    state = TITLE

            elif state == LINK_WAIT:
                render_world()
                panel(24, 78)
                draw_text_centered("LINK PLAY", 28, 2, TEAL)
                connected = False
                try:
                    connected = engine_link.connected()
                except Exception:
                    connected = False
                if connected:
                    link_is_host = engine_link.is_host()
                    if not link_got_hello:
                        # handshake phase: exchange hello packets before
                        # anything else happens on the link (WallRacer does
                        # a settings exchange the same way)
                        link_hello_timer += 1
                        if link_hello_timer % 5 == 1:
                            link_send(9)
                        link_poll()
                        draw_text_centered("CONNECTED", 45, 1, TEAL)
                        draw_text_centered("SYNCING", 58, 1, GREY)
                    elif link_is_host:
                        draw_text_centered("HOST", 50, 1, YELLOW)
                        draw_text_centered("A START MATCH", 60, 1, WHITE)
                        draw_text_centered("LEFT RIGHT CHANGES MAP", 70, 1, GREY)
                        if engine_io.LEFT.is_just_pressed:
                            select_map(map_idx - 1)
                            link_send_map()
                        elif engine_io.RIGHT.is_just_pressed:
                            select_map(map_idx + 1)
                            link_send_map()
                    else:
                        draw_text_centered("JOINED", 50, 1, YELLOW)
                        draw_text_centered("HOST PICKS THE MAP", 60, 1, WHITE)
                        draw_text_centered("WAIT FOR HOST", 70, 1, GREY)
                    link_send(1)  # heartbeat so the other side sees us
                    if link_poll():
                        link_begin_match()
                    elif link_is_host and engine_io.A.is_just_pressed:
                        host_start_timer = 45
                    if not link_is_host and pending_map != map_idx:
                        select_map(pending_map)
                else:
                    draw_text_centered("PLUG IN CABLE", 50, 1, WHITE)
                    draw_text_centered("WAITING", 60, 1, GREY)
                draw_text_centered("MAP " + MAP_DEFS[map_idx][0], 82, 1, TEAL)
                draw_text_centered("B CANCEL", 92, 1, GREY)
                if host_start_timer > 0:
                    host_start_timer -= 1
                    link_send(2)
                    if host_start_timer == 30:
                        link_begin_match()
                if engine_io.B.is_just_pressed or engine_io.MENU.is_just_pressed:
                    to_title()

            elif state == COUNTDOWN:
                if link_mode:
                    if link_is_host:
                        link_send(4)  # broadcast my countdown for sync
                    else:
                        link_send(1)
                    link_poll()
                render_world()
                render_gun_and_hud()
                if link_mode:
                    draw_text_centered("PRIMARY " + WEAPONS[loadout[0]][0], 100, 1, TEAL)
                    draw_text_centered("SECONDARY " + WEAPONS[loadout[1]][0], 110, 1, GREY)
                n = state_timer // 30 + 1
                if n > 3:
                    n = 3
                if n != last_count:
                    last_count = n
                    sfx(1, 660 if n > 1 else 990, 4)
                draw_text_centered(str(n), 48, 6, YELLOW)
                state_timer -= 1
                if state_timer <= 0:
                    state = PLAY

            elif state == PLAY:
                if engine_io.MENU.is_just_pressed:
                    state = PAUSE
                else:
                    # player death / respawn
                    if player.dead > 0:
                        player.dead -= 1
                        VIEW_SHIFT = 0
                        FOV_CUR += (FOV - FOV_CUR) * 0.35
                        if player.dead <= 0:
                            s = SPAWNS[randint(0, 3)]
                            player.respawn(s[0], s[1], s[2])
                            # death brings a fresh random loadout
                            # (feedback round 4)
                            roll_loadout()
                            weapon = loadout[0]
                            for _wi in range(len(WEAPONS)):
                                ammo[_wi] = WEAPONS[_wi][9]
                            reload_timer = 0
                            burst_left = 0
                            swap_timer = 0
                    else:
                        # --- Matt's scheme: LB aim, RB shoot, B tap jump /
                        # hold run, A tap crouch / hold swap gun ---
                        if weapon == 6:
                            # the 1887 trades ADS for the grapple: LB
                            # fires the hook at the wall ahead and it
                            # pulls the player in fast, releasing on
                            # arrival (feedback note round 2)
                            ads = False
                            if (engine_io.LB.is_just_pressed
                                    and grapple_cd <= 0 and not grapple_on):
                                gd, _gside, _gcell = cast_ray(player.x, player.y, player.a)
                                if 1.2 < gd <= 9.5:
                                    grapple_tx = player.x + math.cos(player.a) * (gd - 0.75)
                                    grapple_ty = player.y + math.sin(player.a) * (gd - 0.75)
                                    grapple_on = True
                                    grapple_cd = 50
                                    sfx(0, 700, 4)
                        else:
                            ads = engine_io.LB.is_pressed

                        if engine_io.B.is_pressed:
                            b_hold += 1
                            if b_hold >= 15:
                                sprint = True
                        else:
                            if 0 < b_hold < 15 and jump_t <= 0:
                                jump_t = 18
                            b_hold = 0
                            sprint = False

                        if engine_io.A.is_pressed:
                            a_hold += 1
                            if a_hold == 18 and swap_timer <= 0:
                                # swap between the rolled primary/secondary
                                weapon = loadout[1] if weapon == loadout[0] else loadout[0]
                                grapple_on = False
                                swap_timer = 15
                                reload_timer = 0   # swapping cancels a reload
                                trig_wait = False
                                if ammo[weapon] <= 0:
                                    # an empty gun comes up reloading
                                    reload_timer = WEAPONS[weapon][10]
                                    sfx(1, 320, 3)
                                else:
                                    sfx(1, 500, 3)
                        else:
                            if 0 < a_hold < 18:
                                crouch = not crouch
                            a_hold = 0

                        if jump_t > 0:
                            jump_t -= 1
                            jump_px = int(16 * math.sin(3.14159 * (18 - jump_t) / 18))
                        else:
                            jump_px = 0
                        VIEW_SHIFT = jump_px - (10 if crouch else 0)
                        fov_target = WEAPONS[weapon][14] if ads else FOV
                        if grapple_on:
                            fov_target = FOV * 1.07  # speed kick while pulled
                        FOV_CUR += (fov_target - FOV_CUR) * 0.35

                        spd = 2.6 * WEAPONS[weapon][16] / 100.0
                        if sprint:
                            spd *= 1.6
                        if crouch:
                            spd *= 0.55
                        if ads:
                            spd *= 0.6
                        if boost_timer > 0:
                            spd *= 1.4
                            boost_timer -= 1
                        if ads:
                            # scoped guns turn slower: the factor tracks
                            # the ADS FOV (PULSE works out to the old 0.7)
                            tf = WEAPONS[weapon][14] * 1.124
                            if tf < 0.25:
                                tf = 0.25
                            elif tf > 0.75:
                                tf = 0.75
                            turn = 2.6 * dt * tf * SENS_MULTS[set_sens]
                        else:
                            turn = 2.6 * dt * SENS_MULTS[set_sens]
                        speed = spd * dt
                        if engine_io.LEFT.is_pressed:
                            player.a -= turn
                        if engine_io.RIGHT.is_pressed:
                            player.a += turn
                        ca = math.cos(player.a)
                        sa = math.sin(player.a)
                        if engine_io.UP.is_pressed:
                            player.try_move(player.x + ca * speed, player.y + sa * speed)
                        if engine_io.DOWN.is_pressed:
                            player.try_move(player.x - ca * speed, player.y - sa * speed)

                        if grapple_cd > 0:
                            grapple_cd -= 1
                        if grapple_on:
                            gdx = grapple_tx - player.x
                            gdy = grapple_ty - player.y
                            gd2 = math.sqrt(gdx * gdx + gdy * gdy)
                            ox = player.x
                            oy = player.y
                            if gd2 < 0.3:
                                grapple_on = False
                                sfx(1, 300, 3)
                            else:
                                step = 8.0 * dt
                                if step > gd2:
                                    step = gd2
                                player.try_move(player.x + gdx / gd2 * step,
                                                player.y + gdy / gd2 * step)
                                if player.x == ox and player.y == oy:
                                    grapple_on = False
                                    sfx(1, 300, 3)

                        if swap_timer > 0:
                            swap_timer -= 1
                        if reload_timer > 0:
                            reload_timer -= 1
                            if reload_timer <= 0:
                                ammo[weapon] = WEAPONS[weapon][9]
                                sfx(1, 520, 3)
                        if not engine_io.RB.is_pressed:
                            trig_wait = False
                        (wname, wdmin, wdmax, wcool, wfreq, wrum, wpel,
                         wspread, wspread_ads, wmag, wreload, wauto,
                         wfall0, wfallmin, wadsfov, wadsmult,
                         wspd) = WEAPONS[weapon]
                        if (engine_io.RB.is_pressed and player.cool <= 0
                                and swap_timer <= 0 and reload_timer <= 0
                                and (wauto or not trig_wait)):
                            if ammo[weapon] <= 0:
                                # dry click - the reload runs on its timer
                                reload_timer = wreload
                                sfx(1, 320, 3)
                            else:
                                player.cool = wcool
                                player.muzzle = 3
                                tracer_t = 3
                                tracer_w = weapon
                                if PROJ_KIND[weapon] in (0, 4) and weapon != 7:
                                    # spent brass arcs out of the ejection
                                    # port (feedback round 4)
                                    shells.append([86.0, 100.0,
                                                   1.1 + randint(0, 10) / 10.0,
                                                   -3.2 - randint(0, 10) / 12.0])
                                if not wauto:
                                    trig_wait = True
                                ammo[weapon] -= 1
                                pulse_rumble(wrum, 2)
                                sfx(0, wfreq, 3)
                                sp = wspread_ads if ads else wspread
                                if not link_mode:
                                    # spawn real projectiles; they resolve
                                    # damage when they land (see PLAY tick)
                                    for _ in range(wpel):
                                        off = 0.0
                                        if sp > 0:
                                            off = randint(-100, 100) / 100.0 * sp
                                        ang = player.a + off
                                        shots.append([
                                            player.x + math.cos(ang) * 0.4,
                                            player.y + math.sin(ang) * 0.4,
                                            math.cos(ang), math.sin(ang),
                                            PROJ_SPEED[weapon],
                                            randint(wdmin, wdmax),
                                            wfall0, wfallmin,
                                            wadsmult if ads else 1.0,
                                            PROJ_COL[weapon], 0.0,
                                            PROJ_RANGE[weapon],
                                            PROJ_KIND[weapon],
                                            1 if PROJ_KIND[weapon] == 4 else 0])
                                if weapon == BURST_GUN:
                                    burst_left = 2
                                    burst_timer = 4
                                if ammo[weapon] <= 0:
                                    # last round fired: reload starts now
                                    reload_timer = wreload
                                    sfx(1, 320, 3)

                    if link_mode:
                        link_play_tick()
                    elif mode_horde:
                        horde_tick(dt)
                    elif bot.dead > 0:
                        bot.dead -= 1
                        if bot.dead <= 0:
                            s = SPAWNS[randint(0, 3)]
                            bot.respawn(s[0], s[1], s[2])
                    else:
                        bot_think(dt)

                    # BR-3 burst: the two follow-up rounds
                    if burst_left > 0:
                        burst_timer -= 1
                        if burst_timer <= 0:
                            burst_timer = 4
                            if ammo[weapon] > 0 and reload_timer <= 0 and weapon == BURST_GUN:
                                burst_left -= 1
                                ammo[weapon] -= 1
                                player.muzzle = 2
                                sfx(0, WEAPONS[weapon][4], 3)
                                if not link_mode:
                                    bang = player.a
                                    shots.append([
                                        player.x + math.cos(bang) * 0.4,
                                        player.y + math.sin(bang) * 0.4,
                                        math.cos(bang), math.sin(bang),
                                        PROJ_SPEED[weapon],
                                        randint(WEAPONS[weapon][1], WEAPONS[weapon][2]),
                                        WEAPONS[weapon][12], WEAPONS[weapon][13],
                                        WEAPONS[weapon][15] if ads else 1.0,
                                        PROJ_COL[weapon], 0.0,
                                        PROJ_RANGE[weapon], PROJ_KIND[weapon],
                                        1 if PROJ_KIND[weapon] == 4 else 0])
                                if ammo[weapon] <= 0:
                                    burst_left = 0
                                    reload_timer = WEAPONS[weapon][10]
                            else:
                                burst_left = 0

                    # advance projectiles; resolve hits and sparks
                    if shots:
                        nshots = []
                        for s in shots:
                            step = s[4] * dt
                            if s[12] == 5 and (mode_horde or bot.dead <= 0):
                                # SEEKER: steer toward the opponent (or
                                # nearest zombie) a little each tick
                                cur = math.atan2(s[3], s[2])
                                if mode_horde:
                                    tz = nearest_zombie(s[0], s[1])
                                    if tz is None:
                                        want = cur
                                    else:
                                        want = math.atan2(tz[1] - s[1], tz[0] - s[0])
                                else:
                                    want = math.atan2(bot.y - s[1], bot.x - s[0])
                                diff = (want - cur + math.pi) % (2 * math.pi) - math.pi
                                if diff > 0.06:
                                    diff = 0.06
                                elif diff < -0.06:
                                    diff = -0.06
                                cur += diff
                                s[2] = math.cos(cur)
                                s[3] = math.sin(cur)
                            pvx = s[0]
                            pvy = s[1]
                            s[0] += s[2] * step
                            s[1] += s[3] * step
                            s[10] += step
                            dead = False
                            if s[12] == 2 and mode_horde:
                                for z in zombies:
                                    if z[2] <= -9000:
                                        continue
                                    bdx = z[0] - s[0]
                                    bdy = z[1] - s[1]
                                    if bdx * bdx + bdy * bdy < 0.25:
                                        dead = True  # proximity fuse
                                        break
                            elif s[12] == 2 and bot.dead <= 0:
                                bdx = bot.x - s[0]
                                bdy = bot.y - s[1]
                                if bdx * bdx + bdy * bdy < 0.25:
                                    dead = True  # proximity fuse
                            if not dead and solid(s[0], s[1]):
                                if s[12] == 4 and s[13] > 0:
                                    # BOUNCER: reflect off the wall once
                                    s[13] -= 1
                                    if solid(s[0], pvy):
                                        s[2] = -s[2]
                                    elif solid(pvx, s[1]):
                                        s[3] = -s[3]
                                    else:
                                        s[2] = -s[2]
                                        s[3] = -s[3]
                                    s[0] = pvx + s[2] * step
                                    s[1] = pvy + s[3] * step
                                    sparks.append([pvx, pvy, 3])
                                else:
                                    sparks.append([s[0], s[1], 3])
                                    dead = True
                            elif not dead and s[12] != 2 and mode_horde:
                                # segment check so fast rounds cannot
                                # tunnel through a zombie between frames
                                segx = s[0] - pvx
                                segy = s[1] - pvy
                                seg2 = segx * segx + segy * segy
                                for z in zombies:
                                    if z[2] <= -9000:
                                        continue
                                    r = ZKINDS[z[3]][4]
                                    if seg2 > 0:
                                        t = ((z[0] - pvx) * segx
                                             + (z[1] - pvy) * segy) / seg2
                                        if t < 0:
                                            t = 0
                                        elif t > 1:
                                            t = 1
                                    else:
                                        t = 0
                                    qx = pvx + segx * t - z[0]
                                    qy = pvy + segy * t - z[1]
                                    if qx * qx + qy * qy < r * r:
                                        dmg = int(s[5] * s[8])
                                        if s[10] > s[6]:
                                            f = 1.0 - (1.0 - s[7] / 100.0) * \
                                                (s[10] - s[6]) / (14.0 - s[6])
                                            dmg = int(dmg * f)
                                        if dmg < 1:
                                            dmg = 1
                                        hurt_zombie(z, dmg)
                                        if s[12] == 3:
                                            z[6] = 75  # SHOCK slow
                                        sparks.append([s[0], s[1], 3])
                                        dead = True
                                        break
                            elif not dead and bot.dead <= 0 and s[12] != 2:
                                bdx = bot.x - s[0]
                                bdy = bot.y - s[1]
                                if bdx * bdx + bdy * bdy < 0.16:
                                    dmg = int(s[5] * s[8])
                                    if s[10] > s[6]:
                                        f = 1.0 - (1.0 - s[7] / 100.0) * \
                                            (s[10] - s[6]) / (14.0 - s[6])
                                        dmg = int(dmg * f)
                                    if dmg < 1:
                                        dmg = 1
                                    hurt(bot, dmg, player)
                                    if s[12] == 3:
                                        # SHOCK: the hit also slows the
                                        # opponent (see bot_think)
                                        bot.shock = 75
                                    sparks.append([s[0], s[1], 3])
                                    dead = True
                            if not dead and s[10] >= s[11]:
                                dead = True  # out of range (flames die here)
                            if dead:
                                if s[12] == 2:
                                    # grenade: area damage around the blast
                                    booms.append([s[0], s[1], 8])
                                    for _ in range(6):
                                        sparks.append([s[0] + randint(-6, 6) / 10.0,
                                                       s[1] + randint(-6, 6) / 10.0, 4])
                                    pulse_rumble(150, 4)
                                    sfx(2, 70, 8)
                                    if mode_horde:
                                        for z in zombies:
                                            if z[2] <= -9000:
                                                continue
                                            bdx = z[0] - s[0]
                                            bdy = z[1] - s[1]
                                            bd = math.sqrt(bdx * bdx + bdy * bdy)
                                            if bd < 1.7:
                                                dmg = int(50 * (1.0 - bd / 1.7)) + 8
                                                hurt_zombie(z, dmg)
                                    elif bot.dead <= 0:
                                        bdx = bot.x - s[0]
                                        bdy = bot.y - s[1]
                                        bd = math.sqrt(bdx * bdx + bdy * bdy)
                                        if bd < 1.7:
                                            dmg = int(50 * (1.0 - bd / 1.7)) + 8
                                            hurt(bot, dmg, player)
                                continue
                            nshots.append(s)
                        shots = nshots
                    if sparks:
                        nsparks = []
                        for spk in sparks:
                            spk[2] -= 1
                            if spk[2] > 0:
                                nsparks.append(spk)
                        sparks = nsparks
                    if booms:
                        nbooms = []
                        for bm in booms:
                            bm[2] -= 1
                            if bm[2] > 0:
                                nbooms.append(bm)
                        booms = nbooms

                    # the map's pickup, when this map has one
                    pk = PICKUPS.get(map_idx)
                    if pk is not None:
                        if pickup_active:
                            pdx = pk[1] - player.x
                            pdy = pk[2] - player.y
                            if pdx * pdx + pdy * pdy < 0.49:
                                if pk[0] == "HP":
                                    player.hp += 50
                                    if player.hp > 100:
                                        player.hp = 100
                                elif pk[0] == "AMMO":
                                    ammo[weapon] = WEAPONS[weapon][9]
                                    reload_timer = 0
                                else:
                                    boost_timer = 240
                                jingle([(880, 3), (1320, 4)])
                                pickup_active = False
                                pickup_timer = 360
                        else:
                            pickup_timer -= 1
                            if pickup_timer <= 0:
                                pickup_active = True

                    render_world()
                    render_gun_and_hud()
                    if player.dead > 0:
                        panel(52, 22)
                        draw_text_centered("DOWN", 56, 2, RED)
                        draw_text_centered(str(player.dead // 30 + 1), 84, 2, WHITE)
                    if mode_horde and horde_banner > 0:
                        panel(38, 46)
                        draw_text_centered("WAVE " + str(horde_wave), 44, 3, RED)
                        draw_text_centered(WEAPONS[loadout[0]][0] + " + "
                                           + WEAPONS[loadout[1]][0], 66, 1, TEAL)

                    if not mode_horde and (player.score >= WIN_SCORE or bot.score >= WIN_SCORE):
                        state = WIN
                        if not win_recorded:
                            win_recorded = True
                            if player.score >= WIN_SCORE:
                                wins += 1
                                jingle([(523, 7), (659, 7), (784, 7), (1047, 12)])
                            else:
                                losses += 1
                                jingle([(392, 7), (330, 7), (262, 12)])
                            save_record()

            elif state == PAUSE:
                render_world()
                render_gun_and_hud()
                panel(44, 52)
                draw_text_centered("PAUSED", 48, 2, WHITE)
                draw_text_centered("A RESUME", 68, 1, TEAL)
                draw_text_centered("B QUIT", 78, 1, GREY)
                draw_text_centered("MENU EXIT", 88, 1, GREY)
                if engine_io.A.is_just_pressed:
                    a_hold = 0
                    b_hold = 0
                    state = PLAY
                elif engine_io.B.is_just_pressed:
                    to_title()
                elif engine_io.MENU.is_just_pressed:
                    running = False

            elif state == WIN:
                if link_mode:
                    link_send(1)
                    link_poll()
                render_world()
                panel(30, 52)
                if player.score >= WIN_SCORE:
                    draw_text_centered("YOU WIN", 36, 2, YELLOW)
                elif link_mode:
                    draw_text_centered("P2 WINS", 36, 2, RED)
                else:
                    draw_text_centered("BOT WINS", 36, 2, RED)
                draw_text_centered(str(player.score) + " - " + str(bot.score), 56, 2, WHITE)
                draw_text_centered("A REMATCH", 88, 1, TEAL)
                draw_text_centered("B TITLE", 98, 1, GREY)
                if engine_io.A.is_just_pressed:
                    if link_mode:
                        host_start_timer = 0
                        state = LINK_WAIT
                    else:
                        reset_match()
                        state = COUNTDOWN
                        state_timer = 90
                elif engine_io.B.is_just_pressed:
                    to_title()

            elif state == HORDE_OVER:
                render_world()
                panel(24, 84)
                draw_text_centered("YOU DIED", 30, 3, RED)
                draw_text_centered("WAVE " + str(horde_wave), 54, 2, WHITE)
                draw_text_centered("KILLS " + str(horde_kills), 70, 1, TEAL)
                if horde_new_best:
                    draw_text_centered("NEW BEST WAVE", 80, 1, YELLOW)
                else:
                    draw_text_centered("BEST WAVE " + str(horde_best), 80, 1, GREY)
                draw_text_centered("A RETRY", 92, 1, TEAL)
                draw_text_centered("B TITLE", 101, 1, GREY)
                if engine_io.A.is_just_pressed:
                    roll_loadout()
                    reset_match()
                    state = COUNTDOWN
                    state_timer = 90
                    jingle([(660, 6), (880, 6)])
                elif engine_io.B.is_just_pressed or engine_io.MENU.is_just_pressed:
                    to_title()
finally:
    engine_io.rumble(0)
    audio_stop_all()
    try:
        engine_link.stop()
    except Exception:
        pass
