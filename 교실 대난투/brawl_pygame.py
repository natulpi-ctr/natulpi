# -*- coding: utf-8 -*-
"""
🔔 교실 대난투 (파이게임 버전)

- 위에서 내려다보는 학교 맵, 방(칸)마다 나뉘어 있음: 1반 교실 / 과학실 / 음악실 / 복도 / 급식실 / 체육관
- 최대 4명: 1P(사람) + 2P(사람, 선택) + 빈 자리는 봇
- 혼자 할 땐 내가 있는 방만 밝게 보이고, 다른 방 적은 안 보임 (2명 모드는 전체 공개)
- 야구 배트 / 새총 / 물풍선 / 우유(회복) / 운동화(빨라짐) 주워서 싸우기
- 실행:  pip install pygame  →  python brawl_pygame.py

조작법
  [혼자]  WASD/방향키 이동, J 또는 Space 공격(꾹 = 연속), K 또는 Shift 대시
  [2명]   1P: WASD 이동, F 공격, G 대시
          2P: 방향키 이동, . 공격, / 대시  (숫자패드 1 / 2 도 됨)
  R 다시 하기, ESC 처음 화면 / 종료
"""
import math
import random
from collections import deque

import pygame

V2 = pygame.math.Vector2

# ───────────────────────── 맵 (한 글자 = 한 칸) ─────────────────────────
# #: 벽   .: 바닥   D: 책상/피아노/뜀틀   T: 실험대/급식 테이블   L: 사물함
# *: 수풀(화분) - 안에 들어가면 멀리서 안 보임   S: 부활 자리   +: 아이템 나오는 자리
MAP = [
    '##############################################',
    '#*...........*#LL.........LL#*..............*#',
    '#.............#.............#................#',
    '#.DD..DD..DD..#..TTT...TTT..#...DDD....DDD...#',
    '#.............#..TTT...TTT..#................#',
    '#.DD..DD..DD.........+.............+.........#',
    '#......+.....................................#',
    '#.DD..DD..DD..#..TTT...TTT..#..D..D..D..D....#',
    '#.............#..TTT...TTT..#................#',
    '#S............#.............#...............S#',
    '#*...........*#*.....S.....*#*......*.......*#',
    '######..############...############...########',
    '#............................................#',
    '#...*.....##..........+..........##.....*....#',
    '#.S.......##.....................##.......S..#',
    '#............................................#',
    '########...###################...#######..####',
    '#*..................*#*.....................*#',
    '#....................#.......................#',
    '#..TTTTT....TTTTT....#..##...............##..#',
    '#....................#.......................#',
    '#..TTTTT....TTTTT....#...........+...........#',
    '#........+...........#.......................#',
    '#..TTTTT....TTTTT..........DD.........DD.....#',
    '#............................................#',
    '#..TTTTT....TTTTT....#...........S...........#',
    '#....................#.......................#',
    '#S...................#.....DD.........DD.....#',
    '#....................#.......................#',
    '#LLLL.........LLLLLLL#..##...............##..#',
    '#*..................*#*.....................*#',
    '##############################################']
TW, TH = len(MAP[0]), len(MAP)

# 방(칸) 구역: 같은 방에 있어야 서로 보임 (문 위에 서면 양쪽 방 다 보임)
ROOMS = [
    dict(n='1반 교실', x=1, y=1, w=13, h=10, f=(205, 168, 112), p='wood'),
    dict(n='과학실', x=15, y=1, w=13, h=10, f=(176, 196, 206), p='tile'),
    dict(n='음악실', x=29, y=1, w=16, h=10, f=(142, 104, 178), p='carpet'),
    dict(n='복도', x=1, y=12, w=44, h=4, f=(160, 166, 176), p='tile'),
    dict(n='급식실', x=1, y=17, w=20, h=14, f=(226, 214, 182), p='check'),
    dict(n='체육관', x=22, y=17, w=23, h=14, f=(214, 146, 78), p='wood')]

# ───────────────────────── 무기 / 아이템 / 밸런스 ─────────────────────────
WEAP = [
    dict(n='맨손', melee=True, rng=1.0, arc=60, dmg=12, cd=0.36, kb=4),
    dict(n='야구 배트', melee=True, rng=1.55, arc=72, dmg=26, cd=0.55, kb=9, ammo=12),
    dict(n='새총', melee=False, rng=9, dmg=14, cd=0.3, spd=16, ammo=14),
    dict(n='물풍선', melee=False, rng=6, dmg=20, cd=0.65, ammo=5, rad=1.8)]
ITEMS = [None, dict(n='야구 배트', w=1), dict(n='새총', w=2), dict(n='물풍선', w=3), dict(n='우유', heal=40), dict(n='운동화', spd=6.0)]
ITEM_P = [0, 22, 22, 18, 24, 14]      # 아이템 나올 확률(가중치)
HP, SPEED, SHOES, SLOW = 100, 4.3, 1.35, 0.55
DASH_SPD, DASH_T, DASH_CD = 13.0, 0.17, 1.6
RESPAWN, INV, ITEM_RE, R = 3.0, 1.5, 9.0, 0.36
BOT_ERR, BOT_CD, BOT_REACT = [22, 9, 3], [1.7, 1.2, 1.0], [0.7, 0.4, 0.15]
PCOL = [(59, 123, 255), (255, 77, 77), (46, 204, 113), (255, 196, 0)]
BOT_NAMES = ['로봇 반장', '로봇 부반장', '로봇 전학생', '로봇 선도부']


def tile(x, y):
    return '#' if x < 0 or y < 0 or x >= TW or y >= TH else MAP[y][x]


def solid_c(c):
    return c in '#DTL'


def solid_at(x, y):
    return solid_c(tile(int(math.floor(x)), int(math.floor(y))))


def wall_at(x, y):
    return tile(int(math.floor(x)), int(math.floor(y))) in '#L'


def bush_at(x, y):
    return tile(int(math.floor(x)), int(math.floor(y))) == '*'


ROOMID = [[-1] * TW for _ in range(TH)]
for _y in range(TH):
    for _x in range(TW):
        for _i, _r in enumerate(ROOMS):
            if _r['x'] <= _x < _r['x'] + _r['w'] and _r['y'] <= _y < _r['y'] + _r['h']:
                ROOMID[_y][_x] = _i
                break


def room_at(x, y):
    tx, ty = int(math.floor(x)), int(math.floor(y))
    if tx < 0 or ty < 0 or tx >= TW or ty >= TH:
        return -1
    return ROOMID[ty][tx]


def rooms_of(x, y):
    """이 자리에서 보이는 방들 (문 위면 양쪽 방)"""
    r = room_at(x, y)
    if r >= 0:
        return [r]
    s = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = room_at(x + dx, y + dy)
        if q >= 0 and q not in s:
            s.append(q)
    return s


SPAWNS = [V2(x + 0.5, y + 0.5) for y in range(TH) for x in range(TW) if MAP[y][x] == 'S']
SPOTS = [V2(x + 0.5, y + 0.5) for y in range(TH) for x in range(TW) if MAP[y][x] == '+']
WANDER = [V2(r['x'] + r['w'] / 2, r['y'] + r['h'] / 2) for r in ROOMS] + SPAWNS


def sight_line(a, b):
    d = a.distance_to(b)
    n = max(1, int(math.ceil(d / 0.15)))
    for i in range(1, n):
        t = i / n
        if wall_at(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t):
            return False
    return True


def can_see(p, q):
    if p is q:
        return True
    if q is None or q.dead:
        return False
    if p.pos.distance_to(q.pos) < 2.3:
        return True
    if bush_at(q.pos.x, q.pos.y):
        return False
    a, b = rooms_of(p.pos.x, p.pos.y), rooms_of(q.pos.x, q.pos.y)
    return any(r in b for r in a)


def find_path(sx, sy, gx, gy):
    """칸 단위 BFS 길찾기 (봇용)"""
    s = (min(max(int(sx), 0), TW - 1), min(max(int(sy), 0), TH - 1))
    g = (int(gx), int(gy))
    if solid_c(tile(*g)):
        return []
    prev = {s: s}
    dq = deque([s])
    while dq:
        c = dq.popleft()
        if c == g:
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dy)
            if n in prev or solid_c(tile(*n)):
                continue
            prev[n] = c
            dq.append(n)
    if g not in prev:
        return []
    path = []
    c = g
    while c != s:
        path.append(V2(c[0] + 0.5, c[1] + 0.5))
        c = prev[c]
    return path[::-1]


def collide(p):
    """원(플레이어) ↔ 막힌 칸 밀어내기"""
    for _ in range(2):
        for ty in range(int(math.floor(p.y - R)), int(math.floor(p.y + R)) + 1):
            for tx in range(int(math.floor(p.x - R)), int(math.floor(p.x + R)) + 1):
                if not solid_c(tile(tx, ty)):
                    continue
                cx, cy = min(max(p.x, tx), tx + 1), min(max(p.y, ty), ty + 1)
                dx, dy = p.x - cx, p.y - cy
                d = math.hypot(dx, dy)
                if d >= R:
                    continue
                if d < 1e-6:
                    opts = sorted([(p.x - tx, -1, 0), (tx + 1 - p.x, 1, 0), (p.y - ty, 0, -1), (ty + 1 - p.y, 0, 1)])
                    o = opts[0]
                    p.x += o[1] * (o[0] + R)
                    p.y += o[2] * (o[0] + R)
                else:
                    p.x += dx / d * (R - d)
                    p.y += dy / d * (R - d)
    p.x = min(max(p.x, 1 + R), TW - 1 - R)
    p.y = min(max(p.y, 1 + R), TH - 1 - R)


def ang_diff(a, b):
    d = (a - b) % (math.pi * 2)
    return abs(d - math.pi * 2 if d > math.pi else d)


def dir_of(r):
    return V2(math.cos(r), math.sin(r))


def nrm(v):
    return v.normalize() if v.length_squared() > 1e-9 else V2(0, 0)


# ───────────────────────── 플레이어 ─────────────────────────
class Player:
    def __init__(self, slot, name, bot):
        self.slot, self.name, self.bot = slot, name, bot
        self.pos, self.v, self.kb = V2(0, 0), V2(0, 0), V2(0, 0)
        self.face = 0.0
        self.hp = HP
        self.dead, self.respawn = True, 0.5
        self.inv = self.cd = self.buf = self.dash_cd = self.dash_t = 0.0
        self.dash_dir = V2(1, 0)
        self.slow = self.shoes = self.swing = self.hurt = 0.0
        self.weapon, self.ammo = 0, 0
        self.kills = self.deaths = 0
        self.brain = None


class Ctl:
    def __init__(self, mv=None, atk_h=False, atk=False, dash=False, aim=None):
        self.mv = mv if mv is not None else V2(0, 0)
        self.atk_h, self.atk, self.dash, self.aim = atk_h, atk, dash, aim


KEYSETS = {
    'one': dict(u=[pygame.K_w, pygame.K_UP], d=[pygame.K_s, pygame.K_DOWN], l=[pygame.K_a, pygame.K_LEFT], r=[pygame.K_d, pygame.K_RIGHT],
                a=[pygame.K_j, pygame.K_SPACE], s=[pygame.K_k, pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_l]),
    'p1': dict(u=[pygame.K_w], d=[pygame.K_s], l=[pygame.K_a], r=[pygame.K_d], a=[pygame.K_f, pygame.K_c], s=[pygame.K_g, pygame.K_v]),
    'p2': dict(u=[pygame.K_UP], d=[pygame.K_DOWN], l=[pygame.K_LEFT], r=[pygame.K_RIGHT],
               a=[pygame.K_PERIOD, pygame.K_KP1, pygame.K_RETURN, pygame.K_KP_ENTER], s=[pygame.K_SLASH, pygame.K_KP2, pygame.K_RSHIFT]),
}


class KeyCtl:
    def __init__(self, scheme, game):
        self.k, self.g = KEYSETS[scheme], game

    def read(self):
        held, pr = self.g.held, self.g.pressed
        H = lambda c: any(held[k] for k in self.k[c])
        P = lambda c: any(k in pr for k in self.k[c])
        mv = V2((1 if H('r') else 0) - (1 if H('l') else 0), (1 if H('d') else 0) - (1 if H('u') else 0))
        if mv.length() > 1:
            mv = mv.normalize()
        return Ctl(mv, H('a'), P('a'), P('s'))


# ───────────────────────── 게임 ─────────────────────────
class Game:
    def __init__(self):
        self.rule = dict(mode='time', len=180, ko=10, bots=2, lvl=1)
        self.players = [None] * 4
        self.ctl = [None] * 4
        self.proj, self.feed, self.parts, self.texts = [], [], [], []
        self.items = [dict(x=s.x, y=s.y, type=0, t=0.0) for s in SPOTS]
        self.state, self.mode = 'title', 'solo'
        self.time = self.clock = self.cd = 0.0
        self.msg, self.msg_t, self.small, self.small_t = '', 0.0, '', 0.0
        self.winner = -1
        self.held = pygame.key.get_pressed()
        self.pressed = set()
        self._fonts = {}
        self.map_surf = None
        self.map_S = 0
        self.fade = [0.0] * len(ROOMS)
        self.demo()

    # ── 진행 ──
    def setup(self, mode):
        self.mode = mode
        self.players = [None] * 4
        self.ctl = [None] * 4
        if mode == 'duo':
            self.players[0], self.players[1] = Player(0, '1P', False), Player(1, '2P', False)
            self.ctl[0], self.ctl[1] = KeyCtl('p1', self), KeyCtl('p2', self)
            humans = 2
        else:
            self.players[0] = Player(0, '나', False)
            self.ctl[0] = KeyCtl('one', self)
            humans = 1
        want = min(self.rule['bots'], 4 - humans)
        if mode == 'solo':
            want = max(1, want)
        for i in range(humans, humans + want):
            self.players[i] = Player(i, BOT_NAMES[i], True)
        self.start()

    def demo(self):
        self.mode = 'demo'
        self.players = [Player(i, BOT_NAMES[i], True) for i in range(4)]
        self.ctl = [None] * 4
        self.start()
        self.state = 'title'

    def start(self):
        self.proj, self.feed, self.parts, self.texts = [], [], [], []
        self.state, self.cd = 'count', 3.2
        self.clock = self.rule['len'] if self.rule['mode'] == 'time' else 0.0
        self.winner = -1
        self.msg_t = 0
        for it in self.items:
            it['type'], it['t'] = 0, random.uniform(0.5, 3)
        for p in self.players:
            if p:
                p.kills = p.deaths = 0
                self.spawn(p, True)

    def spawn(self, p, quiet=False):
        best, bs = SPAWNS[0], -1
        for s in SPAWNS:
            m = min([q.pos.distance_to(s) for q in self.players if q and q is not p and not q.dead] or [99])
            sc = m + random.random() * 2
            if sc > bs:
                bs, best = sc, s
        p.pos, p.v, p.kb = V2(best), V2(0, 0), V2(0, 0)
        p.hp, p.dead, p.inv = HP, False, INV
        p.weapon = p.ammo = 0
        p.cd = p.slow = p.shoes = p.dash_t = 0
        p.brain = None
        d = V2(TW / 2, TH / 2) - p.pos
        p.face = math.atan2(d.y, d.x)
        if not quiet:
            self.puff(p.pos, 14, (255, 255, 255), 3, 0.5, 0.09)
            if self.is_mine(p):
                self.show_small('부활! 잠깐 무적이야')

    def is_mine(self, p):
        return p is not None and not p.bot and self.mode in ('solo', 'duo')

    def show_msg(self, t, d=1.4):
        self.msg, self.msg_t = t, d

    def show_small(self, t, d=1.6):
        self.small, self.small_t = t, d

    def step(self, dt):
        self.time += dt
        for it in self.items:
            if not it['type']:
                it['t'] -= dt
                if it['t'] <= 0:
                    it['type'] = random.choices(range(1, 6), ITEM_P[1:])[0]
        if self.state == 'count':
            before = math.ceil(self.cd)
            self.cd -= dt
            if math.ceil(self.cd) != before and self.cd > 0:
                self.show_msg(str(math.ceil(self.cd)), 0.9)
            if self.cd <= 0:
                self.state = 'play'
                self.show_msg('싸워라!', 1)
        play = self.state == 'play'
        live = play or self.state == 'title'
        if play:
            if self.rule['mode'] == 'time':
                self.clock -= dt
                if self.clock <= 0:
                    self.clock = 0
                    self.finish()
            else:
                self.clock += dt
        for p in self.players:
            if not p:
                continue
            if p.bot:
                c = bot_think(self, p, dt) if live else Ctl()
            else:
                c = self.ctl[p.slot].read() if (live and self.ctl[p.slot]) else Ctl()
            self.update_player(p, c, dt, live)
        al = [p for p in self.players if p and not p.dead]
        for i in range(len(al)):
            for j in range(i + 1, len(al)):
                a, b = al[i], al[j]
                d = b.pos - a.pos
                l = d.length()
                if 1e-4 < l < R * 2:
                    k = d * ((R * 2 - l) / l * 0.5)
                    a.pos -= k
                    b.pos += k
                    collide(a.pos)
                    collide(b.pos)
        self.step_proj(dt)
        self.feed = [f for f in self.feed if self.time - f['t'] < 6]
        if play and self.rule['mode'] == 'ko' and any(p and p.kills >= self.rule['ko'] for p in self.players):
            self.finish()

    def finish(self):
        if self.state == 'end':
            return
        self.state = 'end'
        ps = sorted([p for p in self.players if p], key=lambda p: (-p.kills, p.deaths))
        self.winner = ps[0].slot if ps else -1

    def update_player(self, p, c, dt, live):
        p.swing = max(0, p.swing - dt)
        p.hurt = max(0, p.hurt - dt)
        if p.dead:
            if live:
                p.respawn -= dt
                if p.respawn <= 0:
                    self.spawn(p)
            return
        for a in ('inv', 'cd', 'dash_cd', 'slow', 'shoes', 'buf'):
            setattr(p, a, max(0.0, getattr(p, a) - dt))
        mv = c.mv
        if mv.length() > 0.2:
            p.face = math.atan2(mv.y, mv.x)
        spd = SPEED * (SHOES if p.shoes > 0 else 1) * (SLOW if p.slow > 0 else 1) * (0.8 if p.swing > 0 and WEAP[p.weapon]['melee'] else 1)
        if c.dash and p.dash_cd <= 0:
            p.dash_t, p.dash_cd = DASH_T, DASH_CD
            p.dash_dir = nrm(mv) if mv.length() > 0.2 else dir_of(p.face)
            self.puff(p.pos, 8, (230, 230, 230), 2, 0.35, 0.1)
        if p.dash_t > 0:
            p.dash_t -= dt
            p.v = p.dash_dir * (DASH_SPD * (0.7 if p.slow > 0 else 1))
        else:
            k = 1 - math.exp(-22 * dt)
            p.v += (mv * spd - p.v) * k
        tot = p.v + p.kb
        p.kb *= math.exp(-9 * dt)
        steps = max(1, int(math.ceil(tot.length() * dt / 0.18)))
        for _ in range(steps):
            p.pos += tot * (dt / steps)
            collide(p.pos)
        if c.atk:
            p.buf = 0.18
        if (c.atk_h or p.buf > 0) and p.cd <= 0:
            p.buf = 0
            self.attack(p, c.aim)
        for it in self.items:
            if not it['type'] or p.pos.distance_to((it['x'], it['y'])) > 0.75:
                continue
            I = ITEMS[it['type']]
            if 'heal' in I:
                if p.hp >= HP:
                    continue
                p.hp = min(HP, p.hp + I['heal'])
            elif 'spd' in I:
                p.shoes = I['spd']
            else:
                p.weapon, p.ammo = I['w'], WEAP[I['w']]['ammo']
            self.puff(V2(it['x'], it['y']), 10, (255, 230, 90), 3, 0.4, 0.08)
            if self.is_mine(p) and self.state != 'title':
                extra = f" ({WEAP[I['w']]['ammo']}번)" if 'w' in I else f" (+{I['heal']})" if 'heal' in I else ' (빨라짐!)'
                self.show_small(f"{p.name} {I['n']} 획득!{extra}" if self.mode == 'duo' else f"{I['n']} 획득!{extra}")
            it['type'], it['t'] = 0, ITEM_RE

    def attack(self, p, aim):
        w = WEAP[p.weapon]
        d = nrm(aim) if aim is not None else dir_of(p.face)
        if aim is None:   # 가까운 적 쪽으로 살짝 자동 조준
            best, bs = None, 1e9
            for q in self.players:
                if not q or q is p or q.dead or not can_see(p, q):
                    continue
                dd = p.pos.distance_to(q.pos)
                if dd > w['rng'] + 1.0:
                    continue
                to = q.pos - p.pos
                da = ang_diff(math.atan2(to.y, to.x), math.atan2(d.y, d.x))
                if da > (1.0 if w['melee'] else 0.55):
                    continue
                if da + dd * 0.05 < bs:
                    bs, best = da + dd * 0.05, q
            if best:
                d = nrm(best.pos - p.pos)
        p.face = math.atan2(d.y, d.x)
        p.cd = w['cd'] * (BOT_CD[self.rule['lvl']] if p.bot else 1)
        p.swing = 0.22
        if w['melee']:
            for q in self.players:
                if not q or q is p or q.dead:
                    continue
                to = q.pos - p.pos
                dd = to.length()
                if dd > w['rng'] + R:
                    continue
                if dd > 0.5 and ang_diff(math.atan2(to.y, to.x), p.face) > math.radians(w['arc']):
                    continue
                if not sight_line(p.pos, q.pos):
                    continue
                self.damage(q, w['dmg'], p, d * w['kb'], p.weapon)
        elif p.weapon == 2:
            self.proj.append(dict(k=2, pos=p.pos + d * 0.45, v=d * w['spd'], life=w['rng'] / w['spd'], o=p.slot, h=0))
        elif p.weapon == 3:
            dist = 5.0
            for q in self.players:
                if q and q is not p and not q.dead and can_see(p, q):
                    to = q.pos - p.pos
                    if ang_diff(math.atan2(to.y, to.x), p.face) < 0.3:
                        dist = min(dist, to.length())
            dist = min(max(dist, 1.5), w['rng'])
            T = dist / 9
            self.proj.append(dict(k=3, pos=p.pos + d * 0.4, v=d * 9, life=T, T=T, o=p.slot, h=0))
        if p.weapon:
            p.ammo -= 1
            if p.ammo <= 0:
                p.weapon = p.ammo = 0

    def damage(self, q, dmg, src, kb, wi):
        if q.dead or q.inv > 0:
            return
        q.hp -= dmg
        q.kb += kb
        q.hurt = 0.15
        self.puff(q.pos, 7, (255, 240, 180), 4, 0.3, 0.09)
        self.texts.append(dict(x=q.pos.x, y=q.pos.y - 0.6, t='-%d' % dmg, life=0.8, c=(255, 90, 90) if self.is_mine(q) else (255, 255, 255)))
        if q.hp <= 0:
            q.hp, q.dead, q.respawn = 0, True, RESPAWN
            q.deaths += 1
            q.weapon = q.ammo = 0
            k = src if src is not q else None
            if k:
                k.kills += 1
            self.feed.append(dict(a=k.slot if k else -1, b=q.slot, w=wi, t=self.time))
            self.puff(q.pos, 18, PCOL[q.slot], 5, 0.6, 0.12)
            if self.state != 'title':
                if k and self.is_mine(k) and not self.is_mine(q):
                    self.show_msg(f'{q.name} KO!' if self.mode == 'solo' else f'{k.name} → {q.name} KO!', 1.6)
                elif self.is_mine(q) and self.mode == 'solo':
                    self.show_msg(f'{k.name}한테 당했어…' if k else 'KO 당했어…', 2)

    def step_proj(self, dt):
        keep = []
        for b in self.proj:
            b['life'] -= dt
            dead = False
            n = max(1, int(math.ceil(b['v'].length() * dt / 0.15)))
            for _ in range(n):
                b['pos'] += b['v'] * (dt / n)
                hit_wall = solid_at(*b['pos']) if b['k'] == 2 else wall_at(*b['pos'])
                if hit_wall:
                    dead = True
                    if b['k'] == 3:
                        b['pos'] -= nrm(b['v']) * 0.2
                        self.burst(b)
                    else:
                        self.puff(b['pos'], 5, (200, 200, 200), 2, 0.25, 0.06)
                    break
                if b['k'] == 2:
                    for q in self.players:
                        if not q or q.dead or q.slot == b['o'] or q.pos.distance_to(b['pos']) > R + 0.12:
                            continue
                        src = self.players[b['o']] or q
                        self.damage(q, WEAP[2]['dmg'], src, nrm(b['v']) * 3, 2)
                        dead = True
                        break
                if dead:
                    break
            if b['k'] == 3 and b['T'] > 0:
                t = 1 - b['life'] / b['T']
                b['h'] = 4 * 1.1 * t * (1 - t)
            if not dead and b['life'] <= 0:
                dead = True
                if b['k'] == 3:
                    self.burst(b)
            if not dead:
                keep.append(b)
        self.proj = keep

    def burst(self, b):   # 물풍선 터짐
        self.puff(b['pos'], 26, (90, 180, 255), 5, 0.6, 0.11)
        self.parts.append(dict(x=b['pos'].x, y=b['pos'].y, vx=0, vy=0, life=0.5, max=0.5, c=(120, 200, 255), s=WEAP[3]['rad'], kind='ring'))
        src = self.players[b['o']]
        for q in self.players:
            if not q or q.dead or q.slot == b['o'] or q.pos.distance_to(b['pos']) > WEAP[3]['rad']:
                continue
            q.slow = max(q.slow, 1.8)
            self.damage(q, WEAP[3]['dmg'], src or q, nrm(q.pos - b['pos']) * 5, 3)

    def puff(self, pos, n, c, spd, life, size):
        for _ in range(n):
            a, v = random.uniform(0, 7), random.uniform(spd * 0.3, spd)
            self.parts.append(dict(x=pos.x, y=pos.y, vx=math.cos(a) * v, vy=math.sin(a) * v, life=life, max=life, c=c, s=size * random.uniform(0.6, 1.2), kind='dot'))

    # ── 그리기 ──
    def font(self, size, bold=True):
        key = (size, bold)
        if key not in self._fonts:
            f = None
            for name in ("malgungothic", "맑은고딕", "applesdgothicneo", "applegothic", "nanumgothic", "nanumbarungothic",
                         "notosanscjkkr", "notosanskr", "notosanscjk", "gulim", "dotum", "wenquanyizenhei", "unifont"):
                path = pygame.font.match_font(name, bold=bold)
                if path:
                    try:
                        f = pygame.font.Font(path, size)
                        break
                    except Exception:
                        f = None
            self._fonts[key] = f or pygame.font.Font(None, size)
        return self._fonts[key]

    def text(self, surf, t, size, pos, c=(255, 255, 255), center=True, shadow=True):
        f = self.font(size)
        img = f.render(t, True, c)
        r = img.get_rect()
        if center:
            r.center = pos
        else:
            r.topleft = pos
        if shadow:
            sh = f.render(t, True, (0, 0, 0))
            for dx, dy in ((2, 2), (-1, 1), (1, -1), (2, 0)):
                surf.blit(sh, r.move(dx, dy))
        surf.blit(img, r)
        return r

    def build_map(self, S):
        """맵은 한 번만 그려서 재사용"""
        S = max(8, int(S))
        surf = pygame.Surface((TW * S, TH * S))
        surf.fill((43, 47, 60))
        shade = lambda c, k: tuple(max(0, min(255, int(v * k))) for v in c)
        for y in range(TH):
            for x in range(TW):
                ch = MAP[y][x]
                if ch == '#':
                    continue
                ri = ROOMID[y][x]
                if ri < 0:
                    rs = rooms_of(x + 0.5, y + 0.5)
                    ri = rs[0] if rs else 3
                Rm = ROOMS[ri]
                f, X, Y = Rm['f'], x * S, y * S
                pygame.draw.rect(surf, f, (X, Y, S, S))
                if Rm['p'] == 'wood':
                    for i in range(4):
                        pygame.draw.rect(surf, shade(f, 0.94 if (i + x) % 2 else 1.03), (X, Y + i * S // 4, S, S // 4 - 1))
                elif Rm['p'] == 'tile':
                    pygame.draw.rect(surf, shade(f, 0.96 if (x + y) % 2 else 1.02), (X, Y, S, S))
                    pygame.draw.rect(surf, shade(f, 0.85), (X, Y, S, S), 1)
                elif Rm['p'] == 'check':
                    pygame.draw.rect(surf, shade(f, 0.9 if (x + y) % 2 else 1.05), (X, Y, S, S))
                elif Rm['p'] == 'carpet':
                    for i in range(4):
                        pygame.draw.rect(surf, shade(f, 1.12), (X + S // 6 + (i % 2) * S // 2, Y + S // 6 + (i // 2) * S // 2, 2, 2))
        gym = ROOMS[5]
        pygame.draw.rect(surf, (240, 240, 240), ((gym['x'] + 1) * S, (gym['y'] + 1) * S, (gym['w'] - 2) * S, (gym['h'] - 2) * S), 2)
        cx = int((gym['x'] + gym['w'] / 2) * S)
        pygame.draw.line(surf, (240, 240, 240), (cx, (gym['y'] + 1) * S), (cx, (gym['y'] + gym['h'] - 1) * S), 2)
        pygame.draw.circle(surf, (240, 240, 240), (cx, int((gym['y'] + gym['h'] / 2) * S)), int(2.2 * S), 2)
        for y in range(TH):
            for x in range(TW):
                ch, X, Y, ri = MAP[y][x], x * S, y * S, ROOMID[y][x]
                if ch == 'D':
                    if ri == 2:
                        alone = MAP[y][x - 1] != 'D' and MAP[y][x + 1] != 'D'
                        if alone:
                            pygame.draw.rect(surf, (90, 59, 38), (X + S // 4, Y + S // 4, S // 2, S // 2))
                        else:
                            pygame.draw.rect(surf, (22, 22, 28), (X, Y + 2, S, S - 4))
                            pygame.draw.rect(surf, (244, 244, 244), (X, Y + S * 5 // 8, S, S // 4))
                    elif ri == 5:
                        pygame.draw.rect(surf, (233, 226, 210), (X + 1, Y + 2, S - 2, S - 4))
                        pygame.draw.rect(surf, (192, 57, 43), (X + 1, Y + 2, S - 2, S // 5))
                    else:
                        pygame.draw.rect(surf, (0, 0, 0), (X + 4, Y + 6, S - 6, S - 6))
                        pygame.draw.rect(surf, (139, 90, 43), (X + 2, Y + 3, S - 4, S - 7))
                        pygame.draw.rect(surf, (232, 226, 208), (X + S // 4, Y + S // 3, S // 3, S // 4))
                elif ch == 'T':
                    if ri == 1:
                        pygame.draw.rect(surf, (233, 238, 242), (X, Y, S, S))
                        pygame.draw.rect(surf, (32, 38, 46), (X + 1, Y + 1, S - 2, S - 2))
                    else:
                        pygame.draw.rect(surf, (127, 182, 217), (X, Y + 1, S, S - 2))
                        if (x * 7 + y) % 3 == 0:
                            pygame.draw.circle(surf, (255, 255, 255), (X + S // 2, Y + S // 2), S // 5)
                            pygame.draw.circle(surf, (243, 156, 18), (X + S // 2, Y + S // 2), S // 10)
                elif ch == 'L':
                    pygame.draw.rect(surf, (79, 109, 143), (X, Y, S, S))
                    pygame.draw.rect(surf, (102, 136, 173), (X, Y, S, max(2, S // 7)))
                    pygame.draw.line(surf, (59, 84, 112), (X + S // 2, Y + 3), (X + S // 2, Y + S), 2)
                elif ch == '#':
                    front = y + 1 < TH and MAP[y + 1][x] != '#'
                    pygame.draw.rect(surf, (91, 98, 118), (X, Y, S, S))
                    pygame.draw.rect(surf, (108, 116, 137), (X, Y, S, max(2, S // 10)))
                    if front:
                        pygame.draw.rect(surf, (58, 63, 78), (X, Y + int(S * 0.62), S, S - int(S * 0.62)))
        for Rm in ROOMS:
            img = self.font(max(12, int(S * 0.7))).render(Rm['n'], True, (255, 255, 255))
            img.set_alpha(80)
            surf.blit(img, ((Rm['x'] + (5 if Rm['n'] == '복도' else 1.4)) * S, (Rm['y'] + 0.15) * S))
        self.map_surf, self.map_S = surf, S

    def draw(self, sc):
        W, H = sc.get_size()
        top = 48
        S = int(max(8, min(W / TW, (H - top) / TH)))
        if self.map_S != S:
            self.build_map(S)
        ox, oy = (W - TW * S) // 2, top + (H - top - TH * S) // 2
        sx = lambda x: ox + x * S
        sy = lambda y: oy + y * S
        sc.fill((20, 22, 29))
        sc.blit(self.map_surf, (ox, oy))
        # 혼자 할 땐 내 방만 보이게 (안개)
        me = self.players[0] if self.mode == 'solo' else None
        view = rooms_of(me.pos.x, me.pos.y) if me else None
        see_pt = lambda x, y: view is None or any(r in view for r in rooms_of(x, y))
        visible = lambda q: me is None or q is me or (not q.dead and can_see(me, q))
        t = self.time
        for it in self.items:
            if not it['type'] or not see_pt(it['x'], it['y']):
                continue
            bob = math.sin(t * 4 + it['x']) * S * 0.08
            x, y = sx(it['x']), sy(it['y']) - bob
            pygame.draw.circle(sc, (200, 190, 120), (int(x), int(y)), int(S * 0.42))
            self.item_icon(sc, it['type'], x, y, S * 0.7)
        for b in self.proj:
            if not see_pt(b['pos'].x, b['pos'].y):
                continue
            x, y = sx(b['pos'].x), sy(b['pos'].y)
            if b['k'] == 2:
                pygame.draw.circle(sc, (220, 220, 220), (int(x), int(y)), max(2, int(S * 0.1)))
            else:
                pygame.draw.ellipse(sc, (30, 30, 30), (x - S * 0.2, y - S * 0.1, S * 0.4, S * 0.2))
                self.item_icon(sc, 3, x, y - b['h'] * S, S * (0.55 + b['h'] * 0.15))
        ps = sorted([p for p in self.players if p and not p.dead and visible(p)], key=lambda p: p.pos.y)
        for p in ps:
            self.draw_player(sc, p, sx(p.pos.x), sy(p.pos.y), S)
        for y in range(TH):
            for x in range(TW):
                if MAP[y][x] != '*':
                    continue
                X, Y = sx(x + 0.5), sy(y + 0.5)
                for dx, dy, r, c in ((-0.22, 0.05, 0.36, (47, 138, 62)), (0.22, 0.02, 0.36, (47, 138, 62)), (0, -0.2, 0.4, (63, 174, 79)), (-0.1, 0.05, 0.3, (76, 192, 94))):
                    pygame.draw.circle(sc, c, (int(X + dx * S), int(Y + dy * S)), int(r * S))
        # 파티클
        dt = 1 / 60
        alive = []
        for q in self.parts:
            q['life'] -= dt
            if q['life'] <= 0:
                continue
            alive.append(q)
            q['x'] += q['vx'] * dt
            q['y'] += q['vy'] * dt
            q['vx'] *= 0.94
            q['vy'] *= 0.94
            if not see_pt(q['x'], q['y']):
                continue
            a = q['life'] / q['max']
            if q['kind'] == 'ring':
                pygame.draw.circle(sc, q['c'], (int(sx(q['x'])), int(sy(q['y']))), int(q['s'] * S * (1.1 - a * 0.5)), max(1, int(S * 0.12 * a)))
            else:
                pygame.draw.circle(sc, q['c'], (int(sx(q['x'])), int(sy(q['y']))), max(1, int(q['s'] * S * (0.5 + a * 0.5))))
        self.parts = alive
        # 안개
        if view is not None:
            fog = pygame.Surface((W, H), pygame.SRCALPHA)
            for i, Rm in enumerate(ROOMS):
                want = 0 if i in view else 160
                self.fade[i] += (want - self.fade[i]) * 0.2
                if self.fade[i] > 2:
                    fog.fill((8, 10, 18, int(self.fade[i])), (sx(Rm['x']), sy(Rm['y']), Rm['w'] * S, Rm['h'] * S))
            for y in range(TH):
                for x in range(TW):
                    if ROOMID[y][x] < 0 and MAP[y][x] != '#' and not see_pt(x + 0.5, y + 0.5):
                        fog.fill((8, 10, 18, 160), (sx(x), sy(y), S, S))
            sc.blit(fog, (0, 0))
        for p in ps:
            self.draw_tags(sc, p, sx(p.pos.x), sy(p.pos.y), S)
        for tx in list(self.texts):
            tx['life'] -= dt
            tx['y'] -= 1.4 * dt
            if tx['life'] <= 0:
                self.texts.remove(tx)
            elif see_pt(tx['x'], tx['y']):
                self.text(sc, tx['t'], max(14, int(S * 0.55)), (sx(tx['x']), sy(tx['y'])), tx['c'])
        self.draw_hud(sc, W, H, top)

    def item_icon(self, sc, ty, x, y, s):
        x, y = int(x), int(y)
        if ty == 1:
            pts = [V2(-0.1, -0.55), V2(0.1, -0.55), V2(0.07, 0.4), V2(-0.07, 0.4)]
            pts = [(x + (p.rotate(45).x) * s, y + (p.rotate(45).y) * s) for p in pts]
            pygame.draw.polygon(sc, (201, 139, 74), pts)
        elif ty == 2:
            c = (139, 90, 43)
            w = max(2, int(s * 0.12))
            pygame.draw.line(sc, c, (x, y + s * 0.45), (x, y), w)
            pygame.draw.line(sc, c, (x, y), (x - s * 0.28, y - s * 0.38), w)
            pygame.draw.line(sc, c, (x, y), (x + s * 0.28, y - s * 0.38), w)
        elif ty == 3:
            pygame.draw.circle(sc, (79, 179, 255), (x, y), int(s * 0.36))
            pygame.draw.circle(sc, (220, 240, 255), (int(x - s * 0.12), int(y - s * 0.1)), max(1, int(s * 0.1)))
        elif ty == 4:
            pygame.draw.rect(sc, (255, 255, 255), (x - s * 0.25, y - s * 0.25, s * 0.5, s * 0.62))
            pygame.draw.rect(sc, (59, 138, 217), (x - s * 0.25, y + s * 0.05, s * 0.5, s * 0.18))
        elif ty == 5:
            pygame.draw.rect(sc, (255, 90, 90), (x - s * 0.38, y - s * 0.05, s * 0.76, s * 0.32), border_radius=max(1, int(s * 0.12)))
            pygame.draw.rect(sc, (255, 138, 138), (x - s * 0.38, y - s * 0.3, s * 0.36, s * 0.35), border_radius=max(1, int(s * 0.1)))

    def draw_player(self, sc, p, x, y, S):
        r = R * S
        C = PCOL[p.slot]
        dark = tuple(int(v * 0.55) for v in C)
        if p.inv > 0 and int(self.time * 12) % 2:
            C = tuple(int(v * 0.6 + 100) for v in C)
        pygame.draw.ellipse(sc, (15, 15, 20), (x - r * 1.05, y + r * 0.1, r * 2.1, r * 1.1))
        if self.is_mine(p):
            pygame.draw.ellipse(sc, (255, 255, 255), (x - r * 1.35, y - r * 0.25, r * 2.7, r * 1.6), 2)
        f = dir_of(p.face)
        side = V2(-f.y, f.x)
        P = lambda a, b: (int(x + f.x * a * r + side.x * b * r), int(y + f.y * a * r + side.y * b * r))
        sw = 1 - p.swing / 0.22 if p.swing > 0 else 1
        if p.weapon == 1:
            a0 = (-80 + sw * 150) if p.swing > 0 else 30
            bd = f.rotate(a0)
            h0 = V2(P(0.6, 0.55))
            pygame.draw.line(sc, (201, 139, 74), h0, h0 + bd * r * 1.7, max(3, int(r * 0.28)))
        elif p.weapon == 2:
            self.item_icon(sc, 2, *P(1.05, 0), r * 1.1)
        elif p.weapon == 3 and p.swing <= 0:
            pygame.draw.circle(sc, (79, 179, 255), P(1.0, 0.5), int(r * 0.38))
        punch = math.sin(sw * math.pi) * 0.7 if p.weapon == 0 and p.swing > 0 else 0
        skin = (255, 217, 176)
        for a, b in ((0.72 + punch, 0.62), (0.72, -0.62)):
            pygame.draw.circle(sc, skin, P(a, b), max(2, int(r * 0.26)))
            pygame.draw.circle(sc, (90, 70, 60), P(a, b), max(2, int(r * 0.26)), 1)
        pygame.draw.circle(sc, C, (int(x), int(y)), int(r))
        pygame.draw.circle(sc, dark, (int(x), int(y)), int(r), max(2, int(S * 0.05)))
        pygame.draw.circle(sc, skin, P(0.3, 0), int(r * 0.55))
        for s in (-1, 1):
            pygame.draw.circle(sc, (34, 34, 34), P(0.5, s * 0.24), max(1, int(r * 0.11)))
        if p.hurt > 0:
            pygame.draw.circle(sc, (255, 255, 255), (int(x), int(y)), int(r), 0)
        if p.slow > 0:
            pygame.draw.circle(sc, (90, 180, 255), (int(x), int(y)), int(r * 1.15), 2)

    def draw_tags(self, sc, p, x, y, S):
        bw, bh = max(30, S * 1.0), max(4, S * 0.13)
        by = y - R * S - max(8, S * 0.3)
        pygame.draw.rect(sc, (0, 0, 0), (x - bw / 2 - 1, by - 1, bw + 2, bh + 2))
        k = p.hp / HP
        pygame.draw.rect(sc, (76, 217, 100) if k > 0.5 else (255, 204, 0) if k > 0.25 else (255, 59, 48), (x - bw / 2, by, bw * k, bh))
        self.text(sc, ('▼ ' if self.is_mine(p) else '') + p.name, max(11, int(S * 0.45)), (x, by - S * 0.3), tuple(min(255, int(v * 1.25)) for v in PCOL[p.slot]))

    def draw_hud(self, sc, W, H, top):
        f = self.font
        # 위 줄: 점수
        rows = sorted([p for p in self.players if p], key=lambda p: (-p.kills, p.deaths))
        x = 10
        for p in rows:
            r = pygame.Rect(x, 8, 190, 32)
            pygame.draw.rect(sc, (60, 56, 30) if self.is_mine(p) else (36, 38, 48), r, border_radius=8)
            pygame.draw.circle(sc, PCOL[p.slot], (x + 16, 24), 8)
            self.text(sc, p.name, 16, (x + 30, 13), center=False, shadow=False)
            self.text(sc, f'{p.kills} KO', 16, (x + 160, 24), (255, 225, 77), shadow=False)
            x += 198
        tt = (f"{int(self.clock) // 60}:{int(math.ceil(self.clock)) % 60:02d}" if self.rule['mode'] == 'time' else f"{self.rule['ko']} KO 먼저!")
        if self.rule['mode'] == 'time':
            s = max(0, int(math.ceil(self.clock)))
            tt = f'{s // 60}:{s % 60:02d}'
        self.text(sc, tt, 26, (W - 70, 24), (255, 107, 107) if self.rule['mode'] == 'time' and self.clock < 15 and self.state == 'play' else (255, 255, 255))
        # 아래: 내 상태
        mine = [p for p in self.players if self.is_mine(p)]
        for i, p in enumerate(mine):
            bw, bh = 250, 58
            bx = 10 if i == 0 else W - bw - 10
            by = H - bh - 10
            s = pygame.Surface((bw, bh), pygame.SRCALPHA)
            s.fill((0, 0, 0, 160))
            sc.blit(s, (bx, by))
            pygame.draw.rect(sc, PCOL[p.slot], (bx, by + 8, 5, bh - 16))
            k = p.hp / HP
            pygame.draw.rect(sc, (70, 70, 80), (bx + 14, by + 8, bw - 28, 16), border_radius=6)
            if k > 0:
                pygame.draw.rect(sc, (76, 217, 100) if k > 0.5 else (255, 204, 0) if k > 0.25 else (255, 59, 48), (bx + 14, by + 8, (bw - 28) * k, 16), border_radius=6)
            self.text(sc, f'{p.name}  {int(math.ceil(p.hp))}/{HP}', 13, (bx + bw / 2, by + 16), shadow=False)
            w = WEAP[p.weapon]
            self.text(sc, w['n'] + (f'  ×{p.ammo}' if p.weapon else ''), 16, (bx + 16, by + 32), center=False, shadow=False)
            dk = 1 - p.dash_cd / DASH_CD
            pygame.draw.arc(sc, (95, 168, 255) if dk >= 1 else (120, 120, 130), (bx + bw - 36, by + 28, 22, 22), math.pi / 2, math.pi / 2 + math.pi * 2 * max(0.01, dk), 3)
            if p.dead and self.state == 'play':
                self.text(sc, f'{max(1, int(math.ceil(p.respawn)))}초 뒤 부활', 24, (bx + bw / 2, by - 20))
        # 킬 로그
        fy = top + 10
        for fe in self.feed[-4:]:
            a = self.players[fe['a']].name if fe['a'] >= 0 and self.players[fe['a']] else ''
            b = self.players[fe['b']].name if self.players[fe['b']] else '?'
            ic = ['주먹', '배트', '새총', '물풍선'][fe['w']]
            self.text(sc, f'{a} -[{ic}]-> {b}', 15, (W - 16 - f(15).size(f'{a} -[{ic}]-> {b}')[0], fy), center=False)
            fy += 24
        if self.small_t > 0:
            self.small_t -= 1 / 60
            self.text(sc, self.small, 22, (W / 2, H * 0.74))
        if self.msg_t > 0:
            self.msg_t -= 1 / 60
            self.text(sc, self.msg, 60, (W / 2, H * 0.36), (255, 225, 77))
        if self.state == 'end':
            self.draw_result(sc, W, H, rows)

    def draw_result(self, sc, W, H, rows):
        w, h = 460, 140 + len(rows) * 40
        r = pygame.Rect(W / 2 - w / 2, H / 2 - h / 2, w, h)
        pygame.draw.rect(sc, (20, 40, 30), r, border_radius=18)
        pygame.draw.rect(sc, (138, 90, 43), r, 5, border_radius=18)
        win = self.players[self.winner] if self.winner >= 0 else None
        self.text(sc, '★ ' + (win.name + ' 우승!' if win else '무승부'), 40, (W / 2, r.y + 46), (255, 225, 77))
        for i, p in enumerate(rows):
            ry = r.y + 96 + i * 40
            pygame.draw.circle(sc, PCOL[p.slot], (r.x + 34, ry), 10)
            self.text(sc, f'{i + 1}. {p.name}', 20, (r.x + 54, ry - 12), center=False, shadow=False)
            self.text(sc, f'{p.kills} KO  ·  {p.deaths} 다운', 20, (r.right - 110, ry), (255, 225, 77), shadow=False)
        self.text(sc, 'R 다시 하기   ·   ESC 처음 화면', 20, (W / 2, r.bottom - 20))

    def draw_title(self, sc):
        W, H = sc.get_size()
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((5, 12, 8, 175))
        sc.blit(dim, (0, 0))
        cw, ch = 620, 560
        r = pygame.Rect(W / 2 - cw / 2, H / 2 - ch / 2, cw, ch)
        pygame.draw.rect(sc, (30, 66, 50), r, border_radius=18)
        pygame.draw.rect(sc, (138, 90, 43), r, 6, border_radius=18)
        self.text(sc, '교실 대난투', 64, (W / 2, r.y + 60), (255, 225, 77))
        for i, c in enumerate(PCOL):
            pygame.draw.circle(sc, c, (int(W / 2 - 45 + i * 30), r.y + 112), 10)
        self.text(sc, '학교 곳곳에서 최대 4명이 붙는 대난투! 내 방(칸)만 보여', 18, (W / 2, r.y + 145))
        ru = self.rule
        lines = [
            ('M', '방식', '시간제' if ru['mode'] == 'time' else 'KO 먼저'),
            ('T', '시간 / 목표', f"{ru['len'] // 60}분" if ru['mode'] == 'time' else f"{ru['ko']} KO"),
            ('B', '봇 수', f"{ru['bots']}명" if ru['bots'] else '없음'),
            ('L', '봇 실력', ['쉬움', '보통', '어려움'][ru['lvl']])]
        y = r.y + 190
        for k, n, v in lines:
            self.text(sc, f'[{k}]  {n}', 20, (r.x + 120, y), center=False, shadow=False)
            self.text(sc, v, 22, (r.x + 420, y + 12), (255, 225, 77), shadow=False)
            y += 38
        y += 14
        for k, n in (('1', '혼자 하기 (vs 봇)'), ('2', '한 키보드로 2명')):
            b = pygame.Rect(r.x + 70, y, cw - 140, 46)
            pygame.draw.rect(sc, (255, 225, 77) if k == '1' else (59, 123, 255), b, border_radius=14)
            self.text(sc, f'{k} 키 : {n}', 22, b.center, (26, 26, 26) if k == '1' else (255, 255, 255), shadow=False)
            y += 58
        self.text(sc, '1P: WASD · J/Space 공격 · K/Shift 대시   (2명: 1P F/G, 2P 방향키 . /)', 15, (W / 2, r.bottom - 26), (210, 230, 215), shadow=False)

    def key_title(self, k):
        ru = self.rule
        if k == pygame.K_m:
            ru['mode'] = 'ko' if ru['mode'] == 'time' else 'time'
        elif k == pygame.K_t:
            if ru['mode'] == 'time':
                ru['len'] = {120: 180, 180: 300, 300: 120}[ru['len']]
            else:
                ru['ko'] = {5: 10, 10: 15, 15: 5}[ru['ko']]
        elif k == pygame.K_b:
            ru['bots'] = (ru['bots'] + 1) % 4
        elif k == pygame.K_l:
            ru['lvl'] = (ru['lvl'] + 1) % 3
        elif k in (pygame.K_1, pygame.K_KP1, pygame.K_RETURN):
            self.setup('solo')
        elif k in (pygame.K_2, pygame.K_KP2):
            self.setup('duo')


# ───────────────────────── 봇 ─────────────────────────
def bot_think(g, p, dt):
    b = p.brain
    if b is None:
        b = p.brain = dict(t=0, path=[], tgt=None, goal=None, seen=0, side=random.choice((-1, 1)), side_t=0, stuck=0, last=V2(0, 0))
    lvl, w = g.rule['lvl'], WEAP[p.weapon]
    b['t'] -= dt
    b['side_t'] -= dt
    if b['side_t'] <= 0:
        b['side'], b['side_t'] = -b['side'], random.uniform(0.6, 1.6)
    tgt, td = None, 1e9
    for q in g.players:
        if q and q is not p and not q.dead and can_see(p, q):
            d = p.pos.distance_to(q.pos) + (4 if q.inv > 0 else 0)
            if d < td:
                td, tgt = d, q
    if tgt is not b['tgt']:
        b['tgt'], b['seen'] = tgt, 0
    else:
        b['seen'] += dt
    if b['t'] <= 0:
        b['t'] = 0.4
        if tgt:
            goal = tgt.pos
        else:
            want = [it for it in g.items if it['type'] and ((p.hp < 60 and it['type'] == 4) or (p.weapon == 0 and 'w' in ITEMS[it['type']]) or it['type'] == 5)]
            if want:
                it = min(want, key=lambda it: p.pos.distance_to((it['x'], it['y'])))
                goal = V2(it['x'], it['y'])
            else:
                if b['goal'] is None or p.pos.distance_to(b['goal']) < 1.2 or random.random() < 0.02:
                    b['goal'] = random.choice(WANDER)
                goal = b['goal']
        b['path'] = find_path(p.pos.x, p.pos.y, goal.x, goal.y)
        b['stuck'] = b['stuck'] + 1 if p.pos.distance_to(b['last']) < 0.15 else 0
        b['last'] = V2(p.pos)
    while b['path'] and p.pos.distance_to(b['path'][0]) < 0.35:
        b['path'].pop(0)
    mv = nrm(b['path'][0] - p.pos) if b['path'] else V2(0, 0)
    if b['stuck'] > 2:
        mv = dir_of(random.uniform(0, math.pi * 2))
    out = Ctl(mv)
    if tgt:
        to = tgt.pos - p.pos
        d = to.length()
        dn = nrm(to)
        perp = V2(-dn.y * b['side'], dn.x * b['side'])
        los = sight_line(p.pos, tgt.pos)
        react = b['seen'] > BOT_REACT[lvl]
        if w['melee']:
            if d < w['rng'] + 0.3 and los:
                out.mv = dn * 0.3 + perp * 0.5
                out.atk = react
            elif los and d < 5:
                out.mv = dn
            if p.weapon == 1 and 2.2 < d < 3.6 and los and react and random.random() < 0.02 * (lvl + 1):
                out.dash = True
        else:
            if los:
                out.mv = (dn * -0.8 + perp * 0.6) if d < 3 else dn if d > w['rng'] - 1.5 else perp
            out.atk = los and d < w['rng'] and react
        if p.hp < 30 and tgt.hp > 50 and d < 3 and random.random() < 0.015 * (lvl + 1):
            out.mv, out.dash = dn * -1, True
        if out.atk:
            aim = to + tgt.v * (d / WEAP[2]['spd'] * 0.7) if p.weapon == 2 else to
            err = math.radians(BOT_ERR[lvl])
            out.aim = dir_of(math.atan2(aim.y, aim.x) + random.uniform(-err, err))
    return out


# ───────────────────────── 실행 ─────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode((1240, 860), pygame.RESIZABLE)
    pygame.display.set_caption("교실 대난투")
    try:
        pygame.key.stop_text_input()   # 한글 입력기(IME) 때문에 키가 씹히는 거 방지
    except Exception:
        pass
    game = Game()
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 1 / 20)
        game.pressed = set()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    if game.state == 'title':
                        running = False
                    else:
                        game.demo()
                elif game.state == 'title':
                    game.key_title(e.key)
                elif e.key == pygame.K_r and game.state == 'end':
                    game.start()
                else:
                    game.pressed.add(e.key)
        game.held = pygame.key.get_pressed()
        game.step(dt)
        game.draw(screen)
        if game.state == 'title':
            game.draw_title(screen)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
