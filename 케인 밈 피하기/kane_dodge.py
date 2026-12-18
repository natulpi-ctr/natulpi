# -*- coding: utf-8 -*-
"""
🎮 케인 밈 피하기  (비공식 팬게임 · 한국밈 피하기 1.0 방식)

- 옆에서 보는 2D 피하기 게임. 네모 캐릭터로 좌우 이동 + 점프 + 더블 점프
- 밈 패턴이 랜덤으로 계속 나오고, 공격 전에 빨간 위험 표시가 먼저 뜸
- 한 패턴을 한 대도 안 맞고 넘기면 WOW 보너스 점수
- 2000점부터 점수가 오를 때마다 패턴이랑 캐릭터가 같이 빨라짐 (최대 2배)
- 체력은 5칸으로 시작, 회복 아이템 먹으면 최대 10칸까지
- 실행:  pip install pygame  →  python kane_dodge.py

조작법
  A / D  또는  ← / →     좌우 이동
  스페이스 / W / ↑        점프 (공중에서 한 번 더 = 더블 점프, 짧게 누르면 낮게 점프)
  P                      일시정지 (왕잠시)
  R                      다시 시작 (주꾸다시)
  ESC                    종료

밈 바꾸는 법
  아래 PATTERN_TEXT 에서 패턴마다 밈 이름(name), 대사(lines), 떨어지는 글자(words)를 적으면 돼.
  사진을 쓰고 싶으면 이 파일 옆 "케인밈" 폴더에 그림을 넣으면 돼:
    케인밈/kane.png        → 쿵쿵 패턴에서 내려찍는 큰 얼굴
    케인밈/<패턴키>.png     → 그 패턴에서 날아오는 물건 (예: 케인밈/rain.png)
  배경음악을 쓰고 싶으면 케인밈/bgm.mp3 (또는 bgm.ogg) 를 넣으면 자동으로 나와.
"""
import math
import os
import random

import pygame

# ───────────────────────── 밈 설정 (여기만 고치면 돼!) ─────────────────────────
# name  : 패턴 시작할 때 화면 위에 뜨는 밈 이름
# lines : 패턴 도중 화면 아래에 자막으로 나오는 대사 (순서대로 나옴)
# words : 날아오는 물건에 적히는 글자
PATTERN_TEXT = {
    "rain":     {"name": "밈 1 (글자 비)",     "lines": ["대사 1-1", "대사 1-2", "대사 1-3"], "words": ["밈", "글자", "케인"]},
    "charge":   {"name": "밈 2 (돌진)",        "lines": ["대사 2-1", "대사 2-2", "대사 2-3"], "words": ["돌진"]},
    "laser":    {"name": "밈 3 (레이저)",      "lines": ["대사 3-1", "대사 3-2", "대사 3-3"], "words": []},
    "collapse": {"name": "밈 4 (바닥 꺼짐)",   "lines": ["대사 4-1", "대사 4-2", "대사 4-3"], "words": ["뚝"]},
    "stomp":    {"name": "밈 5 (쿵쿵)",        "lines": ["대사 5-1", "대사 5-2", "대사 5-3"], "words": ["케인"]},
    "bounce":   {"name": "밈 6 (튕기는 공)",   "lines": ["대사 6-1", "대사 6-2"],             "words": ["통", "통통"]},
    "conveyor": {"name": "밈 7 (런닝머신)",    "lines": ["대사 7-1", "대사 7-2", "대사 7-3"], "words": ["데굴"]},
    "bomb":     {"name": "밈 8 (폭탄)",        "lines": ["대사 8-1", "대사 8-2", "대사 8-3"], "words": ["펑"]},
}
GAME_TITLE = "케인 밈 피하기"
# 배속 단계: (이 점수 넘으면, 배속, 뜨는 자막)  ← 패턴이랑 캐릭터 둘 다 이만큼 빨라짐
SPEED_STEPS = [
    (2000, 1.2, "한국인이 좋아하는 속도!!"),
    (3500, 1.4, "이건 못 참지!!"),
    (5500, 1.6, "오우 제대로 놀아보자!!"),
    (8000, 1.8, "굉장해 엄청나!!"),
    (11000, 2.0, "이걸 깨는 사람이 있을까?!"),
]
DANGER_TEXT = "체력 한 칸..."                 # 체력 1칸 남았을 때 잠깐 뜨는 경고
HEAL_TEXT = "영양제 +1"                       # 회복 아이템(영양제) 먹었을 때
WOW_TEXTS = ["오옹 나이스", "봤냐 맨이야~"]    # 안 맞고 넘기면 둘 중 하나 랜덤
HIT_TEXT = "아이고난!"                        # 맞았을 때
RETRY_TEXT = "주꾸다시"                       # 다시 하기
PAUSE_TEXT = "왕잠시"                         # 일시정지

# ───────────────────────── 게임 설정 ─────────────────────────
W, H = 1280, 720
FLOOR_Y = 620                   # 바닥 윗면 높이
START_HP = 5
MAX_HP = 10
INVINCIBLE_TIME = 1.5           # 맞은 뒤 무적 시간
HEAL_CHANCE = 0.6               # 패턴 끝날 때 회복 아이템 나올 확률
SCORE_PER_SEC = 25
WOW_BASE = 100                  # WOW 보너스: 1250점마다 100점씩 커짐

PLAYER_SIZE = 26
MOVE_SPEED = 380.0
GRAVITY = 3200.0
JUMP_V = 1000.0
DOUBLE_JUMP_V = 890.0
SHORT_HOP_V = 560.0             # 점프 키를 일찍 떼면 이 속도로 잘라서 낮게 점프
MIN_JUMP_TIME = 0.1             # 아무리 짧게 눌러도 이만큼은 쭉 올라감
JUMP_BUFFER = 0.15              # 땅 닿기 직전에 누른 점프도 기억했다가 바로 뛰기
COYOTE = 0.1
MAX_FALL = 1500.0

# 색 (원작처럼 적은 분홍, 나는 하늘색 네모)
BG = (14, 10, 30)
PINK = (255, 42, 109)
PINK_LIGHT = (255, 140, 180)
PLAYER_COLOR = (60, 230, 255)
FLOOR_COLOR = (44, 30, 70)
PLATFORM_COLOR = (210, 200, 240)
HEAL_COLOR = (90, 255, 140)

GRADES = [
    (0, "D"), (150, "D+"), (300, "C"), (500, "C+"), (1000, "B"), (1500, "B+"),
    (3000, "A"), (5000, "A+"), (7000, "S"), (10000, "S+"), (15000, "SS"),
    (30000, "MASTER"), (50000, "LEGEND"),
]

TITLE, PLAYING, PAUSED, GAME_OVER = range(4)

try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:               # 주피터 노트북에서 실행할 때
    BASE_DIR = os.getcwd()
IMG_DIR = os.path.join(BASE_DIR, "케인밈")
BEST_FILE = os.path.join(BASE_DIR, "kane_dodge_best.txt")


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def grade_of(score):
    g = GRADES[0][1]
    for need, name in GRADES:
        if score >= need:
            g = name
    return g


# ───────────────────────── 글꼴 / 그림 ─────────────────────────
_fonts = {}


def font(size, bold=True):
    key = (size, bold)
    if key not in _fonts:
        f = None
        for name in ("malgungothic", "맑은고딕", "applesdgothicneo", "applegothic", "nanumgothic",
                     "nanumbarungothic", "notosanscjkkr", "notosanskr", "notosanscjk",
                     "gulim", "dotum", "wenquanyizenhei", "unifont"):
            path = pygame.font.match_font(name, bold=bold)
            if path:
                try:
                    f = pygame.font.Font(path, size)
                    break
                except Exception:
                    f = None
        if f is None:
            f = pygame.font.Font(None, size)
        _fonts[key] = f
    return _fonts[key]


_text_cache = {}


def text_outline(txt, size, color=(255, 255, 255), outline=(10, 8, 20), width=2):
    key = (txt, size, color, outline, width)
    if key in _text_cache:
        return _text_cache[key]
    f = font(size)
    base = f.render(txt, True, color)
    out = f.render(txt, True, outline)
    surf = pygame.Surface((base.get_width() + width * 2, base.get_height() + width * 2), pygame.SRCALPHA)
    for dx in range(-width, width + 1):
        for dy in range(-width, width + 1):
            if dx * dx + dy * dy <= width * width:
                surf.blit(out, (dx + width, dy + width))
    surf.blit(base, (width, width))
    if len(_text_cache) > 400:
        _text_cache.clear()
    _text_cache[key] = surf
    return surf


_images = {}


def meme_image(name, w, h):
    """케인밈/<name>.png 이 있으면 (w, h)에 맞춘 그림, 없으면 None"""
    key = (name, int(w), int(h))
    if key in _images:
        return _images[key]
    img = None
    if name not in _images:
        raw = None
        for ext in (".png", ".jpg", ".jpeg", ".gif"):
            path = os.path.join(IMG_DIR, name + ext)
            if os.path.exists(path):
                try:
                    raw = pygame.image.load(path).convert_alpha()
                except Exception:
                    raw = None
                break
        _images[name] = raw
    raw = _images[name]
    if raw is not None and w > 2 and h > 2:
        img = pygame.transform.smoothscale(raw, (int(w), int(h)))
    _images[key] = img
    return img


def draw_label(s, txt, rect):
    if not txt:
        return
    size = int(clamp(min(rect.h * 0.55, rect.w * 0.9 / max(1, len(txt)) * 1.4), 12, 64))
    t = text_outline(txt, size)
    if t.get_width() > rect.w * 0.95:
        k = rect.w * 0.95 / t.get_width()
        t = pygame.transform.smoothscale(t, (max(1, int(t.get_width() * k)), max(1, int(t.get_height() * k))))
    s.blit(t, (rect.centerx - t.get_width() // 2, rect.centery - t.get_height() // 2))


def circle_rect_hit(cx, cy, r, rect):
    nx = clamp(cx, rect.left, rect.right)
    ny = clamp(cy, rect.top, rect.bottom)
    return (cx - nx) ** 2 + (cy - ny) ** 2 < r * r


# ───────────────────────── 장애물들 ─────────────────────────
class Hazard:
    harmful = True
    dead = False

    def update(self, g, dt):
        pass

    def draw(self, g, s):
        pass

    def hit(self, r):
        return False


class Warn(Hazard):
    """빨간 위험 표시 (안 아픔)"""
    harmful = False

    def __init__(self, rect, t, circle=False):
        self.rect = pygame.Rect(rect)
        self.t = self.max_t = t
        self.circle = circle

    def update(self, g, dt):
        self.t -= dt
        if self.t <= 0:
            self.dead = True

    def draw(self, g, s):
        k = 1 - self.t / self.max_t
        blink = 0.5 + 0.5 * math.sin(k * 30)
        a = int(50 + 70 * blink)
        surf = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
        if self.circle:
            r = min(self.rect.w, self.rect.h) // 2
            pygame.draw.circle(surf, (255, 40, 90, a), (self.rect.w // 2, self.rect.h // 2), r)
            pygame.draw.circle(surf, (255, 120, 160, 200), (self.rect.w // 2, self.rect.h // 2), r, 2)
        else:
            surf.fill((255, 40, 90, a))
            pygame.draw.rect(surf, (255, 120, 160, 200), surf.get_rect(), 2)
        s.blit(surf, self.rect.topleft)
        if self.rect.w > 60 and self.rect.h > 60:
            t = text_outline("!", 34, (255, 230, 240))
            s.blit(t, (self.rect.centerx - t.get_width() // 2, self.rect.centery - t.get_height() // 2))


class Box(Hazard):
    """네모난 물건 (글자/사진). 바닥에 닿으면 깨질 수 있음"""

    def __init__(self, x, y, w, h, vx=0.0, vy=0.0, label="", img=None, ay=0.0, shatter=True):
        self.x, self.y, self.w, self.h = x, y, w, h       # x, y = 가운데
        self.vx, self.vy, self.ay = vx, vy, ay
        self.label, self.img = label, img
        self.shatter = shatter
        self.age = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2), int(self.w), int(self.h))

    def update(self, g, dt):
        self.age += dt
        self.vy += self.ay * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.shatter and self.vy > 0 and self.y + self.h / 2 >= FLOOR_Y and g.floor_at(self.x):
            self.dead = True
            g.burst(self.x, FLOOR_Y - 4, PINK, 12)
            g.shake = max(g.shake, 0.25)
        m = max(self.w, self.h) + 200
        if self.x < -m or self.x > W + m or self.y > H + m or self.y < -m - 400:
            self.dead = True

    def draw(self, g, s):
        r = self.rect
        pic = meme_image(self.img, r.w, r.h) if self.img else None
        if pic is not None:
            s.blit(pic, r.topleft)
            pygame.draw.rect(s, PINK, r, 3)
        else:
            pygame.draw.rect(s, PINK, r)
            pygame.draw.rect(s, PINK_LIGHT, r.inflate(-8, -8), 2)
            draw_label(s, self.label, r)

    def hit(self, r):
        return self.rect.inflate(-6, -6).colliderect(r)


class Ball(Hazard):
    """동그란 탄. 중력/튕기기 가능"""

    def __init__(self, x, y, vx, vy, r, label="", img=None, gravity=0.0, bounce=False, life=20.0):
        self.x, self.y, self.vx, self.vy, self.r = x, y, vx, vy, r
        self.label, self.img = label, img
        self.gravity, self.bounce = gravity, bounce
        self.life = life
        self.age = 0.0

    def update(self, g, dt):
        self.age += dt
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.bounce:
            if self.x - self.r < 0 and self.vx < 0 or self.x + self.r > W and self.vx > 0:
                self.vx = -self.vx
            if self.y + self.r > FLOOR_Y and self.vy > 0:
                self.y = FLOOR_Y - self.r
                self.vy = -abs(self.vy) * 0.98
            if self.y - self.r < 0 and self.vy < 0:
                self.vy = -self.vy
        if self.age > self.life:
            self.dead = True
        m = self.r + 150
        if self.x < -m or self.x > W + m or self.y < -m or self.y > H + m:
            self.dead = True

    def draw(self, g, s):
        fade = clamp(self.life - self.age, 0, 1)
        x, y, r = int(self.x), int(self.y), int(self.r)
        pic = meme_image(self.img, r * 2, r * 2) if self.img and r > 14 else None
        if pic is not None:
            s.blit(pic, (x - r, y - r))
            pygame.draw.circle(s, PINK, (x, y), r, 3)
        else:
            col = PINK if fade >= 1 or int(self.age * 12) % 2 else PINK_LIGHT
            pygame.draw.circle(s, col, (x, y), r)
            pygame.draw.circle(s, (255, 255, 255), (x, y), max(2, int(r * 0.45)) if r < 16 else r - 4, 2 if r >= 16 else 0)
            if r >= 22:
                draw_label(s, self.label, pygame.Rect(x - r, y - r, r * 2, r * 2))

    def hit(self, r):
        return circle_rect_hit(self.x, self.y, self.r * 0.85, r)


class Beam(Hazard):
    """레이저: 위험 표시 → 발사"""

    def __init__(self, rect, warn, active):
        self.rect = pygame.Rect(rect)
        self.warn, self.active = warn, active
        self.t = 0.0

    @property
    def firing(self):
        return self.warn <= self.t < self.warn + self.active

    @property
    def harmful(self):
        return self.firing

    def update(self, g, dt):
        was = self.firing
        self.t += dt
        if not was and self.firing:
            g.shake = max(g.shake, 0.3)
        if self.t > self.warn + self.active + 0.2:
            self.dead = True

    def draw(self, g, s):
        r = self.rect
        if self.t < self.warn:
            Warn.draw(_FakeWarn(r, self.warn - self.t, self.warn), g, s)
        elif self.firing:
            k = 1 - (self.t - self.warn) / self.active * 0.3
            glow = r.inflate(int(r.w * 0.4 * k) if r.h > r.w else 0, int(r.h * 0.4 * k) if r.w >= r.h else 0)
            surf = pygame.Surface((glow.w, glow.h), pygame.SRCALPHA)
            surf.fill((255, 42, 109, 110))
            s.blit(surf, glow.topleft)
            pygame.draw.rect(s, PINK, r)
            core = r.inflate(-int(r.w * 0.6) if r.h > r.w else 0, -int(r.h * 0.6) if r.w >= r.h else 0)
            pygame.draw.rect(s, (255, 255, 255), core)
        else:
            a = int(255 * max(0.0, 1 - (self.t - self.warn - self.active) / 0.2))
            surf = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            surf.fill((255, 140, 180, a // 2))
            s.blit(surf, r.topleft)

    def hit(self, r):
        return self.firing and self.rect.inflate(-6, -6).colliderect(r)


class _FakeWarn(Warn):
    def __init__(self, rect, t, max_t):
        self.rect, self.t, self.max_t, self.circle = rect, t, max_t, False


class Wave(Hazard):
    """바닥을 타고 달려가는 충격파 (점프로 넘기)"""

    def __init__(self, x, direction, speed, h=44):
        self.x, self.dir, self.speed, self.h = x, direction, speed, h
        self.w = 34
        self.age = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), FLOOR_Y - self.h, self.w, self.h)

    def update(self, g, dt):
        self.age += dt
        self.x += self.dir * self.speed * dt
        if self.x < -60 or self.x > W + 60:
            self.dead = True

    def draw(self, g, s):
        r = self.rect
        pts = [(r.left, r.bottom), (r.centerx - self.dir * 6, r.top), (r.right, r.bottom)]
        pygame.draw.polygon(s, PINK, pts)
        pygame.draw.polygon(s, (255, 255, 255), pts, 2)

    def hit(self, r):
        return self.rect.inflate(-10, -8).colliderect(r)


class Stomper(Hazard):
    """위에서 큰 게 쿵! (내려찍고 양옆으로 충격파)"""

    def __init__(self, x, label, img, warn=0.8, size=180):
        self.x = x
        self.w = self.h = size
        self.y = -size                    # 윗변 기준 아님, 가운데
        self.state = 0                    # 0 경고/조준, 1 내려찍기, 2 착지, 3 올라감
        self.t = 0.0
        self.warn = warn
        self.label, self.img = label, img
        self.vy = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2), self.w, self.h)

    @property
    def harmful(self):
        return self.state in (1, 2)

    def update(self, g, dt):
        self.t += dt
        if self.state == 0:
            self.y += ((-self.h * 0.15) - self.y) * min(1, dt * 6)
            if self.t >= self.warn:
                self.state, self.t, self.vy = 1, 0.0, 600.0
        elif self.state == 1:
            self.vy += 5200 * dt
            self.y += self.vy * dt
            if self.y + self.h / 2 >= FLOOR_Y:
                self.y = FLOOR_Y - self.h / 2
                self.state, self.t = 2, 0.0
                g.shake = max(g.shake, 0.6)
                g.burst(self.x, FLOOR_Y - 4, PINK, 20)
                g.add(Wave(self.x - self.w / 2, -1, 620))
                g.add(Wave(self.x + self.w / 2, 1, 620))
        elif self.state == 2:
            if self.t > 0.35:
                self.state, self.t = 3, 0.0
        else:
            self.y -= 900 * dt
            if self.y < -self.h:
                self.dead = True

    def draw(self, g, s):
        r = self.rect
        if self.state == 0:
            Warn.draw(_FakeWarn(pygame.Rect(r.left, 0, r.w, FLOOR_Y), self.warn - self.t, self.warn), g, s)
        pic = meme_image(self.img, r.w, r.h) if self.img else None
        if pic is not None:
            s.blit(pic, r.topleft)
            pygame.draw.rect(s, PINK, r, 4)
        else:
            pygame.draw.rect(s, PINK, r, border_radius=18)
            pygame.draw.rect(s, (255, 255, 255), r.inflate(-10, -10), 3, border_radius=14)
            draw_label(s, self.label, r)

    def hit(self, r):
        return self.harmful and self.rect.inflate(-12, -12).colliderect(r)


class Bomb(Hazard):
    """폭탄: 커졌다 작아졌다 하다가 사방으로 탄 퍼짐"""
    harmful = False

    def __init__(self, x, y, fuse, n, speed, label="", r=30):
        self.x, self.y, self.fuse, self.n, self.speed = x, y, fuse, n, speed
        self.label, self.r = label, r
        self.age = 0.0

    def update(self, g, dt):
        self.age += dt
        self.fuse -= dt
        if self.fuse <= 0:
            self.dead = True
            off = random.uniform(0, math.tau)
            for i in range(self.n):
                a = off + math.tau * i / self.n
                g.add(Ball(self.x, self.y, math.cos(a) * self.speed, math.sin(a) * self.speed, 11))
            g.burst(self.x, self.y, PINK, 18)
            g.shake = max(g.shake, 0.35)

    def draw(self, g, s):
        k = 1 + 0.15 * math.sin(self.age * 20)
        rr = int(self.r * k)
        pygame.draw.circle(s, (255, 42, 109), (int(self.x), int(self.y)), int(self.r * 2.2 * min(1, self.fuse)) + rr, 2)
        pygame.draw.circle(s, PINK_LIGHT if int(self.age * 10) % 2 else PINK, (int(self.x), int(self.y)), rr)
        draw_label(s, self.label, pygame.Rect(int(self.x - rr), int(self.y - rr), rr * 2, rr * 2))


class Solid:
    """바닥/발판 (blink 동안 깜빡이다가 사라짐)"""

    def __init__(self, rect, is_floor=False):
        self.rect = pygame.Rect(rect)
        self.is_floor = is_floor
        self.gone = False
        self.blink = 0.0

    def update(self, dt):
        if self.blink > 0:
            self.blink -= dt
            if self.blink <= 0:
                self.gone = True


class Heal:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vy = 0.0
        self.age = 0.0
        self.dead = False


class Particle:
    def __init__(self, x, y, color):
        a = random.uniform(0, math.tau)
        sp = random.uniform(80, 420)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(a) * sp, math.sin(a) * sp
        self.life = self.max_life = random.uniform(0.3, 0.7)
        self.color = color
        self.size = random.uniform(3, 7)


# ───────────────────────── 게임 본체 ─────────────────────────
class Game:
    def __init__(self):
        self.best = self.load_best()
        self.state = TITLE
        self.clock_t = 0.0
        self.reset()

    # ---------- 기록 ----------
    def load_best(self):
        try:
            with open(BEST_FILE, encoding="utf-8") as f:
                return int(float(f.read().strip()))
        except Exception:
            return 0

    def save_best(self):
        try:
            with open(BEST_FILE, "w", encoding="utf-8") as f:
                f.write(str(int(self.best)))
        except Exception:
            pass

    # ---------- 시작 ----------
    def reset(self):
        self.px, self.py = W / 2, FLOOR_Y          # 발 가운데
        self.vx = self.vy = 0.0
        self.on_ground = True
        self.jumps = 0
        self.coyote = 0.0
        self.jump_held = False
        self.jump_t = 9.0
        self.jump_buf = 0.0
        self.face = 1
        self.hp = START_HP
        self.inv = 0.0
        self.score = 0.0
        self.speed = 1.0
        self.speed_step = 0
        self.hazards = []
        self.solids = [Solid((0, FLOOR_Y, W, H - FLOOR_Y), True)]
        self.conveyor = 0.0
        self.heals = []
        self.particles = []
        self.tasks = []
        self.pattern = None          # 지금 패턴 (generator)
        self.pattern_key = None
        self.pattern_name = ""
        self.pattern_name_t = 0.0
        self.pattern_hit = False
        self.gap = 1.5               # 다음 패턴까지 남은 시간
        self.last_keys = []
        self.subtitle = None         # [글자, 남은 시간]
        self.popups = []             # [글자, x, y, 남은 시간, 색, 크기]
        self.shake = 0.0
        self.flash = 0.0
        self.danger_t = 0.0
        self.new_best = False
        self.dead_t = 0.0

    # ---------- 도우미 ----------
    @property
    def player_rect(self):
        return pygame.Rect(int(self.px - PLAYER_SIZE / 2), int(self.py - PLAYER_SIZE), PLAYER_SIZE, PLAYER_SIZE)

    def add(self, h):
        self.hazards.append(h)
        return h

    def warn(self, rect, t, circle=False):
        return self.add(Warn(rect, t, circle))

    def say(self, i, dur=2.2):
        lines = PATTERN_TEXT[self.pattern_key]["lines"]
        if lines:
            self.subtitle = [lines[min(i, len(lines) - 1)], dur]

    def word(self):
        ws = PATTERN_TEXT[self.pattern_key]["words"]
        return random.choice(ws) if ws else ""

    def floor_at(self, x):
        for so in self.solids:
            if so.is_floor and not so.gone and so.rect.left <= x <= so.rect.right:
                return True
        return False

    def burst(self, x, y, color, n):
        for _ in range(n):
            self.particles.append(Particle(x, y, color))

    def popup(self, txt, x, y, color=(255, 255, 255), size=30, t=1.2):
        self.popups.append([txt, x, y, t, color, size])

    def run(self, gen):
        self.tasks.append([gen, 0.0])

    # ═════════════════════ 패턴들 (yield 숫자 = 그만큼 기다리기) ═════════════════════
    def p_rain(self):
        """밈 1: 위에서 글자가 우수수 (빨간 기둥 보고 피하기)"""
        self.say(0)
        for rnd in range(4):
            n = 3 + rnd
            xs = random.sample(range(60, W - 60, 110), n)
            for x in xs:
                self.warn((x - 45, 0, 90, FLOOR_Y), 0.7)
            yield 0.7
            for x in xs:
                self.add(Box(x, -60, 80, 80, vy=950, label=self.word(), img="rain"))
            yield 0.8
            if rnd == 1:
                self.say(1)
        self.say(2)
        x = clamp(self.px, 120, W - 120)
        self.warn((x - 110, 0, 220, FLOOR_Y), 0.9)
        yield 0.9
        self.add(Box(x, -120, 220, 200, vy=1100, label=PATTERN_TEXT["rain"]["words"][0] if PATTERN_TEXT["rain"]["words"] else "", img="rain"))
        yield 1.4

    def p_charge(self):
        """밈 2: 옆에서 돌진 (아래쪽은 점프, 위쪽은 가만히)"""
        self.say(0)
        for i in range(6):
            side = random.choice((-1, 1))
            low = random.random() < 0.55
            y0, h = (FLOOR_Y - 60, 60) if low else (FLOOR_Y - 170, 90)
            self.warn((0, y0, W, h), 0.75)
            yield 0.75
            x = -120 if side == -1 else W + 120
            self.add(Box(x, y0 + h / 2, 140, h, vx=-side * 950, label=self.word(), img="charge", shatter=False))
            yield 0.75
            if i == 2:
                self.say(1)
        self.say(2)
        # 마지막: 아래 → 위 연속
        side = random.choice((-1, 1))
        self.warn((0, FLOOR_Y - 60, W, 60), 0.7)
        yield 0.7
        self.add(Box(-120 if side == -1 else W + 120, FLOOR_Y - 30, 160, 60, vx=-side * 900, label=self.word(), img="charge", shatter=False))
        yield 0.55
        self.warn((0, FLOOR_Y - 170, W, 90), 0.6)
        yield 0.6
        self.add(Box(W + 120 if side == -1 else -120, FLOOR_Y - 125, 160, 90, vx=side * 900, label=self.word(), img="charge", shatter=False))
        yield 1.6

    def p_laser(self):
        """밈 3: 레이저 (빨간 표시 사라지고 0.4초 뒤 발사)"""
        self.say(0)
        for rnd in range(3):
            xs = random.sample(range(80, W - 80, 120), 3 + rnd)
            for x in xs:
                self.add(Beam((x - 28, 0, 56, FLOOR_Y), 0.9, 0.4))
            yield 1.5
        self.say(1)
        # 번갈아 가며 칸 채우기
        cols = list(range(0, W, 160))
        for phase in range(4):
            for i, x in enumerate(cols):
                if i % 2 == phase % 2:
                    self.add(Beam((x, 0, 160, FLOOR_Y), 0.8, 0.4))
            yield 1.3
        self.say(2)
        # 바닥 레이저 (점프) → 머리 레이저 (가만히)
        self.add(Beam((0, FLOOR_Y - 40, W, 40), 0.9, 0.4))
        yield 1.4
        self.add(Beam((0, FLOOR_Y - 220, W, 70), 0.9, 0.5))
        yield 1.5
        self.add(Beam((0, FLOOR_Y - 40, W, 40), 0.8, 0.4))
        yield 1.4

    def p_collapse(self):
        """밈 4: 바닥이 꺼지고 발판 옮겨 다니기"""
        self.say(0)
        plats = [self.add_solid((140 + i * 280, 470 - (i % 2) * 60, 170, 18)) for i in range(4)]
        yield 0.4
        floor = self.solids[0]
        floor.blink = 1.6
        self.popup("바닥 조심!", W / 2, FLOOR_Y + 40, (255, 200, 120), 30, 1.6)
        yield 2.0
        self.say(1)
        # 발판 하나씩 깜빡이다 사라졌다 돌아옴 + 위에서 뚝뚝
        for rnd in range(6):
            standing = None
            for p in plats:
                r = p.rect
                if r.left - 10 <= self.px <= r.right + 10 and abs(self.py - r.top) < 4:
                    standing = p
            cand = [p for p in plats if not p.gone and p.blink <= 0]
            target = standing if standing in cand and random.random() < 0.7 else (random.choice(cand) if cand else None)
            if target:
                target.blink = 1.0
            x = random.randrange(100, W - 100)
            self.warn((x - 35, 0, 70, 460), 0.7)
            yield 0.7
            self.add(Box(x, -40, 60, 60, vy=800, label=self.word(), img="collapse", shatter=False))
            yield 0.6
            for p in plats:
                if p.gone and p is not target:
                    p.gone = False
            if rnd == 3:
                self.say(2)
        for p in plats:
            p.gone = False
        yield 0.6
        floor.gone = False
        floor.blink = 0
        self.burst(W / 2, FLOOR_Y, PLATFORM_COLOR, 20)
        yield 0.8
        for p in plats:
            p.blink = 0.6
        yield 0.8
        self.solids = [s for s in self.solids if s.is_floor]

    def p_stomp(self):
        """밈 5: 큰 얼굴이 내 위로 쿵! 충격파는 점프"""
        self.say(0)
        word = PATTERN_TEXT["stomp"]["words"][0] if PATTERN_TEXT["stomp"]["words"] else ""
        for i in range(4):
            self.add(Stomper(clamp(self.px, 100, W - 100), word, "kane", warn=0.9 - i * 0.08))
            yield 2.0
            if i == 1:
                self.say(1)
        self.say(2)
        # 마지막은 두 개 연속
        self.add(Stomper(clamp(self.px - 200, 100, W - 100), word, "kane", warn=0.8))
        yield 0.5
        self.add(Stomper(clamp(self.px + 200, 100, W - 100), word, "kane", warn=0.8))
        yield 2.4

    def p_bounce(self):
        """밈 6: 통통 튀는 공"""
        self.say(0)
        n = 4
        for i in range(n):
            x = random.choice((140, W - 140)) + random.uniform(-60, 60)
            y = random.uniform(120, 260)
            self.warn((x - 40, y - 40, 80, 80), 0.6, circle=True)
            yield 0.6
            self.add(Ball(x, y, random.choice((-1, 1)) * random.uniform(220, 330), -200, 34,
                          label=self.word(), img="bounce", gravity=1400, bounce=True, life=9.0 - i * 0.9))
            yield 0.5
        self.say(1)
        yield 6.0

    def p_conveyor(self):
        """밈 7: 바닥이 런닝머신, 반대로 버티면서 굴러오는 거 점프"""
        self.say(0)
        for rnd in range(2):
            d = random.choice((-1, 1))
            self.conveyor = 0.0
            self.popup("<<<<<" if d < 0 else ">>>>>", W / 2, FLOOR_Y + 45, (255, 220, 120), 40, 1.0)
            yield 1.0
            self.conveyor = d * 230
            for i in range(5):
                x = W + 60 if d < 0 else -60
                self.add(Ball(x, FLOOR_Y - 26, d * 520, 0, 26, label=self.word(), img="conveyor", life=6))
                # 위에서도 하나씩
                fx = random.randrange(100, W - 100)
                self.warn((fx - 30, 0, 60, FLOOR_Y), 0.6)
                yield 0.6
                self.add(Box(fx, -40, 54, 54, vy=900, label="", img="conveyor"))
                yield 0.55
            self.say(1 + rnd)
        self.conveyor = 0.0
        yield 1.2

    def p_bomb(self):
        """밈 8: 폭탄이 터지면서 사방으로"""
        self.say(0)
        for rnd in range(3):
            for i in range(2 + rnd):
                x = random.uniform(150, W - 150)
                y = random.uniform(150, FLOOR_Y - 160)
                if abs(x - self.px) < 140 and abs(y - self.py) < 160:
                    x = clamp(x + 300, 150, W - 150)
                self.add(Bomb(x, y, 1.3, 10 + rnd * 2, 300, label=self.word()))
                yield 0.4
            yield 1.4
            if rnd == 1:
                self.say(1)
        self.say(2)
        self.add(Bomb(W / 2, 220, 1.6, 22, 280, label=self.word(), r=48))
        yield 3.0

    def add_solid(self, rect):
        so = Solid(rect)
        self.solids.append(so)
        return so

    PATTERNS = ["rain", "charge", "laser", "collapse", "stomp", "bounce", "conveyor", "bomb"]

    def next_pattern(self):
        choices = [k for k in self.PATTERNS if k not in self.last_keys[-2:]]
        key = random.choice(choices)
        self.last_keys.append(key)
        self.pattern_key = key
        self.pattern_name = PATTERN_TEXT[key]["name"]
        self.pattern_name_t = 2.2
        self.pattern_hit = False
        self.pattern = getattr(self, "p_" + key)()
        self.pattern_wait = 0.0

    def end_pattern(self):
        self.pattern = None
        self.conveyor = 0.0
        self.solids = [s for s in self.solids if s.is_floor]
        for s in self.solids:
            s.gone, s.blink = False, 0.0
        if not self.pattern_hit:
            bonus = WOW_BASE * (1 + int(self.score // 1250))
            self.score += bonus
            self.popup(random.choice(WOW_TEXTS), W / 2, 250, (255, 230, 90), 72, 1.6)
            self.popup(f"+{bonus}", W / 2, 330, (255, 255, 255), 34, 1.6)
        if self.hp < MAX_HP and random.random() < HEAL_CHANCE:
            self.heals.append(Heal(random.uniform(120, W - 120), -30))
        self.gap = 1.6

    # ═════════════════════ 업데이트 ═════════════════════
    def jump_pressed(self):
        if self.state != PLAYING:
            return
        self.jump_held = True
        if not self.try_jump():
            self.jump_buf = JUMP_BUFFER      # 땅 닿기 직전에 누른 것도 기억했다가 바로 점프

    def try_jump(self):
        if self.on_ground or self.coyote > 0:
            self.vy = -JUMP_V
            self.jumps = 1
            self.on_ground = False
            self.coyote = 0
        elif self.jumps < 2:
            self.vy = -DOUBLE_JUMP_V
            self.jumps = 2
            self.burst(self.px, self.py, PLAYER_COLOR, 8)
        else:
            return False
        self.jump_t = 0.0
        self.jump_buf = 0.0
        return True

    def jump_released(self):
        self.jump_held = False

    def step(self, dt, keys):
        self.clock_t += dt
        if self.state == GAME_OVER:
            self.dead_t += dt
            self.update_fx(dt)
            return
        if self.state != PLAYING:
            return

        wdt = dt * self.speed                     # 패턴은 배속 적용
        self.inv = max(0.0, self.inv - dt)
        self.shake = max(0.0, self.shake - dt * 2.5)
        self.flash = max(0.0, self.flash - dt)
        self.danger_t = max(0.0, self.danger_t - dt)
        self.pattern_name_t = max(0.0, self.pattern_name_t - dt)
        if self.subtitle:
            self.subtitle[1] -= wdt
            if self.subtitle[1] <= 0:
                self.subtitle = None

        # 점수 / 배속
        self.score += SCORE_PER_SEC * dt * self.speed
        while self.speed_step < len(SPEED_STEPS) and self.score >= SPEED_STEPS[self.speed_step][0]:
            _, self.speed, txt = SPEED_STEPS[self.speed_step]
            self.speed_step += 1
            self.popups = [p for p in self.popups if p[2] != 180]
            self.popup(txt, W / 2, 180, (255, 120, 170), 56, 2.5)
            self.flash = 0.4

        self.update_player(wdt, keys)               # 캐릭터도 같은 배속

        # 패턴 진행
        if self.pattern is None:
            self.gap -= wdt
            if self.gap <= 0:
                self.next_pattern()
        else:
            self.pattern_wait -= wdt
            while self.pattern is not None and self.pattern_wait <= 0:
                try:
                    self.pattern_wait += next(self.pattern)
                except StopIteration:
                    self.end_pattern()

        for so in self.solids:
            so.update(wdt)
        for h in self.hazards:
            h.update(self, wdt)
        self.hazards = [h for h in self.hazards if not h.dead]

        # 회복 아이템
        pr = self.player_rect
        for it in self.heals:
            it.age += dt
            it.vy = min(it.vy + 1500 * dt, 700)
            it.y += it.vy * dt
            top = self.support_top(it.x, it.y - it.vy * dt, it.y)
            if top is not None:
                it.y, it.vy = top, 0
            if it.y > H + 50 or it.age > 9:
                it.dead = True
            if pygame.Rect(int(it.x - 16), int(it.y - 34), 32, 32).colliderect(pr):
                it.dead = True
                if self.hp < MAX_HP:
                    self.hp += 1
                self.popup(HEAL_TEXT, it.x, it.y - 50, HEAL_COLOR, 32, 1.0)
                self.burst(it.x, it.y - 16, HEAL_COLOR, 14)
        self.heals = [it for it in self.heals if not it.dead]

        self.update_fx(dt)

        # 맞았나?
        if self.inv <= 0:
            hb = pr.inflate(-4, -4)
            for h in self.hazards:
                if h.harmful and h.hit(hb):
                    self.get_hit()
                    break

    def support_top(self, x, prev_y, new_y):
        """x 위치에서 prev_y → new_y 로 내려올 때 밟히는 바닥/발판 높이"""
        best = None
        for so in self.solids:
            if so.gone:
                continue
            r = so.rect
            if r.left - 2 <= x <= r.right + 2 and prev_y <= r.top + 1 and new_y >= r.top:
                if best is None or r.top < best:
                    best = r.top
        return best

    def update_player(self, dt, keys):
        mx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        if mx:
            self.face = mx
        self.vx = mx * MOVE_SPEED
        if self.on_ground and self.standing_on_floor():
            self.vx += self.conveyor
        self.jump_t += dt
        # 점프 키를 일찍 떼면 낮게 (단, 최소 0.1초는 쭉 올라감)
        if not self.jump_held and self.jump_t >= MIN_JUMP_TIME and self.vy < -SHORT_HOP_V:
            self.vy = -SHORT_HOP_V
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL)
        prev_y = self.py
        self.px = clamp(self.px + self.vx * dt, PLAYER_SIZE / 2, W - PLAYER_SIZE / 2)
        self.py += self.vy * dt
        was_ground = self.on_ground
        self.on_ground = False
        if self.vy >= 0:
            top = None
            for so in self.solids:
                if so.gone:
                    continue
                r = so.rect
                if r.left - PLAYER_SIZE / 2 < self.px < r.right + PLAYER_SIZE / 2 and prev_y <= r.top + 1 and self.py >= r.top:
                    if top is None or r.top < top:
                        top = r.top
            if top is not None:
                self.py = top
                self.vy = 0
                self.on_ground = True
                self.jumps = 0
        if was_ground and not self.on_ground and self.vy >= 0:
            self.coyote = COYOTE
        else:
            self.coyote = max(0.0, self.coyote - dt)
        if self.jump_buf > 0:
            self.jump_buf -= dt
            if self.on_ground:
                self.try_jump()
        # 낙사
        if self.py > H + 60:
            self.get_hit(fell=True)

    def standing_on_floor(self):
        for so in self.solids:
            if so.is_floor and not so.gone and abs(self.py - so.rect.top) < 2:
                return True
        return False

    def respawn(self):
        best = None
        for so in self.solids:
            if so.gone or so.blink > 0:
                continue
            d = abs(so.rect.centerx - W / 2) + (0 if so.is_floor else -50)
            if best is None or d < best[0]:
                best = (d, so)
        if best:
            r = best[1].rect
            self.px = clamp(W / 2, r.left + 20, r.right - 20)
            self.py = r.top - 120
        else:
            self.px, self.py = W / 2, 100
        self.vx = self.vy = 0.0

    def get_hit(self, fell=False):
        self.hp -= 1
        self.pattern_hit = True
        self.inv = INVINCIBLE_TIME
        self.shake = 0.8
        self.flash = 0.18
        self.burst(self.px, self.py - PLAYER_SIZE / 2, PLAYER_COLOR, 24)
        if self.hp > 0:
            self.popup(HIT_TEXT, clamp(self.px, 90, W - 90), max(60, self.py - PLAYER_SIZE - 40), PINK_LIGHT, 34, 0.9)
        if fell:
            self.respawn()
            self.inv = INVINCIBLE_TIME + 0.5
        if self.hp == 1:
            self.danger_t = 2.5
        if self.hp <= 0:
            self.state = GAME_OVER
            self.dead_t = 0.0
            self.burst(self.px, self.py - PLAYER_SIZE / 2, (255, 255, 255), 50)
            if self.score > self.best:
                self.best = int(self.score)
                self.new_best = True
                self.save_best()

    def update_fx(self, dt):
        for p in self.particles:
            p.life -= dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= 0.9
            p.vy *= 0.9
        self.particles = [p for p in self.particles if p.life > 0]
        for pp in self.popups:
            pp[3] -= dt
            pp[2] -= 20 * dt
        self.popups = [pp for pp in self.popups if pp[3] > 0]

    # ---------- 키 ----------
    def key_down(self, k):
        if self.state == TITLE:
            if k in (pygame.K_SPACE, pygame.K_RETURN):
                self.reset()
                self.state = PLAYING
        elif self.state == PLAYING:
            if k in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                self.jump_pressed()
            elif k == pygame.K_p:
                self.state = PAUSED
            elif k == pygame.K_r:
                self.reset()
        elif self.state == PAUSED:
            if k in (pygame.K_p, pygame.K_RETURN):
                self.state = PLAYING
            elif k == pygame.K_r:
                self.reset()
                self.state = PLAYING
        elif self.state == GAME_OVER:
            if self.dead_t > 0.8 and k in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                self.reset()
                self.state = PLAYING
            elif k == pygame.K_t:
                self.state = TITLE

    def key_up(self, k):
        if self.state == PLAYING and k in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
            self.jump_released()

    # ═════════════════════ 그리기 ═════════════════════
    def draw_bg(self, s):
        s.fill(BG)
        t = self.clock_t
        # 박자처럼 은은하게 숨쉬는 원들
        glow = pygame.Surface((W, H), pygame.SRCALPHA)
        for i in range(5):
            x = (i * 300 + t * 30) % (W + 300) - 150
            y = 200 + math.sin(t * 0.7 + i) * 80
            r = 120 + 30 * math.sin(t * 2 + i)
            pygame.draw.circle(glow, (255, 42, 109, 14), (int(x), int(y)), int(r))
        for x in range(0, W, 80):
            pygame.draw.line(glow, (255, 255, 255, 10), (x, 0), (x, FLOOR_Y))
        s.blit(glow, (0, 0))

    def draw_solids(self, s, ox, oy):
        for so in self.solids:
            if so.gone:
                continue
            if so.blink > 0 and int(so.blink * 14) % 2 == 0:
                continue
            r = so.rect.move(ox, oy)
            if so.is_floor:
                pygame.draw.rect(s, FLOOR_COLOR, r)
                pygame.draw.line(s, PINK if so.blink > 0 else PLATFORM_COLOR, r.topleft, r.topright, 4)
                if self.conveyor:
                    d = 1 if self.conveyor > 0 else -1
                    off = (self.clock_t * 160 * d) % 60
                    for x in range(-60, W + 60, 60):
                        cx = x + off
                        pts = [(cx, r.top + 10), (cx + 14 * d, r.top + 18), (cx, r.top + 26)]
                        pygame.draw.lines(s, (255, 220, 120), False, pts, 3)
            else:
                pygame.draw.rect(s, PINK if so.blink > 0 else PLATFORM_COLOR, r, border_radius=4)

    def draw_player(self, s, ox, oy):
        if self.inv > 0 and int(self.inv * 14) % 2 == 0:
            return
        pr = self.player_rect.move(ox, oy)          # 크기 안 변하는 정사각형
        pygame.draw.rect(s, (10, 10, 20), pr.inflate(6, 6))
        pygame.draw.rect(s, PLAYER_COLOR, pr)
        pygame.draw.rect(s, (255, 255, 255), pr, 2)
        ex = pr.centerx + self.face * 5
        pygame.draw.rect(s, (15, 20, 40), (ex - 2, pr.y + 7, 4, 7))
        pygame.draw.rect(s, (15, 20, 40), (ex + 5 * self.face - 2, pr.y + 7, 4, 7))

    def draw_heal(self, s, it, ox, oy):
        x, y = int(it.x + ox), int(it.y + oy - 16 + math.sin(it.age * 5) * 3)
        if it.age > 7 and int(it.age * 10) % 2 == 0:
            return
        # 영양제 캡슐 (반은 초록, 반은 흰색)
        cap = pygame.Rect(0, 0, 40, 20)
        cap.center = (x, y)
        pygame.draw.rect(s, (10, 30, 20), cap.inflate(6, 6), border_radius=13)
        pygame.draw.rect(s, (245, 250, 245), cap, border_radius=10)
        pygame.draw.rect(s, HEAL_COLOR, (cap.x, cap.y, cap.w // 2, cap.h),
                         border_top_left_radius=10, border_bottom_left_radius=10)
        pygame.draw.rect(s, (255, 255, 255), (cap.x + 6, cap.y + 4, 10, 4), border_radius=2)

    def heart(self, s, x, y, r, col):
        pygame.draw.circle(s, col, (x - r // 2, y - r // 4), r // 2 + 2)
        pygame.draw.circle(s, col, (x + r // 2, y - r // 4), r // 2 + 2)
        pygame.draw.polygon(s, col, [(x - r - 1, y - r // 6), (x + r + 1, y - r // 6), (x, y + r)])

    def draw_hud(self, s):
        for i in range(MAX_HP):
            x = 30 + i * 30
            if i < self.hp:
                self.heart(s, x, 30, 11, PINK)
            elif i < START_HP:
                self.heart(s, x, 30, 11, (70, 50, 90))
        sc = text_outline(f"{int(self.score):,}", 40)
        s.blit(sc, (W / 2 - sc.get_width() / 2, 10))
        gd = text_outline(grade_of(self.score), 20, (255, 220, 120))
        s.blit(gd, (W / 2 - gd.get_width() / 2, 58))
        bt = text_outline(f"최고 {self.best:,}", 20, (180, 230, 255))
        s.blit(bt, (W - bt.get_width() - 18, 16))
        if self.speed > 1:
            sp = text_outline(f"x{self.speed:.1f}", 20, (255, 140, 180))
            s.blit(sp, (W - sp.get_width() - 18, 44))
        if self.pattern_name_t > 0 and self.pattern_name:
            a = min(1.0, self.pattern_name_t)
            t = text_outline(self.pattern_name, 28, (255, 200, 225))
            t.set_alpha(int(255 * a))
            s.blit(t, (W / 2 - t.get_width() / 2, 92))

    def center(self, s, txt, size, y, color=(255, 255, 255)):
        t = text_outline(txt, size, color, width=3 if size >= 40 else 2)
        s.blit(t, (W / 2 - t.get_width() / 2, y))
        return t

    def draw(self, s):
        self.draw_bg(s)
        if self.state == TITLE:
            self.draw_title(s)
            return
        ox = oy = 0
        if self.shake > 0:
            m = 9 * self.shake
            ox, oy = int(random.uniform(-m, m)), int(random.uniform(-m, m))

        world = s
        self.draw_solids(world, ox, oy)
        # 위험 표시 먼저, 그 위에 진짜 장애물
        for h in self.hazards:
            if isinstance(h, Warn):
                h.draw(self, world)
        for it in self.heals:
            self.draw_heal(world, it, ox, oy)
        if self.state != GAME_OVER:
            self.draw_player(world, ox, oy)
        for h in self.hazards:
            if not isinstance(h, Warn):
                h.draw(self, world)
        for p in self.particles:
            a = p.life / p.max_life
            sz = max(1, int(p.size * a))
            pygame.draw.rect(world, p.color, (int(p.x + ox) - sz // 2, int(p.y + oy) - sz // 2, sz, sz))

        # 자막
        if self.subtitle:
            t = text_outline(self.subtitle[0], 34, (255, 255, 255), width=3)
            s.blit(t, (W / 2 - t.get_width() / 2, FLOOR_Y + 30))

        for txt, x, y, left, col, size in (self.popups if self.state != GAME_OVER else []):
            t = text_outline(txt, size, col, width=3)
            t.set_alpha(int(255 * min(1.0, left * 2)))
            s.blit(t, (x - t.get_width() / 2, y - t.get_height() / 2))

        if self.danger_t > 0:
            k = min(1.0, self.danger_t)
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            for i in range(18):
                pygame.draw.rect(ov, (180, 0, 40, int(10 * k)), (i * 6, i * 6, W - i * 12, H - i * 12), 12)
            s.blit(ov, (0, 0))
            if int(self.danger_t * 6) % 2 == 0:
                t = text_outline(DANGER_TEXT, 44, (255, 90, 110), width=3)
                s.blit(t, (W / 2 - t.get_width() / 2, 160))

        if self.flash > 0:
            fl = pygame.Surface((W, H), pygame.SRCALPHA)
            fl.fill((255, 255, 255, int(110 * min(1, self.flash * 4))))
            s.blit(fl, (0, 0))

        self.draw_hud(s)

        if self.state == PAUSED:
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 160))
            s.blit(dim, (0, 0))
            self.center(s, PAUSE_TEXT, 64, H / 2 - 80)
            self.center(s, f"P: 계속    R: {RETRY_TEXT}    ESC: 종료", 24, H / 2 + 10, (220, 220, 240))

        if self.state == GAME_OVER:
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((0, 0, 0, min(180, int(self.dead_t * 300))))
            s.blit(dim, (0, 0))
            if self.dead_t > 0.5:
                self.center(s, "GAME OVER", 80, H / 2 - 190, PINK)
                self.center(s, f"점수  {int(self.score):,}", 44, H / 2 - 80)
                self.center(s, f"등급  {grade_of(self.score)}", 40, H / 2 - 20, (255, 220, 120))
                if self.new_best:
                    if int(self.dead_t * 4) % 2 == 0:
                        self.center(s, "★ 최고 기록! ★", 34, H / 2 + 45, (255, 230, 90))
                else:
                    self.center(s, f"최고 기록  {self.best:,}", 28, H / 2 + 50, (180, 230, 255))
                self.center(s, f"R / 스페이스: {RETRY_TEXT}     T: 처음 화면", 22, H / 2 + 130, (220, 220, 240))

    def draw_title(self, s):
        t = self.clock_t
        pygame.draw.rect(s, FLOOR_COLOR, (0, FLOOR_Y, W, H - FLOOR_Y))
        pygame.draw.line(s, PLATFORM_COLOR, (0, FLOOR_Y), (W, FLOOR_Y), 4)
        # 데모 네모가 통통
        hop = abs(math.sin(t * 3)) * 120
        r = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
        r.midbottom = (W * 0.15, FLOOR_Y - hop)
        pygame.draw.rect(s, PLAYER_COLOR, r)
        pygame.draw.rect(s, (255, 255, 255), r, 2)
        for i in range(6):
            x = (i * 260 + t * 220) % (W + 200) - 100
            box = pygame.Rect(0, 0, 60, 60)
            box.center = (x, 300 + math.sin(t * 2 + i) * 40)
            pygame.draw.rect(s, PINK, box)
            pygame.draw.rect(s, PINK_LIGHT, box.inflate(-8, -8), 2)
        bob = math.sin(t * 2.5) * 6
        self.center(s, GAME_TITLE, 88, 110 + bob, (255, 255, 255))
        self.center(s, "쏟아지는 밈을 피해서 점수를 올려라!", 24, 225, (255, 200, 225))
        if int(t * 2) % 2 == 0:
            self.center(s, "스페이스 / 엔터로 시작", 34, 400, (140, 230, 255))
        self.center(s, "A·D / ←→ 이동     스페이스·W·↑ 점프 (공중에서 한 번 더 = 더블 점프)     P 왕잠시", 18, 460, (220, 210, 240))
        self.center(s, f"최고 기록  {self.best:,}   ({grade_of(self.best)})", 22, 495, (180, 230, 255))
        self.center(s, "※ 비공식 팬게임", 16, H - 40, (170, 160, 190))


# ───────────────────────── 실행 ─────────────────────────
def start_music():
    for name in ("bgm.mp3", "bgm.ogg", "bgm.wav"):
        path = os.path.join(IMG_DIR, name)
        if os.path.exists(path):
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(0.6)
                pygame.mixer.music.play(-1)
            except Exception:
                pass
            return


def main():
    pygame.init()
    window = pygame.display.set_mode((W, H), pygame.RESIZABLE)
    pygame.display.set_caption(GAME_TITLE)
    try:
        pygame.key.stop_text_input()   # 한글 입력기(IME) 때문에 키가 씹히는 거 방지
    except Exception:
        pass
    start_music()
    screen = pygame.Surface((W, H))
    game = Game()
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 1 / 20)
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False
            elif e.type == pygame.KEYDOWN:
                game.key_down(e.key)
            elif e.type == pygame.KEYUP:
                game.key_up(e.key)
            elif e.type == pygame.WINDOWFOCUSLOST and game.state == PLAYING:
                game.state = PAUSED
        game.step(dt, pygame.key.get_pressed())
        game.draw(screen)
        ww, wh = window.get_size()
        k = min(ww / W, wh / H)
        sw, sh = int(W * k), int(H * k)
        window.fill((0, 0, 0))
        if (sw, sh) == (W, H):
            window.blit(screen, (0, 0))
        else:
            window.blit(pygame.transform.smoothscale(screen, (sw, sh)), ((ww - sw) // 2, (wh - sh) // 2))
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
