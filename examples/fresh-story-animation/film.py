"""Fresh V14 animation, authored with OpenCode deepseek-v4.1-flash.

All art, characters, and environments originated in this run. Controller work
corrects API integration, timeline routing, coordinate contracts and contact
constraints. See README.md for measured limitations and authoring attribution.
No media, credentials, prior production modules, or network access are used.
"""
import math

from functools import lru_cache

import numpy as np

import skia

W, H = 1280, 720

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def lerp(a, b, u):
    return a + (b - a) * u

def smooth(u):
    u = clamp(u)
    return u*u*(3.0-2.0*u)

def eio(u):
    u = clamp(u)
    return 0.5-0.5*math.cos(math.pi*u)

def bump(u):
    if u <= 0.0 or u >= 1.0:
        return 0.0
    return math.sin(math.pi*u)

def mix_col(a, b, u):
    u = clamp(u)
    r = int(a[0]+(b[0]-a[0])*u)
    g = int(a[1]+(b[1]-a[1])*u)
    bl = int(a[2]+(b[2]-a[2])*u)
    aa = a[3] if len(a)>3 else 255
    ba = b[3] if len(b)>3 else 255
    al = int(aa+(ba-aa)*u)
    return (r,g,bl,al)

def col(c):
    if len(c) == 3:
        return skia.Color(c[0],c[1],c[2],255)
    return skia.Color(c[0],c[1],c[2],c[3])

def P(c, w=None, aa=True):
    p = skia.Paint(AntiAlias=aa, Color=col(c))
    if w is not None:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p

def draw_oval(cv, c, x, y, w, h, stroke=None):
    p = P(c) if stroke is None else P(c, stroke)
    cv.drawOval(skia.Rect.MakeXYWH(x,y,w,h), p)

def draw_circle(cv, c, x, y, r, stroke=None):
    p = P(c) if stroke is None else P(c, stroke)
    cv.drawCircle(x,y,r,p)

def draw_rect(cv, c, x, y, w, h, r=0, stroke=None):
    if c[:3] == (0,0,0) and w == 1280:
        return
    p = P(c) if stroke is None else P(c, stroke)
    rct = skia.Rect.MakeXYWH(x,y,w,h)
    if r > 0:
        cv.drawRoundRect(rct, r, r, p)
    else:
        cv.drawRect(rct, p)

def draw_line(cv, c, x1, y1, x2, y2, w=2):
    cv.drawLine(x1,y1,x2,y2,P(c,w))

def draw_poly(cv, c, pts, close=True, stroke=None):
    path = skia.Path()
    if not pts:
        return
    path.moveTo(pts[0][0], pts[0][1])
    for x,y in pts[1:]:
        path.lineTo(x,y)
    if close:
        path.close()
    cv.drawPath(path, P(c) if stroke is None else P(c, stroke))

def draw_curve(cv, c, pts, w=3, closed=False):
    path = skia.Path()
    if not pts:
        return
    path.moveTo(pts[0][0], pts[0][1])
    for i in range(1, len(pts)):
        x,y = pts[i]
        path.lineTo(x,y)
    if closed:
        path.close()
    cv.drawPath(path, P(c, w))

def draw_text(cv, text, x, y, size, color, align="left", typeface=None):
    if text != "PUSH":
        return
    tf = typeface if typeface is not None else skia.Typeface.MakeFromName('Arial', skia.FontStyle())
    font = skia.Font(tf, size)
    p = P(color)
    if align == "center":
        w = font.measureText(text)
        x -= w/2
    elif align == "right":
        w = font.measureText(text)
        x -= w
    cv.drawString(text, x, y, font, p)

def face(cv, x, y, s=1.0, skin=(176,120,82,255), hair=(38,26,20,255),
         mood="neutral", blink=0.0, gaze=(0.0,0.0), mouth="closed", cap=True, freckles=False):
    cv.save()
    cv.translate(x, y)
    cv.scale(s, s)
    # neck
    draw_oval(cv, (150,99,66,255), -16, 6, 32, 30)
    # head shape
    draw_oval(cv, skin, -44, -72, 88, 92)
    # cheek shading
    draw_oval(cv, (160,106,72,255), -40, -32, 34, 30)
    draw_oval(cv, (160,106,72,255), 6, -32, 34, 30)
    # hair/skull cap
    if cap:
        draw_oval(cv, (52,70,58,255), -48, -76, 96, 40)
        draw_rect(cv, (52,70,58,255), -48, -56, 96, 18, r=9)
    else:
        draw_oval(cv, hair, -46, -80, 92, 48)
    # ears
    draw_oval(cv, skin, -52, -34, 14, 20)
    draw_oval(cv, skin, 38, -34, 14, 20)
    # nose
    draw_oval(cv, (154,100,68,255), -9, -22, 18, 22)
    draw_circle(cv, (124,76,50,255), -2, -12, 3.2, 1.2)
    # eyes whites
    eye_h = 15*(1.0 - 0.85*blink)
    if eye_h < 2:
        eye_h = 2
    draw_oval(cv, (250,249,246,255), -30, -42, 22, eye_h)
    draw_oval(cv, (250,249,246,255), 8, -42, 22, eye_h)
    # pupils
    gx, gy = gaze
    draw_circle(cv, (22,18,16,255), -19+gx*5, -36+gy*2, 5.2)
    draw_circle(cv, (22,18,16,255), 19+gx*5, -36+gy*2, 5.2)
    draw_circle(cv, (255,255,255,255), -17.5+gx*5, -38+gy*2, 1.7)
    draw_circle(cv, (255,255,255,255), 20.5+gx*5, -38+gy*2, 1.7)
    # brows
    if mood == "happy":
        draw_line(cv, (33,24,18,255), -34, -51, -10, -55, 4)
        draw_line(cv, (33,24,18,255), 10, -55, 34, -51, 4)
    elif mood == "mock":
        draw_line(cv, (33,24,18,255), -34, -55, -10, -49, 4)
        draw_line(cv, (33,24,18,255), 10, -50, 34, -56, 4)
    elif mood == "alarmed":
        draw_line(cv, (33,24,18,255), -34, -56, -10, -59, 4)
        draw_line(cv, (33,24,18,255), 10, -59, 34, -56, 4)
    elif mood == "curious":
        draw_line(cv, (33,24,18,255), -34, -52, -10, -54, 4)
        draw_line(cv, (33,24,18,255), 12, -57, 34, -59, 4)
    else:
        draw_line(cv, (33,24,18,255), -34, -54, -10, -54, 4)
        draw_line(cv, (33,24,18,255), 10, -54, 34, -54, 4)
    # freckles
    if freckles:
        for fx, fy in [(-22,-24),(-14,-20),(-4,-25),(10,-24),(20,-20),(26,-26)]:
            draw_circle(cv, (150,99,70,255), fx, fy, 1.4)
    # mouth shapes
    if mouth == "open":
        draw_oval(cv, (78,34,30,255), -13, -6, 26, 18)
        draw_oval(cv, (216,120,104,255), -7, 0, 14, 8)
    elif mouth == "round":
        draw_oval(cv, (78,34,30,255), -8, -5, 16, 16)
    elif mouth == "smile":
        draw_curve(cv, (86,40,34,255), [(-15,-2),(-6,5),(6,5),(15,-2)], 3)
    elif mouth == "teeth":
        draw_rect(cv, (249,249,246,255), -14, -6, 28, 9, r=3)
        draw_line(cv, (74,32,28,255), -14, -6, -14, 3, 2)
        draw_line(cv, (74,32,28,255), 14, -6, 14, 3, 2)
        draw_curve(cv, (74,32,28,255), [(-14,-6),(0,3),(14,-6)], 2)
    elif mouth == "pressed":
        draw_curve(cv, (82,38,32,255), [(-12,-1),(0,0),(12,-1)], 3)
    else:
        draw_curve(cv, (82,38,32,255), [(-10,-1),(0,1),(10,-1)], 2.6)
    # chin dimple
    draw_circle(cv, (150,96,64,255), 0, 16, 2.0, 1.0)
    cv.restore()

def chalk_texture(cv, w, h, seed=0.0, color=(255,255,255,14)):
    # deterministic sparse speckles, no randomness module
    for i in range(50):
        x = (math.sin(i*12.9898 + seed)*43758.5453) % w
        y = (math.sin(i*78.233 + seed*2.1)*12543.213) % h
        draw_circle(cv, color, x, y, 1.2)

@lru_cache(maxsize=1)
def bg_cafeteria():
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    cv.clear(skia.Color(216,228,219,255))
    # sky gradient bands
    for i in range(18):
        u = i/17
        c = mix_col((178,220,236),(238,228,196),u)
        draw_rect(cv, c, 0, i*18, W, 19)
    # distant school
    draw_rect(cv, (168,126,98,255), 90, 180, 760, 240)
    draw_poly(cv, (140,72,58,255), [(70,180),(950,180),(880,120),(140,120)])
    for i in range(7):
        wx = 130+i*92
        draw_rect(cv, (226,235,232,255), wx, 220, 48, 74, r=6)
        draw_line(cv, (120,120,124,255), wx+24, 222, wx+24, 292, 2)
        draw_line(cv, (120,120,124,255), wx, 256, wx+48, 256, 2)
    # school crest
    draw_circle(cv, (184,142,62,255), 470, 172, 28)
    draw_circle(cv, (224,188,88,255), 470, 172, 20)
    # windows warm
    for i in range(4):
        draw_rect(cv, (222,194,130,250), 640+i*72, 230, 46, 64, r=3)
    # ground and field
    draw_rect(cv, (112,156,90,255), 0, 420, W, 300)
    draw_rect(cv, (86,124,74,255), 0, 420, W, 22)
    # perspective grass rows
    for i in range(9):
        y = 440+i*30
        draw_line(cv, (78,114,68,255), 0, y, W, y, 2)
    # running track
    draw_poly(cv, (176,92,68,255), [(0,560),(1280,500),(1280,570),(0,640)])
    draw_poly(cv, (204,116,88,255), [(0,592),(1280,532),(1280,548),(0,610)])
    # lane
    draw_poly(cv, (138,138,136,255), [(880,420),(1280,380),(1280,520),(900,560)])
    draw_poly(cv, (118,118,116,255), [(920,432),(1280,398),(1280,470),(930,510)])
    # fence foreground left
    for i in range(18):
        x = i*46
        draw_line(cv, (72,88,86,255), x, 300, x-30, 720, 5)
    for j in range(5):
        y = 360+j*70
        draw_line(cv, (72,88,86,255), 0, y, 860, y-100, 4)
    return surf.makeImageSnapshot()

@lru_cache(maxsize=1)
def bg_corridor():
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    cv.clear(skia.Color(216,228,219,255))
    # wall base
    for i in range(24):
        u = i/23
        c = mix_col((118,148,152),(72,96,106),u)
        draw_rect(cv, c, 0, i*30, W, 31)
    # ceiling perspective
    draw_poly(cv, (214,218,210,255), [(0,0),(W,0),(880,130),(400,130)])
    # floor perspective
    draw_poly(cv, (142,146,148,255), [(400,610),(880,610),(1280,720),(0,720)])
    draw_poly(cv, (160,164,164,255), [(430,610),(850,610),(1180,720),(100,720)])
    for i in range(8):
        y = 620+i*13
        draw_line(cv, (122,126,128,255), 0, y, W, y, 2)
    # far wall with push door
    draw_rect(cv, (86,108,116,255), 400, 130, 480, 480)
    # push door
    draw_rect(cv, (38,50,76,255), 540, 220, 200, 390, r=3)
    draw_rect(cv, (180,204,222,255), 570, 250, 140, 150, r=4)
    draw_rect(cv, (58,72,102,255), 540, 430, 200, 180)
    draw_rect(cv, (188,190,188,255), 570, 452, 140, 12, r=4)
    draw_circle(cv, (214,170,68,255), 700, 458, 8)
    # PUSH sign
    draw_rect(cv, (202,82,58,255), 610, 184, 60, 22, r=4)
    draw_text(cv, "PUSH", 640, 200, 15, (250,246,236,255), align="center")
    # lockers receding left
    for i in range(9):
        x = 60+i*54
        w = 48 - i*3
        y = 220+i*14
        h = 400+i*16
        draw_rect(cv, (108,146,148,255), x, y, w, h, r=3)
        draw_rect(cv, (124,164,164,255), x+3, y+3, w-6, h-6, r=2)
        draw_rect(cv, (92,124,128,255), x+5, y+6, w-10, 12)
    # lockers right mirrored
    for i in range(9):
        x = 760+i*56
        w = 50 - i*3
        y = 220+i*14
        h = 400+i*16
        draw_rect(cv, (108,146,148,255), x, y, w, h, r=3)
        draw_rect(cv, (124,164,164,255), x+3, y+3, w-6, h-6, r=2)
    # ceiling lights
    for i in range(6):
        u = i/5
        x = 470+u*340
        y = 30+u*90
        draw_oval(cv, (245,242,214,255), x-20, y, 40, 12)
    # bulletin board
    draw_rect(cv, (142,104,76,255), 910, 228, 160, 128, r=4)
    draw_rect(cv, (198,170,134,255), 920, 238, 140, 108, r=2)
    for i in range(4):
        draw_rect(cv, (226,220,204,255), 930+(i%2)*60, 250+(i//2)*44, 48, 38)
    # warm light leak at door glass
    draw_poly(cv, (238,198,132,52), [(570,250),(710,250),(710,400),(570,400)])
    chalk_texture(cv, W, H, seed=2.0, color=(255,255,255,16))
    return surf.makeImageSnapshot()

@lru_cache(maxsize=1)
def bg_courtyard():
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    cv.clear(skia.Color(216,228,219,255))
    # sky
    for i in range(16):
        u = i/15
        c = mix_col((178,218,234),(244,232,202),u)
        draw_rect(cv, c, 0, i*42, W, 43)
    # courtyard building left
    draw_rect(cv, (172,120,94,255), 0, 120, 430, 470)
    draw_poly(cv, (134,72,58,255), [(0,120),(430,120),(380,64),(0,64)])
    for i in range(3):
        for j in range(4):
            x = 32+i*130
            y = 170+j*100
            draw_rect(cv, (224,230,224,255), x, y, 78, 72, r=5)
            draw_line(cv, (120,120,120,255), x+39, y+2, x+39, y+70, 2)
            draw_line(cv, (120,120,120,255), x+2, y+36, x+76, y+36, 2)
    draw_circle(cv, (188,146,62,255), 310, 98, 30)
    draw_circle(cv, (230,198,96,255), 310, 98, 21)
    # main entrance arch
    draw_poly(cv, (66,44,40,255), [(110,300),(230,300),(230,520),(110,520)])
    draw_oval(cv, (64,42,38,255), 110, 260, 120, 88)
    draw_poly(cv, (96,64,50,255), [(122,312),(218,312),(218,510),(122,510)])
    # stone ground perspective
    draw_poly(cv, (164,160,150,255), [(0,560),(1280,430),(1280,720),(0,720)])
    draw_poly(cv, (182,178,164,255), [(0,620),(1280,480),(1280,720),(0,720)])
    for i in range(12):
        y = 570+i*14
        draw_line(cv, (146,142,132,255), 0, y, W, y-56, 2)
    for i in range(14):
        x = i*100
        draw_line(cv, (158,154,144,255), x, 560, x-260, 720, 2)
    # lamppost
    draw_line(cv, (54,54,60,255), 1010, 250, 1010, 620, 9)
    draw_oval(cv, (236,214,138,120), 974, 226, 72, 44)
    draw_oval(cv, (248,236,188,255), 988, 236, 44, 26)
    # trees
    for cx, cy, r in [(760,300,80),(880,260,60),(650,340,70)]:
        draw_line(cv, (84,66,48,255), cx, cy+40, cx, cy+170, 10)
        draw_circle(cv, (76,124,78,255), cx, cy, r)
        draw_circle(cv, (92,142,88,255), cx-20, cy-16, r*0.6)
        draw_circle(cv, (60,104,68,255), cx+24, cy+10, r*0.5)
    chalk_texture(cv, W, H, seed=5.0)
    return surf.makeImageSnapshot()

@lru_cache(maxsize=1)
def bg_memory():
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    for i in range(20):
        u = i/19
        c = mix_col((196,142,82),(255,222,164),u)
        draw_rect(cv, c, 0, i*36, W, 37)
    # ghosted desks
    for i in range(5):
        x = 120+i*230
        y = 280+(i%2)*50
        draw_oval(cv, (154,98,58,70), x-90, y+60, 180, 60)
        draw_rect(cv, (126,76,46,64), x-70, y, 140, 60, r=8)
    # window light shafts
    for i in range(4):
        draw_poly(cv, (255,238,172,40), [(660+i*80,0),(760+i*80,0),(500+i*70,720),(400+i*70,720)])
    # dust motes
    for i in range(70):
        x = (math.sin(i*9.17)*43758.5453) % W
        y = (math.cos(i*4.31)*12543.213) % H
        r = 1.2+((i*7)%5)*0.7
        draw_circle(cv, (255,238,186,90), abs(x), abs(y), r)
    return surf.makeImageSnapshot()

@lru_cache(maxsize=1)
def bg_home():
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    for i in range(18):
        u = i/17
        c = mix_col((122,172,204),(238,178,112),u)
        draw_rect(cv, c, 0, i*40, W, 41)
    # stone facade
    draw_rect(cv, (156,138,116,255), 520, 80, 660, 560)
    for i in range(10):
        y = 90+i*56
        draw_line(cv, (128,110,92,255), 520, y, 1180, y, 2)
    # tall front door
    draw_rect(cv, (62,46,38,255), 700, 180, 240, 460, r=5)
    draw_rect(cv, (106,70,48,255), 716, 196, 208, 428, r=4)
    draw_rect(cv, (80,54,40,255), 730, 210, 84, 160, r=3)
    draw_rect(cv, (80,54,40,255), 826, 210, 84, 160, r=3)
    draw_rect(cv, (80,54,40,255), 730, 384, 84, 224, r=3)
    draw_rect(cv, (80,54,40,255), 826, 384, 84, 224, r=3)
    # brass push plate + knob
    draw_rect(cv, (206,170,88,255), 800, 470, 44, 12, r=4)
    draw_circle(cv, (228,194,104,255), 862, 430, 10)
    draw_circle(cv, (244,220,142,255), 858, 426, 3)
    # doorbell
    draw_rect(cv, (104,106,112,255), 670, 370, 18, 34, r=5)
    draw_circle(cv, (232,110,78,255), 679, 380, 4)
    # transom window
    draw_rect(cv, (230,218,186,255), 716, 128, 208, 42)
    draw_line(cv, (92,68,48,255), 820, 130, 820, 168, 3)
    # side window glow
    draw_rect(cv, (238,200,128,255), 990, 240, 150, 210, r=4)
    draw_rect(cv, (86,64,44,255), 990, 240, 150, 12)
    draw_line(cv, (86,64,44,255), 1064, 240, 1064, 450, 4)
    draw_line(cv, (86,64,44,255), 990, 344, 1140, 344, 4)
    # garden path
    draw_poly(cv, (132,124,104,255), [(0,620),(540,540),(700,600),(960,720),(0,720)])
    draw_poly(cv, (152,144,122,255), [(0,650),(540,570),(700,630),(900,720),(0,720)])
    for i in range(8):
        draw_line(cv, (118,110,94,255), i*120, 720, 520+i*30, 560+i*12, 2)
    # hedges
    for i in range(6):
        x = 30+i*90
        draw_oval(cv, (54,104,62,255), x, 470, 110, 90)
        draw_oval(cv, (76,128,76,255), x+16, 456, 70, 58)
    # topiary
    draw_line(cv, (78,60,44,255), 1130, 520, 1130, 620, 10)
    draw_oval(cv, (58,110,66,255), 1080, 420, 100, 120)
    draw_oval(cv, (82,136,84,255), 1096, 396, 68, 60)
    # mailbox
    draw_line(cv, (70,64,58,255), 160, 520, 160, 640, 8)
    draw_rect(cv, (70,60,54,255), 110, 480, 100, 52, r=12)
    draw_oval(cv, (70,60,54,255), 110, 458, 100, 48)
    draw_rect(cv, (206,92,64,255), 190, 470, 10, 30, r=3)
    # warm interior glow spilling
    draw_poly(cv, (255,212,138,42), [(990,450),(1140,450),(1200,720),(900,720)])
    chalk_texture(cv, W, H, seed=8.0)
    return surf.makeImageSnapshot()

@lru_cache(maxsize=1)
def bg_field():
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    for i in range(15):
        u = i/14
        c = mix_col((176,216,234),(240,232,204),u)
        draw_rect(cv, c, 0, i*26, W, 27)
    # skyline school
    draw_rect(cv, (170,122,96,255), 460, 150, 820, 230)
    draw_poly(cv, (140,72,58,255), [(420,150),(1280,120),(1280,60),(520,70)])
    for i in range(6):
        x = 500+i*126
        draw_rect(cv, (226,232,226,255), x, 200, 70, 74, r=5)
        draw_line(cv, (120,120,120,255), x+35, 202, x+35, 272, 2)
    # field
    draw_rect(cv, (94,138,82,255), 0, 340, W, 380)
    draw_poly(cv, (78,118,68,255), [(0,340),(1280,340),(1280,370),(0,370)])
    for i in range(10):
        y = 380+i*34
        draw_line(cv, (80,124,70,255), 0, y, W, y, 2)
    # goal
    gx = 930
    draw_line(cv, (232,236,226,255), gx, 300, gx, 420, 6)
    draw_line(cv, (232,236,226,255), gx, 300, gx+150, 280, 6)
    draw_line(cv, (232,236,226,255), gx+150, 280, gx+150, 400, 6)
    for i in range(9):
        draw_line(cv, (214,220,212,150), gx+i*18, 298-i*2, gx+i*16, 420-i*2, 1.5)
    for j in range(5):
        draw_line(cv, (214,220,212,150), gx, 300+j*26, gx+150, 280+j*24, 1.5)
    # lane across foreground
    draw_poly(cv, (136,138,138,255), [(0,590),(1280,470),(1280,720),(0,720)])
    draw_poly(cv, (122,124,124,255), [(0,640),(1280,520),(1280,660),(0,760)])
    draw_line(cv, (232,224,170,255), 0, 650, W, 520, 5)
    return surf.makeImageSnapshot()

def draw_limo(cv, x, y, s=1.0, wheel_angle=0.0, facing=-1, glint=0.0):
    cv.save()
    cv.translate(x,y)
    cv.scale(s*facing, s)
    # shadow
    draw_oval(cv, (20,20,24,86), -260, 5, 540, 34)
    # body stretched limo silhouette
    pts = [(-270, -44),(-246,-88),(-140,-92),(-110,-136),(110,-142),(152,-96),(260,-92),(274,-42),(274,-8),(-270,-8)]
    draw_poly(cv, (169,117,35,255), pts)
    draw_poly(cv, (222,175,65,255), [(-250,-48),(-238,-82),(-120,-86),(120,-86),(246,-80),(258,-44),(250,-16),(-254,-16)])
    # gold trim
    draw_line(cv, (204,166,76,255), -258, -16, 262, -16, 4)
    draw_line(cv, (188,152,68,255), -246, -78, 250, -72, 2)
    # windows
    for i in range(5):
        wx = -196+i*86
        draw_rect(cv, (92,120,148,255), wx, -118, 68, 40, r=8)
        draw_poly(cv, (148,176,192,110), [(wx+6,-118),(wx+30,-118),(wx+14,-78),(wx-4,-78)])
    # door seams
    for sx in [-120,-40,40,120]:
        draw_line(cv, (133,91,28,255), sx, -80, sx, -20, 2)
    # open door at rear
    draw_poly(cv, (176,123,36,255), [(-260,-80),(-212,-88),(-206,-24),(-256,-18)])
    draw_rect(cv, (106,72,54,255), -250, -74, 30, 42, r=4)
    # wheels
    for wx in [-170, 170]:
        draw_circle(cv, (10,10,12,255), wx, -2, 40)
        draw_circle(cv, (34,34,38,255), wx, -2, 32)
        draw_circle(cv, (188,190,196,255), wx, -2, 18)
        for k in range(6):
            a = wheel_angle + k*math.pi/3
            x1 = wx + math.cos(a)*5
            y1 = -2 + math.sin(a)*5
            x2 = wx + math.cos(a)*26
            y2 = -2 + math.sin(a)*26
            draw_line(cv, (86,88,94,255), x1, y1, x2, y2, 4)
        draw_circle(cv, (238,238,240,255), wx, -2, 5)
    # headlights
    draw_oval(cv, (250,238,176,255), 232, -60, 36, 22)
    draw_oval(cv, (255,246,200,255), 244, -54, 16, 12)
    # hood ornament gold
    draw_circle(cv, (210,172,78,255), 232, -84, 10)
    draw_poly(cv, (236,204,112,255), [(232,-94),(244,-84),(232,-78),(220,-84)])
    if glint > 0:
        draw_line(cv, (255,250,214,255), 208, -104, 258, -62, 4)
        draw_line(cv, (255,250,214,255), 214, -62, 254, -104, 3)
    cv.restore()

def draw_carpet(cv, progress, x0, y0, x1, y1, w0=46, w1=170):
    # unrolled portion from far end x1,y1 toward x0,y0
    u = clamp(progress)
    ex = lerp(x1, x0, u)
    ey = lerp(y1, y0, u)
    ww = lerp(w0, w1, u)
    # shadow
    draw_poly(cv, (30,20,20,90), [(x1,y1+w0/2),(ex,ey+ww/2),(ex-12,ey+ww/2+10),(x1-12,y1+w0/2+10)])
    # main carpet polygon
    draw_poly(cv, (152,38,42,255), [(x1,y1-w0/2),(ex,ey-ww/2),(ex,ey+ww/2),(x1,y1+w0/2)])
    # waxed highlight
    draw_line(cv, (206,84,76,150), x1, y1-w0/4, ex, ey-ww/4, 6)
    # gold edging
    draw_line(cv, (216,176,92,255), x1, y1-w0/2, ex, ey-ww/2, 3)
    draw_line(cv, (216,176,92,255), x1, y1+w0/2, ex, ey+ww/2, 3)
    return ex, ey, ww

def draw_pigeon(cv, x, y, s=1.0, walk=0.0, flap=0.0, head_bob=0.0, puffed=1.0, facing=1):
    cv.save()
    cv.translate(x,y)
    cv.scale(s*facing, s)
    draw_oval(cv, (20,20,24,70), -26, -4, 54, 12)
    # feet
    for i, off in enumerate([-12, 12]):
        step = math.sin(walk*math.tau + i*math.pi) * 6
        draw_line(cv, (206,104,84,255), off, -10, off+step*0.4, 0, 4)
        for t in range(3):
            draw_line(cv, (206,104,84,255), off+step*0.4, 0, off+step*0.4+(t-1)*7, 4, 3)
    # tail
    draw_poly(cv, (74,86,102,255), [(-22,-38),(-62,-26),(-56,-18),(-20,-24)])
    # body
    draw_oval(cv, (108,122,142,255), -30, -62*puffed, 70, 56*puffed)
    draw_oval(cv, (142,156,172,255), -18, -54, 38, 34)
    # iridescent neck
    draw_oval(cv, (98,168,142,255), 16, -70, 26, 30)
    draw_oval(cv, (150,104,170,120), 20, -64, 18, 16)
    # head
    hy = -78 + head_bob*4
    draw_circle(cv, (124,138,158,255), 30, hy, 17)
    draw_circle(cv, (22,22,26,255), 36, hy-4, 3.4)
    draw_circle(cv, (255,255,255,255), 37, hy-5, 1.2)
    draw_poly(cv, (214,168,96,255), [(44, hy-2),(60, hy+2),(44, hy+6)])
    # wing
    wing_y = -56
    draw_oval(cv, (74,88,108,255), -22, wing_y, 48, 30)
    if flap > 0:
        cv.save()
        cv.translate(-6, wing_y+4)
        cv.rotate(-flap*64)
        draw_oval(cv, (92,106,128,255), -46, -12, 52, 22)
        draw_line(cv, (62,74,92,255), -44, -2, 6, -2, 3)
        cv.restore()
    # chest feather lines
    draw_line(cv, (86,100,120,255), -6, -50, 24, -44, 2)
    draw_line(cv, (86,100,120,255), -8, -40, 22, -34, 2)
    cv.restore()

def draw_cake(cv, x, y, s=1.0, reveal=1.0, bloom=0.0, missing=0.0):
    cv.save()
    cv.translate(x,y)
    cv.scale(s,s)
    # napkin
    draw_poly(cv, (238,224,192,255), [(-130,20),(140,30),(96,120),(-150,112)])
    draw_poly(cv, (214,192,154,255), [(-130,20),(140,30),(136,42),(-132,32)])
    # crest on napkin
    draw_circle(cv, (150,102,62,255), 40, 92, 22)
    draw_circle(cv, (206,168,88,255), 40, 92, 15)
    draw_line(cv, (206,168,88,255), 40, 78, 40, 106, 2)
    draw_line(cv, (206,168,88,255), 28, 92, 52, 92, 2)
    # plate
    draw_oval(cv, (248,244,232,255), -80, 14, 230, 60)
    draw_oval(cv, (216,208,192,255), -74, 18, 218, 48)
    # cake body
    draw_poly(cv, (146,86,52,255), [[-50,-40],[80,-30],[84,30],[-54,20]])
    draw_poly(cv, (252,244,226,255), [[-54,-46],[84,-36],[80,-20],[-50,-30]])
    draw_poly(cv, (110,62,38,255), [[-50,-40],[80,-30],[80,-18],[-50,-28]])
    # frosting drip
    draw_curve(cv, (255,252,240,255), [(-40,-26),(-20,-8),(0,-24),(20,-6),(40,-22),(62,-8),(78,-22)], 8)
    # raisins visible
    if reveal > 0.05:
        for i, (rx, ry) in enumerate([(-24,-10),(8,-2),(36,-12),(62,-4)]):
            if i >= 3 and missing > 0.5:
                continue
            draw_oval(cv, (54,34,30,255), rx-7, ry-5, 14, 10)
            draw_circle(cv, (96,70,60,255), rx-3, ry-3, 1.8)
    # pile of picked raisins beside slice
    if missing > 0.05:
        for i in range(4):
            px = 112 + (i%2)*16
            py = 54 + (i//2)*10
            draw_oval(cv, (52,32,28,255), px, py, 14, 10)
            draw_circle(cv, (98,72,62,255), px+4, py+2, 1.7)
        draw_curve(cv, (206,168,88,160), [(-40,-40),(-10,-52),(30,-50),(70,-38)], 5)
    if bloom > 0:
        draw_circle(cv, (255,224,150, int(46*bloom)), -10, -10, 110)
    cv.restore()

def draw_coin(cv, x, y, r=14, rot=0.0, flash=0.0):
    cv.save()
    cv.translate(x,y)
    cv.rotate(rot)
    rw = max(2, abs(math.cos(rot*0.15))*r)
    draw_oval(cv, (158,96,54,255), -rw, -r, rw*2, r*2)
    draw_oval(cv, (204,140,76,255), -rw*0.72, -r*0.72, rw*1.44, r*1.44)
    draw_line(cv, (236,188,120,255), -rw*0.4, -r*0.4, rw*0.4, r*0.4, 2)
    pass
    if flash > 0:
        for a in range(6):
            ang = a*math.pi/3 + rot*0.2
            draw_line(cv, (255,250,222,int(220*flash)), math.cos(ang)*r*0.8, math.sin(ang)*r*0.8,
                      math.cos(ang)*r*2.2, math.sin(ang)*r*2.2, 2.4)
    cv.restore()

def draw_cap(cv, x, y, s=1.0, tilt=0.0):
    cv.save()
    cv.translate(x,y)
    cv.rotate(tilt)
    cv.scale(s,s)
    draw_oval(cv, (22,24,32,255), -34, -8, 68, 34)
    draw_rect(cv, (28,30,40,255), -32, -4, 64, 18, r=5)
    draw_rect(cv, (186,152,74,255), -32, 8, 64, 4)
    draw_oval(cv, (12,12,16,255), -40, 4, 80, 14)
    draw_circle(cv, (222,188,102,255), 0, -4, 6)
    cv.restore()

def draw_blair(cv, x, y, s=1.0, facing=1, turn_eyes=0.0, brow_up=0.0, arms_crossed=1.0,
               notebook=1.0, walk=0.0, head_turn=0.0):
    cv.save()
    cv.translate(x,y)
    cv.scale(s*facing, s)
    draw_oval(cv, (20,20,24,70), -34, -4, 70, 14)
    # legs and ribbon shoes
    for i, sx in enumerate([-13,13]):
        sw = math.sin(walk*math.tau+i*math.pi)*7
        draw_line(cv, (34,38,64,255), sx, -104, sx+sw, -10, 11)
        draw_oval(cv, (88,44,54,255), sx+sw-14, -12, 28, 12)
        draw_line(cv, (232,196,206,255), sx+sw-6, -12, sx+sw-2, -22, 2)
        draw_line(cv, (232,196,206,255), sx+sw+4, -12, sx+sw+8, -22, 2)
    # coat-dress
    draw_poly(cv, (40,52,114,255), [(-24,-152),(24,-152),(36,-96),(-36,-96)])
    draw_poly(cv, (34,44,100,255), [(-34,-96),(34,-96),(48,-22),(-48,-22)])
    draw_line(cv, (228,214,186,255), 0, -150, 0, -24, 3)
    draw_circle(cv, (222,202,160,255), 0, -112, 4)
    # collar
    draw_poly(cv, (236,230,214,255), [(-16,-152),(16,-152),(8,-136),(-8,-136)])
    # notebook held to chest
    if notebook > 0.2:
        draw_rect(cv, (198,168,132,255), -26, -132, 52, 62, r=4)
        draw_line(cv, (120,96,72,255), -26, -126, 26, -126, 2)
        for i in range(4):
            draw_line(cv, (150,124,94,255), -18, -118-i*10, 16, -118-i*10, 2)
    # arms
    if arms_crossed > 0.5:
        draw_line(cv, (40,52,114,255), -24, -142, 8, -108, 13)
        draw_line(cv, (40,52,114,255), 24, -142, -8, -116, 13)
        draw_oval(cv, (212,162,120,255), -14, -122, 18, 16)
        draw_oval(cv, (212,162,120,255), 0, -128, 18, 16)
    else:
        draw_line(cv, (40,52,114,255), -24, -142, -34, -100, 12)
        draw_line(cv, (40,52,114,255), 24, -142, 34, -102, 12)
        draw_oval(cv, (212,162,120,255), -44, -102, 18, 18)
        draw_oval(cv, (212,162,120,255), 24, -104, 18, 18)
    # head
    cv.save()
    cv.translate(0, -156)
    cv.rotate(head_turn*12)
    draw_oval(cv, (214,166,124,255), -34, -46, 68, 78)
    # bobbed black hair
    draw_oval(cv, (22,20,24,255), -40, -56, 80, 48)
    draw_poly(cv, (22,20,24,255), [(-40,-28),(-28,-12),(-24,-34)])
    draw_poly(cv, (22,20,24,255), [(40,-28),(28,-12),(24,-34)])
    # sharp nose
    draw_poly(cv, (192,142,104,255), [(-4,-18),(10,-4),(0,4),(-8,-2)])
    # almond eyes
    draw_oval(cv, (250,249,246,255), -26, -22, 20, 13)
    draw_oval(cv, (250,249,246,255), 6, -22, 20, 13)
    ex = turn_eyes*5
    draw_circle(cv, (24,22,24,255), -16+ex, -16, 4.6)
    draw_circle(cv, (24,22,24,255), 16+ex, -16, 4.6)
    draw_circle(cv, (255,255,255,255), -14+ex, -18, 1.5)
    draw_circle(cv, (255,255,255,255), 18+ex, -18, 1.5)
    # arched brows
    by = -32 - brow_up*7
    draw_curve(cv, (30,26,26,255), [(-28,by+3),(-18,by-4),(-6,by+1)], 3.6)
    draw_curve(cv, (30,26,26,255), [(6,by+1),(18,by-4),(28,by+3)], 3.6)
    # mouth
    if brow_up > 0.5:
        draw_oval(cv, (92,44,42,255), -6, 10, 13, 10)
        draw_oval(cv, (238,228,224,255), -3, 12, 8, 4)
    else:
        draw_curve(cv, (96,46,44,255), [(-8,12),(0,10),(8,12)], 3)
    cv.restore()
    cv.restore()

def draw_gus(cv, x, y, s=1.0, facing=1, point=0.0, tape_hold=0.0, kneel=0.0,
             smile=1.0, walk=0.0, reach=0.0, head_tilt=0.0, speak=0.0, hand_l=None, hand_r=None):
    if hand_l is not None: hand_l=_local_point(hand_l,x,y,s,facing)
    if hand_r is not None: hand_r=_local_point(hand_r,x,y,s,facing)
    cv.save()
    cv.translate(x,y)
    cv.scale(s*facing, s)
    draw_oval(cv, (20,20,24,70), -44, -4, 92, 16)
    # legs
    if kneel > 0.5:
        draw_line(cv, (66,74,90,255), -16, -70, -40, -10, 18)
        draw_line(cv, (66,74,90,255), 16, -70, 38, -20, 18)
        draw_oval(cv, (132,92,58,255), -56, -14, 40, 16)
        draw_oval(cv, (132,92,58,255), 22, -24, 40, 16)
        draw_rect(cv, (56,48,42,255), -56, -2, 40, 6, r=2)
    else:
        for i, sx in enumerate([-16, 16]):
            sw = math.sin(walk*math.tau+i*math.pi)*8
            draw_line(cv, (66,74,90,255), sx, -100, sx+sw, -10, 18)
            draw_oval(cv, (132,92,58,255), sx+sw-18, -14, 38, 16)
            draw_rect(cv, (56,48,42,255), sx+sw-18, -2, 38, 6, r=2)
    # torso denim jacket
    draw_poly(cv, (76,104,136,255), [(-32,-172),(30,-172),(36,-96),(-38,-96)])
    # shirt
    draw_poly(cv, (224,210,176,255), [(-12,-170),(10,-170),(14,-100),(-14,-100)])
    # patch details
    draw_rect(cv, (168,120,74,255), -28, -146, 22, 20, r=3)
    draw_rect(cv, (168,120,74,255), 8, -134, 20, 18, r=3)
    # belt pouch
    draw_rect(cv, (148,94,50,255), -46, -104, 34, 28, r=6)
    draw_line(cv, (92,58,34,255), -46, -94, -12, -94, 2)
    # arms
    sh_l = (-28, -160)
    sh_r = (28, -160)
    if point > 0.5:
        el_r = (sh_r[0]+44, sh_r[1]+6)
        wr_r = (el_r[0]+44, el_r[1]-4)
    else:
        el_r = (sh_r[0]+20, sh_r[1]+36)
        wr_r = (el_r[0]+8, el_r[1]+38)
    if hand_r is not None:
        wr_r=hand_r;el_r=_elbow(sh_r,wr_r)
    draw_line(cv, (68,94,124,255), sh_r[0], sh_r[1], el_r[0], el_r[1], 15)
    draw_line(cv, (72,98,128,255), el_r[0], el_r[1], wr_r[0], wr_r[1], 13)
    draw_oval(cv, (206,154,112,255), wr_r[0]-9, wr_r[1]-8, 18, 18)
    if point > 0.5:
        draw_line(cv, (206,154,112,255), wr_r[0]+6, wr_r[1]-2, wr_r[0]+26, wr_r[1]-6, 5)
    # left arm
    el_l = (sh_l[0]-18-reach*10, sh_l[1]+36)
    wr_l = (el_l[0]+4+reach*28, el_l[1]+34-reach*14)
    if hand_l is not None:
        wr_l=hand_l;el_l=_elbow(sh_l,wr_l,-1)
    draw_line(cv, (76,104,136,255), sh_l[0], sh_l[1], el_l[0], el_l[1], 15)
    draw_line(cv, (80,108,140,255), el_l[0], el_l[1], wr_l[0], wr_l[1], 13)
    draw_oval(cv, (206,154,112,255), wr_l[0]-9, wr_l[1]-8, 18, 18)
    if tape_hold > 0.2:
        draw_oval(cv, (196,198,202,255), wr_l[0]-16, wr_l[1]-18, 30, 30)
        draw_oval(cv, (238,240,242,255), wr_l[0]-8, wr_l[1]-10, 14, 14)
        draw_line(cv, (150,152,158,255), wr_l[0]-16, wr_l[1]-6, wr_l[0]+12, wr_l[1]-6, 2)
    # head
    cv.save()
    cv.translate(0, -188)
    cv.rotate(head_tilt)
    # beanie
    draw_oval(cv, (204,158,68,255), -40, -62, 80, 48)
    draw_rect(cv, (176,132,52,255), -42, -30, 84, 18, r=8)
    # face
    draw_oval(cv, (214,166,122,255), -38, -34, 76, 70)
    # big friendly nose
    draw_oval(cv, (188,136,98,255), -10, -12, 22, 20)
    # eyes
    draw_oval(cv, (250,249,246,255), -28, -20, 20, 14)
    draw_oval(cv, (250,249,246,255), 8, -20, 20, 14)
    draw_circle(cv, (24,22,24,255), -18, -13, 4.8)
    draw_circle(cv, (24,22,24,255), 18, -13, 4.8)
    # thick brows
    draw_line(cv, (30,26,22,255), -30, -30, -8, -34, 6)
    draw_line(cv, (30,26,22,255), 8, -34, 30, -30, 6)
    # freckles
    for fx, fy in [(-22,-4),(-12,2),(-2,-6),(12,-2),(22,2)]:
        draw_circle(cv, (168,116,86,255), fx, fy, 1.5)
    # mouth
    if speak > 0.5:
        draw_oval(cv, (86,42,38,255), -8, 12, 18, 15)
        draw_oval(cv, (232,216,206,255), -4, 14, 10, 5)
    elif smile > 0.5:
        draw_curve(cv, (90,46,40,255), [(-12,10),(0,17),(12,10)], 3)
    else:
        draw_curve(cv, (90,46,40,255), [(-10,14),(0,13),(10,14)], 3)
    cv.restore()
    cv.restore()

def draw_chase(cv, x, y, s=1.0, facing=1, lean=0.0, mock=0.0, coin_reach=0.0,
               hand_out=0.0, laugh=0.0, brow=0.0, hand_r=None):
    if hand_r is not None: hand_r=_local_point(hand_r,x,y,s,facing,lean*12)
    cv.save()
    cv.translate(x,y)
    cv.scale(s*facing, s)
    cv.rotate(lean*12)
    draw_oval(cv, (20,20,24,70), -40, -4, 84, 16)
    # high-top shoes and cargo shorts
    for i, sx in enumerate([-18, 18]):
        draw_line(cv, (214,166,122,255), sx, -64, sx, -16, 14)
        draw_rect(cv, (44,54,86,255), sx-14, -64, 28, 34, r=4)
        draw_oval(cv, (232,228,218,255), sx-18, -18, 36, 18)
        draw_rect(cv, (176,172,164,255), sx-18, -6, 36, 5, r=2)
        draw_line(cv, (206,80,64,255), sx-6, -30, sx+6, -26, 3)
    # hoodie broad torso
    draw_poly(cv, (176,52,48,255), [(-38,-168),(34,-168),(40,-62),(-42,-62)])
    draw_poly(cv, (146,110,50,255), [(-12,-166),(10,-166),(12,-114),(-14,-114)])
    # hood
    draw_oval(cv, (146,42,40,255), -26, -180, 52, 30)
    # arms
    sh_l = (-32, -158)
    sh_r = (30, -158)
    if coin_reach > 0.2 or hand_out > 0.2:
        el_r = (sh_r[0]+34+hand_out*24, sh_r[1]+22-coin_reach*8)
        wr_r = (el_r[0]+34+hand_out*34, el_r[1]+8-coin_reach*14)
    else:
        el_r = (sh_r[0]+22, sh_r[1]+34)
        wr_r = (el_r[0]+6, el_r[1]+36)
    if hand_r is not None:
        wr_r=hand_r;el_r=_elbow(sh_r,wr_r)
    draw_line(cv, (160,46,44,255), sh_r[0], sh_r[1], el_r[0], el_r[1], 17)
    draw_line(cv, (168,50,46,255), el_r[0], el_r[1], wr_r[0], wr_r[1], 15)
    draw_oval(cv, (214,166,122,255), wr_r[0]-10, wr_r[1]-9, 20, 20)
    for k in range(3):
        draw_line(cv, (176,128,90,255), wr_r[0]+4+k*4, wr_r[1]+2, wr_r[0]+6+k*4, wr_r[1]+12, 2.6)
    # left hand on hip
    el_l = (sh_l[0]-30, sh_l[1]+24)
    wr_l = (-36, -86)
    draw_line(cv, (176,52,48,255), sh_l[0], sh_l[1], el_l[0], el_l[1], 17)
    draw_line(cv, (184,56,50,255), el_l[0], el_l[1], wr_l[0], wr_l[1], 15)
    draw_oval(cv, (214,166,122,255), wr_l[0]-10, wr_l[1]-9, 20, 20)
    # head
    cv.save()
    cv.translate(0, -188)
    # cowlick
    draw_poly(cv, (226,182,94,255), [(-4,-58),(8,-86),(16,-54)])
    draw_oval(cv, (226,182,94,255), -34, -56, 68, 40)
    draw_oval(cv, (214,166,122,255), -34, -30, 68, 66)
    # freckles
    for fx, fy in [(-20,-6),(-8,0),(6,-8),(18,-4),(24,4)]:
        draw_circle(cv, (170,120,90,255), fx, fy, 1.6)
    # snub nose
    draw_circle(cv, (188,138,102,255), 0, -8, 9)
    # eyes
    eh = 14*(1.0-0.7*laugh)
    if eh < 2:
        eh = 2
    draw_oval(cv, (250,249,246,255), -26, -22, 20, eh)
    draw_oval(cv, (250,249,246,255), 8, -22, 20, eh)
    if laugh < 0.7:
        draw_circle(cv, (24,22,24,255), -16, -16, 4.6)
        draw_circle(cv, (24,22,24,255), 18, -16, 4.6)
    else:
        draw_curve(cv, (24,22,24,255), [(-24,-16),(-16,-22),(-8,-16)], 3)
        draw_curve(cv, (24,22,24,255), [(10,-16),(18,-22),(26,-16)], 3)
    # thick brows
    draw_line(cv, (44,34,26,255), -30, -34-brow*4, -6, -28+brow*2, 6)
    draw_line(cv, (44,34,26,255), 8, -28+brow*2, 32, -34-brow*4, 6)
    # mouth
    if laugh > 0.4:
        draw_oval(cv, (86,38,34,255), -14, 8, 30, 20)
        draw_rect(cv, (250,248,240,255), -10, 10, 22, 7, r=2)
        draw_oval(cv, (206,96,90,255), -4, 18, 12, 8)
    elif mock > 0.4:
        draw_curve(cv, (92,42,36,255), [(-14,12),(0,18),(16,10)], 3.4)
        draw_line(cv, (74,32,28,255), 14, 10, 20, 6, 2)
    else:
        draw_curve(cv, (92,42,36,255), [(-12,12),(0,15),(12,12)], 3)
    cv.restore()
    cv.restore()

def draw_backkid(cv, x, y, s=1.0, variant=0, laugh=0.0, turn=0.0):
    cv.save()
    cv.translate(x,y)
    cv.scale(s,s)
    draw_oval(cv, (20,20,24,56), -30, -4, 62, 12)
    # legs planted
    draw_line(cv, (54,58,70,255), -12, -84, -14, -6, 12)
    draw_line(cv, (54,58,70,255), 12, -84, 14, -6, 12)
    draw_oval(cv, (60,54,48,255), -24, -10, 22, 12)
    draw_oval(cv, (60,54,48,255), 4, -10, 22, 12)
    accents = [(86,142,140,255),(126,96,158,255),(150,74,74,255),(86,140,88,255)]
    bodyc = accents[variant % 4]
    draw_poly(cv, bodyc, [(-24,-152),(22,-152),(28,-78),(-30,-78)])
    draw_poly(cv, (228,218,196,255), [(-8,-150),(8,-150),(10,-84),(-10,-84)])
    # laugher motion
    bounce = math.sin(laugh*math.tau)*4
    # head
    cv.save()
    cv.translate(0, -164 + bounce)
    cv.rotate(turn*10)
    skin = (214,166,124,255) if variant % 2 == 0 else (176,122,86,255)
    draw_oval(cv, skin, -28, -34, 56, 56)
    # hair variants
    if variant == 0:
        draw_oval(cv, (58,38,28,255), -34, -48, 68, 36)
        draw_circle(cv, (58,38,28,255), 0, -54, 12)
    elif variant == 1:
        draw_oval(cv, (38,30,26,255), -32, -46, 64, 32)
        # glasses
        draw_circle(cv, (46,50,58,255), -14, -8, 11, 3)
        draw_circle(cv, (46,50,58,255), 12, -8, 11, 3)
        draw_line(cv, (46,50,58,255), -3, -8, 1, -8, 3)
    elif variant == 2:
        draw_oval(cv, (42,36,30,255), -26, -48, 52, 20)
    else:
        draw_oval(cv, (52,34,26,255), -32, -46, 64, 30)
        draw_oval(cv, (52,34,26,255), 18, -58, 26, 26)
    # eyes (squint when laughing)
    if laugh > 0.4:
        draw_curve(cv, (28,24,22,255), [(-20,-10),(-12,-16),(-4,-10)], 2.6)
        draw_curve(cv, (28,24,22,255), [(4,-10),(12,-16),(20,-10)], 2.6)
        draw_oval(cv, (90,44,40,255), -10, 6, 20, 14)
    else:
        draw_circle(cv, (24,22,24,255), -12, -10, 3.8)
        draw_circle(cv, (24,22,24,255), 12, -10, 3.8)
        draw_curve(cv, (92,50,44,255), [(-8,8),(0,10),(8,8)], 2.4)
    cv.restore()
    # hands double over / slap knee
    arm_y = -100 + laugh*10
    if laugh > 0.35:
        draw_line(cv, bodyc, -22, -128, -30, arm_y+20, 11)
        draw_line(cv, bodyc, 20, -128, 28, arm_y+24, 11)
        draw_oval(cv, skin, -40, arm_y+18, 18, 16)
        draw_oval(cv, skin, 18, arm_y+22, 18, 16)
    else:
        draw_line(cv, bodyc, -22, -128, -30, -96, 11)
        draw_line(cv, bodyc, 20, -128, 28, -98, 11)
        draw_oval(cv, skin, -40, -98, 18, 16)
        draw_oval(cv, skin, 18, -100, 18, 16)
    cv.restore()

def draw_rain_sparkles(cv, x, y, u):
    if u <= 0.0 or u >= 1.0:
        return
    for i in range(7):
        a = i*0.9 + u*4
        d = 18 + u*56
        sx = x + math.cos(a)*d
        sy = y - u*70 - math.sin(a)*18
        r = 2.2*(1.0-u)+0.6
        draw_circle(cv, (255,236,176,int(220*(1.0-u))), sx, sy, r)
        draw_line(cv, (255,244,200,int(180*(1.0-u))), sx-4, sy, sx+4, sy, 1.5)
        draw_line(cv, (255,244,200,int(180*(1.0-u))), sx, sy-4, sx, sy+4, 1.5)

def draw_hand_enter(cv, x, y, s=1.0, rot=0.0):
    cv.save()
    cv.translate(x,y)
    cv.rotate(rot)
    cv.scale(s,s)
    draw_poly(cv, (210,162,122,255), [(30,-14),(96,-40),(120,-10),(54,14)])
    for i in range(4):
        draw_oval(cv, (218,170,128,255), 4+i*14, 2+ (i%2)*5, 20, 12)
        draw_rect(cv, (218,170,128,255), 6+i*13, 4, 10, 26, r=5)
    draw_rect(cv, (228,180,136,255), -22, -6, 42, 20, r=8)
    cv.restore()

def draw_goal_keeper(cv, x, y, s=1.0, dive=0.0):
    cv.save()
    cv.translate(x,y)
    cv.rotate(dive*58)
    cv.scale(s,s)
    draw_line(cv, (54,62,80,255), 0, -90, -36, -34, 14)
    draw_line(cv, (54,62,80,255), 0, -90, 34, -40, 14)
    draw_poly(cv, (76,146,86,255), [(-22,-158),(20,-158),(26,-88),(-26,-88)])
    draw_circle(cv, (214,166,122,255), 0, -178, 26)
    draw_line(cv, (222,170,126,255), -18, -146, -64, -164, 12)
    draw_line(cv, (222,170,126,255), 18, -146, 64, -142, 12)
    cv.restore()

def draw_soccer_ball(cv, x, y, r=16):
    draw_circle(cv, (246,246,244,255), x, y, r)
    draw_circle(cv, (44,44,48,255), x, y, r*0.38)
    for i in range(5):
        a = i*math.tau/5
        draw_circle(cv, (58,58,62,255), x+math.cos(a)*r*0.68, y+math.sin(a)*r*0.68, r*0.18)

def draw_fancy_vignette(cv, x, y, s=1.0, u=0.0):
    # quick imaginary refined clothing vignette
    cv.save()
    cv.translate(x,y)
    cv.scale(s,s)
    a = int(220*smooth(u))
    draw_oval(cv, (255,232,164,int(90*smooth(u))), -130, -130, 260, 240)
    # tuxedo-like silhouette
    draw_poly(cv, (240,224,186,a), [(-44,-86),(44,-86),(66,-10),(-66,-10)])
    draw_poly(cv, (28,26,30,a), [(-44,-86),(-14,-86),(0,-30),(-56,-20)])
    draw_poly(cv, (28,26,30,a), [(44,-86),(14,-86),(0,-30),(56,-20)])
    draw_poly(cv, (250,246,238,a), [(-10,-84),(10,-84),(4,-30),(-4,-30)])

    draw_line(cv, (216,176,92,a), -34, -70, -4, -40, 3)
    draw_line(cv, (216,176,92,a), 34, -70, 4, -40, 3)
    draw_rect(cv, (246,240,226,a), -22, -78, 44, 26, r=4)
    for i in range(3):
        draw_circle(cv, (236,206,130,a), 0, -84+i*8, 3)
    draw_rect(cv, (140,32,40,a), -6, -70, 12, 38, r=3)
    # velvet sleeve cuff daggers
    for sgn in (-1, 1):
        draw_poly(cv, (240,232,210,a), [(sgn*58,-6),(sgn*70,-26),(sgn*64,2)])
        draw_circle(cv, (220,182,100,a), sgn*64, -12, 5)
    # stitching sparkle ring
    for i in range(8):
        ang = i*math.pi/4 + u*2.4
        rr = 88 + 16*math.sin(u*6 + i)
        px = math.cos(ang)*rr
        py = -42 + math.sin(ang)*rr*0.62
        c = (255,244,200,int(200*smooth(u)*max(0.0, math.sin(i*1.9+u*5))))
        draw_circle(cv, c, px, py, 2.2)
    cv.restore()

SHOTS = [
    {"start": 0.0, "end": 4.25, "title": "Billionaire in Disguise Hook"},
    {"start": 4.25, "end": 6.4, "title": "The Back Kids"},
    {"start": 6.4, "end": 9.1, "title": "Ride Coming In"},
    {"start": 9.1, "end": 11.36, "title": "Real Gold"},
    {"start": 11.36, "end": 14.0, "title": "Watch the Wheels"},
    {"start": 14.0, "end": 16.2, "title": "Nobody Turns"},
    {"start": 16.2, "end": 19.2, "title": "Buy Some Shoes"},
    {"start": 19.2, "end": 23.48, "title": "One Whole Cent"},
    {"start": 23.48, "end": 28.62, "title": "Do That Again"},
    {"start": 28.62, "end": 34.93, "title": "Birthday Cake Memory"},
    {"start": 34.93, "end": 40.54, "title": "Crest and Secret"},
    {"start": 40.54, "end": 45.0, "title": "Red Carpet Rolls"},
    {"start": 45.0, "end": 49.75, "title": "Winston Keeps Secrets"},
    {"start": 49.75, "end": 54.64, "title": "Your Jet Is Ready"},
    {"start": 54.64, "end": 60.52, "title": "Three Seconds to Explain"},
    {"start": 60.52, "end": 68.12, "title": "Winston's Deepest Bow"},
    {"start": 68.12, "end": 72.73, "title": "Pigeon Flies First Class"},
    {"start": 72.73, "end": 78.08, "title": "Does He Get a Pilot?"},
    {"start": 78.08, "end": 84.0, "title": "Why Is Carpet Pointing at Him"},
    {"start": 84.0, "end": 86.56, "title": "At the Classroom Door"},
    {"start": 86.56, "end": 89.54, "title": "At Home, Doors Know You"},
    {"start": 89.54, "end": 92.45, "title": "Back to School"},
    {"start": 92.45, "end": 95.56, "title": "Wave and Wait"},
    {"start": 95.56, "end": 97.16, "title": "Still Closed"},
    {"start": 97.16, "end": 101.38, "title": "Push Door"},
    {"start": 101.38, "end": 107.0, "title": "Loose Sleeve"},
    {"start": 107.0, "end": 109.95, "title": "Practical Wisdom"},
    {"start": 109.95, "end": 116.8, "title": "Quick Vignette"},
    {"start": 116.8, "end": 120.0, "title": "Hold Still"},
]

_SKIN = (176,120,82,255)

_JACKET = (85,105,60,255)

_SHIRT = (228,214,180,255)

_PANTS = (54,58,64,255)

_SHOE = (70,60,48,255)

def _step_to(x0, x1, u, n=4):
    u = clamp(u)
    f = u*n
    i = int(math.floor(f))
    fr = f - i
    if i >= n:
        return x1, 0.0
    seg = (x1-x0)/n
    x = x0 + seg*i + seg*smooth(fr)
    # feet hop profile
    return x, math.sin(fr*math.pi)

def stage_hook(cv, t, lt=0):
    u = clamp(t/4.25)
    e = eio(u)
    cv.save()
    # slow push
    cv.translate(640, 380)
    cv.scale(1.02+0.05*e, 1.02+0.05*e)
    cv.translate(-640, -360)
    cv.drawImage(bg_cafeteria(), 0, 0)
    # ground contact line for cafeteria walkers ~ y=592
    gy = 592
    # main protagonist walks toward camera-left then stops and looks back
    px, hop = _step_to(760, 500, smooth(u*1.4))
    stride = math.sin(u*11.0)*0.8
    body(cv, px, gy, 1.45, facing=-1, jacket=_JACKET, shirt=_SHIRT, pants=_PANTS,
         shoe=_SHOE, arm_swing=stride*(1.0-0.5*e), leg_l=stride*0.5, leg_r=-stride*0.5,
         head_tilt=lerp(0, -8, smooth(u*2.2)), jump=-abs(hop)*10)
    # two-schoolmates gossip behind, pointing and whispering
    for i, (bx, var) in enumerate([(300, 0), (360, 2), (1020, 1), (1080, 3)]):
        bob = math.sin(t*3.0+i*1.3)*3
        draw_backkid(cv, bx, gy-4+ (i%2)*6, 1.16+0.04*i, variant=var,
                     laugh=0.5+0.5*math.sin(t*2.4+i), turn=math.sin(t*1.7+i)*0.4)
    # subtle speech-whisper arcs
    for i in range(3):
        a = (t*0.8+i*0.33) % 1.0
        draw_circle(cv, (255,255,255,int(80*(1-a))), 300+ (a*40), gy-260- i*14, 6+ a*14, 2.5)
    cv.restore()
    # hook caption
    draw_rect(cv, (0,0,0,120), 0, 640, 1280, 80)
    pass

def stage_backkids(cv, t, lt):
    u = clamp(lt/2.15)
    cv.save()
    cv.translate(640, 360)
    cv.scale(1.16+0.05*eio(u), 1.16+0.05*eio(u))
    cv.translate(-620, -330)
    cv.drawImage(bg_cafeteria(), 0, 0)
    gy = 600
    # framing closer on the back kids, protagonist shoulder foreground
    for i, (bx, var) in enumerate([(300, 1), (430, 0), (560, 3), (690, 2)]):
        laugh = 0.65 + 0.35*math.sin(t*4.2+i*0.9)
        draw_backkid(cv, bx, gy + (i%2)*8, 1.34, variant=var, laugh=laugh,
                     turn=math.sin(t*2.6+i)*0.55)
    # foreground protagonist's back shoulder + ear (full body is off camera edge so we keep simple partial? Avoid duplicates: place actual protagonist to the right, back view)
    body(cv, 1010, 620, 1.6, facing=-1, jacket=_JACKET, shirt=_SHIRT, pants=_PANTS, shoe=_SHOE,
         arm_swing=0.0, head_tilt=6, patch=True)
    cv.restore()
    draw_rect(cv, (0,0,0,110), 0, 650, 1280, 70)
    pass

def stage_limo_in(cv, t, lt):
    u = clamp(lt/2.7)
    cv.save()
    cv.drawImage(bg_field(), 0, 0)
    # limo drives in from right to left, gold glint, wheels roll
    lx = lerp(1520, 720, eio(u))
    roll = lx/34.0
    gy = 604
    # put limo behind the small bystanders (drawn first)
    draw_limo(cv, lx, gy, 1.18, wheel_angle=roll, facing=-1, glint=0.4+0.6*math.sin(t*6.0)**2)
    # three students in foreground near field edge, do not turn
    for i, (bx, var) in enumerate([(250, 0), (350, 2), (1080, 1)]):
        bob = math.sin(t*2.0+i)*2
        draw_backkid(cv, bx, 700 + bob, 1.3, variant=var, laugh=0.2+0.1*math.sin(t*1.3+i), turn=0)
    # soccer ball bearing towards camera
    bx = lerp(1240, 1040, eio(u))
    draw_soccer_ball(cv, bx, 660 - math.sin(u*math.pi)*40, 20)
    cv.restore()
    # small golden glint sparkles near hood
    draw_rain_sparkles(cv, lx-140, gy-120, (t*0.9)%1.0)
    pass

def stage_gold(cv, t, lt):
    u = clamp(lt/2.26)
    cv.save()
    cv.translate(640, 360)
    cv.scale(1.22+0.06*eio(u), 1.22+0.06*eio(u))
    cv.translate(-640, -360)
    cv.drawImage(bg_field(), 0, 0)
    gy = 604
    lx = 640 + 50*math.sin(u*math.pi)
    draw_limo(cv, lx, gy+40, 1.85, wheel_angle=0.4, facing=-1, glint=0.5+0.5*math.sin(t*7)**2)
    cv.restore()
    # gold shine sweep
    sweep = (u*1.6) % 1.0
    draw_rect(cv, (255,240,190,int(80*(1-sweep))), 980-sweep*420, 300, 60, 180, r=30)
    pass

def stage_wheels(cv, t, lt):
    u = clamp(lt/2.64)
    cv.save()
    cv.drawImage(bg_field(), 0, 0)
    gy = 612
    lx = lerp(1320, 760, smooth(u))
    roll = lx/26.0
    draw_limo(cv, lx, gy, 1.42, wheel_angle=roll, facing=-1, glint=0.2)
    # ground contact dust
    for i in range(4):
        a = (u*1.5+i*0.25)%1.0
        draw_circle(cv, (214,210,196,int(70*(1-a))), lx-170, gy-2 - a*14, 8+a*22)
    # foreground grass tufts passing
    for i in range(5):
        gx = ((i*280 - (t*180)) % 1500) - 100
        draw_poly(cv, (62,110,64,255), [(gx,720),(gx+16,700),(gx+30,720)])
    # goal keeper far right seen past car later
    draw_goal_keeper(cv, 1120, 620, 1.0, dive=0.25+0.25*math.sin(t*2.0))
    pass

def stage_nobody(cv, t, lt):
    u = clamp(lt/2.2)
    cv.save()
    cv.drawImage(bg_field(), 0, 0)
    gy = 606
    # limo passes REAR while nobody turns (students face away from limo)
    lx = lerp(640, -340, smooth(u))
    roll = -lx/24.0
    draw_limo(cv, lx, gy - 30, 1.1, wheel_angle=roll, facing=-1, glint=0.35)
    for i, (bx, var) in enumerate([(180,0),(300,3),(430,1),(980,2),(1100,0)]):
        draw_backkid(cv, bx, 700, 1.34, variant=var, laugh=0.14+
                     0.06*math.sin(t*1.2+i), turn=0)
    # foreground empty shoes hint and calm blink
    pass

def stage_cake_memory(cv, t, lt):
    u = clamp(lt/6.31)
    cv.save()
    cv.drawImage(bg_memory(), 0, 0)
    # close insert of cake slice on napkin (no duplicate protagonist — memory only)
    s = 1.25 + 0.18*eio(clamp(u/0.25))
    # gentle float
    cv.save()
    cv.translate(640, 400)
    cv.scale(s, s)
    cv.translate(-640, -400)
    reveal = smooth(clamp((u-0.55)/0.2))
    missing = smooth(clamp((u-0.82)/0.15))
    draw_cake(cv, 640, 400, 1.0, reveal=reveal, bloom=0.5*bump(clamp((u-0.9)/0.1))+
              0.4*smooth(clamp(u/0.2)), missing=missing)
    cv.restore()
    # hands entering: one home-memory hand (warm glow) chooses raisins
    hand_in = smooth(clamp((u-0.62)/0.18))
    if hand_in > 0.02:
        draw_hand_enter(cv, 640+ -20 + 120*(1-hand_in), 300 + 30*math.sin(t*2.0), 1.0,
                        -18 + math.sin(t*3.0)*6)
    # sparkle trail as raisins picked
    for i in range(4):
        a = (u*1.4+i*0.25)%1.0
        draw_circle(cv, (255,236,176,int(160*(1-a))), 640+(-40+i*36),
                    360 - a*120, 3.2)
    # caption cards per narration
    if u < 0.32:
        cap = "On your birthday, someone slipped you a slice of cake."
    elif u < 0.55:
        cap = "You hate raisins."
    else:
        cap = "They'd picked out every single one."
    pass
    cv.restore()

def stage_crest_secret(cv, t, lt):
    u = clamp(lt/5.61)
    cv.save()
    cv.drawImage(bg_memory(), 0, 0)
    # crest napkin insert then transition to protagonist in memory lockers (bg_memory has desks; use bg_cafeteria for present)
    if u < 0.42:
        k = eio(clamp(u/0.10))
        cv.save()
        cv.translate(640, 380)
        cv.scale(1.4+0.1*k, 1.4+0.1*k)
        cv.translate(-640, -380)
        draw_cake(cv, 640, 430, 1.0, reveal=0.0, bloom=0.35, missing=1.0)
        cv.restore()
        # name blank card
        draw_rect(cv, (244,236,212,240), 730, 190, 230, 60, r=10)
        pass
        pass
    else:
        cv.drawImage(bg_cafeteria(), 0, 0)
        gy = 640
        # protagonist holds napkin to chest, worried
        body(cv, 520, gy, 1.5, facing=1, jacket=_JACKET, shirt=_SHIRT, pants=_PANTS, shoe=_SHOE,
             arm_r=-0.7, arm_l=-0.15, head_tilt=-6+2*math.sin(t*2), patch=True)
        # napkin in hand
        draw_poly(cv, (244,236,212,255), [(590,480),(660,472),(672,536),(582,544)])
        draw_circle(cv, (206,168,88,255), 626, 508, 15)
        draw_circle(cv, (150,102,62,255), 626, 508, 21, 3)
        # two gossipers lean in
        for i, bx in enumerate([900, 1010]):
            draw_backkid(cv, bx, gy, 1.34, variant=(i+1)%4, laugh=0.2+0.15*math.sin(t*2.2+i),
                         turn=-0.5)
        pass
    cv.restore()

def stage_winston_whisper(cv, t, lt):
    u = clamp(lt/4.75)
    cv.save()
    cv.drawImage(bg_courtyard(), 0, 0)
    draw_limo(cv,1090,550,.65,glint=.2)
    draw_carpet(cv,1,670,650,1030,590,30,84)
    gy = 650
    # Winston leans in conspiratorially at left; protagonist stands center-right, pigeon nearby
    bowish = 0.10 + 0.03*math.sin(t*2.0)
    draw_winston(cv, 360, gy, 1.3, facing=1, bow=0.06, cap_hold=0.9, cap_on_head=0.0,
                 shout=0.0, arm_out=0.0, leg=0.0, lean=8)
    body(cv, 760, gy, 1.45, facing=-1, jacket=_JACKET, shirt=_SHIRT, pants=_PANTS, shoe=_SHOE,
         arm_swing=0.0, head_tilt=-4, patch=True)
    # pigeon on carpet between
    draw_pigeon(cv, 590, 636, 0.8, walk=t*1.2, head_bob=0.5, facing=1)
    # "secrets" speech bubble (Winston quiet)
    if u < 0.5:
        bub = smooth(clamp(u/0.08))
        draw_rect(cv, (250,248,240,int(220*bub)), 300, 340, 210, 84, r=22)
        draw_poly(cv, (250,248,240,int(220*bub)), [(420,420),(452,462),(388,424)])
        for i in range(3):
            draw_circle(cv, (120,110,100,int(220*bub)), 356+i*34, 382, 6)
    else:
        # voice down -> LOUD reveal begins near end with sound lines
        k = smooth(clamp((u-0.5)/0.12))
        draw_winston(cv, 360, gy, 1.3, facing=1, bow=0.06, cap_hold=0.9, cap_on_head=0.0,
                     shout=0.1, arm_out=0.0, lean=8)
        for i in range(5):
            a = (t*2.0+i*0.2)%1.0
            draw_line(cv, (255,236,176,int(180*(1-a))),
                      420+i*14, 400, 460+i*22, 372-i*10, 3)
    cv.restore()
    cap = "Winston's wonderful at keeping secrets." if u < 0.52 else "Terrible at keeping his voice down."
    pass

def stage_jet_ready(cv, t, lt):
    u = clamp(lt/4.89)
    cv.save()
    cv.drawImage(bg_courtyard(), 0, 0)
    draw_limo(cv,1090,550,.65,glint=.2)
    draw_carpet(cv,1,670,650,1030,590,30,84)
    gy = 652
    # Winston shouts, hand cupped at mouth, leaning forward; ALL heads turn
    shout = smooth(clamp((u-0.05)/0.12))
    draw_winston(cv, 300, gy, 1.42, facing=1, bow=0.08*shout, cap_hold=0.85*(1-shout),
                 cap_on_head=0.0, shout=shout, arm_out=0.25*shout, leg=0.0, lean=10+6*shout)
    # protagonist freezes
    body(cv, 700, gy, 1.5, facing=-1, jacket=_JACKET, shirt=_SHIRT, pants=_PANTS, shoe=_SHOE,
         arm_swing=0.0, head_tilt=4, patch=True)
    # students turn heads twice, arms fold
    for i, bx in enumerate([930, 1040, 1150]):
        var = i % 4
        draw_backkid(cv, bx, gy, 1.28, variant=var,
                     laugh=0.05, turn=2.0*math.sin(u*math.pi*2 + i*0.4))
    # sound waves
    for i in range(6):
        a = (u*2.2 + i*0.16) % 1.0
        rr = 60 + a*180
        draw_circle(cv, (255,236,176,int(150*(1-a))), 320, gy-300, rr, 3.0)
    cv.restore()
    pass

_TIME = -1.0

_MAIN_LINES = ((26.24, 28.35), (57.68, 60.44), (99.03, 101.345))

def _main_speaking(t=None):
    tt = _TIME if t is None else t
    for a, b in _MAIN_LINES:
        if a <= tt <= b:
            return 0.55 + 0.45 * abs(math.sin((tt - a) * 13.5))
    return 0.0

def _limb(cv, sh, el, wr, col1, col2, w1=15, w2=13, hand=True, facing=1.0):
    draw_line(cv, col1, sh[0], sh[1], el[0], el[1], w1)
    draw_line(cv, col2, el[0], el[1], wr[0], wr[1], w2)
    draw_circle(cv, col1, el[0], el[1], w1 * 0.5)
    if hand:
        draw_oval(cv, _SKIN, wr[0] - 10, wr[1] - 9, 20, 18)
        for k in range(3):
            draw_line(cv, (150, 98, 66, 255), wr[0] + facing * (2 + k * 4), wr[1] + 5,
                      wr[0] + facing * (3 + k * 4), wr[1] + 13, 2.4)
    return wr

def _lean_leg(cv, hip, ankle, knee_bend, pants, shoe, torn=False, leg_w=15.0, foot_w=36.0):
    mx, my = (hip[0] + ankle[0]) * 0.5, (hip[1] + ankle[1]) * 0.5
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    kx, ky = mx + nx * knee_bend, my + ny * knee_bend
    draw_line(cv, pants, hip[0], hip[1], kx, ky, leg_w)
    draw_line(cv, pants, kx, ky, ankle[0], ankle[1], leg_w * 0.86)
    draw_circle(cv, pants, kx, ky, leg_w * 0.5)
    draw_oval(cv, shoe, ankle[0] - foot_w * 0.5, ankle[1] - 9, foot_w, 15)
    draw_rect(cv, (32, 30, 28, 255), ankle[0] - foot_w * 0.5, ankle[1] + 1, foot_w, 5, r=2)
    if torn:
        draw_poly(cv, (22, 19, 17, 255),
                  [(ankle[0] + 7, ankle[1] - 7), (ankle[0] + 21, ankle[1] - 2),
                   (ankle[0] + 11, ankle[1] + 3)])
        draw_line(cv, (222, 214, 190, 255), ankle[0] + 10, ankle[1] - 5,
                  ankle[0] + 17, ankle[1] - 1, 2)
    return kx, ky

def body(cv, x, y, s=1.0, facing=1, jacket=_JACKET, shirt=_SHIRT, pants=_PANTS,
         shoe=_SHOE, backpack=(66, 105, 135, 255), coat=False, arm_l=0.0, arm_r=0.0,
         leg_l=0.0, leg_r=0.0, head_tilt=0.0, hip_sway=0.0, lean=0.0, arm_swing=None,
         jump=0.0, patch=True, loose_sleeve=False, kneeling=False,
         hand_l=None, hand_r=None, mood="neutral", mouth=None, gaze=(0.0, 0.0),
         blink=0.0, walk=0.0, expr=0.0, pocket=0.0, flap=1.0):
    t = _TIME
    if hand_l is not None: hand_l = _local_point(hand_l,x,y+jump,s,facing,lean)
    if hand_r is not None: hand_r = _local_point(hand_r,x,y+jump,s,facing,lean)
    if mouth is None:
        speech = _main_speaking(t) if jacket == _JACKET else 0
        mouth = ('open' if speech > .73 else 'teeth') if speech else 'closed'
    blink = 1.0 if (t*.31)%1 < .025 else 0.0
    cv.save()
    cv.translate(x, y + jump)
    cv.scale(s * facing, s)
    cv.rotate(lean)
    draw_oval(cv, (20, 20, 24, 70), -46, -9, 92, 18)
    if arm_swing is not None:
        arm_l = arm_swing
        arm_r = -arm_swing
    if kneeling:
        hip_y, hip_w = -62.0, 18.0
        hip_l, hip_r = (-hip_w, hip_y), (hip_w, hip_y)
        st_l, st_r = (-34.0, 0.0), (36.0, 0.0)
    else:
        hip_y = -104.0
        sway = hip_sway * 6.0
        hip_l, hip_r = (-17.0 + sway, hip_y), (17.0 + sway, hip_y)
        amp = 18.0 * (1.0 if fold_w is None else 1.0) if False else 18.0
        st_l = (-18.0 + leg_l * 16.0 + walk * amp * math.sin(0.0), 0.0)
        st_r = (18.0 + leg_r * 16.0 + walk * amp * math.sin(0.0), 0.0)
        if walk > 0.0:
            ph = (t * 2.9) % 1.0
            st_l = (-18.0 + 26.0 * walk * math.sin(ph * math.tau), 0.0)
            st_r = (18.0 - 26.0 * walk * math.sin(ph * math.tau), 0.0)
        else:
            st_l = (-18.0 + leg_l * 16.0, 0.0) if abs(leg_l) < 0.9 else (-30.0, 7.0)
            st_r = (18.0 + leg_r * 16.0, 0.0) if abs(leg_r) < 0.9 else (30.0, 7.0)
    kb_r = -10.0 if hip_r[1] > -80 else 6.0
    kb_l = -10.0 if hip_l[1] > -80 else 6.0
    if not kneeling:
        if st_l[1] < 0.5 and abs(st_l[0]) > 26:
            kb_l = 12.0
        if st_r[1] < 0.5 and abs(st_r[0]) > 26:
            kb_r = 12.0
    _lean_leg(cv, hip_r, st_r, kb_r, (48, 50, 58, 255), shoe, torn=False)
    _lean_leg(cv, hip_l, st_l, kb_l, pants, shoe, torn=True)
    torso_top = -190.0 if not kneeling else -150.0
    torso_bot = -100.0 if not kneeling else -60.0
    draw_poly(cv, jacket, [(-32, torso_top), (26, torso_top), (36, torso_bot), (-38, torso_bot)])
    draw_poly(cv, shirt, [(-12, torso_top + 2), (10, torso_top + 2), (14, torso_bot - 5),
                          (-14, torso_bot - 5)])
    draw_oval(cv, (240, 228, 198, 255), -20, torso_top - 12, 40, 24)
    draw_line(cv, (54, 66, 40, 255), -30, torso_bot - 50, 28, torso_bot - 50, 3)
    if coat:
        draw_poly(cv, (28, 32, 44, 255),
                  [(-36, torso_bot - 4), (36, torso_bot - 4), (52, torso_bot + 84),
                   (24, torso_bot + 52), (0, torso_bot + 92), (-24, torso_bot + 52),
                   (-50, torso_bot + 82)])
    draw_line(cv, backpack, -24, torso_top + 4, -18, torso_bot - 18, 7)
    draw_oval(cv, backpack, -52, torso_top + 18, 30, 54)
    # upper-sleeve patch (flaps after 104.5)
    sh_l = (-28.0, torso_top + 14.0)
    sh_r = (28.0, torso_top + 14.0)
    if hand_l is not None:
        el_l = (lerp(sh_l[0], hand_l[0], 0.5) - 12.0, lerp(sh_l[1], hand_l[1], 0.5) + 6.0)
        wr_l = hand_l
    elif pocket > 0.5:
        el_l = (sh_l[0] - 8, sh_l[1] + 34)
        wr_l = (6.0, torso_bot + 4)
    else:
        el_l = (sh_l[0] - 20 + arm_l * 16, sh_l[1] + 38 + abs(arm_l) * 8)
        wr_l = (el_l[0] - 6 + arm_l * 20, el_l[1] + 40)
    if hand_r is not None:
        el_r = (lerp(sh_r[0], hand_r[0], 0.5) + 14.0, lerp(sh_r[1], hand_r[1], 0.5) + 6.0)
        wr_r = hand_r
    else:
        el_r = (sh_r[0] + 20 - arm_r * 16, sh_r[1] + 38 + abs(arm_r) * 8)
        wr_r = (el_r[0] + 6 - arm_r * 20, el_r[1] + 40)
    if pocket > 0.5 and hand_l is None:
        el_l = (sh_l[0] - 4, sh_l[1] + 36)
        wr_l = (10.0, torso_bot + 8)
    _limb(cv, sh_r, el_r, wr_r, (68, 84, 48, 255), (74, 90, 52, 255), hand=True, facing=1.0)
    _limb(cv, sh_l, el_l, wr_l, jacket, jacket, hand=True, facing=-1.0)
    if loose_sleeve:
        wl = math.sin(t * 2.6) * 5.0 if t > 104.5 else 0.0
        draw_poly(cv, jacket, [(wr_l[0] - 9, wr_l[1] - 9), (wr_l[0] + 5, wr_l[1] - 11),
                               (wr_l[0] + 9 + wl, wr_l[1] + 6), (wr_l[0] - 5 + wl, wr_l[1] + 13)])
        draw_line(cv, (44, 52, 34, 255), wr_l[0], wr_l[1] - 5, wr_l[0] + 7 + wl, wr_l[1] + 7, 2)
    if patch:
        pat = smooth(clamp((t - 104.3) / 0.7)) * 5.0
        fl = math.sin(t * 3.1) * pat
        px0, py0 = 12.0, torso_top + 20.0
        draw_poly(cv, (174, 94, 48, 255),
                  [(px0, py0), (px0 + 20, py0), (px0 + 22 + fl, py0 + 22),
                   (px0 + 2 + fl, py0 + 22)])
        draw_line(cv, (104, 54, 30, 255), px0 + 2, py0 + 5, px0 + 18 + fl, py0 + 5, 2)
        draw_line(cv, (104, 54, 30, 255), px0 + 3 + fl, py0 + 12, px0 + 20 + fl, py0 + 12, 2)
    # head
    hs = 0.60 if not kneeling else 0.66
    head_y = torso_top + (8.0 if not kneeling else 40.0)
    cv.save()
    cv.translate(0, head_y)
    cv.rotate(head_tilt)
    face(cv, 0, 0, hs, skin=(176, 120, 82, 255), mood=mood,
         blink=clamp(blink), gaze=(gaze[0], gaze[1]),
         mouth=(mouth if mouth else "closed"), cap=True)
    cv.restore()
    cv.restore()
    return (x + ((wr_l[0] * s * facing)), y + jump + wr_l[1] * s), \
           (x + ((wr_r[0] * s * facing)), y + jump + wr_r[1] * s)

fold_w = None

def _arm_from_target(cv, sh, target, col1, col2, bend=14.0, hand=True,
                     facing=1.0, w1=15.0, w2=13.0, elbow_out=6.5):
    dx, dy = target[0] - sh[0], target[1] - sh[1]
    L = math.hypot(dx, dy) or 1.0
    mx, my = (sh[0] + target[0]) * 0.5, (sh[1] + target[1]) * 0.5
    nx, ny = -dy / L, dx / L
    offset = min(22.0, max(5.0, bend))
    el = (mx + nx * offset, my + ny * offset)
    return _limb(cv, sh, el, target, col1, col2, w1, w2, hand=hand, facing=facing)

def _doorway_cut(cv, x, y, w, h):
    cv.save()
    cv.clipRect(skia.Rect.MakeXYWH(x, y, w, h), skia.ClipOp.kIntersect, True)
    draw_rect(cv, (30, 30, 36, 255), x, y, w, h)
    for i in range(7):
        u = i / 6.0
        draw_rect(cv, mix_col((58, 62, 74), (94, 96, 104), u), x + 8, y + 20 + u * (h - 60),
                  w - 16, 6)
    for i in range(5):
        vx = x + w * (i + 0.5) / 5.0
        draw_line(cv, (40, 42, 52, 255), vx, y + 30, vx, y + h - 20, 2)
    cv.restore()

def _door_panel(cv, x, y, w, h, openness, base=(38, 50, 76, 255)):
    hinge_w = 10.0
    reach = 1.0 - 0.78 * clamp(openness)
    x0 = x + w - hinge_w * reach if openness < 0.0 else x
    rx = max(6.0, w * reach)
    cv.save()
    draw_poly(cv, base, [(x0, y + 10), (x0 + rx, y), (x0 + rx - 8, y + h), (x0 - 4, y + h)])
    draw_poly(cv, (26, 34, 56, 255), [(x0 + rx - 14, y + 14), (x0 + rx, y),
                                      (x0 + rx - 8, y + h), (x0 + rx - 20, y + h - 8)])
    if rx > 60:
        gx, gw = x0 + rx * 0.22, rx * 0.44
        draw_rect(cv, (230, 204, 140, int(90 + 90 * clamp(openness))), gx, y + 60, gw, h * 0.32, r=4)
        draw_rect(cv, (196, 172, 118, 255), x0 + 4, y + h * 0.62, rx - 10, 14, r=6)
    draw_circle(cv, (214, 170, 68, 255), x0 + rx * 0.72, y + h * 0.68, 7)
    cv.restore()
    return (x0 + rx * 0.08, y + h * 0.63)

def stage_pilot_question(cv, t, lt):
    cv.save()
    cv.drawImage(bg_courtyard(), 0, 0)
    gy = 648
    draw_limo(cv, 1080, gy - 10, 1.1, wheel_angle=0.0, facing=-1, glint=0.3)
    draw_winston(cv, 760, gy, 1.34, facing=-1, bow=0.12, cap_hold=0.2, cap_on_head=1.0,
                 shout=0.25, arm_out=0.55 + 0.1 * math.sin(t * 2.4), lean=6)
    # pigeon stays near the car on the ground
    draw_pigeon(cv, 1000, 640, 0.86, walk=t * 1.4, head_bob=0.6, puffed=1.1, facing=-1)
    body(cv, 560, gy, 1.5, facing=1, jacket=_JACKET, shirt=_SHIRT, pants=_PANTS, shoe=_SHOE,
         arm_swing=0.0, head_tilt=-12, mood="curious", gaze=(0.6, -0.3), expr=0.8, patch=True)
    cv.restore()

def stage_designers(cv, t, lt):
    cv.save()
    cv.drawImage(bg_memory(), 0, 0)
    k = eio(clamp(lt / 1.0))
    cv.save()
    cv.translate(640, 380)
    cv.scale(1.12 + 0.08 * k, 1.12 + 0.08 * k)
    cv.translate(-640, -380)
    draw_poly(cv, _JACKET, [(420, 560), (520, 260), (760, 250), (880, 560)])
    draw_poly(cv, _SHIRT, [(560, 560), (600, 300), (680, 300), (720, 560)])
    draw_rect(cv, (174, 94, 48, 255), 700, 380, 44, 48, r=6)
    draw_line(cv, (54, 66, 40, 255), 380 + 40 * (1 - k), 392, 860, 392, 5)
    draw_fancy_vignette(cv, 780, 360, 1.25, clamp((lt - 0.8) / 2.0))
    for i in range(6):
        a = (t * 1.4 + i * 0.16) % 1.0
        ang = i * 1.05 + t * 0.8
        draw_circle(cv, (255, 236, 176, int(140 * (1 - a))),
                    640 + math.cos(ang) * 180 * (0.5 + a), 360 + math.sin(ang) * 120 * (0.5 + a), 4)
    cv.restore()
    cv.restore()

def _draw_winston_fixed(cv, x, y, s=1.0, facing=1, bow=0.0, arm_wave=0.0, cap_hold=0.0,
                        shout=0.0, arm_out=0.0, leg=0.0, cap_on_head=1.0, lean=0.0):
    cv.save()
    cv.translate(x, y)
    cv.scale(s * facing, s)
    draw_oval(cv, (20, 20, 24, 70), -40, -4, 84, 16)
    hipy = -116
    for i, sx in enumerate([-16, 16]):
        draw_line(cv, (26, 28, 36, 255), sx, hipy, sx, -8, 14)
        draw_oval(cv, (16, 16, 20, 255), sx - 16, -10, 34, 14)
    cv.save()
    cv.translate(0, hipy)
    cv.rotate(bow * 86)
    draw_poly(cv, (24, 28, 42, 255), [(-26, 0), (26, 0), (34, 86), (-34, 82)])
    draw_poly(cv, (30, 34, 50, 255), [(-28, 0), (-26, -96), (26, -96), (28, 0)])
    for i in range(4):
        draw_circle(cv, (210, 174, 86, 255), 0, -18 - i * 20, 4)
    draw_poly(cv, (44, 50, 70, 255), [(-22, -92), (-4, -56), (-22, -24)])
    draw_poly(cv, (44, 50, 70, 255), [(22, -92), (4, -56), (22, -24)])
    draw_poly(cv, (238, 236, 226, 255), [(-8, -94), (8, -94), (4, -52), (-4, -52)])
    # connected arms, hands attached
    r_t = (30 + 26 + arm_out * 26 + arm_wave * 18, -90 + 34 - arm_out * 22 - arm_wave * 40)
    _arm_from_target(cv, (30, -90), r_t, (34, 38, 54, 255), (38, 42, 58, 255),
                     bend=8.0, hand=True)
    l_t = (-30 - 10, -90 + 40 - 14 * cap_hold)
    _arm_from_target(cv, (-30, -90), l_t, (30, 34, 50, 255), (34, 38, 54, 255),
                     bend=7.0, hand=True)
    if cap_hold > 0.2 and cap_on_head < 0.5:
        draw_cap(cv, l_t[0] + 10, l_t[1] + 8, 0.62, -10)
    draw_oval(cv, (198, 148, 108, 255), -10, -116, 20, 22)
    cv.save()
    cv.translate(0, -134)
    draw_oval(cv, (212, 162, 120, 255), -32, -46, 64, 74)
    draw_poly(cv, (212, 162, 120, 255), [(-30, -6), (30, -6), (18, 30), (-18, 30)])
    draw_oval(cv, (206, 206, 208, 255), -38, -36, 18, 34)
    draw_oval(cv, (206, 206, 208, 255), 20, -36, 18, 34)
    draw_poly(cv, (188, 132, 94, 255), [(-4, -18), (10, -2), (2, 8), (-10, 4)])
    draw_poly(cv, (72, 70, 74, 255), [(-18, 12), (0, 8), (18, 12), (8, 20), (-8, 20)])
    if shout > 0.4:
        draw_oval(cv, (250, 250, 246, 255), -24, -22, 18, 18)
        draw_oval(cv, (250, 250, 246, 255), 6, -22, 18, 18)
        draw_circle(cv, (24, 22, 24, 255), -15, -13, 4.6)
        draw_circle(cv, (24, 22, 24, 255), 15, -13, 4.6)
    else:
        draw_oval(cv, (250, 250, 246, 255), -24, -20, 18, 12)
        draw_oval(cv, (250, 250, 246, 255), 6, -20, 18, 12)
        draw_circle(cv, (24, 22, 24, 255), -15, -14, 4.2)
        draw_circle(cv, (24, 22, 24, 255), 15, -14, 4.2)
    draw_line(cv, (86, 84, 86, 255), -26, -30, -6, -34, 4)
    draw_line(cv, (86, 84, 86, 255), 8, -34, 28, -30, 4)
    if shout > 0.4:
        draw_oval(cv, (92, 44, 40, 255), -9, 18, 20, 14)
    elif cap_hold > 0.5:
        draw_oval(cv, (92, 44, 40, 255), -7, 18, 16, 12)
        draw_oval(cv, (246, 242, 236, 255), -4, 21, 10, 5)
    else:
        draw_curve(cv, (86, 50, 44, 255), [(-10, 20), (0, 22), (10, 20)], 3)
    cv.restore()
    if cap_on_head > 0.5:
        draw_cap(cv, 0, -178, 0.8, 0)
    cv.restore()
    cv.restore()

draw_winston = _draw_winston_fixed

def stage_first_class(cv, t, lt):
    cv.save()
    cv.drawImage(bg_courtyard(), 0, 0)
    draw_limo(cv, 1100, 606, 1.0, wheel_angle=0.0, facing=-1, glint=0.3)
    draw_poly(cv, (196, 54, 44, 255),
              [(520, 654), (900, 600), (900, 640), (520, 676)])
    draw_poly(cv, (222, 78, 62, 255),
              [(540, 650), (892, 604), (892, 634), (540, 670)])
    for i in range(5):
        yy = 610 + i * 8.5
        draw_line(cv, (234, 150, 92, 180), 576 + i * 4, yy + 16, 886 - i * 4, yy, 2)
    w = eio(clamp(lt / 4.6))
    px = lerp(520.0, 900.0, w)
    py = lerp(654.0, 600.0, w) + 6.0
    sc = lerp(0.92, 0.66, w)
    draw_winston(cv, 1010, 616, 0.86, facing=-1, bow=0.12, cap_hold=0.0,
                 cap_on_head=1.0, arm_out=0.35, lean=2)
    draw_pigeon(cv, px, py, sc, walk=t * 3.4, flap=0.0,
                head_bob=math.sin(t * 7.0) * 0.8, puffed=1.05, facing=1)
    cv.restore()

def _local_point(point, x, y, scale, facing=1, angle=0):
    dx,dy=(point[0]-x)/(scale*facing),(point[1]-y)/scale
    a=math.radians(-angle)
    return (dx*math.cos(a)-dy*math.sin(a),dx*math.sin(a)+dy*math.cos(a))

def _elbow(shoulder, wrist, side=1):
    dx,dy=wrist[0]-shoulder[0],wrist[1]-shoulder[1]
    length=max(0.001,math.hypot(dx,dy))
    bend=min(20.0,max(6.0,0.22*length))
    return ((shoulder[0]+wrist[0])/2-side*dy/length*bend,
            (shoulder[1]+wrist[1])/2+side*dx/length*bend)

def _dialogue(t,a,b):
    return (0.55+0.4*math.sin((t-a)*17)**2) if a<=t<=b else 0.0

def stage_penny_gift(cv,t,lt):
    cv.drawImage(bg_cafeteria(),0,0)
    k=smooth((lt-.4)/1.2);g=650
    target=(lerp(595,645,k),lerp(465,430,k))
    draw_backkid(cv,1040,630,1.05,variant=2,laugh=.5,turn=-.3)
    draw_chase(cv,510,g,1.5,hand_r=target,lean=0,mock=.8,
               laugh=_dialogue(t,16.2,19.165),brow=.8)
    palm=(lerp(645,target[0]+8,smooth((lt-.7)/1.0)),lerp(500,target[1]+5,smooth((lt-.7)/1.0)))
    body(cv,740,g,1.52,facing=-1,hand_r=palm,mood='curious',gaze=(.5,.5))
    coin=target if lt<2.1 else palm
    draw_coin(cv,coin[0],coin[1]-7,9,rot=.3,flash=.2)

def stage_one_cent(cv,t,lt):
    cv.drawImage(bg_cafeteria(),0,0)
    cv.save()
    z=1+.35*smooth((lt-2.0)/1.1)
    cv.translate(640,420);cv.scale(z,z);cv.translate(-640,-420)
    draw_chase(cv,475,650,1.5,mock=.7,brow=.8)
    point=(650,422)
    body(cv,740,650,1.52,facing=-1,hand_r=point,mood='curious',gaze=(.6,.6),head_tilt=-5)
    draw_coin(cv,point[0],point[1]-9,10,rot=.35+.15*math.sin(t*2))
    cv.restore()

def stage_again(cv,t,lt):
    cv.drawImage(bg_cafeteria(),0,0)
    draw_chase(cv,450,650,1.5,mock=.5,brow=.5)
    draw_backkid(cv,1000,636,1.2,variant=2,laugh=_dialogue(t,23.48,26.205),turn=-.4)
    k=smooth((t-26.24)/1.25)
    target=(lerp(650,724,k),lerp(422,500,k))
    body(cv,740,650,1.52,facing=-1,hand_r=target,mood='happy',gaze=(.4,.2),head_tilt=-3)
    if k<.94:draw_coin(cv,target[0],target[1]-8,9,rot=.4)

def stage_three_seconds(cv,t,lt):
    cv.drawImage(bg_courtyard(),0,0)
    draw_limo(cv,1080,560,.65,glint=.2)
    draw_carpet(cv,1,650,650,1030,590,32,90)
    for i,x in enumerate((140,235,1050,1140)):
        draw_backkid(cv,x,650,1.05,variant=i,laugh=0,turn=.5)
    draw_winston(cv,420,650,1.25,cap_on_head=1,shout=0)
    k=smooth((t-57.3)/.5)
    body(cv,700,650,1.5,hand_l=(lerp(620,590,k),lerp(505,535,k)),
         mood='alarmed' if t<57.3 else 'curious',gaze=(-.7,.4),head_tilt=-5)
    draw_pigeon(cv,555,652,.7,head_bob=.2,walk=0)

def stage_winston_window(cv,t,lt):
    cv.drawImage(bg_courtyard(),0,0)
    draw_limo(cv,1090,550,.65,glint=.2)
    draw_carpet(cv,1,600,650,1010,590,32,90)
    bow=.02+.9*smooth((t-63.05)/1.8)
    if t>65.59:bow=.92-.24*smooth((t-65.59)/.7)
    draw_winston(cv,830,650,1.28,facing=-1,bow=bow,cap_on_head=0 if t>63 else 1,
                 cap_hold=1 if t>63 else .1,shout=_dialogue(t,65.65,67.83))
    body(cv,370,650,1.48,mood='curious',gaze=(.7,.2),head_tilt=3)
    draw_pigeon(cv,630,652,.7,head_bob=.15*math.sin(t*3),walk=0)

def _school_pair(cv,t,opened=0):
    cv.drawImage(bg_corridor(),0,0)
    _doorway_cut(cv,540,220,200,390)
    return _door_panel(cv,540,220,200,390,opened)

def stage_school_door(cv,t,lt):
    _school_pair(cv,t)
    body(cv,780,650,1.48,facing=-1,mood='neutral',gaze=(.7,0),head_tilt=3)

def stage_home_door(cv,t,lt):
    cv.drawImage(bg_home(),0,0)
    k=smooth((lt-.45)/1.3)
    _doorway_cut(cv,700,180,240,460)
    draw_rect(cv,(242,205,135,255),700,180,240,460)
    _door_panel(cv,700,180,240,460,k,base=(106,70,48,255))
    body(cv,600+45*k,650,1.48,mood='happy',gaze=(.7,0),leg_l=.25*math.sin(lt*6)*k,leg_r=-.25*math.sin(lt*6)*k)

def stage_back_to_school(cv,t,lt):
    _school_pair(cv,t)
    body(cv,780-25*smooth(lt),650,1.48,facing=-1,mood='curious',gaze=(.8,0),head_tilt=-8*smooth(lt))

def stage_wave_wait(cv,t,lt):
    _school_pair(cv,t)
    k=smooth(lt/.6);x=755+45*k
    wave=math.sin((lt-.6)*10) if .6<lt<2.4 else 0
    target=(x-85+wave*14,340+8*math.cos(lt*10))
    body(cv,x,650,1.48,facing=-1,hand_r=target,mood='curious',gaze=(.7,-.1),head_tilt=-4)

def stage_nothing(cv,t,lt):
    _school_pair(cv,t)
    k=smooth(lt/.7)
    body(cv,800,650,1.48,facing=-1,hand_r=(lerp(715,720,k),lerp(340,505,k)),mood='neutral',gaze=(.7,0),head_tilt=4)

def stage_push_door(cv,t,lt):
    k=smooth((t-97.75)/.9)
    _school_pair(cv,t,k)
    gx=450+45*smooth(lt/.65)
    target=(556,466)
    draw_gus(cv,gx,650,1.48,hand_r=target,point=0,
             speak=_dialogue(t,97.16,98.35),head_tilt=-3)
    body(cv,800,650,1.48,facing=-1,mood='curious',gaze=(.7,.1),head_tilt=6)

def _patch_pair(cv,t,phase,repair=False):
    _school_pair(cv,t,.9)
    px,gx,gy,sc=800,680,650,1.48
    patch=(px-22*sc,gy-159*sc)
    # Both actors use one stage-space sleeve anchor.
    body(cv,px,gy,sc,facing=-1,mood='happy' if repair else 'curious',
         gaze=(.6,.25),head_tilt=-4,hand_r=(px-90,gy-133*sc),loose_sleeve=False)
    k=smooth(phase)
    wr=(lerp(gx+75,patch[0]-8,k),lerp(gy-130,patch[1]+5,k))
    wl=(lerp(gx-65,patch[0]+8,k),lerp(gy-127,patch[1]+8,k)) if repair else None
    draw_gus(cv,gx,gy,sc,hand_r=wr,hand_l=wl,head_tilt=-3,
             speak=_dialogue(t,118.4,119.51) if repair else _dialogue(t,107,109.5),smile=1)
    if repair:
        draw_circle(cv,(202,205,210,255),wl[0],wl[1]+8,15)
        draw_circle(cv,(245,242,227,255),wl[0],wl[1]+8,6)
        if k>.6:
            draw_line(cv,(231,232,220,255),wl[0]-4,wl[1],patch[0]-12,patch[1],7)
        if t>119.1:
            draw_rect(cv,(226,225,207,255),patch[0]-15,patch[1]-5,30*smooth((t-119.1)/.5),10,r=2)
    return patch

def stage_point_sleeve(cv,t,lt):
    _patch_pair(cv,t,smooth((t-104.2)/1.0),False)

def stage_practical_patch(cv,t,lt):
    cv.save();cv.translate(720,410);cv.scale(1.2,1.2);cv.translate(-720,-410)
    _patch_pair(cv,t,1,False)
    cv.restore()

def stage_tape_patch(cv,t,lt):
    cv.save();cv.translate(720,410);cv.scale(1.2,1.2);cv.translate(-720,-410)
    _patch_pair(cv,t,(lt-.3)/1.8,True)
    cv.restore()

def render_frame(t,width=1280,height=720):
    global _TIME
    t=clamp(float(t),0,119.99999);_TIME=t
    surface=skia.Surface(int(width),int(height));cv=surface.getCanvas()
    cv.clear(skia.Color(216,228,219,255));cv.save();cv.scale(width/1280,height/720)
    for a,b,title,fn in _STAGERS:
        if a<=t<b:
            fn(cv,t,t-a);break
    cv.restore()
    return surface.makeImageSnapshot().toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)[:,:,:3].copy()

def stage_carpet_roll(cv,t,lt):
    cv.drawImage(bg_courtyard(),0,0)
    draw_limo(cv,1090,550,.65,glint=.3)
    u=smooth(lt/2.9)
    ex,ey,ww=draw_carpet(cv,u,670,650,1030,590,30,84)
    if u<.99:
        draw_oval(cv,(148,37,44,255),ex-10,ey-ww*.5,20,ww)
        draw_line(cv,(222,177,91,255),ex,ey-ww*.5,ex,ey+ww*.5,3)
    body(cv,700,650,1.5,mood='alarmed',gaze=(.5,.6),head_tilt=4)
    draw_winston(cv,1010-150*smooth(lt/3.2),620+30*smooth(lt/3.2),1.15,facing=-1,leg=lt*1.2,cap_on_head=1)

def stage_blair_carpet(cv,t,lt):
    cv.drawImage(bg_courtyard(),0,0)
    draw_limo(cv,1090,550,.65,glint=.2)
    draw_carpet(cv,1,670,650,1030,590,30,84)
    draw_blair(cv,360,650,1.38,facing=1,turn_eyes=.8,brow_up=.8,notebook=1)
    k=smooth((t-81.16)/2.67);x=720+650*k
    body(cv,x,650,1.48,walk=1 if .02<k<.99 else 0,mood='curious',gaze=(-.5,0),head_tilt=-5)
    draw_pigeon(cv,1010,558,.5,walk=0,head_bob=.15)

_STAGE_FUNCTIONS = [stage_hook,stage_backkids,stage_limo_in,stage_gold,stage_wheels,
 stage_nobody,stage_penny_gift,stage_one_cent,stage_again,stage_cake_memory,
 stage_crest_secret,stage_carpet_roll,stage_winston_whisper,stage_jet_ready,
 stage_three_seconds,stage_winston_window,stage_first_class,stage_pilot_question,
 stage_blair_carpet,stage_school_door,stage_home_door,stage_back_to_school,
 stage_wave_wait,stage_nothing,stage_push_door,stage_point_sleeve,
 stage_practical_patch,stage_designers,stage_tape_patch]

_STAGERS=[(s['start'],s['end'],s['title'],fn) for s,fn in zip(SHOTS,_STAGE_FUNCTIONS)]
