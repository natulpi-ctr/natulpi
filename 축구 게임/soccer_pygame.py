# -*- coding: utf-8 -*-
"""
⚽ 파이게임 축구  (유니티 SoccerFIFA 버전을 파이게임으로 옮긴 거)

- 11 대 11, 4-4-2 포메이션, 사람(블루 FC) vs AI(레드 유나이티드)
- 유니티 버전의 규칙/AI/조작법을 그대로 옮기고, 화면만 2.5D(살짝 기울어진 중계 시점)로 그림
- 실행:  pip install pygame  →  python soccer_pygame.py

조작법
  [공격] WASD/방향키 이동, Shift 스프린트
         J 패스, L 스루패스, I 로빙패스(크로스)
         K 슛 (꾹 누를수록 세짐, W/S로 좌우 조준)
  [수비] K 태클, J / Q 선수 변경
  V 카메라 줌, R 재시작, H 도움말 숨기기, ESC 종료
"""
import math
import random

import pygame

V2 = pygame.math.Vector2   # 이 게임에서 V2(x, y) 의 y 는 유니티의 z (경기장 세로 방향)

# ───────────────────────── 경기 설정 ─────────────────────────
MATCH_LENGTH_SECONDS = 240.0   # 실제 4분 = 경기 90분
HOME_NAME = "블루 FC"
AWAY_NAME = "레드 유나이티드"
AI_DIFFICULTY = 0.5            # 0 ~ 1
HOME_COLOR = (38, 102, 242)
AWAY_COLOR = (230, 38, 38)

HALF_L, HALF_W = 50.0, 32.0            # 경기장 100 x 64
GOAL_HALF_W, GOAL_H = 3.66, 2.44       # 실제 골대 규격
BOX_DEPTH, BOX_HALF_W = 16.5, 20.15
GOAL_DEPTH = 2.0
BALL_R = 0.22
GRAVITY = 9.81

KICKOFF, PLAYING, SET_PIECE, GOAL_SCORED, FULL_TIME = range(5)
GROUND, THROUGH, LOB = range(3)

# 4-4-2 포메이션 (x: -1 우리 골라인 ~ 1 상대 골라인, y: -1 ~ 1 좌우)
FORMATION = [
    (-0.95, 0.0),
    (-0.62, -0.62), (-0.68, -0.2), (-0.68, 0.2), (-0.62, 0.62),
    (-0.25, -0.66), (-0.3, -0.22), (-0.3, 0.22), (-0.25, 0.66),
    (0.12, -0.2), (0.12, 0.2),
]

# 화면 투영 (살짝 기울어진 중계 카메라 느낌)
KZ = 0.72   # 경기장 세로 방향 눌림
KH = 0.85   # 높이 → 화면 위쪽
FIG = 1.3   # 선수/공 그림 크기 배율 (잘 보이게)


# ───────────────────────── 수학 도우미 (유니티 Mathf 대신) ─────────────────────────
def clamp(v, a, b):
    return a if v < a else b if v > b else v


def clamp01(v):
    return clamp(v, 0.0, 1.0)


def lerp(a, b, t):
    return a + (b - a) * clamp01(t)


def inv_lerp(a, b, v):
    if a == b:
        return 0.0
    return clamp01((v - a) / (b - a))


def sign(v):
    return 1.0 if v >= 0 else -1.0


def norm(v):
    l = v.length()
    return v / l if l > 1e-6 else V2(0, 0)


def move_towards(cur, target, max_delta):
    d = target - cur
    l = d.length()
    if l <= max_delta or l < 1e-9:
        return V2(target)
    return cur + d / l * max_delta


# ───────────────────────── 키 입력 ─────────────────────────
KEYS = {
    "W": [pygame.K_w], "A": [pygame.K_a], "S": [pygame.K_s], "D": [pygame.K_d],
    "Up": [pygame.K_UP], "Down": [pygame.K_DOWN], "Left": [pygame.K_LEFT], "Right": [pygame.K_RIGHT],
    "Shift": [pygame.K_LSHIFT, pygame.K_RSHIFT],
    "J": [pygame.K_j], "K": [pygame.K_k], "L": [pygame.K_l], "I": [pygame.K_i],
    "Q": [pygame.K_q], "R": [pygame.K_r], "H": [pygame.K_h], "V": [pygame.K_v],
}


class GameInput:
    def __init__(self):
        self.pressed = set()
        self.keys = None

    def begin_frame(self, events):
        self.pressed = {e.key for e in events if e.type == pygame.KEYDOWN}
        self.keys = pygame.key.get_pressed()

    def held(self, k):
        return self.keys is not None and any(self.keys[c] for c in KEYS[k])

    def down(self, k):
        return any(c in self.pressed for c in KEYS[k])

    # WASD / 방향키 이동 (x = 오른쪽, y = 화면 위쪽)
    def move(self):
        x = y = 0.0
        if self.held("A") or self.held("Left"): x -= 1
        if self.held("D") or self.held("Right"): x += 1
        if self.held("S") or self.held("Down"): y -= 1
        if self.held("W") or self.held("Up"): y += 1
        v = V2(x, y)
        return v.normalize() if v.length_squared() > 1 else v


# ───────────────────────── 공 ─────────────────────────
class SoccerBall:
    def __init__(self, game):
        self.g = game
        self.pos = V2(0, 0)   # 바닥 위치
        self.h = BALL_R       # 높이
        self.vel = V2(0, 0)   # 수평 속도
        self.vh = 0.0         # 수직 속도
        self.owner = None     # 지금 공 가진 선수
        self.last_touch = None
        self.roll = 0.0

    def speed(self):
        return math.sqrt(self.vel.length_squared() + self.vh * self.vh)

    def set_owner(self, p):
        self.owner = p
        self.last_touch = p
        self.vel = V2(0, 0)
        self.vh = 0.0

    def kick(self, vel, vy, kicker):
        self.owner = None
        self.last_touch = kicker
        self.vel = V2(vel)
        self.vh = vy

    def release(self):
        self.owner = None
        self.vel = V2(0, 0)
        self.vh = 0.0

    # 드리블 중이면 공을 선수 발 앞에 붙여둠 (키퍼는 손에 듦)
    def follow_owner(self, dt):
        o = self.owner
        if o is None:
            return
        hands = o.is_keeper and self.g.in_box(o.pos, o.team)
        spd = o.vel.length()
        touch = 0.0 if hands else math.sin(self.g.time * (4 + spd * 1.3)) * 0.12 * clamp01(spd / 8)
        self.pos = o.pos + o.fwd * ((0.5 if hands else 0.75) + touch)
        self.h = 1.1 if hands else BALL_R
        if not hands:
            self.roll += spd / BALL_R * dt

    def physics(self, dt):
        if self.owner is not None:
            return
        prev = V2(self.pos)
        prev_h = self.h
        self.vh -= GRAVITY * dt
        self.pos += self.vel * dt
        self.h += self.vh * dt
        if self.h < BALL_R:
            self.h = BALL_R
            if self.vh < -1.0:
                self.vh = -self.vh * 0.55   # 바운드
                self.vel *= 0.9
            else:
                self.vh = 0.0
        # 땅에서 구를 땐 마찰 크게, 공중에선 거의 없게
        grounded = self.h < BALL_R + 0.08
        k = max(0.0, 1.0 - (0.6 if grounded else 0.04) * dt)
        self.vel *= k
        if not grounded:
            self.vh *= k
        self.collide_goals(prev, prev_h)
        # 경기장 밖 벽
        if abs(self.pos.x) > HALF_L + 18 or abs(self.pos.y) > HALF_W + 18:
            self.pos.x = clamp(self.pos.x, -HALF_L - 18, HALF_L + 18)
            self.pos.y = clamp(self.pos.y, -HALF_W - 18, HALF_W + 18)
            self.vel = V2(0, 0)
        self.roll += self.vel.length() / BALL_R * dt

    def collide_goals(self, prev, prev_h):
        R = BALL_R
        for s in (1, -1):
            gx = s * HALF_L
            # 골대 기둥
            if self.h < GOAL_H + 0.06:
                for pz in (-GOAL_HALF_W, GOAL_HALF_W):
                    post = V2(gx, pz)
                    d = self.pos - post
                    dist = d.length()
                    if 1e-6 < dist < 0.06 + R:
                        n = d / dist
                        self.pos = post + n * (0.06 + R)
                        vn = self.vel.dot(n)
                        if vn < 0:
                            self.vel -= n * vn * 1.55
            # 크로스바
            if abs(self.pos.y) < GOAL_HALF_W:
                dx, dy = self.pos.x - gx, self.h - GOAL_H
                dist = math.hypot(dx, dy)
                if 1e-6 < dist < 0.06 + R:
                    nx, ny = dx / dist, dy / dist
                    self.pos.x = gx + nx * (0.06 + R)
                    self.h = GOAL_H + ny * (0.06 + R)
                    vn = self.vel.x * nx + self.vh * ny
                    if vn < 0:
                        self.vel.x -= 1.55 * vn * nx
                        self.vh -= 1.55 * vn * ny
            # 골망
            a, pa = s * self.pos.x, s * prev.x
            back = HALF_L + GOAL_DEPTH
            if HALF_L < a < back + 0.5:
                came_in = abs(prev.y) < GOAL_HALF_W and prev_h < GOAL_H and pa < back
                if came_in:   # 골대 안에 들어온 공은 그물 안에 가둠
                    if a > back - R:
                        self.pos.x = s * (back - R)
                        self.vel.x *= -0.15
                        self.vel.y *= 0.5
                    if abs(self.pos.y) > GOAL_HALF_W - R:
                        self.pos.y = sign(self.pos.y) * (GOAL_HALF_W - R)
                        self.vel.y *= -0.15
                    if self.h > GOAL_H - R:
                        self.h = GOAL_H - R
                        self.vh = -abs(self.vh) * 0.15
                else:          # 바깥에서 그물에 맞음
                    if prev_h >= GOAL_H and self.h < GOAL_H + R and abs(self.pos.y) < GOAL_HALF_W + R:
                        self.h = GOAL_H + R
                        self.vh = abs(self.vh) * 0.3
                    elif abs(prev.y) >= GOAL_HALF_W and abs(self.pos.y) < GOAL_HALF_W + R and self.h < GOAL_H:
                        self.pos.y = sign(prev.y) * (GOAL_HALF_W + R)
                        self.vel.y *= -0.15
                    elif pa >= back + R and a < back + R and abs(self.pos.y) < GOAL_HALF_W and self.h < GOAL_H:
                        self.pos.x = s * (back + R)
                        self.vel.x *= -0.15


# ───────────────────────── 선수 ─────────────────────────
class SoccerPlayer:
    def __init__(self, game, team, idx):
        self.g = game
        self.team = team            # 0 = 홈(오른쪽 공격), 1 = 원정(왼쪽 공격)
        self.index = idx            # 0 = 골키퍼, 1~4 수비, 5~8 미드, 9~10 공격
        self.is_keeper = idx == 0
        self.home = V2(FORMATION[idx])
        self.human = False

        self.pos = V2(0, 0)
        self.vel = V2(0, 0)
        self.fwd = V2(self.attack_dir, 0)
        self.stun = self.pickup_cd = self.tackle_cd = self.decision = self.hold = 0.0
        self.slide = 0.0
        self.slide_dir = V2(1, 0)
        self.charging = False
        self.shot_charge = 0.0
        self.ai_tackle = 0.0
        self.last_aim = V2(self.attack_dir, 0)
        self.phase = random.uniform(0, 6.28)

        if self.is_keeper:
            self.shirt = (26, 217, 77) if team == 0 else (255, 217, 26)
        else:
            self.shirt = HOME_COLOR if team == 0 else AWAY_COLOR
        self.shorts = (255, 255, 255) if team == 0 else (26, 26, 31)

    # ── 속성 ──
    @property
    def attack_dir(self):
        return 1.0 if self.team == 0 else -1.0

    @property
    def has_ball(self):
        return self.g.ball.owner is self

    @property
    def opp_goal(self):
        return V2(HALF_L * self.attack_dir, 0)

    @property
    def own_goal(self):
        return V2(-HALF_L * self.attack_dir, 0)

    @property
    def shot_charge_value(self):
        return self.shot_charge if self.charging else 0.0

    @property
    def speed_mul(self):
        return lerp(0.9, 1.06, AI_DIFFICULTY) if self.team == 1 else 1.0

    def reset_at(self, pos, face):
        self.pos = V2(pos)
        self.vel = V2(0, 0)
        if face.length_squared() > 0.001:
            self.fwd = norm(V2(face))
        self.stun = self.slide = self.pickup_cd = 0.0
        self.charging = False

    def turn_towards(self, look, max_deg):
        cur = math.atan2(self.fwd.y, self.fwd.x)
        tgt = math.atan2(look.y, look.x)
        diff = (tgt - cur + math.pi) % (2 * math.pi) - math.pi
        m = math.radians(max_deg)
        a = cur + clamp(diff, -m, m)
        self.fwd = V2(math.cos(a), math.sin(a))

    # ── 메인 업데이트 (게임이 순서대로 호출) ──
    def tick(self, dt):
        g = self.g
        self.pickup_cd -= dt
        self.tackle_cd -= dt
        self.stun -= dt
        self.decision -= dt
        self.slide -= dt
        if self.has_ball:
            self.hold += dt

        desired, face = V2(0, 0), V2(0, 0)
        st = g.state
        if st in (GOAL_SCORED, FULL_TIME, KICKOFF):
            pass
        elif st == SET_PIECE:
            if not self.has_ball and not self.is_keeper:
                desired = self.arrive(g.formation_target(self), 7.5)
                face = g.ball.pos - self.pos
        elif self.slide > 0:
            desired = self.slide_dir * 11
            face = V2(self.slide_dir)
        elif self.stun > 0:
            pass
        elif self.human:
            desired, face = self.human_control(dt)
        elif self.is_keeper:
            desired, face = self.keeper_ai(dt)
        else:
            desired, face = self.field_ai(dt)

        accel = 60 if self.slide > 0 else (30 if self.has_ball else 40)
        self.vel = move_towards(self.vel, desired, accel * dt)
        p = self.pos + self.vel * dt
        p.x = clamp(p.x, -HALF_L - 2, HALF_L + 2)
        p.y = clamp(p.y, -HALF_W - 2, HALF_W + 2)
        self.pos = p
        self.phase += self.vel.length() * dt * 1.9

        look = face if face.length_squared() > 0.001 else self.vel
        if look.length_squared() > 0.04:
            self.turn_towards(look, (540 if self.has_ball else 720) * dt)

    def arrive(self, target, max_speed):
        to = target - self.pos
        d = to.length()
        if d < 0.3:
            return V2(0, 0)
        return to / d * min(max_speed, d * 2)

    # ── 사람 조작 ──
    def human_control(self, dt):
        g = self.g
        inp = g.inp
        d = inp.move()
        sprint = inp.held("Shift")
        can_act = g.human_switch_frame != g.frame   # 같은 프레임 중복 입력 방지
        if d.length_squared() > 0.01:
            self.last_aim = norm(d)

        if self.has_ball:
            desired = d * (9.3 if sprint else 7.0)
            face = V2(d)
            if not can_act or g.state != PLAYING:
                return desired, face
            if inp.down("J"):
                self.pass_to(self.choose_pass_target(self.last_aim), GROUND)
                return desired, face
            if inp.down("L"):
                self.pass_to(self.choose_pass_target(self.last_aim), THROUGH)
                return desired, face
            if inp.down("I"):
                self.pass_to(self.choose_pass_target(self.last_aim), LOB)
                return desired, face
            if inp.down("K"):
                self.charging = True
                self.shot_charge = 0.0
            if self.charging:
                self.shot_charge = min(1.0, self.shot_charge + dt * 1.2)
                if not inp.held("K") or self.shot_charge >= 1.0:
                    power = max(0.2, self.shot_charge)
                    self.charging = False
                    self.shoot(power, d)
            return desired, face

        self.charging = False
        desired = d * (10.2 if sprint else 7.4)
        face = V2(d)
        # 패스 받을 때 손 안 대면 자동으로 공 쪽으로 감
        if d.length_squared() < 0.01 and g.pass_target is self and g.ball.owner is None:
            desired = self.arrive(self.intercept_point(), 8.5)
        if not can_act:
            return desired, face
        if inp.down("Q") or inp.down("J"):
            g.manual_switch()
            return desired, face
        if inp.down("K"):
            self.try_tackle(True)
        return desired, face

    def choose_pass_target(self, aim):
        g = self.g
        if aim.length_squared() < 0.01:
            aim = self.fwd
        best, best_s = None, -math.inf
        for m in g.players:
            if m.team != self.team or m is self:
                continue
            to = m.pos - self.pos
            d = to.length()
            if d < 1.5:
                continue
            align = (to / d).dot(aim)
            s = align * 4 - d * 0.04 + min(g.lane_openness(self.pos, m.pos, self.team), 5) * 0.15
            if m.is_keeper:
                s -= 1.5
            if s > best_s:
                best_s, best = s, m
        return best

    # ── 패스 / 슛 / 태클 ──
    def pass_to(self, target, kind):
        g = self.g
        ball = g.ball
        if target is None:
            ball.kick(self.fwd * 14, 0.0, self)
            self.after_kick()
            return
        frm = V2(ball.pos)
        tp = V2(target.pos)
        if kind == THROUGH:
            tp += V2(target.attack_dir * 7, 0) + target.vel * 0.4
        else:
            tp += target.vel * 0.5
        tp.x = clamp(tp.x, -HALF_L + 1, HALF_L - 1)
        tp.y = clamp(tp.y, -HALF_W + 1, HALF_W - 1)

        to = tp - frm
        d = max(0.5, to.length())
        dr = to / d
        if kind == LOB:
            t = clamp(d / 15, 0.7, 2.2)
            hv, vy = dr * (d / t), 0.5 * GRAVITY * t
        else:
            hv, vy = dr * clamp(5 + d * 0.65, 8, 30), 0.0
        err = (1.5 if self.human else lerp(4, 1.2, AI_DIFFICULTY)) * random.uniform(-1, 1)
        hv = hv.rotate(err)

        ball.kick(hv, vy, self)
        self.after_kick()
        g.on_pass(self, target, tp)

    def shoot(self, power, aim_input):
        g = self.g
        ball = g.ball
        if self.human:
            aim_z = clamp(aim_input.y, -1, 1) * 2.9
        else:
            gk = g.keeper(1 - self.team)
            side = -1.0 if gk.pos.y > 0 else 1.0
            if random.random() < 0.3:
                side = -side
            aim_z = side * random.uniform(1.2, 3.1)
        frm = V2(ball.pos)
        dist = (self.opp_goal - frm).length()
        err = (0.25 + dist * 0.035 + power * power * 0.7) * (1.0 if self.human else lerp(1.4, 0.8, AI_DIFFICULTY))
        tgt_h = lerp(0.4, 1.9, power) + random.uniform(0, err * 0.5)
        tgt = self.opp_goal + V2(0, aim_z + random.uniform(-err, err))

        speed = lerp(15, 31, power)
        flat = tgt - frm
        dh = max(1.0, flat.length())
        t = dh / speed
        vy = (tgt_h - ball.h) / t + 0.5 * GRAVITY * t
        ball.kick(flat / dh * speed, vy, self)
        self.after_kick()
        g.pass_target = None
        g.show_message("슛!", 0.6)

    def after_kick(self):
        self.pickup_cd = 0.35
        self.hold = 0.0
        self.charging = False

    def try_tackle(self, human):
        g = self.g
        ball = g.ball
        if self.tackle_cd > 0:
            return
        self.tackle_cd = 0.9 if human else 1.2
        o = ball.owner
        to = ball.pos - self.pos
        d = to.length()
        self.slide_dir = to / d if d > 0.1 else V2(self.fwd)
        self.slide = 0.3

        if o is not None and o.team != self.team and d < 2.4:
            chance = 0.7 if human else lerp(0.3, 0.55, AI_DIFFICULTY)
            if o.is_keeper:
                chance *= 0.3
            if random.random() < chance:
                g.gain_ball(self)
                o.stun = 0.6
                o.pickup_cd = 0.6
                if self.team == 0:
                    g.show_message("태클 성공!", 0.8)
            else:
                self.stun = 0.9   # 슬라이딩 후 넘어짐
        elif o is None and d < 2.2 and ball.h < 1:
            g.gain_ball(self)

    def intercept_point(self):
        g = self.g
        ball = g.ball
        if g.pass_target is self and ball.h > 1:
            return V2(g.pass_point)   # 로빙이면 떨어지는 지점
        bp = V2(ball.pos)
        v = V2(ball.vel)
        if v.length_squared() < 1:
            return bp
        vn = v.normalize()
        along = (self.pos - bp).dot(vn)
        if along < 0:
            return bp
        along = min(along, v.length() / 0.6)
        return bp + vn * along

    # ── 필드 플레이어 AI ──
    def field_ai(self, dt):
        g = self.g
        if self.has_ball:
            return self.ai_with_ball()

        o = g.ball.owner
        bp = V2(g.ball.pos)

        if g.pass_target is self and o is None:
            return self.arrive(self.intercept_point(), 8.5), bp - self.pos

        if g.is_chaser(self):
            if o is not None:
                target = o.pos + o.vel * 0.3
                target += norm(self.own_goal - o.pos) * 1.0   # 골대 쪽에서 막기
            else:
                target = bp + g.ball.vel * 0.3
            desired = self.arrive(target, 8.4 * self.speed_mul)
            if o is not None and o.team != self.team and (o.pos - self.pos).length() < 1.8:
                self.ai_tackle += dt
                if self.ai_tackle > lerp(1.0, 0.5, AI_DIFFICULTY):
                    self.ai_tackle = 0.0
                    self.try_tackle(False)
            return desired, bp - self.pos

        ft = g.formation_target(self)
        dd = (ft - self.pos).length()
        return self.arrive(ft, (7.8 if dd > 6 else 5.5) * self.speed_mul), bp - self.pos

    def ai_with_ball(self):
        g = self.g
        goal = self.opp_goal
        to_goal = goal - self.pos
        d_goal = to_goal.length()
        dr = to_goal / max(0.1, d_goal)

        near, pressure = g.nearest_opponent(self)
        if near is not None and pressure < 5:
            away = self.pos - near.pos
            if (-norm(away)).dot(dr) > 0.2:   # 앞에 수비가 있으면 옆으로 피함
                side = V2(dr.y, -dr.x)
                if side.dot(away) < 0:
                    side = -side
                dr = norm(dr + side * 1.1)
        if abs(self.pos.y) > HALF_W - 4:
            dr.y -= sign(self.pos.y) * 0.8
        dr = norm(dr)

        set_piece_taker = self.hold < 2.5 and (abs(self.pos.x) > HALF_L - 2.5 or abs(self.pos.y) > HALF_W - 1.5)
        desired = V2(0, 0) if set_piece_taker else dr * 7.0 * self.speed_mul
        face = V2(self.fwd) if set_piece_taker else V2(dr)

        if g.state != PLAYING or self.decision > 0:
            return desired, face
        self.decision = random.uniform(0.25, 0.5)

        # 슛 판단
        in_range = d_goal < 24 and abs(self.pos.y) < 20 and not set_piece_taker
        if in_range:
            p = 0.75 if d_goal < 13 else 0.4 if d_goal < 18 else 0.15
            if random.random() < p:
                self.shoot(random.uniform(0.45, 0.95), V2(0, 0))
                return desired, face

        # 패스 판단
        best, score, through = self.best_ai_pass()
        urge = 0.85 if pressure < 2.2 else 0.45 if pressure < 4 else 0.12
        if self.hold > 3:
            urge += 0.3
        if set_piece_taker:
            urge = 1.0
        if best is not None and score > -0.5 and random.random() < urge:
            d = (best.pos - self.pos).length()
            corner = abs(self.pos.x) > HALF_L - 2.5 and abs(self.pos.y) > HALF_W - 2.5
            k = THROUGH if through else (LOB if d > 28 or corner else GROUND)
            self.pass_to(best, k)
        return desired, face

    def best_ai_pass(self):
        g = self.g
        best_score, through, best = -math.inf, False, None
        for m in g.players:
            if m.team != self.team or m is self or m.is_keeper:
                continue
            d = (m.pos - self.pos).length()
            if d < 5 or d > 45:
                continue
            lane = g.lane_openness(self.pos, m.pos, self.team)
            if lane < 1.6:
                continue
            _, mark = g.nearest_opponent(m)
            gain = (m.pos.x - self.pos.x) * self.attack_dir
            s = gain * 0.06 + min(lane, 6) * 0.12 + min(mark, 8) * 0.12 - d * 0.015
            th = False
            if gain > 0 and mark > 3:
                tp = m.pos + V2(self.attack_dir * 7, 0)
                if abs(tp.x) < HALF_L - 3 and g.lane_openness(self.pos, tp, self.team) > 2 \
                        and g.nearest_opponent_dist(tp, self.team) > 4:
                    s += 0.5
                    th = True
            if s > best_score:
                best_score, best, through = s, m, th
        return best, best_score, through

    # ── 골키퍼 AI ──
    def keeper_ai(self, dt):
        g = self.g
        ball = g.ball
        goal = self.own_goal
        bpf = V2(ball.pos)
        face = bpf - self.pos

        if self.has_ball:
            if g.state == PLAYING and self.hold > 1.2:
                best, _, _ = self.best_ai_pass()
                if best is None:
                    best = g.nearest_teammate(self)
                if best is not None:
                    d = (best.pos - self.pos).length()
                    self.pass_to(best, LOB if d > 25 else GROUND)
            return V2(0, 0), V2(self.attack_dir, 0)

        v = ball.vel
        d_goal_ball = (bpf - goal).length()
        out_x = lerp(1.2, 4, inv_lerp(35, 12, d_goal_ball))
        spot = goal + V2(self.attack_dir * out_x, clamp(bpf.y * 0.18, -2.8, 2.8))
        spd = 6.5
        vx_toward = v.x * self.attack_dir   # 음수면 우리 골대 쪽으로 오는 중

        if ball.owner is None and vx_toward < -6 and d_goal_ball < 30 and abs(v.x) > 0.01:
            t = (self.pos.x - bpf.x) / v.x
            if 0 < t < 2:
                z = bpf.y + v.y * t
                spot = V2(self.pos.x, clamp(z, -4, 4))
                spd = 11.0   # 다이빙
        elif ball.owner is None and g.in_box(bpf, self.team) and v.length() < 8:
            spot = bpf
            spd = 8.5   # 박스 안 루즈볼 잡으러 나옴
        elif ball.owner is not None and ball.owner.team != self.team and g.in_box(bpf, self.team) and d_goal_ball < 14:
            spot = goal.lerp(bpf, 0.55)
            spd = 8.0   # 1대1 각 좁히기
            if (ball.owner.pos - self.pos).length() < 1.6:
                self.try_tackle(False)

        to = spot - self.pos
        dist = to.length()
        desired = V2(0, 0) if dist < 0.2 else to / dist * min(spd, dist * 5)
        return desired, face


# ───────────────────────── 게임 ─────────────────────────
class SoccerGame:
    def __init__(self):
        self.inp = GameInput()
        self.ball = SoccerBall(self)
        self.players = []
        for t in range(2):
            for i in range(11):
                self.players.append(SoccerPlayer(self, t, i))
        self.human = None
        self.pass_target = None
        self.pass_point = V2(0, 0)
        self.human_switch_frame = -1
        self.state = KICKOFF
        self.score = [0, 0]
        self.pass_timer = self.state_timer = self.clock = self.auto_switch_cd = self.message_timer = 0.0
        self.message = ""
        self.last_conceded = 0
        self.show_help = True
        self.chaser = [None, None]
        self.frame = 0
        self.time = 0.0

        # 카메라
        self.zoomed = False
        self.cam = V2(0, 0)
        self.S = 16.0
        self.W, self.H = 1280, 720

        self._fonts = {}
        self._build_static()
        self.start_match()

    # ── 기본 도우미 ──
    @property
    def minute(self):
        return min(90.0, self.clock / MATCH_LENGTH_SECONDS * 90.0)

    def get(self, team, idx):
        return self.players[team * 11 + idx]

    def keeper(self, team):
        return self.get(team, 0)

    def is_chaser(self, p):
        return self.chaser[p.team] is p

    # ── 경기 흐름 ──
    def start_match(self):
        self.score = [0, 0]
        self.clock = 0.0
        self.setup_kickoff(0)

    def setup_kickoff(self, team):
        self.ball.release()
        for p in self.players:
            x = p.home.x if p.is_keeper else min(p.home.x, -0.2)
            p.reset_at(V2(x * HALF_L * p.attack_dir, p.home.y * HALF_W), V2(p.attack_dir, 0))
            p.hold = 0.0
        kicker = self.get(team, 9)
        mate = self.get(team, 10)
        kicker.reset_at(V2(-kicker.attack_dir * 0.75, 0), V2(kicker.attack_dir, 0))
        mate.reset_at(V2(-mate.attack_dir * 2, 5), V2(mate.attack_dir, 0))
        self.ball.set_owner(kicker)
        self.ball.follow_owner(0)
        kicker.decision = 0.4

        self.set_human(kicker if team == 0 else self.get(0, 9))
        self.pass_target = None
        self.state = KICKOFF
        self.state_timer = 1.5
        self.show_message("킥오프!", 1.5)

    def end_match(self):
        self.state = FULL_TIME
        if self.ball.owner is not None:
            self.ball.release()
        if self.score[0] > self.score[1]:
            result = HOME_NAME + " 승리!"
        elif self.score[0] < self.score[1]:
            result = AWAY_NAME + " 승리!"
        else:
            result = "무승부!"
        self.show_message("경기 종료 - " + result, 9999)

    def show_message(self, m, t):
        self.message = m
        self.message_timer = t

    def set_human(self, p):
        if p is None or p is self.human:
            return
        if self.human is not None:
            self.human.human = False
        self.human = p
        p.human = True
        self.human_switch_frame = self.frame

    def manual_switch(self):
        bp = V2(self.ball.pos)
        best, bd = None, math.inf
        for i in range(1, 11):
            p = self.get(0, i)
            if p is self.human:
                continue
            d = (p.pos - bp).length_squared()
            if d < bd:
                bd, best = d, p
        self.set_human(best)
        self.auto_switch_cd = 1.5

    def gain_ball(self, p):
        self.ball.set_owner(p)
        p.hold = 0.0
        p.decision = random.uniform(0.2, 0.5)
        self.pass_target = None
        if p.team == 0 and not p.is_keeper:
            self.set_human(p)

    def on_pass(self, frm, to, point):
        self.pass_target = to
        self.pass_point = V2(point)
        self.pass_timer = 2.5
        if to.team == 0 and not to.is_keeper:
            self.set_human(to)   # 피파처럼 받는 선수로 조작 전환

    def step(self, dt):
        self.frame += 1
        self.time += dt
        n = max(1, int(math.ceil(dt / 0.005)))   # 공 물리는 잘게 나눠서
        for _ in range(n):
            self.ball.physics(dt / n)
        self.update(dt)
        self.update_camera(dt)

    def update(self, dt):
        inp = self.inp
        if inp.down("R"):
            self.start_match()
            return
        if inp.down("H"):
            self.show_help = not self.show_help
        if inp.down("V"):
            self.zoomed = not self.zoomed
        if self.message_timer > 0:
            self.message_timer -= dt
        if self.pass_timer > 0:
            self.pass_timer -= dt
            if self.pass_timer <= 0:
                self.pass_target = None
        self.auto_switch_cd -= dt

        if self.state in (KICKOFF, SET_PIECE):
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = PLAYING
        elif self.state == GOAL_SCORED:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.setup_kickoff(self.last_conceded)
        elif self.state == PLAYING:
            self.clock += dt
            if self.minute >= 90:
                self.end_match()

        self.compute_chasers()
        for p in self.players:
            p.tick(dt)
        self.separate()
        if self.state == PLAYING:
            self.handle_pickup()
        self.ball.follow_owner(dt)
        if self.state == PLAYING:
            self.check_ball_out()
        if self.state == PLAYING:
            self.auto_switch()

    def compute_chasers(self):
        ball = self.ball
        target = V2(ball.pos)
        if ball.owner is None:
            target += ball.vel * 0.35
        for t in range(2):
            self.chaser[t] = None
            if ball.owner is not None and ball.owner.team == t:
                continue   # 우리 공이면 쫓을 필요 없음
            best, bd = None, math.inf
            for i in range(1, 11):
                p = self.get(t, i)
                if p.human or p.stun > 0:
                    continue
                d = (p.pos - target).length()
                if d < bd:
                    bd, best = d, p
            if t == 0 and self.human is not None:
                # 사람 팀: 상대 공일 땐 사람이 직접 압박, 루즈볼은 AI가 확실히 가까울 때만
                if ball.owner is not None:
                    best = None
                elif bd > (self.human.pos - target).length() - 3:
                    best = None
            self.chaser[t] = best

    def separate(self):
        mn = 0.8
        ps = self.players
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                d = ps[i].pos - ps[j].pos
                m = d.length()
                if 0.0001 < m < mn:
                    push = d / m * (mn - m) * 0.5
                    ps[i].pos += push
                    ps[j].pos -= push

    def in_box(self, pos, team):
        gx = -HALF_L if team == 0 else HALF_L
        return abs(pos.y) < BOX_HALF_W and abs(pos.x - gx) < BOX_DEPTH and abs(pos.x) <= HALF_L + 0.5

    def handle_pickup(self):
        ball = self.ball
        if ball.owner is not None:
            return
        bp = ball.pos
        if abs(bp.x) > HALF_L or abs(bp.y) > HALF_W:
            return   # 이미 나간 공은 못 잡음
        spd = ball.speed()
        best, best_d, best_hands = None, math.inf, False
        for p in self.players:
            if p.pickup_cd > 0 or p.stun > 0:
                continue
            hands = p.is_keeper and self.in_box(p.pos, p.team)
            reach = 1.6 if hands else 0.95
            max_h = 2.7 if hands else 1.1
            if ball.h > max_h:
                continue
            d = (p.pos - bp).length()
            if d < reach and d < best_d:
                best_d, best, best_hands = d, p, hands
        if best is None:
            return

        if best_hands:
            save = 0.55 if spd > 30 else 0.75 if spd > 24 else 0.95
            if random.random() > save:
                sz = 1.0 if bp.y >= 0 else -1.0
                d3 = V2(best.attack_dir * 0.6, sz)
                l3 = math.sqrt(d3.length_squared() + 0.35 * 0.35)
                k = max(6.0, spd * 0.4) / l3
                ball.kick(d3 * k, 0.35 * k, best)
                best.pickup_cd = 0.6
                self.show_message("선방!", 1.0)
                return
            self.gain_ball(best)
            if spd > 15:
                self.show_message("캐치!", 0.8)
            return

        if spd > 22 and random.random() < 0.5:
            # 강한 공은 몸에 맞고 튕김
            v = ball.vel
            defl = V2(-v.x * 0.3 + random.uniform(-3, 3), -v.y * 0.3 + random.uniform(-3, 3))
            ball.kick(defl, abs(ball.vh) * 0.3 + 1, best)
            best.pickup_cd = 0.4
            return
        self.gain_ball(best)

    def check_ball_out(self):
        ball = self.ball
        bp = ball.pos
        last = ball.owner if ball.owner is not None else ball.last_touch
        if abs(bp.x) > HALF_L + BALL_R:
            s = 1 if bp.x > 0 else -1
            if abs(bp.y) < GOAL_HALF_W and ball.h < GOAL_H:
                self.goal(0 if s > 0 else 1)
                return
            defending = 1 if s > 0 else 0
            if last is not None and last.team == defending:
                self.corner(1 - defending, s, 1 if bp.y >= 0 else -1)
            else:
                self.goal_kick(defending)
        elif abs(bp.y) > HALF_W + BALL_R:
            team = 0 if last is None else 1 - last.team
            self.throw_in(team, clamp(bp.x, -HALF_L + 1, HALF_L - 1), 1 if bp.y > 0 else -1)

    def goal(self, team):
        if self.ball.owner is not None:
            self.ball.release()
        self.score[team] += 1
        self.last_conceded = 1 - team
        self.state = GOAL_SCORED
        self.state_timer = 3.0
        self.pass_target = None
        self.show_message("골!!!  " + (HOME_NAME if team == 0 else AWAY_NAME), 3.0)

    def nearest_field_player(self, team, pos):
        best, bd = None, math.inf
        for i in range(1, 11):
            p = self.get(team, i)
            d = (p.pos - pos).length_squared()
            if d < bd:
                bd, best = d, p
        return best

    def start_set_piece(self, taker, spot, face_dir, msg, wait):
        face_dir = norm(V2(face_dir))
        off = 0.5 if taker.is_keeper else 0.75
        taker.reset_at(spot - face_dir * off, face_dir)
        self.ball.release()
        self.ball.set_owner(taker)
        self.ball.follow_owner(0)
        taker.hold = 0.0
        taker.decision = 0.3
        self.pass_target = None
        self.state = SET_PIECE
        self.state_timer = wait
        self.show_message(msg, wait)
        if taker.team == 0 and not taker.is_keeper:
            self.set_human(taker)

    def throw_in(self, team, x, side):
        spot = V2(x, side * (HALF_W - 0.3))
        self.start_set_piece(self.nearest_field_player(team, spot), spot, V2(0, -side), "스로인", 1.0)

    def corner(self, team, s, zs):
        spot = V2(s * (HALF_L - 0.4), zs * (HALF_W - 0.4))
        face = V2(s * (HALF_L - 11), 0) - spot
        self.start_set_piece(self.nearest_field_player(team, spot), spot, face, "코너킥", 2.0)

    def goal_kick(self, team):
        s = -1.0 if team == 0 else 1.0
        spot = V2(s * (HALF_L - 5.5), 0)
        self.start_set_piece(self.keeper(team), spot, V2(-s, 0), "골킥", 1.2)

    def auto_switch(self):
        if self.human is None or self.auto_switch_cd > 0:
            return
        ball = self.ball
        opp_has = ball.owner is not None and ball.owner.team == 1
        loose = ball.owner is None and self.pass_target is None
        if not opp_has and not loose:
            return
        bp = V2(ball.pos)
        hd = (self.human.pos - bp).length()
        c = self.nearest_field_player(0, bp)
        if c is not self.human and hd > 18 and (c.pos - bp).length() < hd - 8:
            self.set_human(c)
            self.auto_switch_cd = 1.5

    # ── AI 도우미 ──
    def formation_target(self, p):
        b = self.ball.pos
        bx = clamp(b.x / HALF_L * p.attack_dir, -1, 1)
        bz = clamp(b.y / HALF_W, -1, 1)
        team_has = self.ball.owner is not None and self.ball.owner.team == p.team
        opp_has = self.ball.owner is not None and self.ball.owner.team != p.team

        x = p.home.x + bx * 0.45 + (0.15 if team_has else -0.06 if opp_has else 0.0)
        if p.index >= 9 and team_has:
            x += 0.08
        if opp_has and p.index <= 4:
            x = min(x, bx - 0.05)   # 수비는 공보다 뒤에
        x = clamp(x, -0.9, 0.86)
        z = clamp(p.home.y * 0.85 + bz * 0.3, -0.92, 0.92)
        return V2(x * HALF_L * p.attack_dir, z * HALF_W)

    def lane_openness(self, a, b, team):
        ab = b - a
        len2 = ab.length_squared()
        mn = 99.0
        for o in self.players:
            if o.team == team:
                continue
            t = clamp01((o.pos - a).dot(ab) / len2) if len2 > 0.001 else 0.0
            d = (a + ab * t - o.pos).length()
            if d < mn:
                mn = d
        return mn

    def nearest_opponent(self, me):
        best, dist = None, 99.0
        for o in self.players:
            if o.team == me.team:
                continue
            d = (o.pos - me.pos).length()
            if d < dist:
                dist, best = d, o
        return best, dist

    def nearest_opponent_dist(self, pos, team):
        dist = 99.0
        for o in self.players:
            if o.team == team:
                continue
            d = (o.pos - pos).length()
            if d < dist:
                dist = d
        return dist

    def nearest_teammate(self, me):
        best, bd = None, math.inf
        for o in self.players:
            if o.team != me.team or o is me or o.is_keeper:
                continue
            d = (o.pos - me.pos).length_squared()
            if d < bd:
                bd, best = d, o
        return best

    # ───────────────────────── 카메라 / 그리기 ─────────────────────────
    def update_camera(self, dt):
        target_s = 24.0 if self.zoomed else 16.0
        self.S += (target_s - self.S) * (1 - math.exp(-5 * dt))
        half_w = self.W / 2 / self.S
        half_h = self.H / 2 / (self.S * KZ)
        b = self.ball.pos
        max_x = max(0.0, HALF_L + 12 - half_w)
        max_z = max(0.0, HALF_W + 12 - half_h)
        target = V2(clamp(b.x, -max_x, max_x), clamp(b.y * 0.9, -max_z, max_z))
        self.cam = self.cam.lerp(target, 1 - math.exp(-3 * dt))

    def P(self, x, z, h=0.0):
        return (self.W * 0.5 + (x - self.cam.x) * self.S,
                self.H * 0.5 - (z - self.cam.y) * self.S * KZ - h * self.S * KH)

    def font(self, size, bold=True):
        key = (size, bold)
        if key not in self._fonts:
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
            self._fonts[key] = f
        return self._fonts[key]

    def _build_static(self):
        # 경기장 선 (월드 좌표 선분 목록)
        L = []

        def line(a, b):
            L.append((a, b))

        def circle(c, r, seg, keep=None):
            for i in range(seg):
                a0, a1 = i * math.tau / seg, (i + 1) * math.tau / seg
                p0 = (c[0] + math.cos(a0) * r, c[1] + math.sin(a0) * r)
                p1 = (c[0] + math.cos(a1) * r, c[1] + math.sin(a1) * r)
                if keep is None or (keep(p0) and keep(p1)):
                    line(p0, p1)

        a, b, c, d = (-HALF_L, -HALF_W), (HALF_L, -HALF_W), (HALF_L, HALF_W), (-HALF_L, HALF_W)
        line(a, b); line(b, c); line(c, d); line(d, a)
        line((0, -HALF_W), (0, HALF_W))
        circle((0, 0), 9.15, 48)
        self.spots = [((0, 0), 0.2)]
        for s in (-1, 1):
            x0, x1, x2 = s * HALF_L, s * (HALF_L - BOX_DEPTH), s * (HALF_L - 5.5)
            line((x0, -BOX_HALF_W), (x1, -BOX_HALF_W))
            line((x1, -BOX_HALF_W), (x1, BOX_HALF_W))
            line((x1, BOX_HALF_W), (x0, BOX_HALF_W))
            line((x0, -9.16), (x2, -9.16))
            line((x2, -9.16), (x2, 9.16))
            line((x2, 9.16), (x0, 9.16))
            spot = (s * (HALF_L - 11), 0)
            self.spots.append((spot, 0.15))
            circle(spot, 9.15, 48, lambda p: abs(p[0]) < HALF_L - BOX_DEPTH)
        self.lines = L

        # 관중석 + 관중 (유니티 버전처럼 시드 7로 고정)
        rng = random.Random(7)
        fans_colors = [HOME_COLOR, AWAY_COLOR, (255, 255, 255), (255, 217, 51), (51, 51, 51)]
        self.fans = [[] for _ in range(4)]
        for _ in range(450):
            tier = rng.randrange(4)
            off = 10 + tier * 4 + rng.uniform(-1.4, 1.4)
            h = 1.5 + tier * 2 + 0.35
            side = rng.randrange(3)
            if side == 0:
                pos = (rng.uniform(-HALF_L - 12, HALF_L + 12), HALF_W + off)
            else:
                pos = ((1 if side == 1 else -1) * (HALF_L + off), rng.uniform(-HALF_W - 8, HALF_W + 8))
            self.fans[tier].append((pos, h, rng.choice(fans_colors), rng.uniform(0, 6.28)))

    # 박스(관중석, 광고판) 그리기: 윗면 + 카메라 쪽 앞면
    def draw_box(self, surf, x0, x1, z0, z1, h, top, front):
        pygame.draw.polygon(surf, front, [self.P(x0, z0, 0), self.P(x1, z0, 0), self.P(x1, z0, h), self.P(x0, z0, h)])
        pygame.draw.polygon(surf, top, [self.P(x0, z0, h), self.P(x1, z0, h), self.P(x1, z1, h), self.P(x0, z1, h)])

    def draw_world(self, surf):
        S = self.S
        surf.fill((24, 26, 34))
        grass, grass2 = (43, 128, 51), (56, 148, 61)
        pygame.draw.polygon(surf, grass, [self.P(-HALF_L - 20, -HALF_W - 20), self.P(HALF_L + 20, -HALF_W - 20),
                                          self.P(HALF_L + 20, HALF_W + 20), self.P(-HALF_L - 20, HALF_W + 20)])
        n = 12
        w = HALF_L * 2 / n
        for i in range(0, n, 2):
            xa = -HALF_L + w * i
            pygame.draw.polygon(surf, grass2, [self.P(xa, -HALF_W), self.P(xa + w, -HALF_W),
                                               self.P(xa + w, HALF_W), self.P(xa, HALF_W)])
        lw = max(1, int(round(0.15 * S)))
        for a, b in self.lines:
            pygame.draw.line(surf, (255, 255, 255), self.P(*a), self.P(*b), lw)
        for (c, r) in self.spots:
            x, y = self.P(*c)
            pygame.draw.ellipse(surf, (255, 255, 255), (x - r * S, y - r * S * KZ, 2 * r * S, 2 * r * S * KZ))

        # 관중석 (건너편 + 양 끝), 먼 곳부터
        stand_cols = [(70, 72, 84), (78, 80, 92), (86, 88, 100), (94, 96, 108)]
        for tier in range(3, -1, -1):
            off, h = 10 + tier * 4, 1.5 + tier * 2
            wdt = HALF_L * 2 + 30 + tier * 8
            top, front = stand_cols[tier], tuple(int(c * 0.7) for c in stand_cols[tier])
            self.draw_box(surf, -wdt / 2, wdt / 2, HALF_W + off - 2, HALF_W + off + 2, h, top, front)
        for tier in range(4):
            off, h = 10 + tier * 4, 1.5 + tier * 2
            top, front = stand_cols[tier], tuple(int(c * 0.7) for c in stand_cols[tier])
            for s in (-1, 1):
                xa, xb = s * (HALF_L + off) - 2, s * (HALF_L + off) + 2
                self.draw_box(surf, xa, xb, -HALF_W - 10, HALF_W + 10, h, top, front)
        # 관중 (살짝 들썩들썩)
        fs = max(2, int(0.6 * S))
        cheer = 3.0 if self.state == GOAL_SCORED else 1.0
        for tier in range(4):
            for (pos, h, col, ph) in self.fans[tier]:
                x, y = self.P(pos[0], pos[1], h + max(0, math.sin(self.time * 6 * cheer + ph)) * 0.15 * cheer)
                if -fs < x < self.W + fs and -fs < y < self.H + fs:
                    pygame.draw.rect(surf, col, (x - fs / 2, y - fs, fs, fs))
        # 광고판
        ads = [(26, 77, 204), (242, 191, 26), (217, 26, 51), (26, 179, 102)]
        k = 0
        x = -HALF_L
        while x < HALF_L:
            col = ads[k % len(ads)]
            self.draw_box(surf, x + 0.1, x + 7.9, HALF_W + 3.9, HALF_W + 4.1, 1.0, tuple(min(255, c + 40) for c in col), col)
            x += 8
            k += 1

    def draw_goal(self, surf, s, front_part):
        """front_part=False: 그물 지붕/뒤판 (선수 뒤), True: 골대 기둥/크로스바"""
        S = self.S
        gx, bx = s * HALF_L, s * (HALF_L + GOAL_DEPTH)
        net = (225, 225, 225)
        if not front_part:
            tmp = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            roof = [self.P(gx, -GOAL_HALF_W, GOAL_H), self.P(bx, -GOAL_HALF_W, GOAL_H),
                    self.P(bx, GOAL_HALF_W, GOAL_H), self.P(gx, GOAL_HALF_W, GOAL_H)]
            backp = [self.P(bx, -GOAL_HALF_W, 0), self.P(bx, GOAL_HALF_W, 0),
                     self.P(bx, GOAL_HALF_W, GOAL_H), self.P(bx, -GOAL_HALF_W, GOAL_H)]
            far_side = [self.P(gx, GOAL_HALF_W, 0), self.P(bx, GOAL_HALF_W, 0),
                        self.P(bx, GOAL_HALF_W, GOAL_H), self.P(gx, GOAL_HALF_W, GOAL_H)]
            for poly in (far_side, backp, roof):
                pygame.draw.polygon(tmp, (230, 230, 230, 60), poly)
            surf.blit(tmp, (0, 0))
            # 그물 무늬
            step = 0.5
            zz = -GOAL_HALF_W
            while zz <= GOAL_HALF_W + 0.01:
                pygame.draw.line(surf, net, self.P(gx, zz, GOAL_H), self.P(bx, zz, GOAL_H), 1)
                pygame.draw.line(surf, net, self.P(bx, zz, 0), self.P(bx, zz, GOAL_H), 1)
                zz += step
            hh = 0.0
            while hh <= GOAL_H + 0.01:
                pygame.draw.line(surf, net, self.P(bx, -GOAL_HALF_W, hh), self.P(bx, GOAL_HALF_W, hh), 1)
                pygame.draw.line(surf, net, self.P(gx, GOAL_HALF_W, hh), self.P(bx, GOAL_HALF_W, hh), 1)
                hh += step
            xx = 0.0
            while xx <= GOAL_DEPTH + 0.01:
                xs = gx + s * xx
                pygame.draw.line(surf, net, self.P(xs, -GOAL_HALF_W, GOAL_H), self.P(xs, GOAL_HALF_W, GOAL_H), 1)
                xx += step
        else:
            pw = max(2, int(0.14 * S))
            for pz in (-GOAL_HALF_W, GOAL_HALF_W):
                pygame.draw.line(surf, (255, 255, 255), self.P(gx, pz, 0), self.P(gx, pz, GOAL_H), pw)
                pygame.draw.line(surf, net, self.P(gx, pz, GOAL_H), self.P(bx, pz, GOAL_H), 1)
                pygame.draw.line(surf, net, self.P(bx, pz, 0), self.P(bx, pz, GOAL_H), 1)
            pygame.draw.line(surf, (255, 255, 255), self.P(gx, -GOAL_HALF_W, GOAL_H), self.P(gx, GOAL_HALF_W, GOAL_H), pw)
            # 바깥쪽(카메라 쪽) 옆그물
            hh = 0.0
            while hh <= GOAL_H + 0.01:
                pygame.draw.line(surf, net, self.P(gx, -GOAL_HALF_W, hh), self.P(bx, -GOAL_HALF_W, hh), 1)
                hh += 0.5

    def draw_shadow(self, surf, x, z, rx, rz, alpha=90):
        sx, sy = self.P(x, z)
        w, h = max(2, int(rx * 2)), max(2, int(rz * 2))
        sh = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, alpha), (0, 0, w, h))
        surf.blit(sh, (sx - w / 2 + 2, sy - h / 2 + 1))

    def draw_player(self, surf, p):
        S = self.S * FIG
        x, z = p.pos.x, p.pos.y
        gx, gy = self.P(x, z)
        hk = S * KH   # 높이 1m 당 픽셀
        skin = (242, 199, 158)
        dark = (20, 20, 25)
        self.draw_shadow(surf, x, z, 0.5 * S, 0.22 * S)

        lying = p.stun > 0 and p.slide <= 0
        sliding = p.slide > 0
        if lying or sliding:   # 넘어지거나 슬라이딩: 누운 자세
            dirx = 1 if p.fwd.x >= 0 else -1
            body = pygame.Rect(0, 0, 1.1 * S, 0.45 * S)
            body.center = (gx, gy - 0.3 * hk)
            pygame.draw.ellipse(surf, p.shirt, body)
            pygame.draw.ellipse(surf, dark, body, 1)
            pygame.draw.rect(surf, skin, (gx - dirx * 0.95 * S - (0.25 * S if dirx > 0 else 0), gy - 0.3 * hk - 0.06 * S, 0.5 * S, 0.12 * S))
            pygame.draw.circle(surf, skin, (gx + dirx * 0.6 * S, gy - 0.35 * hk), max(2, int(0.18 * S)))
            if sliding:
                for i in range(3):
                    pygame.draw.circle(surf, (190, 170, 120), (gx - p.slide_dir.x * (0.6 + i * 0.35) * S, gy + 0.05 * S), max(1, int((0.15 - i * 0.03) * S)))
            return

        spd = p.vel.length()
        stride = math.sin(p.phase) * clamp01(spd / 7) * 0.12
        leg_w = max(2, int(0.17 * S))
        for side, lift in ((-1, max(0, stride)), (1, max(0, -stride))):
            lx = gx + side * 0.14 * S - leg_w / 2
            top = gy - 0.54 * hk
            bottom = gy - lift * hk
            pygame.draw.rect(surf, skin, (lx, top, leg_w, max(1, bottom - top)))
            pygame.draw.rect(surf, dark, (lx, bottom - 0.08 * hk, leg_w, 0.08 * hk + 1))   # 축구화
        # 반바지
        sr = pygame.Rect(0, 0, 0.58 * S, 0.3 * hk)
        sr.midbottom = (gx, gy - 0.46 * hk)
        pygame.draw.rect(surf, p.shorts, sr, border_radius=max(1, int(0.06 * S)))
        # 상의
        br = pygame.Rect(0, 0, 0.66 * S, 0.7 * hk)
        br.midbottom = (gx, gy - 0.66 * hk)
        pygame.draw.ellipse(surf, p.shirt, br)
        pygame.draw.ellipse(surf, tuple(int(c * 0.6) for c in p.shirt), br, max(1, int(0.04 * S)))
        # 팔 (뛸 때 흔들기)
        arm = math.sin(p.phase) * clamp01(spd / 7) * 0.1 * hk
        for side in (-1, 1):
            ax = gx + side * 0.36 * S
            pygame.draw.line(surf, skin, (ax, gy - 1.25 * hk), (ax + side * 0.04 * S, gy - 0.85 * hk + side * arm), max(2, int(0.12 * S)))
        # 머리
        hr = max(3, int(0.2 * S))
        hx, hy = gx + p.fwd.x * 0.05 * S, gy - 1.7 * hk
        pygame.draw.circle(surf, skin, (hx, hy), hr)
        pygame.draw.circle(surf, (60, 40, 25), (hx - p.fwd.x * 0.06 * S, hy - (0.06 * S if p.fwd.y > -0.3 else 0.1 * S)), hr, draw_top_left=True, draw_top_right=True)
        # 가슴 패치 (보는 방향 표시) — 카메라 쪽을 볼 때만 보임
        if p.fwd.y < 0.35:
            pr = pygame.Rect(0, 0, 0.22 * S, 0.2 * hk)
            pr.center = (gx + p.fwd.x * 0.18 * S, gy - 1.08 * hk)
            pygame.draw.rect(surf, (255, 255, 255), pr)

    def draw_ball(self, surf):
        b = self.ball
        S = self.S
        r = max(4, int(0.38 * S))
        sc = 1 + max(0, b.h - BALL_R) * 0.05
        self.draw_shadow(surf, b.pos.x, b.pos.y, r * 1.1 / sc, r * 0.5 / sc, alpha=int(110 / sc))
        x, y = self.P(b.pos.x, b.pos.y, b.h)
        y -= r * 0.4
        rr = int(r * sc)
        pygame.draw.circle(surf, (255, 255, 255), (x, y), rr)
        for i in range(3):
            a = b.roll + i * 2.1
            ox, oy = math.cos(a) * rr * 0.5, math.sin(a * 0.7) * rr * 0.45
            pygame.draw.circle(surf, (25, 25, 25), (x + ox, y + oy), max(1, int(rr * 0.35)))
        pygame.draw.circle(surf, (40, 40, 40), (x, y), rr, 1)

    def draw_indicators(self, surf, below):
        h = self.human
        if h is None:
            return
        S = self.S * FIG
        y_col = (255, 230, 26)
        if below:
            x, y = self.P(h.pos.x, h.pos.y)
            pygame.draw.ellipse(surf, y_col, (x - 0.7 * S, y - 0.7 * S * KZ, 1.4 * S, 1.4 * S * KZ), max(2, int(0.08 * S)))
            return
        bob = 2.4 + math.sin(self.time * 5) * 0.12
        x, y = self.P(h.pos.x, h.pos.y, bob * FIG)
        hw = 0.22 * S * abs(math.cos(self.time * math.pi))   # 빙글빙글
        hh = 0.25 * S
        pygame.draw.polygon(surf, y_col, [(x - max(1, hw), y - hh), (x + max(1, hw), y - hh), (x, y + hh * 0.6)])

    # ── UI ──
    def box(self, surf, rect, color, alpha=255):
        s = pygame.Surface((max(1, int(rect[2])), max(1, int(rect[3]))), pygame.SRCALPHA)
        s.fill((*color, alpha))
        surf.blit(s, (rect[0], rect[1]))

    def text(self, surf, txt, size, rect, align="center", shadow=False, color=(255, 255, 255)):
        f = self.font(size)
        lines = txt.split("\n")
        lh = f.get_linesize()
        total = lh * len(lines)
        for i, ln in enumerate(lines):
            img = f.render(ln, True, color)
            if align == "center":
                x = rect[0] + (rect[2] - img.get_width()) / 2
                y = rect[1] + (rect[3] - total) / 2 + i * lh
            else:
                x = rect[0]
                y = rect[1] + i * lh
            if shadow:
                sh = f.render(ln, True, (0, 0, 0))
                sh.set_alpha(205)
                surf.blit(sh, (x + 3, y + 3))
            surf.blit(img, (x, y))

    def draw_ui(self, surf):
        s = self.H / 900   # UI 배율
        # 스코어보드
        sb = (24 * s, 24 * s, 640 * s, 64 * s)
        self.box(surf, sb, (0, 0, 0), 178)
        self.box(surf, (sb[0], sb[1], 10 * s, sb[3]), HOME_COLOR)
        self.box(surf, (sb[0] + sb[2] - 10 * s, sb[1], 10 * s, sb[3]), AWAY_COLOR)
        self.text(surf, f"{HOME_NAME}   {self.score[0]} : {self.score[1]}   {AWAY_NAME}     {int(self.minute)}'",
                  int(32 * s), sb)

        # 슛 파워 게이지
        h = self.human
        if h is not None and h.shot_charge_value > 0:
            c = h.shot_charge_value
            pb = (self.W / 2 - 200 * s, self.H - 110 * s, 400 * s, 26 * s)
            self.box(surf, pb, (0, 0, 0), 153)
            col = tuple(int(a + (b - a) * c) for a, b in zip((51, 230, 77), (255, 51, 26)))
            self.box(surf, (pb[0] + 3 * s, pb[1] + 3 * s, (pb[2] - 6 * s) * c, pb[3] - 6 * s), col)
            self.text(surf, "슛 파워", int(32 * s), (pb[0], pb[1] - 40 * s, pb[2], 36 * s), shadow=True)

        # 중앙 메시지
        if self.message_timer > 0 and self.message:
            self.text(surf, self.message, int(72 * s), (0, self.H * 0.3, self.W, 120 * s), shadow=True)
        if self.state == FULL_TIME:
            self.text(surf, "R 키로 다시 하기", int(32 * s), (0, self.H * 0.3 + 110 * s, self.W, 60 * s), shadow=True)

        # 조작법
        if self.show_help:
            hr = (24 * s, self.H - 190 * s, 600 * s, 166 * s)
            self.box(surf, hr, (0, 0, 0), 140)
            self.text(surf,
                      "[공격]  WASD/방향키 이동   Shift 스프린트\n"
                      "J 패스   L 스루패스   I 로빙패스(크로스)\n"
                      "K 슛 (꾹 누를수록 세짐, W/S로 좌우 조준)\n"
                      "[수비]  K 태클   J / Q 선수 변경\n"
                      "V 카메라 줌   R 재시작   H 도움말 숨기기   ESC 종료",
                      int(20 * s), (hr[0] + 14 * s, hr[1] + 12 * s, hr[2], hr[3]), align="left")

    def draw(self, surf):
        self.W, self.H = surf.get_size()
        self.draw_world(surf)
        self.draw_goal(surf, 1, False)
        self.draw_goal(surf, -1, False)
        self.draw_indicators(surf, below=True)
        # 먼 것(z 큰 것)부터 그리기
        things = [(p.pos.y, 0, p) for p in self.players]
        things.append((self.ball.pos.y - 0.01, 1, self.ball))
        things.sort(key=lambda t: -t[0])
        for _, kind, obj in things:
            if kind == 0:
                self.draw_player(surf, obj)
            else:
                self.draw_ball(surf)
        self.draw_goal(surf, 1, True)
        self.draw_goal(surf, -1, True)
        self.draw_indicators(surf, below=False)
        self.draw_ui(surf)


# ───────────────────────── 실행 ─────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.display.set_caption("파이게임 축구")
    try:
        pygame.key.stop_text_input()   # 한글 입력기(IME) 때문에 키가 씹히는 거 방지
    except Exception:
        pass
    game = SoccerGame()
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 1 / 20)
        events = pygame.event.get()
        for e in events:
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False
        game.inp.begin_frame(events)
        game.step(dt)
        game.draw(screen)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
