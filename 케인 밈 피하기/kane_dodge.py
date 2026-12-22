# -*- coding: utf-8 -*-
"""
🎮 케인 밈 피하기  (비공식 팬게임 · 한국밈 피하기 1.0 방식)

- 옆에서 보는 2D 피하기 게임. 네모 캐릭터로 좌우 이동 + 점프 + 더블 점프
- 밈 패턴이 랜덤으로 계속 나오고, 공격 전에 빨간 위험 표시가 먼저 뜸
- 한 패턴을 한 대도 안 맞고 넘기면 WOW 보너스 점수
- 5000점부터 점수가 오를 때마다 패턴이랑 캐릭터가 같이 빨라짐 (최대 2배)
- 체력은 5칸으로 시작, 회복 아이템 먹으면 최대 10칸까지
- 실행:  pip install pygame  →  python kane_dodge.py

조작법
  A / D  또는  ← / →     좌우 이동
  스페이스 / W / ↑        점프 (공중에서 한 번 더 = 더블 점프, 짧게 누르면 낮게 점프)
  P                      일시정지 (왕잠시)
  M                      소리 켜기/끄기
  C                      맵 고르기 (처음 화면·일시정지·게임 오버에서, 마우스로 눌러도 됨)
  R                      다시 시작 (주꾸다시)
  ESC                    종료

밈 바꾸는 법
  아래 PATTERN_TEXT 에서 패턴마다 밈 이름(name), 대사(lines), 떨어지는 글자(words)를 적으면 돼.
  사진을 쓰고 싶으면 이 파일 옆 "케인밈" 폴더에 그림을 넣으면 돼:
    케인밈/kane.png        → 쿵쿵 패턴에서 내려찍는 큰 얼굴
    케인밈/<패턴키>.png     → 그 패턴에서 날아오는 물건 (예: 케인밈/rain.png)
  배경음악을 쓰고 싶으면 케인밈/bgm.mp3 (또는 bgm.ogg) 를 넣으면 자동으로 나와.
  효과음은 코드로 만들어서 나오는데, 케인밈 폴더에 같은 이름의 소리 파일을 넣으면 그걸로 바뀌어.
    (예: 케인밈/아이고난.wav → 맞았을 때, 케인밈/춘잣.wav → 춘잣맨 퀵무브, 목록은 아래 SOUND_FILES)
"""
import math
import os
import random
from array import array

import pygame

# ───────────────────────── 밈 설정 (여기만 고치면 돼!) ─────────────────────────
# name  : 패턴 시작할 때 화면 위에 뜨는 밈 이름
# lines : 패턴 도중 화면 아래에 자막으로 나오는 대사 (순서대로 나옴)
#         [[...], [...]] 처럼 여러 세트를 적으면 패턴 나올 때마다 한 세트를 랜덤으로 골라
# words : 날아오는 물건에 적히는 글자
PATTERN_TEXT = {
    # 밈 1: 처음엔 보글보글(비눗방울) 인 척하다가 → "변화구!" → 김성근 응원가 예예예 글자 비
    "rain":     {"name": "보글보글 한 판만~", "name2": "변화구! 한화의 김성근 감독님 사랑해",
                 "lines": ["한판마안~", "보글보글~", "한화의 김성근 감독님 사랑해", "예 예 예 예예예", "ㅖㅖㅖㅖㅖㅖ"],
                 "words": ["예"]},
    # 밈 2: 춘잣! 버스 정류장에 뭉탱이로 서 있는 사람들 사이로 "지 혼자!" 퀵무브 새치기
    "charge":   {"name": "춘잣!",             "lines": ["춘잣!", "빠르게 춘잣!", "퀵무브로 춘잣!"], "words": ["춘잣"]},
    # 밈 3: 카페 댓글에 혀 짤 도배(스크롤 방해) → 화난 얼굴이 버럭!
    "laser":    {"name": "너 내가 이런 거 하지 말라고 했지?!",
                 "lines": ["너 내가...", "이런 거 하지 말라고 했지?!", "하지 말라고 했지?!!", "너 내가 이런 거 하라고 했지 ㅎㅎ", "너 내가 이런 거 하라고 했었나?"], "words": []},
    # 밈 4: 바닥이 꺼지면 아래는 지하실. 위에서 상황극 총·망치, 배급 치킨이 떨어짐 (내 쪽 or 발판 무너뜨림)
    "collapse": {"name": "방음부스 지하실",     "lines": ["방음부스 지하실", "꺼내주세요", "살려주세요"], "words": ["뚝"]},
    # 밈 5: 아직 밈 안 정함. 대사는 스틱 팔치녀(은평구 대지진)로 정할 때 쓰는 원본 대사
    "stomp":    {"name": "밈 5 (쿵쿵)",        "lines": ["뭐 이런 게 다 있어?!", "혼자 뭐하냐고 지금!", "은평구 대지진!"], "words": ["케인"]},
    # 밈 6: 노란 테니스공
    "bounce":   {"name": "테니스공",           "lines": ["테니스공 무슨 색?", "노란색!", "연두색이라고!!"], "words": []},
    # 밈 7: 의자자님 (케인 자리 비우면 의자자님이 대리방송 → 집 다녀오기: 마하 9)
    "conveyor": {"name": "의자자님",           "lines": ["의자자님 한판 해요", "집 다녀오기: 마하 9"],
                 "words": ["도네"]},
    "bomb":     {"name": "코발진",             "lines": ["코발진!", "뭐가 헉이야!", "내가 알아서 한다구우우우웃!"], "words": ["헉"]},
    # 새 패턴: 뭉탱이 (무빙맨 원본 손동작) — 손바닥 마주 보고 빙글빙글 → 유링게숭 양옆으로 쫙 → 아이그냥 다시 모임 (3번, 마지막은 "아이"에서 끊김)
    "mung":     {"name": "뭉탱이",             "lines": ["뭉탱이로 있다가~", "유링게숭", "아이그냥", "아이"], "words": ["뭉", "탱", "이"]},
    # 새 패턴: 방송 도중 나타난 불청객 (바퀴벌레)
    "roach":    {"name": "방송 도중 나타난 불청객",
                 "lines": ["어 어? 어?...", "흐악! 흐억!", "신원파악킬러 렛츠고 반제곱 방어부스터"],
                 "words": ["신원파악킬러", "렛츠고", "반제곱", "방어부스터"]},
    # 새 패턴: 열차가 바닥을 지나감 → 발판 위로 피하기, 열차 놓친 승객이 뒤따라 뜀
    "train":    {"name": "열차를 놓친 승객을 보고 활짝 웃는 나",
                 "lines": ["열차가 출발할..", "어머! 못탔어ㅋㅋ 어뜩해ㅋㅋ", "뛴다 어떡해ㅋㅋㅋㅋ"], "words": []},
    # 새 패턴: 치트 다운로드 → 해킹!! 화면 지지직 → 코인이 날아감
    "hack":     {"name": "클로버핏 비트코인 해킹",
                 "lines": ["클로버핏 치트 다운로드 중...", "해킹!!", "코인이 날아간다~"], "words": []},
    # 새 패턴: 한탕이가 통통 → 채팅 헉 도배 → 계약서 팔랑팔랑
    "contract": {"name": "한탕이 / 계약서 깠다구",
                 "lines": ["한탕이 등장!", "헉 헉 헉 헉", "계약서 깠다구!"], "words": ["헉"]},
    # 새 패턴: 누수 물맵 (에어컨 물방울 → 물 차오름 → 출렁출렁 → 큰 파도). 대사 = 누수 사건 직후 쏟아진 영도 키워드
    "leak":     {"name": "누수",              "lines": ["누수", "홍수", "파도", "워터파크"], "words": []},
    # 새 패턴: 뭉탱이월드 추락탑 (우리가 만든 화면 2장짜리 낙하 맵. 시간 안에 빨리 밑으로 떨어지기, 두 바퀴)
    "mungtower": {"name": "뭉탱이월드 추락탑", "lines": ["뭉탱이월드!"], "words": []},
    # 새 패턴: 죄송합니다 / 안 죄송해 (2020년 6월 14일 방송에서 양복 입고 셀프 패러디한 "안죄송해!")
    "sorry":    {"name": "죄송합니다 / 안 죄송해",
                 "lines": ["죄송합니다", "안 죄송해!", "지금부터는..", "사실 안 죄송합니다~", "느타리리님이 더 자라났다", "헉"], "words": []},
    # 새 패턴: 저스틴 썩 등신대 (저스틴 선이 바나나 작품 사서 먹은 얘기 + 케인이 물린 코인 거래소 HTX, 재채기하면 채팅에 TX)
    "justin":   {"name": "저스틴 썩 등신대", "lines": ["저스틴 썩", "바나나", "행운의 클로버", "에취!", "HTX"], "words": []},
    # 새 패턴: 유썩TV. 커트 앵글 입장곡에 맞춰 관중이 외치는 "유! 썩!" + 유썩TV 사진 문제 + 커트 앵글이 진짜 쓰는 기술
    "yusuk":    {"name": "유썩TV", "lines": ["유썩! 유썩!", "10초 동안 사진을 자세히 바라보세요", "안녕하세요. 유썩TV의 유썩입니다",
                 "앵클 락!", "저먼 수플렉스 3연속!", "앵글 슬램!"], "words": []},
    # 새 패턴: 타지리의 그린 미스트 = 녹즙
    "tajiri":   {"name": "타지리 녹즙", "lines": ["타지리", "녹즙", "그린 미스트!"], "words": []},
    # 새 패턴: 케범수 (유희낙락)
    "bogoho":   {"name": "죽을만큼 보고호", "lines": ["자 케인! 시~작!", "보고호~", "이걸 왜 해~"], "words": []},
}
GAME_TITLE = "케인 밈 피하기"
# 배속 단계: (이 점수 넘으면, 배속, 뜨는 자막)  ← 패턴이랑 캐릭터 둘 다 이만큼 빨라짐
SPEED_STEPS = [                                # 자막은 전부 케인이 실제로 하는 말
    (5000, 1.2, "이렇게 되면 무슨 현상 발생?"),
    (10000, 1.4, "이런 현상 발생~"),
    (17000, 1.6, "안 되겠네. 주캐 갑니다"),
    (26000, 1.8, "초특급 역전 갑니다"),
    (37000, 2.0, "마하 9"),
]
DANGER_TEXT = "체력 한 칸..."                 # 체력 1칸 남았을 때 잠깐 뜨는 경고
HEAL_TEXT = "영양제 +1"                       # 회복 아이템(영양제) 먹었을 때
WOW_TEXTS = ["오옹 나이스", "봤냐 맨이야~"]    # 안 맞고 넘기면 둘 중 하나 랜덤
HIT_TEXT = "아이고난!"                        # 맞았을 때
RETRY_TEXT = "주꾸다시"                       # 다시 하기
PAUSE_TEXT = "왕잠시"                         # 일시정지

# ───────────────────────── 게임 설정 ─────────────────────────
W, H = 1024, 576               # 놀이터 크기 (좁을수록 빡빡함)
FLOOR_Y = 496                   # 바닥 윗면 높이
START_HP = 5
MAX_HP = 10
INVINCIBLE_TIME = 1.5           # 맞은 뒤 무적 시간
HEAL_CHANCE = 0.6               # 패턴 끝날 때 회복 아이템 나올 확률
SCORE_PER_SEC = 25
WOW_BASE = 100                  # WOW 보너스: 1250점마다 100점씩 커짐

PLAYER_SIZE = 22                # 보이는 네모 = 히트박스 (딱 이 크기만큼만 맞음)
MOVE_SPEED = 380.0
GRAVITY = 3200.0
JUMP_V = 1000.0
DOUBLE_JUMP_V = 890.0
SHORT_HOP_V = 560.0             # 점프 키를 일찍 떼면 이 속도로 잘라서 낮게 점프
MIN_JUMP_TIME = 0.1             # 아무리 짧게 눌러도 이만큼은 쭉 올라감
JUMP_BUFFER = 0.15              # 땅 닿기 직전에 누른 점프도 기억했다가 바로 뛰기
COYOTE = 0.1
MAX_FALL = 1500.0

# 색 (원작처럼 적은 분홍, 나는 주황색으로 꽉 찬 네모)
BG = (14, 10, 30)
PINK = (255, 42, 109)
PINK_LIGHT = (255, 140, 180)
PLAYER_COLOR = (255, 150, 40)  # 주황 (선 색이랑 같은 주황, 대신 속까지 꽉 채움)
FLOOR_COLOR = (44, 30, 70)
PLATFORM_COLOR = (210, 200, 240)
HEAL_COLOR = (90, 255, 140)
TENNIS_COLOR = (255, 228, 40)          # 테니스공은 노란색!

GRADES = [
    (0, "D"), (400, "D+"), (900, "C"), (1600, "C+"), (3000, "B"), (5000, "B+"),
    (9000, "A"), (15000, "A+"), (22000, "S"), (32000, "S+"), (48000, "SS"),
    (90000, "MASTER"), (150000, "LEGEND"),
]

TITLE, PLAYING, PAUSED, GAME_OVER, SELECT = range(5)

# 맵 고르기 화면 (고른 맵만 나옴, 최고 기록엔 안 들어감)
PICK_COLS = 7                                  # 한 줄에 맵 몇 개
PICK_ICONS = {                                 # 맵 칸에 보여 줄 케인밈 그림 (없으면 글자만)
    "rain": "bubble", "charge": "charge", "laser": "laser", "collapse": "chicken", "stomp": "kane",
    "bounce": "bounce", "conveyor": "chair", "bomb": "bomb", "mung": "mung_hand", "roach": "roach",
    "contract": "contract", "leak": "aircon", "mungtower": "tower_icon",
    "sorry": "sorry_kane", "justin": "standee", "tajiri": "tajiri", "bogoho": "bogoho",
    "yusuk": "yusuk_thumb",
}
PICK_BTN = pygame.Rect(W - 224, 512, 204, 48)      # 처음 화면·일시정지·게임 오버의 "맵 고르기"
BACK_BTN = pygame.Rect(28, 436, 210, 56)
CLEAR_BTN = pygame.Rect(258, 436, 210, 56)
GO_BTN = pygame.Rect(488, 436, 508, 56)


def pick_cell(i):                              # 맵 고르기 화면에서 i번째 칸 자리
    return pygame.Rect(27 + (i % PICK_COLS) * 140, 100 + (i // PICK_COLS) * 108, 130, 98)

# ───────────────────────── 한 색깔 선 스타일 ─────────────────────────
# 원작처럼 그림·UI를 전부 한 색깔 선으로 그림 (칠한 도형 → 빈 테두리).
# 내 캐릭터(하늘색 네모)랑 빨간 경고만 원래 색 그대로.
LINE_STYLE = True               # False 로 바꾸면 원래 색칠 버전
LINE_COLOR = (255, 150, 40)     # 주황 선
LINE_W = 3                      # 칠한 도형이 바뀌는 테두리 두께
_raw_draw = {n: getattr(pygame.draw, n) for n in ("rect", "circle", "ellipse", "polygon", "line", "lines", "aaline", "aalines", "arc")}
_raw_depth = [0]


class raw_colors:
    """이 안에서 그린 건 원래 색 그대로 (캐릭터, 빨간 경고)"""

    def __enter__(self):
        _raw_depth[0] += 1

    def __exit__(self, *a):
        _raw_depth[0] -= 1


def line_color(color):
    """원래 색 → 주황 (어두운 색은 흐린 주황, 아주 어두운 그림자는 None = 안 그림)"""
    if not LINE_STYLE or _raw_depth[0]:
        return color
    c = pygame.Color(color) if not isinstance(color, (tuple, list)) else pygame.Color(*color)
    lum = 0.3 * c.r + 0.59 * c.g + 0.11 * c.b
    if lum < 26:
        return None
    k = max(0.15, min(1.0, (lum - 20) / 70))
    rgb = tuple(int(BG[i] + (LINE_COLOR[i] - BG[i]) * k) for i in range(3))
    return rgb + (c.a,) if c.a < 255 else rgb


def _filled(name):
    raw = _raw_draw[name]
    width_pos = {"rect": 3, "circle": 4, "ellipse": 3, "polygon": 3}[name]

    def draw(surface, color, *args, **kw):
        if not LINE_STYLE or _raw_depth[0]:
            return raw(surface, color, *args, **kw)
        c = line_color(color)
        if c is None:
            return pygame.Rect(0, 0, 0, 0)
        args = list(args)
        i = width_pos - 2
        if len(args) > i:
            if args[i] == 0:
                args[i] = LINE_W
        elif kw.get("width", 0) == 0:
            kw["width"] = LINE_W
        return raw(surface, c, *args, **kw)
    return draw


def _stroked(name):
    raw = _raw_draw[name]

    def draw(surface, color, *args, **kw):
        if not LINE_STYLE or _raw_depth[0]:
            return raw(surface, color, *args, **kw)
        c = line_color(color)
        if c is None:
            return pygame.Rect(0, 0, 0, 0)
        return raw(surface, c, *args, **kw)
    return draw


for _n in ("rect", "circle", "ellipse", "polygon"):
    setattr(pygame.draw, _n, _filled(_n))
for _n in ("line", "lines", "aaline", "aalines", "arc"):
    setattr(pygame.draw, _n, _stroked(_n))


def keep_colors(fn):
    """함수 안에서 그린 건 원래 색 그대로"""
    def wrapped(*a, **kw):
        with raw_colors():
            return fn(*a, **kw)
    return wrapped

try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:               # 주피터 노트북에서 실행할 때
    BASE_DIR = os.getcwd()
IMG_DIR = os.path.join(BASE_DIR, "케인밈")
BULLET_SPEED = 1450.0           # 지하실 총알 (빠르고 작음)
CHICKEN_SPEED = 560.0           # 지하실 배급 치킨 (느리고 큼)
HAMMER_SPEED = 820.0            # 지하실 상황극 망치 (중간)
# ── 뭉탱이월드 추락탑 (화면 2장 길이) ──
TOWER_LEN = H                   # 화면 1장 + 이만큼 더 내려감 (= 2장)
TOWER_ORANGE = (214, 88, 20)    # 발판 색 (내 캐릭터 주황보다 진하게)
TOWER_EDGE = (255, 220, 160)    # 밟는 윗면 색
# 발판 [x, y, 너비, 높이]. y는 탑 맨 위가 0. 두께가 60 넘으면 벽 (옆이 막힘), 얇은 건 밑에서 점프로 통과
TOWER_STONES = [
    (0, 130, 300, 24), (420, 130, 604, 24),                          # 몸풀기
    (130, 260, 510, 24), (760, 260, 264, 24),
    (0, 390, 120, 24), (240, 390, 200, 24), (560, 390, 464, 24),     # 왼쪽 구멍 = 막다른 주머니, 오른쪽 = 진짜 길
    (100, 414, 20, 142), (240, 414, 20, 142), (100, 556, 160, 20),   # 막다른 주머니 (2단 점프로 다시 나와야 함)
    (420, 540, 170, 24), (700, 540, 220, 24),                        # 세 갈래 길
    (570, 564, 20, 270), (700, 564, 20, 270),                        # 가운데: 제일 빠른 굴뚝 (물방울)
    (830, 700, 194, 24),                                             # 오른쪽: 중간 길 (치킨)
    (180, 680, 390, 24), (0, 790, 330, 24),                          # 왼쪽: 돌아가는 안전한 길
    (0, 900, 200, 24), (320, 900, 420, 24), (860, 900, 164, 24),
    (160, 985, 220, 24), (660, 985, 220, 24),
]
# 길목 밈 (그림, "down" 위에서 뚝 / "side" 옆으로 쌩, 자리(x 또는 발 높이), 시작, 끝, 크기, 지나가는 박자, 첫 박자)
TOWER_MEMES = [
    ("drop", "down", 645, 440, 850, 44, 2, 3),
    ("chicken", "down", 775, 560, 860, 46, 2, 5),
    ("roach", "side", 900, 340, 720, 40, 2, 7),
]
TOWER_MEMES2 = TOWER_MEMES + [("charge", "side", 260, -60, W + 60, 62, 3, 0)]   # 둘째 바퀴엔 하나 더
TOWER_WARN, TOWER_REST = 2, 2   # 빨간 길 미리 보여주는 박자, 지나간 뒤 쉬는 박자
TOWER_TIME = (19, 17)           # 바퀴마다 제한 시간 (박자 수, 2박자 = 1초)
TOWER_WALL = 60
TOWER_BEAT = 0.5                # 추락탑 한 박자 (초)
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
    if LINE_STYLE and not _raw_depth[0]:
        color = line_color(color) or LINE_COLOR          # 글자도 같은 주황
        outline = BG                                     # 테두리는 배경색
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
LINE_TRACE = False              # True = 케인밈 폴더 그림도 주황 선으로 따기, False = 원래 그림(원본 짤) 그대로


def trace_lines(raw):
    """사진/그림 → 주황 선 그림 (윤곽선 따기). 한 번만 계산해서 저장해 둠"""
    w0, h0 = raw.get_size()
    k = 256 / max(w0, h0)                                # 256 크기로 줄여서 선 따기
    sw, sh = max(8, int(w0 * k)), max(8, int(h0 * k))
    img = pygame.transform.smoothscale(raw, (sw, sh))
    out = pygame.Surface((sw, sh), pygame.SRCALPHA)
    out.fill(LINE_COLOR + (0,))
    try:
        import numpy as np
        rgb = pygame.surfarray.array3d(img).astype(np.float32)
        alpha = pygame.surfarray.array_alpha(img).astype(np.float32) / 255
        gray = (rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11) * alpha + alpha * 60   # 투명한 곳 경계도 선
        p = np.pad(gray, 1, mode="edge")
        gx = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
        gy = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
        mag = np.hypot(gx, gy)
        lo = np.percentile(mag, 80)
        hi = max(lo + 1, np.percentile(mag, 97))
        a = np.clip((mag - lo) / (hi - lo), 0, 1) * 255
        pa = pygame.surfarray.pixels_alpha(out)
        pa[:] = a.astype(np.uint8)
        del pa
    except ImportError:                                  # numpy 없으면 pygame 기능으로
        bg = pygame.Surface((sw, sh))
        bg.blit(img, (0, 0))
        edge = pygame.transform.laplacian(pygame.transform.grayscale(bg))
        for x in range(sw):
            for y in range(sh):
                v = edge.get_at((x, y)).r
                if v > 24:
                    out.set_at((x, y), LINE_COLOR + (min(255, v * 4),))
    return out


def bold_lines(surf, r):
    """선 그림의 선을 r 픽셀만큼 굵게 (작게 줄여도 선이 또렷하게)"""
    try:
        import numpy as np
    except ImportError:
        return surf
    a = pygame.surfarray.array_alpha(surf)
    p = np.pad(a, r)
    m = a.copy()
    sw, sh = a.shape
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                m = np.maximum(m, p[r + dx:r + dx + sw, r + dy:r + dy + sh])
    out = surf.copy()
    pa = pygame.surfarray.pixels_alpha(out)
    pa[:] = m
    del pa
    return out


def meme_image(name, w, h):
    """케인밈/<name>.png 이 있으면 (w, h)에 맞춘 그림, 없으면 None (주황 선 모드면 선으로 딴 그림)"""
    key = (name, int(w), int(h))
    if key in _images:
        return _images[key]
    img = None
    if name not in _images:
        raw = None
        for ext in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
            path = os.path.join(IMG_DIR, name + ext)
            if os.path.exists(path):
                try:
                    raw = pygame.image.load(path).convert_alpha()
                except Exception:
                    raw = None
                break
        _images[name] = raw
    raw = _images[name]
    if raw is not None and LINE_STYLE and LINE_TRACE:
        tk = ("__trace__", name)
        if tk not in _images:
            _images[tk] = trace_lines(raw)
        raw = _images[tk]
        r = min(8, int(round(0.9 * max(raw.get_size()) / max(1, w, h))))   # 작게 줄일수록 선을 굵게 (안 그러면 흐려서 안 보임)
        if r > 0:
            bk = ("__bold__", name, r)
            if bk not in _images:
                _images[bk] = bold_lines(raw, r)
            raw = _images[bk]
    if raw is not None and w > 2 and h > 2:
        img = pygame.transform.smoothscale(raw, (int(w), int(h)))
    _images[key] = img
    return img


def sheet_image(name, cols, cw, ch, i, w, h, flip=False, keep=None):
    """프레임이 줄줄이 붙은 그림(한 칸 cw x ch, 한 줄에 cols 칸)에서 i번째 칸을 (w, h)로. 그림이 없으면 None
    flip = 좌우 뒤집기, keep = 뒤집어도 그대로 둘 가운데 자리 (글자가 거꾸로 안 되게, 0~1 비율)"""
    key = ("__sheet__", name, i, int(w), int(h), flip)
    if key not in _images:
        meme_image(name, 1, 1)                     # 원본 불러오기
        raw = _images.get(name)
        pic = None
        if raw is not None:
            pic = pygame.transform.smoothscale(raw.subsurface((i % cols * cw, i // cols * ch, cw, ch)), (int(w), int(h)))
            if flip:
                src, pic = pic, pygame.transform.flip(pic, True, False)
                if keep:
                    r = pygame.Rect(int(keep[0] * w), int(keep[1] * h), int(keep[2] * w), int(keep[3] * h))
                    pic.fill((0, 0, 0, 0), r)
                    pic.blit(src, r.topleft, r)
        _images[key] = pic
    return _images[key]


# ───────────────────────── 소리 (효과음) ─────────────────────────
# 소리는 코드로 직접 만들어서 나와. 케인밈 폴더에 같은 이름(또는 한글 이름)의
# .wav / .ogg / .mp3 파일을 넣으면 그 파일로 바뀜. (예: 케인밈/아이고난.wav → 맞았을 때)
SOUND_FILES = {
    "jump": "점프", "hit": "아이고난", "heal": "영양제", "wow": "오옹나이스", "bubble": "보글보글",
    "switch": "변화구", "ye": "예", "chunjat": "춘잣", "dash": "슈슉", "drip": "누수", "splash": "첨벙",
    "tennis": "테니스공", "boom": "코발진", "thud": "쿵", "scatter": "유링게숭", "roach": "바퀴",
    "shriek": "흐악", "speedup": "배속", "gameover": "게임오버", "zap": "레이저",
    "glare": "하지말랬지", "tongue": "혀짤", "train": "열차", "tick": "다운로드", "hack": "해킹", "coin": "코인", "paper": "계약서",
    "chair": "의자자님", "flood": "물차오름", "wave": "파도", "gun": "총", "hammer": "망치", "chicken": "치킨",
    "squish": "뭉탱이", "swat": "아이그냥", "towerlow": "추락탑쿵", "towerhigh": "추락탑딩",
    "sorry": "죄송합니다", "nosorry": "안죄송해", "usuk": "유썩", "mist": "녹즙", "bogoho": "보고호",
}
SOUND_VOLUME = 0.5
RATE = 22050
_sounds = {}
_sound_last = {}
sound_on = True


def _synth(dur, f0, f1=None, wave="square", vol=0.3, attack=0.004, decay=3.0, noise=0.0, vib=0.0):
    """간단한 신디사이저: f0→f1 으로 음 높이가 바뀌는 소리 (샘플 리스트)"""
    f1 = f0 if f1 is None else f1
    n = int(RATE * dur)
    out = []
    ph = 0.0
    for i in range(n):
        t = i / RATE
        k = i / max(1, n - 1)
        f = f0 + (f1 - f0) * k
        if vib:
            f *= 1 + 0.03 * math.sin(t * vib * math.tau)
        ph += f / RATE
        x = ph % 1.0
        if wave == "square":
            v = 1.0 if x < 0.5 else -1.0
        elif wave == "saw":
            v = 2 * x - 1
        elif wave == "tri":
            v = 4 * abs(x - 0.5) - 1
        else:
            v = math.sin(ph * math.tau)
        if noise:
            v = v * (1 - noise) + random.uniform(-1, 1) * noise
        env = min(1.0, t / attack) * (1 - k) ** decay
        out.append(v * env * vol)
    return out


def _mix(*parts):
    """(시작 초, 샘플들) 여러 개를 합치기"""
    n = max(int(st * RATE) + len(sm) for st, sm in parts)
    buf = [0.0] * n
    for st, sm in parts:
        o = int(st * RATE)
        for i, v in enumerate(sm):
            buf[o + i] += v
    return buf


def _make_sounds():
    sy = _synth
    return {
        "jump": sy(0.11, 330, 660, "square", 0.18, decay=1.5),
        "hit": _mix((0, sy(0.32, 420, 110, "square", 0.3, decay=1.2)), (0, sy(0.18, 1, 1, "sine", 0.25, noise=1.0))),
        "heal": _mix((0, sy(0.09, 660, 660, "sine", 0.35)), (0.08, sy(0.16, 990, 990, "sine", 0.35))),
        "wow": _mix(*[(i * 0.07, sy(0.12, f, f, "square", 0.16, decay=2)) for i, f in enumerate((523, 659, 784, 1046))]),
        "bubble": _mix((0, sy(0.07, 260, 900, "sine", 0.4, decay=1.0)), (0.09, sy(0.06, 320, 1000, "sine", 0.3, decay=1.0))),
        "switch": _mix((0, sy(0.28, 900, 80, "saw", 0.3, decay=1.0)), (0.2, sy(0.6, 1, 1, "sine", 0.3, noise=1.0, decay=2.5))),
        "ye": _mix((0, sy(0.2, 330, 300, "saw", 0.22, decay=2.0, vib=8)), (0, sy(0.2, 440, 400, "square", 0.12, decay=2.0)),
                   (0, sy(0.12, 130, 45, "sine", 0.5, decay=1.5)), (0, sy(0.05, 1, 1, "sine", 0.2, noise=1.0))),
        "chunjat": _mix((0, sy(0.22, 1, 1, "sine", 0.3, attack=0.12, decay=1.0, noise=1.0)), (0.12, sy(0.08, 700, 1400, "square", 0.15))),
        "dash": sy(0.16, 1, 1, "sine", 0.25, attack=0.03, decay=1.5, noise=1.0),
        "drip": sy(0.07, 1400, 600, "sine", 0.4, decay=1.0),
        "splash": sy(0.3, 1, 1, "sine", 0.3, decay=2.5, noise=1.0),
        "tennis": _mix((0, sy(0.06, 520, 480, "sine", 0.35, decay=2)), (0, sy(0.015, 1, 1, "sine", 0.3, noise=1.0))),
        "boom": _mix((0, sy(0.5, 1, 1, "sine", 0.4, decay=2.2, noise=1.0)), (0, sy(0.35, 110, 35, "sine", 0.5, decay=1.2))),
        "thud": _mix((0, sy(0.2, 150, 45, "sine", 0.55, decay=1.2)), (0, sy(0.08, 1, 1, "sine", 0.2, noise=1.0))),
        "scatter": _mix(*[(i * 0.045, sy(0.05, 500 + i * 180, 800 + i * 180, "square", 0.28, decay=1.0)) for i in range(5)]),
        "roach": _mix(*[(i * 0.045, sy(0.012, 1, 1, "sine", 0.3, noise=1.0, decay=0.5)) for i in range(7)]),
        "shriek": sy(0.3, 900, 1500, "square", 0.14, decay=1.0, vib=14),
        "speedup": sy(0.4, 250, 1300, "square", 0.16, decay=0.8),
        "gameover": _mix(*[(i * 0.16, sy(0.2, f, f * 0.97, "square", 0.18, decay=1.5)) for i, f in enumerate((523, 392, 330, 262))]),
        "zap": _mix((0, sy(0.14, 1300, 250, "square", 0.14, decay=1.2)), (0, sy(0.1, 1, 1, "sine", 0.12, noise=1.0))),
        "train": _mix((0, sy(0.55, 330, 330, "saw", 0.12, attack=0.03, decay=0.6)), (0, sy(0.55, 415, 415, "saw", 0.1, attack=0.03, decay=0.6))),
        "tick": sy(0.06, 880, 880, "square", 0.12, decay=2.0),
        "hack": _mix(*[(i * 0.045, sy(0.045, f, f * 0.7, "square", 0.13, decay=0.5))
                       for i, f in enumerate((1200, 300, 900, 150, 1500, 600, 200, 1100))]),
        "coin": _mix((0, sy(0.07, 988, 988, "square", 0.13, decay=0.5)), (0.07, sy(0.22, 1319, 1319, "square", 0.13, decay=2.0))),
        "paper": sy(0.18, 1, 1, "sine", 0.18, attack=0.03, decay=1.5, noise=1.0),
        "flood": _mix((0, sy(1.2, 1, 1, "sine", 0.22, attack=0.2, decay=1.2, noise=1.0)), (0, sy(1.2, 70, 50, "sine", 0.4, attack=0.2, decay=1.2))),
        "wave": _mix((0, sy(0.6, 1, 1, "sine", 0.3, attack=0.15, decay=1.6, noise=1.0)), (0.05, sy(0.4, 200, 90, "sine", 0.25, decay=1.5))),
        "gun": _mix((0, sy(0.12, 1, 1, "sine", 0.45, decay=3.0, noise=1.0)), (0, sy(0.15, 160, 50, "sine", 0.5, decay=2.0)),
                    (0.02, sy(0.05, 1800, 700, "square", 0.08, decay=1.5))),
        "hammer": _mix((0, sy(0.18, 1, 1, "sine", 0.2, attack=0.04, decay=1.2, noise=1.0)), (0.02, sy(0.25, 120, 60, "sine", 0.3, decay=1.5))),
        "chicken": _mix(*[(i * 0.03, sy(0.025, 1, 1, "sine", 0.25, noise=1.0, decay=0.4)) for i in range(5)],
                        (0, sy(0.35, 1, 1, "sine", 0.18, attack=0.05, decay=1.5, noise=1.0))),
        "chair": _mix(*[(i * 0.05, sy(0.03, 1, 1, "sine", 0.22, noise=1.0, decay=0.6)) for i in range(6)],
                      (0, sy(0.3, 180, 120, "square", 0.08, decay=1.0))),
        "tongue": sy(0.22, 1, 1, "sine", 0.16, attack=0.02, decay=1.4, noise=1.0),
        "glare": _mix((0, sy(0.45, 220, 900, "saw", 0.13, attack=0.05, decay=0.4, vib=12)), (0, sy(0.45, 110, 450, "square", 0.07, attack=0.05, decay=0.4))),
        # 뭉탱이: 손 빙글빙글 굴리는 소리 (뭉탱뭉탱) / 아이그냥 손 다시 모으는 소리 (휙!)
        "squish": _mix(*[(i * 0.07, sy(0.09, 240 - i * 40, 90 - i * 10, "square", 0.2, decay=1.2, vib=20)) for i in range(3)],
                       (0, sy(0.25, 1, 1, "sine", 0.12, attack=0.02, decay=1.5, noise=1.0))),
        "swat": _mix((0, sy(0.22, 1, 1, "sine", 0.32, attack=0.06, decay=1.0, noise=1.0)), (0.02, sy(0.18, 900, 300, "sine", 0.18, decay=1.0))),
        # 뭉탱이월드 추락탑 박자: 쿵 / 딩
        "towerlow": _mix((0, sy(0.16, 120, 55, "sine", 0.36, decay=1.8)), (0, sy(0.04, 1, 1, "sine", 0.06, decay=2.0, noise=1))),
        "towerhigh": _mix((0, sy(0.2, 784, 784, "sine", 0.12, decay=2.4)), (0, sy(0.12, 1568, 1568, "sine", 0.05, decay=2.6))),
        # 죄송합니다(꾸벅) / 안 죄송해! / 유썩 / 녹즙 푸우 / 보고호~  (실제 소리 파일 넣기 전 임시 소리)
        "sorry": sy(0.3, 300, 150, "tri", 0.4, decay=1.0),
        "nosorry": _mix((0, sy(0.1, 300, 420, "square", 0.2, decay=0.6)), (0.1, sy(0.22, 560, 480, "square", 0.22, decay=1.0))),
        "usuk": _mix((0, sy(0.16, 180, 90, "saw", 0.28, decay=1.0)), (0, sy(0.08, 1, 1, "sine", 0.25, noise=1.0))),
        "mist": sy(0.4, 1, 1, "sine", 0.34, attack=0.02, decay=1.3, noise=1.0),
        "bogoho": sy(0.55, 420, 880, "tri", 0.34, attack=0.04, decay=0.6, vib=9),
    }


def init_sounds():
    """믹서가 켜져 있으면 효과음 준비 (파일 있으면 파일, 없으면 만든 소리)"""
    global _sounds
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(RATE, -16, 1, 512)
        freq, size, ch = pygame.mixer.get_init()
    except Exception:
        _sounds = {}
        return
    made = None
    for key, kor in SOUND_FILES.items():
        snd = None
        for name in (key, kor):
            for ext in (".wav", ".ogg", ".mp3"):
                path = os.path.join(IMG_DIR, name + ext)
                if snd is None and os.path.exists(path):
                    try:
                        snd = pygame.mixer.Sound(path)
                    except Exception:
                        snd = None
        if snd is None:
            if made is None:
                made = _make_sounds()
            samples = made[key]
            k = freq / RATE
            if abs(k - 1) > 0.01:          # 믹서 주파수에 맞춰 다시 샘플링
                samples = [samples[min(len(samples) - 1, int(i / k))] for i in range(int(len(samples) * k))]
            data = array("h", (int(clamp(v, -1, 1) * 32000) for v in samples))
            if ch == 2:
                st = array("h", [0]) * (len(data) * 2)
                st[0::2] = data
                st[1::2] = data
                data = st
            try:
                snd = pygame.mixer.Sound(buffer=data.tobytes())
            except Exception:
                snd = None
        if snd is not None:
            snd.set_volume(SOUND_VOLUME)
            _sounds[key] = snd


def play_sound(name):
    if not sound_on or name not in _sounds:
        return
    now = pygame.time.get_ticks()
    if now - _sound_last.get(name, -999) < 45:     # 같은 소리 너무 겹치지 않게
        return
    _sound_last[name] = now
    try:
        _sounds[name].play()
    except Exception:
        pass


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

    @keep_colors                         # 빨간 경고는 원래 색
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

    def __init__(self, x, y, vx, vy, r, label="", img=None, gravity=0.0, bounce=False, life=20.0,
                 color=None, snd=None, person=False, kind=None):
        self.x, self.y, self.vx, self.vy, self.r = x, y, vx, vy, r
        self.label, self.img = label, img
        self.color, self.snd, self.person = color, snd, person
        self.kind = kind                    # "coin" / "clover" / "paper" 이면 모양이 바뀜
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
            if self.y + self.r > FLOOR_Y and self.vy > 0 and g.floor_at(self.x):
                self.y = FLOOR_Y - self.r
                self.vy = -abs(self.vy) * 0.98
                if self.snd:
                    g.sfx(self.snd)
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
            if not self.color:
                pygame.draw.circle(s, PINK, (x, y), r, 3)
        elif self.kind == "coin":           # 비트코인
            pygame.draw.circle(s, (120, 80, 0), (x, y), r + 3)
            pygame.draw.circle(s, (255, 200, 40), (x, y), r)
            pygame.draw.circle(s, (255, 235, 130), (x, y), max(2, r - 5), 2)
            t = text_outline("B", max(12, int(r * 1.25)), (190, 120, 0), outline=(255, 240, 170), width=1)
            s.blit(t, (x - t.get_width() // 2, y - t.get_height() // 2))
            for dx in (-2, 3):
                pygame.draw.line(s, (190, 120, 0), (x + dx, y - r * 0.8), (x + dx, y - r * 0.45), 2)
                pygame.draw.line(s, (190, 120, 0), (x + dx, y + r * 0.45), (x + dx, y + r * 0.8), 2)
        elif self.kind == "clover":         # 네잎클로버
            d, lr = r * 0.48, int(r * 0.58)
            pygame.draw.line(s, (40, 120, 50), (x, y), (x + r * 0.5, y + r * 1.1), 3)
            leaves = ((-1, 0), (1, 0), (0, -1), (0, 1))
            for ax, ay in leaves:
                pygame.draw.circle(s, (15, 50, 20), (int(x + ax * d), int(y + ay * d)), lr + 2)
            for ax, ay in leaves:
                pygame.draw.circle(s, (60, 200, 90), (int(x + ax * d), int(y + ay * d)), lr)
            pygame.draw.circle(s, (150, 255, 160), (x, y), max(2, r // 6))
        elif self.kind == "paper":          # 계약서 조각
            pr = pygame.Rect(0, 0, r * 2, int(r * 2.4))
            pr.center = (x, y)
            pygame.draw.rect(s, (30, 25, 40), pr.inflate(4, 4))
            pygame.draw.rect(s, (250, 248, 240), pr)
            for i in range(3):
                yy = pr.y + 5 + i * (pr.h - 8) // 3
                pygame.draw.line(s, (170, 170, 180), (pr.x + 3, yy), (pr.right - 4, yy), 1)
        elif self.color:                    # 테니스공
            pygame.draw.circle(s, (20, 15, 10), (x, y), r + 3)
            pygame.draw.circle(s, self.color, (x, y), r)
            rot = self.age * (3 if self.vx >= 0 else -3)
            c, sn = math.cos(rot), math.sin(rot)
            for sgn in (-1, 1):             # 테니스공 하얀 곡선 2개
                cx0 = sgn * r * 1.45
                pts = []
                for i in range(41):
                    a = math.tau * i / 40 - math.pi + (math.pi if sgn > 0 else 0)
                    px, py = cx0 + math.cos(a) * r * 1.05, math.sin(a) * r * 1.05
                    if px * px + py * py < (r - 3) ** 2:
                        pts.append((x + px * c - py * sn, y + px * sn + py * c))
                if len(pts) > 1:
                    pygame.draw.lines(s, (255, 255, 255), False, pts, 3)
        elif self.person:                   # 흩어지는 뭉탱이 사람
            draw_person(s, x, y + r, r * 2.4, PINK_LIGHT, self.age, True, 1 if self.vx >= 0 else -1)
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
            g.sfx("zap")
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
            surf.fill(tuple((line_color(PINK) or PINK)[:3]) + (110,))
            s.blit(surf, glow.topleft)
            pygame.draw.rect(s, PINK, r)
            core = r.inflate(-int(r.w * 0.6) if r.h > r.w else 0, -int(r.h * 0.6) if r.w >= r.h else 0)
            pygame.draw.rect(s, (255, 255, 255), core)
        else:
            a = int(255 * max(0.0, 1 - (self.t - self.warn - self.active) / 0.2))
            surf = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            surf.fill(tuple((line_color(PINK_LIGHT) or PINK_LIGHT)[:3]) + (a // 2,))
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
                g.sfx("thud")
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
            g.sfx("boom")
            g.shake = max(g.shake, 0.35)

    def draw(self, g, s):
        k = 1 + 0.15 * math.sin(self.age * 20)
        rr = int(self.r * k)
        pygame.draw.circle(s, (255, 42, 109), (int(self.x), int(self.y)), int(self.r * 2.2 * min(1, self.fuse)) + rr, 2)
        x, y = int(self.x), int(self.y)
        pic = meme_image("bomb", rr * 2, rr * 2)
        if pic is not None:
            s.blit(pic, (x - rr, y - rr))
            return
        hot = int(self.age * 10) % 2
        pygame.draw.circle(s, (20, 8, 14), (x, y), rr + 3)
        pygame.draw.circle(s, (255, 70, 70) if hot else PINK, (x, y), rr)
        # 버럭한 얼굴 (코발진)
        e = rr * 0.38
        for sx in (-1, 1):
            pygame.draw.line(s, (25, 5, 10), (x + sx * e * 1.5, y - e * 1.15), (x + sx * e * 0.35, y - e * 0.6), max(2, rr // 9))
            pygame.draw.circle(s, (255, 255, 255), (int(x + sx * e), int(y - e * 0.2)), max(2, rr // 7))
        pygame.draw.circle(s, (255, 190, 170), (x, int(y + e * 0.45)), max(3, int(rr * 0.24)))
        pygame.draw.arc(s, (25, 5, 10), (x - e, y + e * 0.9, e * 2, e), 0.2, math.pi - 0.2, max(2, rr // 10))
        if self.label:
            t = text_outline(self.label, max(14, rr // 2 + 6), (255, 255, 255))
            s.blit(t, (x - t.get_width() // 2, y - rr - t.get_height() + 2))


class Later(Hazard):
    """잠깐 뒤에 장애물을 만들어 줌 (안 아픔)"""
    harmful = False

    def __init__(self, t, make, snd=None):
        self.t, self.make, self.snd = t, make, snd

    def update(self, g, dt):
        self.t -= dt
        if self.t <= 0:
            self.dead = True
            g.add(self.make())
            if self.snd:
                g.sfx(self.snd)


class Bubble(Hazard):
    """보글보글 비눗방울: 바닥에서 흔들흔들 올라감"""

    def __init__(self, x, y, r, vy):
        self.x0, self.x, self.y, self.r, self.vy = x, x, y, r, vy
        self.age = 0.0
        self.ph = random.uniform(0, math.tau)

    def pop(self, g):
        self.dead = True
        g.burst(self.x, self.y, (170, 225, 255), 10)

    def update(self, g, dt):
        self.age += dt
        self.y += self.vy * dt
        self.x = self.x0 + math.sin(self.age * 4 + self.ph) * 22
        if self.y < -self.r - 10:
            self.dead = True

    def draw(self, g, s):
        x, y, r = int(self.x), int(self.y), int(self.r)
        pic = meme_image("bubble", r * 2, r * 2)
        if pic is not None:
            s.blit(pic, (x - r, y - r))
            return
        surf = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        c = r + 2
        pygame.draw.circle(surf, (120, 200, 255, 70), (c, c), r)
        pygame.draw.circle(surf, (190, 235, 255, 230), (c, c), r, 3)
        pygame.draw.ellipse(surf, (255, 255, 255, 220), (c - r * 0.55, c - r * 0.6, r * 0.5, r * 0.32))
        pygame.draw.circle(surf, (255, 255, 255, 160), (int(c + r * 0.45), int(c + r * 0.4)), max(2, r // 8))
        s.blit(surf, (x - c, y - c))

    def hit(self, rect):
        return circle_rect_hit(self.x, self.y, self.r * 0.85, rect)


def draw_person(s, x, foot_y, h, color, age=0.0, moving=False, face=1, flash=False):
    """작은 사람 모양 (춘잣맨 / 뭉탱이 사람들)"""
    head = h * 0.3
    body_top = foot_y - h + head
    leg = h * 0.32
    col = (255, 255, 255) if flash else color
    swing = math.sin(age * 22) * h * 0.14 if moving else 0
    for sx in (-1, 1):
        pygame.draw.line(s, (15, 10, 25), (x + sx * h * 0.08, foot_y - leg), (x + sx * h * 0.08 + sx * swing, foot_y), max(3, int(h * 0.11)))
    body = pygame.Rect(0, 0, int(h * 0.42), int(h - head - leg + 4))
    body.midtop = (int(x), int(body_top))
    pygame.draw.rect(s, (15, 10, 25), body.inflate(4, 4), border_radius=6)
    pygame.draw.rect(s, col, body, border_radius=5)
    hx, hy, hr = int(x), int(foot_y - h + head / 2), int(head / 2 + 1)
    pygame.draw.circle(s, (15, 10, 25), (hx, hy), hr + 2)
    pygame.draw.circle(s, (255, 222, 200), (hx, hy), hr)
    ex = hx + face * hr * 0.35
    pygame.draw.circle(s, (20, 20, 30), (int(ex), hy - 1), max(1, hr // 5))
    pygame.draw.circle(s, (20, 20, 30), (int(ex - face * hr * 0.55), hy - 1), max(1, hr // 5))


class Chaser(Hazard):
    """춘잣맨: 화면 끝에서 "춘잣!" (반짝) → 퀵무브로 정류장 사람들 사이를 휙 새치기하며 지나감 (점프로 넘기)"""

    def __init__(self, side, tell=0.45, speed=950):
        self.w, self.h = 40, 62
        self.dir = -side
        self.x = 26 if side < 0 else W - 26
        self.y = FLOOR_Y
        self.vx = 0.0
        self.speed = speed
        self.state, self.t = "tell", tell
        self.age = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), self.w, self.h)

    @property
    def harmful(self):
        return self.state == "dash"

    def update(self, g, dt):
        self.age += dt
        if self.state == "tell":
            self.t -= dt
            if self.t <= 0:
                self.state, self.vx = "dash", self.dir * self.speed
                g.sfx("dash")
        else:
            self.x += self.vx * dt
            if self.x < -80 or self.x > W + 80:
                self.dead = True

    def draw(self, g, s):
        r = self.rect
        if self.state == "tell":
            surf = pygame.Surface((r.w + 30, r.h + 30), pygame.SRCALPHA)
            pygame.draw.ellipse(surf, (255, 230, 90, 90), surf.get_rect())
            s.blit(surf, (r.x - 15, r.y - 15))
        pic = meme_image("charge", r.w, r.h)
        if pic is not None:
            s.blit(pygame.transform.flip(pic, self.dir < 0, False), r.topleft)
        else:
            draw_person(s, self.x, self.y, self.h, PINK, self.age, self.state == "dash", self.dir,
                        flash=self.state == "tell" and int(self.age * 16) % 2 == 0)
        if self.state == "dash":
            for i in range(3):
                yy = r.y + 14 + i * 16
                pygame.draw.line(s, (255, 200, 225), (r.centerx - self.dir * (30 + i * 8), yy), (r.centerx - self.dir * (60 + i * 14), yy), 2)

    def hit(self, rect):
        return self.state == "dash" and self.rect.inflate(-10, -6).colliderect(rect)

    def leave(self):
        if self.state == "tell":
            self.dead = True


class Crowd(Hazard):
    """동인천역 앞 버스 정류장: 줄 안 서고 뭉탱이로 서 있는 사람들 (안 아픔, 배경)"""
    harmful = False

    def __init__(self):
        self.people = [(W * 0.3 + i * 62 + random.uniform(-12, 12), random.uniform(44, 56)) for i in range(7)]
        self.age = 0.0
        self.k = 0.0                 # 나타나기/사라지기
        self.leaving = False

    def leave(self):
        self.leaving = True

    def update(self, g, dt):
        self.age += dt
        self.k = clamp(self.k + (-dt if self.leaving else dt) * 3, 0, 1)
        if self.leaving and self.k <= 0:
            self.dead = True

    def draw(self, g, s):
        if self.k <= 0:
            return
        sx = int(W * 0.3 - 70)                                   # 정류장 표지판
        pygame.draw.line(s, PLATFORM_COLOR, (sx, FLOOR_Y), (sx, FLOOR_Y - 110), 3)
        pygame.draw.rect(s, PLATFORM_COLOR, (sx - 22, FLOOR_Y - 140, 44, 30), 2, border_radius=6)
        draw_label(s, "버스", pygame.Rect(sx - 22, FLOOR_Y - 140, 44, 30))
        for x, h in self.people:
            draw_person(s, x, FLOOR_Y, h * self.k, PLATFORM_COLOR, self.age, False, 1)


class Drop(Hazard):
    """누수 물방울: 발판에 떨어지면 그 발판이 무너짐"""

    def __init__(self, x, target=None, vy=760):
        self.x, self.y, self.vy = x, -24.0, vy
        self.target = target
        self.age = 0.0

    def update(self, g, dt):
        self.age += dt
        self.y += self.vy * dt
        t = self.target
        if t is not None and not t.gone and t.rect.left - 4 <= self.x <= t.rect.right + 4 and self.y >= t.rect.top - 8:
            self.dead = True
            g.burst(self.x, t.rect.top, (90, 170, 255), 14)
            g.sfx("splash")
            if t.blink <= 0:
                t.blink = 0.75
            return
        if self.y > H + 40:
            self.dead = True

    def draw(self, g, s):
        x, y = int(self.x), int(self.y)
        pic = meme_image("drop", 28, 40)
        if pic is not None:
            s.blit(pic, (x - 14, y - 26))
            return
        pygame.draw.polygon(s, (15, 10, 25), [(x, y - 30), (x - 15, y - 1), (x + 15, y - 1)])
        pygame.draw.circle(s, (15, 10, 25), (x, y), 15)
        pygame.draw.polygon(s, (90, 170, 255), [(x, y - 26), (x - 12, y - 1), (x + 12, y - 1)])
        pygame.draw.circle(s, (90, 170, 255), (x, y), 12)
        pygame.draw.circle(s, (220, 240, 255), (x - 4, y - 3), 3)

    def hit(self, rect):
        return circle_rect_hit(self.x, self.y - 6, 12, rect)


def draw_hand(s, x, y, size, kind, flip=False):
    """그림 없을 때 손 그리기 (side = 손바닥이 옆을 보는 손 / open = 쫙 편 손). flip 이면 왼쪽을 가리킴"""
    d = -1 if flip else 1
    skin = (255, 205, 70)
    if kind == "side":                           # 손가락이 d 쪽을 가리키는 옆 손
        palm = pygame.Rect(0, 0, int(size * 0.5), int(size * 0.62))
        palm.center = (int(x - d * size * 0.18), int(y))
        pygame.draw.rect(s, skin, palm, border_radius=int(size * 0.2))
        fw = max(4, int(size * 0.13))
        for i in range(4):
            fy = y - size * 0.2 + i * size * 0.135
            ln = size * (0.42 if i in (1, 2) else 0.36)
            x0 = x - d * size * 0.05
            pygame.draw.line(s, skin, (x0, fy), (x0 + d * ln, fy), fw)
            pygame.draw.circle(s, skin, (int(x0 + d * ln), int(fy)), fw // 2)
        pygame.draw.line(s, skin, (x - d * size * 0.15, y - size * 0.25), (x + d * size * 0.12, y - size * 0.45), fw)   # 엄지
        return
    palm = (x, y + size * 0.18)
    pygame.draw.circle(s, skin, (int(palm[0]), int(palm[1])), int(size * 0.3))
    for ang, ln in ((0.5, 0.42), (0.17, 0.5), (-0.12, 0.52), (-0.42, 0.46), (-1.2, 0.34)):   # 손가락 4개 + 엄지
        a = -math.pi / 2 + ang * d
        x0, y0 = palm[0] + math.cos(a) * size * 0.15, palm[1] + math.sin(a) * size * 0.15
        x1, y1 = palm[0] + math.cos(a) * size * (0.15 + ln), palm[1] + math.sin(a) * size * (0.15 + ln)
        pygame.draw.line(s, skin, (x0, y0), (x1, y1), max(4, int(size * 0.13)))
        pygame.draw.circle(s, skin, (int(x1), int(y1)), max(2, int(size * 0.065)))


class MungHand(Hazard):
    """뭉탱이 손 (무빙맨에서 케인이 '뭉탱이' 할 때 그 손!)
    side = 손바닥 마주 보고 빙글빙글 굴리는 손, open = 유링게숭 할 때 양옆에서 쫙 편 손
    left = 왼쪽 손(오른쪽을 가리킴) / 오른쪽 손(왼쪽을 가리킴)
    그림: 케인밈/mung_side_l.png, mung_side_r.png, mung_hand.png (없으면 직접 그림)"""

    def __init__(self, x, y, left, size=100):
        self.x, self.y, self.left, self.size = x, y, left, size
        self.kind = "side"
        self.mode = "rest"               # rest 가만히 / line 목표까지 일정한 속도로 / roll 빙글빙글
        self.sx = self.sy = self.ex = self.ey = 0.0
        self.t = self.dur = 0.0
        self.cx, self.cy, self.tcx, self.tcy = x, y, x, y      # 빙글빙글 가운데 (스르륵 따라감)
        self.spin = 0.0
        self.wiggle = False
        self.fade = -1.0                 # 0 이상이면 사라지는 중 ("아이"에서 뚝 끊김)
        self.age = 0.0

    @property
    def rect(self):
        w, h = self.size, self.size * 0.82
        return pygame.Rect(int(self.x - w / 2), int(self.y - h / 2), int(w), int(h))

    @property
    def harmful(self):
        return self.fade < 0

    def move_to(self, x, y, dur):
        self.mode, self.sx, self.sy, self.ex, self.ey = "line", self.x, self.y, x, y
        self.t, self.dur = 0.0, max(0.01, dur)

    def roll(self, cx, cy, snap=False):
        if self.mode != "roll" or snap:
            self.cx, self.cy = (cx, cy) if snap else (self.x, self.y)
        self.mode, self.tcx, self.tcy = "roll", cx, cy

    def vanish(self):
        self.fade = 0.0

    def update(self, g, dt):
        self.age += dt
        if self.fade >= 0:
            self.fade += dt
            if self.fade > 0.25:
                self.dead = True
            return
        if self.mode == "line":
            self.t += dt
            k = min(1.0, self.t / self.dur)
            self.x = self.sx + (self.ex - self.sx) * k
            self.y = self.sy + (self.ey - self.sy) * k
            if k >= 1:
                self.mode = "rest"
        elif self.mode == "roll":       # 손바닥 마주 보고 서로 빙글빙글 (두 손이 반대편에서 돔)
            k = min(1.0, dt * 14)
            self.cx += (self.tcx - self.cx) * k
            self.cy += (self.tcy - self.cy) * k
            self.spin += dt * 11
            a = self.spin + (0 if self.left else math.pi)
            side = -1 if self.left else 1
            self.x = self.cx + side * self.size * 0.3 + math.cos(a) * self.size * 0.22
            self.y = self.cy + math.sin(a) * self.size * 0.35

    def draw(self, g, s):
        r = self.rect
        name = "mung_hand" if self.kind == "open" else ("mung_side_l" if self.left else "mung_side_r")
        flip = self.kind == "open" and self.left
        ang = math.sin(self.age * 26) * 14 if self.wiggle else 0.0
        pic = meme_image(name, r.w, r.h if self.kind == "side" else r.w)
        if pic is not None:
            if flip:
                key = ("__flip__", name, pic.get_width(), pic.get_height())
                if key not in _images:
                    _images[key] = pygame.transform.flip(pic, True, False)
                pic = _images[key]
            if ang:
                pic = pygame.transform.rotate(pic, ang * (-1 if self.left else 1))
            if self.fade >= 0:
                pic = pic.copy()
                pic.set_alpha(int(255 * max(0.0, 1 - self.fade / 0.25)))
            s.blit(pic, (int(self.x - pic.get_width() / 2), int(self.y - pic.get_height() / 2)))
        elif self.fade < 0 or int(self.fade * 30) % 2:
            ox = math.sin(self.age * 26) * 5 if self.wiggle else 0
            draw_hand(s, self.x + ox, self.y, self.size, self.kind, flip=not self.left if self.kind == "side" else self.left)

    def hit(self, rect):
        return self.harmful and self.rect.inflate(-self.size * 0.22, -self.size * 0.2).colliderect(rect)


class Roach(Hazard):
    """바퀴벌레: 바닥을 막 기어다니다가 갑자기 방향을 홱 바꿈"""

    def __init__(self, x, y, d, fall=False):
        self.x, self.y, self.dir = x, y, d
        self.fall = fall
        self.vy = 0.0
        self.speed = random.uniform(270, 330)
        self.turn = random.uniform(0.6, 1.3)
        self.pause = 0.0
        self.leaving = False
        self.age = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 21), int(self.y - 20), 42, 20)

    def leave(self):
        self.leaving = True
        self.pause = 0.0
        self.dir = -1 if self.x < W / 2 else 1

    def update(self, g, dt):
        self.age += dt
        if self.fall:
            self.vy += 2400 * dt
            self.y += self.vy * dt
            if self.y >= FLOOR_Y:
                self.y, self.fall = FLOOR_Y, False
                g.sfx("roach")
            return
        if self.pause > 0:
            self.pause -= dt
            if self.pause <= 0:
                self.dir = -self.dir
            return
        self.x += self.dir * self.speed * dt
        if self.leaving:
            if self.x < -60 or self.x > W + 60:
                self.dead = True
            return
        self.turn -= dt
        if self.turn <= 0 or (self.x < 30 and self.dir < 0) or (self.x > W - 30 and self.dir > 0):
            self.turn = random.uniform(0.6, 1.4)
            self.pause = 0.2                     # 멈칫 → 반대로
            g.sfx("roach")

    def draw(self, g, s):
        x, y, d = self.x, self.y, self.dir
        pic = meme_image("roach", 46, 26)
        if pic is not None:
            s.blit(pygame.transform.flip(pic, d < 0, False), (int(x - 23), int(y - 26)))
            return
        jit = math.sin(self.age * 40) * 2 if self.pause > 0 else 0
        x += jit
        for i in range(3):                       # 다리
            lx = x - 10 + i * 10
            k = math.sin(self.age * 30 + i * 2) * 4
            pygame.draw.line(s, (60, 30, 10), (lx, y - 9), (lx - 6 + k, y), 2)
            pygame.draw.line(s, (60, 30, 10), (lx, y - 9), (lx + 6 - k, y - 1), 2)
        body = pygame.Rect(0, 0, 38, 16)
        body.center = (int(x), int(y - 11))
        pygame.draw.ellipse(s, (20, 10, 5), body.inflate(4, 4))
        pygame.draw.ellipse(s, (125, 65, 25), body)
        pygame.draw.line(s, (70, 35, 10), (body.centerx, body.top + 2), (body.centerx, body.bottom - 2), 2)
        pygame.draw.ellipse(s, (200, 140, 90), (body.x + 8, body.y + 3, 10, 4))
        hx = x + d * 20
        pygame.draw.circle(s, (60, 30, 10), (int(hx), int(y - 11)), 6)
        wv = math.sin(self.age * 12) * 5
        pygame.draw.line(s, (60, 30, 10), (hx, y - 14), (hx + d * 16, y - 26 + wv), 2)
        pygame.draw.line(s, (60, 30, 10), (hx, y - 12), (hx + d * 18, y - 20 - wv), 2)

    def hit(self, rect):
        return self.rect.inflate(-6, -4).colliderect(rect)


def thick_line(s, color, p0, p1, w):
    """두꺼운 선 (기울어진 레이저용)"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    pygame.draw.polygon(s, color, [(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny),
                                   (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)])


class Tongue(Box):
    """밈 3: 혀 짤 (케인 혀를 길~게 늘인 짤). 카페 댓글 도배처럼 위에서 아래로 스크롤돼서 내려옴"""

    def __init__(self, x, vy, h=300):
        super().__init__(x, -h / 2, 64, h, vy=vy, img="tongue", shatter=False)

    def update(self, g, dt):
        super().update(g, dt)
        if self.y - self.h / 2 > FLOOR_Y:
            self.dead = True

    def draw(self, g, s):
        r = self.rect
        pic = meme_image("tongue", r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
            return
        pygame.draw.rect(s, PINK, r, 3, border_radius=6)                     # 짤 테두리
        face = pygame.Rect(r.x + 8, r.y + 8, r.w - 16, r.w - 16)             # 위쪽 얼굴
        pygame.draw.ellipse(s, PINK_LIGHT, face, 3)
        for sx in (-1, 1):
            pygame.draw.circle(s, PINK_LIGHT, (face.centerx + sx * 10, face.centery - 4), 3)
        tw = 22                                                             # 아래로 쭉 늘어난 혀
        tongue = pygame.Rect(r.centerx - tw // 2, face.centery + 8, tw, r.bottom - 10 - face.centery - 8)
        pygame.draw.rect(s, (255, 110, 140), tongue, border_radius=tw // 2)
        pygame.draw.line(s, (200, 60, 100), (r.centerx, tongue.top + 8), (r.centerx, tongue.bottom - 12), 2)

    def hit(self, rect):
        return self.rect.inflate(-14, -10).colliderect(rect)


class Glare(Hazard):
    """밈 3: 화난 얼굴 '너 내가 이런 거 하지 말라고 했지?!' (얼굴은 안 아픔). charge 동안 부들부들 → 버럭"""
    harmful = False

    def __init__(self, x, y, r=56):
        self.x, self.y, self.r = x, -r - 20.0, r
        self.tx, self.ty = x, y
        self.charge = 0.0          # 버럭 직전 (부들부들, 빨개짐)
        self.leaving = False
        self.age = 0.0

    def move_to(self, x):
        self.tx = x

    def leave(self):
        self.leaving = True
        self.ty = -self.r * 3

    def update(self, g, dt):
        self.age += dt
        self.charge = max(0.0, self.charge - dt)
        k = min(1.0, dt * 7)
        self.x += (self.tx - self.x) * k
        self.y += (self.ty - self.y) * k
        if self.leaving and self.y < -self.r * 2:
            self.dead = True

    def draw(self, g, s):
        r = self.r
        x = self.x + (math.sin(self.age * 50) * 3 if self.charge > 0 else 0)
        y = self.y
        hot = self.charge > 0 and int(self.age * 14) % 2 == 0
        pic = meme_image("laser", r * 2, r * 2)
        if pic is not None:
            s.blit(pic, (int(x - r), int(y - r)))
            return
        dark = (25, 5, 12)
        pygame.draw.circle(s, dark, (int(x), int(y)), r + 4)
        pygame.draw.circle(s, (255, 70, 70) if hot else PINK_LIGHT, (int(x), int(y)), r)
        e = r * 0.38
        for sx in (-1, 1):                     # 버럭 눈썹
            thick_line(s, dark, (x + sx * e * 1.55, y - r * 0.55), (x + sx * e * 0.3, y - r * 0.3), max(4, r // 7))
            pygame.draw.circle(s, (255, 255, 255), (int(x + sx * e), int(y - r * 0.1)), int(r * 0.17))
            pygame.draw.circle(s, dark, (int(x + sx * e), int(y - r * 0.08)), int(r * 0.08))
        mouth = pygame.Rect(0, 0, int(r * 0.8), int(r * 0.48))   # 소리 지르는 입
        mouth.center = (int(x), int(y + r * 0.45))
        pygame.draw.ellipse(s, (60, 8, 20), mouth)
        pygame.draw.ellipse(s, dark, mouth, 3)


class Train(Hazard):
    """열차: 바닥을 길게 지나감 (발판 위로 피하기)"""

    def __init__(self, side, length, speed, h=72):
        self.dir = -side
        self.w, self.h, self.speed = length, h, speed
        self.x = -length / 2 - 20 if side < 0 else W + length / 2 + 20     # 가운데
        self.age = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), FLOOR_Y - self.h, int(self.w), self.h)

    def update(self, g, dt):
        self.age += dt
        self.x += self.dir * self.speed * dt
        if (self.dir > 0 and self.x - self.w / 2 > W + 40) or (self.dir < 0 and self.x + self.w / 2 < -40):
            self.dead = True

    def draw(self, g, s):
        r = self.rect
        n = max(1, round(self.w / 180))
        cw = self.w / n
        for i in range(n):
            cr = pygame.Rect(int(r.x + i * cw + 3), r.y, int(cw - 6), r.h - 10)
            pygame.draw.rect(s, (20, 12, 30), cr.inflate(4, 4), border_radius=10)
            pygame.draw.rect(s, (235, 235, 245), cr, border_radius=8)
            pygame.draw.rect(s, PINK, (cr.x, int(cr.y + cr.h * 0.62), cr.w, 8))
            for wx in range(cr.x + 14, cr.right - 30, 34):
                pygame.draw.rect(s, (90, 150, 220), (wx, cr.y + 10, 24, 20), border_radius=3)
            for wx in (cr.x + 24, cr.right - 24):
                pygame.draw.circle(s, (20, 12, 30), (wx, FLOOR_Y - 9), 9)
                pygame.draw.circle(s, (150, 150, 165), (wx, FLOOR_Y - 9), 4)
        hx = r.right - 10 if self.dir > 0 else r.x + 10          # 앞쪽 불빛
        pygame.draw.circle(s, (255, 235, 120), (hx, int(r.y + r.h * 0.42)), 7)

    def hit(self, rect):
        return self.rect.inflate(-10, -8).colliderect(rect)


class Runner(Hazard):
    """열차 놓친 승객: 열차 쫓아서 막 뜀 (점프로 넘기)"""

    def __init__(self, side, speed, h=50):
        self.dir = -side
        self.speed, self.h, self.w = speed, h, 30
        self.x = -30 if side < 0 else W + 30
        self.y = FLOOR_Y
        self.age = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), self.w, self.h)

    def update(self, g, dt):
        self.age += dt
        self.x += self.dir * self.speed * dt
        if (self.dir > 0 and self.x > W + 60) or (self.dir < 0 and self.x < -60):
            self.dead = True

    def draw(self, g, s):
        draw_person(s, self.x, self.y, self.h, (120, 200, 255), self.age, True, self.dir)
        for i in range(2):                                   # 땀
            pygame.draw.circle(s, (150, 210, 255), (int(self.x - self.dir * (14 + i * 7)), int(self.y - self.h + 4 + i * 6)), 3)

    def hit(self, rect):
        return self.rect.inflate(-8, -6).colliderect(rect)


class Progress(Hazard):
    """치트 다운로드 진행 막대 (안 아픔)"""
    harmful = False

    def __init__(self, dur):
        self.dur, self.t = dur, 0.0

    def update(self, g, dt):
        self.t += dt
        if self.t >= self.dur + 0.4:
            self.dead = True

    def draw(self, g, s):
        k = min(1.0, self.t / self.dur)
        r = pygame.Rect(0, 0, 420, 24)
        r.center = (W // 2, 200)
        pygame.draw.rect(s, (20, 12, 30), r.inflate(8, 8), border_radius=8)
        pygame.draw.rect(s, (60, 45, 90), r, border_radius=6)
        if k > 0:
            pygame.draw.rect(s, (90, 230, 120) if k < 1 else (255, 60, 60), (r.x, r.y, int(r.w * k), r.h), border_radius=6)
        txt = f"클로버핏 치트 다운로드 중... {int(k * 100)}%" if k < 1 else "다운로드 완료...?"
        t = text_outline(txt, 20, (255, 255, 255))
        s.blit(t, (W // 2 - t.get_width() // 2, r.y - 30))


class GlitchBox(Beam):
    """해킹 지지직 블록: 빨간 표시 → 깨진 화면 조각 (아픔)"""

    def draw(self, g, s):
        r = self.rect
        if self.t < self.warn:
            Warn.draw(_FakeWarn(r, self.warn - self.t, self.warn), g, s)
            return
        if not self.firing:
            return
        pygame.draw.rect(s, (10, 8, 20), r)
        cols = ((0, 255, 200), (255, 0, 140), (255, 255, 255), (90, 60, 200))
        for yy in range(r.y, r.bottom, 10):
            for xx in range(r.x, r.right, 10):
                if random.random() < 0.55:
                    pygame.draw.rect(s, random.choice(cols), (xx, yy, min(10, r.right - xx), min(10, r.bottom - yy)))
        pygame.draw.rect(s, (255, 0, 140), r, 3)


class Hopper(Hazard):
    """한탕이: 통통 뛰어서 내 자리에 쿵 (착지할 곳은 빨간 표시)"""

    def __init__(self, side):
        self.w = self.h = 64
        self.x = -50 if side < 0 else W + 50
        self.y = FLOOR_Y                     # 발 위치
        self.hop = None                      # [시작 x, 도착 x, 지난 시간, 걸리는 시간]
        self.leaving = False
        self.face = -side
        self.age = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), self.w, self.h)

    def hop_to(self, x1, dur=0.75):
        self.hop = [self.x, x1, 0.0, dur]
        self.face = 1 if x1 > self.x else -1

    def leave(self):
        self.leaving = True
        self.hop_to(-80 if self.x < W / 2 else W + 80, 0.8)

    def update(self, g, dt):
        self.age += dt
        if not self.hop:
            return
        x0, x1, t, d = self.hop
        t += dt
        self.hop[2] = t
        k = min(1.0, t / d)
        self.x = x0 + (x1 - x0) * k
        self.y = FLOOR_Y - math.sin(k * math.pi) * 230
        if k >= 1:
            self.hop = None
            self.y = FLOOR_Y
            if self.leaving:
                self.dead = True
            else:
                g.shake = max(g.shake, 0.4)
                g.burst(self.x, FLOOR_Y - 4, PINK, 14)
                g.sfx("thud")

    def draw(self, g, s):
        r = self.rect
        pic = meme_image("hantang", r.w, r.h)
        if pic is not None:
            s.blit(pygame.transform.flip(pic, self.face < 0, False), r.topleft)
        else:
            dark = (30, 15, 25)
            cx, cy, hr = r.centerx, r.y + 34, 30
            for sx in (-1, 1):                                   # 발
                pygame.draw.ellipse(s, dark, (cx + sx * 14 - 9, r.bottom - 10, 18, 10))
            pygame.draw.circle(s, dark, (cx, cy), hr + 3)
            pygame.draw.circle(s, (255, 236, 215), (cx, cy), hr)
            ex = cx + self.face * 6
            for sx in (-1, 1):
                pygame.draw.circle(s, dark, (ex + sx * 10, cy - 4), 4)
                pygame.draw.ellipse(s, (255, 150, 170), (ex + sx * 15 - 6, cy + 5, 12, 6))
            pygame.draw.arc(s, dark, (ex - 7, cy - 2, 14, 12), math.pi + 0.4, math.tau - 0.4, 2)
        t = text_outline("한탕이", 16, (255, 230, 120))
        s.blit(t, (r.centerx - t.get_width() // 2, r.y - 22))

    def hit(self, rect):
        return self.rect.inflate(-10, -8).colliderect(rect)


class Paper(Hazard):
    """계약서: 팔랑팔랑 떨어짐. 큰 계약서는 바닥에서 '깐다' → 종이 조각이 튐"""

    def __init__(self, x, w=60, h=78, vy=160, sway=60, big=False):
        self.x0 = self.x = x
        self.w, self.h, self.vy, self.sway, self.big = w, h, vy, sway, big
        self.y = -h
        self.age = 0.0
        self.ph = random.uniform(0, math.tau)

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2), self.w, self.h)

    def update(self, g, dt):
        self.age += dt
        self.y += self.vy * dt
        self.x = self.x0 + math.sin(self.age * 2.4 + self.ph) * self.sway
        if self.y + self.h / 2 >= FLOOR_Y:
            self.dead = True
            if self.big:
                for i in range(10):
                    side = -1 if i % 2 == 0 else 1
                    g.add(Ball(self.x + side * 30, FLOOR_Y - 30, side * random.uniform(150, 420), random.uniform(-650, -300), 9,
                               gravity=1400, life=1.6, kind="paper"))
                g.popup("계약서 깠다구!", W / 2, 230, (255, 230, 90), 64, 1.4)
                g.shake = max(g.shake, 0.5)
                g.sfx("paper")
                g.sfx("thud")
            else:
                g.burst(self.x, FLOOR_Y - 4, (250, 248, 240), 8)

    def draw(self, g, s):
        r = self.rect
        pic = meme_image("contract", r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
            return
        pygame.draw.rect(s, (30, 25, 40), r.inflate(6, 6), border_radius=3)
        pygame.draw.rect(s, (250, 248, 240), r, border_radius=2)
        t = text_outline("계약서", max(12, r.w // 4), (40, 30, 60), outline=(250, 248, 240), width=1)
        s.blit(t, (r.centerx - t.get_width() // 2, r.y + 4))
        top = r.y + t.get_height() + 8
        for yy in range(top, r.bottom - r.h // 3, max(6, r.h // 10)):
            pygame.draw.line(s, (170, 170, 180), (r.x + 6, yy), (r.right - 6, yy), 1)
        q = max(10, r.w // 4)                                       # QR 코드
        qr = pygame.Rect(r.right - q - 6, r.bottom - q - 6, q, q)
        pygame.draw.rect(s, (20, 20, 25), qr)
        c = q // 3
        for i, j in ((0, 0), (2, 0), (0, 2), (1, 1)):
            pygame.draw.rect(s, (250, 248, 240), (qr.x + i * c + 1, qr.y + j * c + 1, max(1, c - 2), max(1, c - 2)))
        if self.big:
            pygame.draw.circle(s, (220, 40, 60), (r.x + r.w // 3, r.bottom - r.h // 4), r.w // 7, 3)

    def hit(self, rect):
        return self.rect.inflate(-8, -8).colliderect(rect)


class Chair(Hazard):
    """의자자님: 바퀴 달린 의자. speed 0이면 그 자리에 앉아서 대리방송 중 (닿으면 아픔, 점프로 넘기)"""

    def __init__(self, side, speed):
        self.d = -1 if side > 0 else 1
        self.x = W + 50 if side > 0 else -50
        self.y = FLOOR_Y
        self.vy = 0.0
        self.speed = speed
        self.w, self.h = 52, 58
        self.age = 0.0
        self.seen_floor = False

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), self.w, self.h)

    def leave(self):
        self.speed = max(self.speed, 500.0)

    def update(self, g, dt):
        self.age += dt
        self.x += self.d * self.speed * dt
        on = g.floor_at(self.x)
        self.seen_floor = self.seen_floor or on
        if self.seen_floor and not on:          # 바닥 끝나면 아래로 떨어짐
            self.vy += 2600 * dt
            self.y += self.vy * dt
        if self.x < -120 or self.x > W + 120 or self.y > H + 120:
            self.dead = True

    def draw(self, g, s):
        r = self.rect
        pic = meme_image("chair", r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
            return
        back_x = r.right - 14 if self.d < 0 else r.left + 2     # 등받이는 뒤쪽
        pygame.draw.rect(s, (90, 90, 110), (back_x, r.top, 12, 34), border_radius=5)
        pygame.draw.rect(s, (60, 60, 80), (r.left + 4, r.top + 28, r.w - 8, 10), border_radius=4)   # 앉는 곳
        pygame.draw.rect(s, (150, 150, 170), (r.centerx - 3, r.top + 38, 6, 10))                # 가스 실린더
        pygame.draw.line(s, (150, 150, 170), (r.left + 6, r.bottom - 8), (r.right - 6, r.bottom - 8), 4)
        ang = self.x / 9.0
        for wx in (r.left + 8, r.right - 8):                                               # 바퀴 (굴러감)
            pygame.draw.circle(s, (30, 30, 40), (wx, r.bottom - 5), 5)
            pygame.draw.line(s, (200, 200, 210), (wx, r.bottom - 5),
                             (wx + math.cos(ang) * 5, r.bottom - 5 + math.sin(ang) * 5), 2)

    def hit(self, rect):
        return self.rect.inflate(-10, -8).colliderect(rect)


class Armrest(Box):
    """느타리리님 (의자 팔걸이): 위에서 떨어짐. size로 크게 (느타리리님이 더 자라났다)"""

    def __init__(self, x, vy=900, size=1.0):
        super().__init__(x, -40 * size, 56 * size, 50 * size, vy=vy, img="armrest")

    def draw(self, g, s):
        r = self.rect
        pic = meme_image("armrest", r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
            return
        pygame.draw.ellipse(s, (120, 110, 130), (r.left, r.top, r.w, 20))                    # 느타리 갓 = 팔걸이 패드
        pygame.draw.ellipse(s, (160, 150, 170), (r.left + 6, r.top + 3, r.w - 12, 8))
        pygame.draw.rect(s, (80, 80, 95), (r.centerx - 7, r.top + 14, 14, r.h - 14), border_radius=4)  # 기둥
        pygame.draw.rect(s, (80, 80, 95), (r.centerx - 7, r.bottom - 8, 22, 8), border_radius=3)

    def hit(self, rect):
        return self.rect.inflate(-10, -6).colliderect(rect)


class Aircon(Hazard):
    """천장 에어컨 (안 아픔). 물방울이 여기서 떨어짐"""
    harmful = False

    def __init__(self, x):
        self.x, self.tx = x, x
        self.y, self.ty = -60.0, 108.0
        self.age = 0.0

    def move_to(self, x):
        self.tx = clamp(x, 90, W - 90)

    def leave(self):
        self.ty = -100.0

    def update(self, g, dt):
        self.age += dt
        k = min(1.0, dt * 6)
        self.x += (self.tx - self.x) * k
        self.y += (self.ty - self.y) * k
        if self.ty < 0 and self.y < -80:
            self.dead = True

    def draw(self, g, s):
        r = pygame.Rect(int(self.x - 80), int(self.y - 22), 160, 44)
        pic = meme_image("aircon", r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
            return
        pygame.draw.rect(s, (220, 225, 235), r, border_radius=10)
        pygame.draw.rect(s, (120, 125, 140), r, 2, border_radius=10)
        for i in range(4):
            y = r.bottom - 14 + i * 3
            pygame.draw.line(s, (120, 125, 140), (r.left + 16, y), (r.right - 16, y), 1)
        pygame.draw.circle(s, (90, 255, 140), (r.right - 16, r.top + 12), 3)
        wob = math.sin(self.age * 9) * 2
        pygame.draw.circle(s, (90, 170, 255), (int(self.x + wob), r.bottom + 6), 5)        # 새는 물


class Flood(Hazard):
    """차오르는 물: 물에 닿으면 아픔. level=물 높이, tilt=출렁(왼쪽이 올라가면 +), 큰 파도 하나"""

    def __init__(self):
        self.level, self.to_level, self.rate = FLOOR_Y + 40.0, FLOOR_Y + 40.0, 120.0
        self.tilt, self.to_tilt, self.tilt_rate = 0.0, 0.0, 500.0
        self.wave_x, self.wave_d, self.wave_h = None, 1, 0.0
        self.age = 0.0

    @property
    def harmful(self):
        return self.level < FLOOR_Y - 4

    def rise(self, level, secs):
        self.to_level = level
        self.rate = abs(level - self.level) / max(0.05, secs)

    def slosh(self, tilt, secs):
        self.to_tilt = tilt
        self.tilt_rate = abs(tilt - self.tilt) / max(0.05, secs)

    def big_wave(self, d, h):
        self.wave_d, self.wave_h = d, h
        self.wave_x = -80.0 if d > 0 else W + 80.0

    def surface(self, x):
        y = self.level - self.tilt * (1 - x / (W / 2))          # 가운데는 그대로, 양쪽이 시소처럼
        if self.wave_x is not None:
            y -= self.wave_h * math.exp(-((x - self.wave_x) / 62.0) ** 2)
        return y

    def update(self, g, dt):
        self.age += dt
        for a, b, r in (("level", "to_level", "rate"), ("tilt", "to_tilt", "tilt_rate")):
            v, t, rt = getattr(self, a), getattr(self, b), getattr(self, r)
            v = min(t, v + rt * dt) if v < t else max(t, v - rt * dt)
            setattr(self, a, v)
        if self.wave_x is not None:
            self.wave_x += self.wave_d * 560 * dt
            if self.wave_x < -200 or self.wave_x > W + 200:
                self.wave_x = None

    def draw(self, g, s):
        pts = []
        for x in range(0, W + 16, 16):
            pts.append((x, self.surface(x) + math.sin(self.age * 4 + x * 0.04) * 3))
        surf = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(surf, (60, 130, 230, 110), pts + [(W, H), (0, H)])
        s.blit(surf, (0, 0))
        pygame.draw.lines(s, (150, 210, 255), False, pts, 3)
        for k in range(1, 4):                       # 물 속 물결 줄
            yy = [(x, y + k * 26 + math.sin(self.age * 3 + x * 0.05 + k) * 3) for x, y in pts]
            yy = [(x, y) for x, y in yy if y < H]
            if len(yy) > 1:
                pygame.draw.lines(s, (90, 160, 240), False, yy, 1)

    def hit(self, rect):
        return rect.bottom > self.surface(rect.centerx) + 6


class Gun(Hazard):
    """상황극 총 (안 아픔): 위에서 내려와서 아래로 조준 → 탕!"""
    harmful = False

    def __init__(self, x, warn):
        self.x, self.warn = x, warn
        self.y = 92.0
        self.t = 0.0
        self.fired = 0.0

    def update(self, g, dt):
        self.t += dt
        self.fired = max(0.0, self.fired - dt)
        if self.t > self.warn + 0.5:
            self.dead = True

    def draw(self, g, s):
        slide = min(1.0, self.t / 0.2)                     # 위에서 쓱 내려옴
        x = self.x
        y = self.y - self.fired * 40 - (1 - slide) * 130   # 쏘면 반동으로 살짝 위로
        pic = meme_image("gun", 40, 64)
        if pic is not None:
            s.blit(pic, (x - 20, y - 32))
        else:
            pygame.draw.rect(s, (150, 150, 165), (x - 6, y - 20, 12, 44), border_radius=3)     # 총열 (아래로)
            pygame.draw.rect(s, (110, 110, 125), (x - 30, y - 26, 30, 14), border_radius=4)    # 손잡이
            pygame.draw.circle(s, (150, 150, 165), (int(x - 10), int(y - 6)), 6, 2)            # 방아쇠
        if self.fired > 0.05:
            pygame.draw.circle(s, (255, 230, 120), (int(x), int(y + 32)), int(8 + self.fired * 40))  # 탕!


class Bullet(Hazard):
    """총알/망치/치킨: 위에서 아래로 쭉. target 발판이 있으면 거기 박혀서 발판이 무너짐
    상황극 총알은 빠르고 작음, 상황극 망치는 중간, 배급 치킨은 느리고 큼"""

    def __init__(self, x, y, target=None, kind="bullet"):
        self.x, self.y, self.target, self.kind = x, y, target, kind
        self.speed = {"bullet": BULLET_SPEED, "hammer": HAMMER_SPEED}.get(kind, CHICKEN_SPEED)
        self.w, self.h = {"bullet": (8, 22), "hammer": (30, 46)}.get(kind, (34, 50))
        self.age = 0.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2), self.w, self.h)

    def update(self, g, dt):
        self.age += dt
        self.y += self.speed * dt
        t = self.target
        if t is not None and not t.gone and self.y + self.h / 2 >= t.rect.top:
            self.dead = True
            g.burst(self.x, t.rect.top, (255, 230, 120), 12)
            g.sfx("thud")
            g.shake = max(g.shake, 0.2)
            if t.blink <= 0:
                t.blink = 0.75
            return
        if self.y > H + 60:
            self.dead = True

    def draw(self, g, s):
        r = self.rect
        if self.kind == "hammer":                       # 상황극 망치 (빙글빙글)
            ang = self.age * 10
            pic = meme_image("hammer", 50, 50)
            if pic is not None:
                p2 = pygame.transform.rotate(pic, -math.degrees(ang))
                s.blit(p2, p2.get_rect(center=r.center))
                return
            c, sn = math.cos(ang), math.sin(ang)
            rot = lambda px, py: (r.centerx + px * c - py * sn, r.centery + px * sn + py * c)
            thick_line(s, (180, 130, 80), rot(0, 22), rot(0, -10), 7)            # 자루
            head = [rot(-16, -10), rot(16, -10), rot(16, -24), rot(-16, -24)]     # 머리
            pygame.draw.polygon(s, (150, 150, 165), head)
            pygame.draw.polygon(s, (220, 220, 230), head, 2)
            return
        if self.kind == "chicken":                      # 배급 치킨 다리 (빙글빙글)
            ang = self.age * 8
            pic = meme_image("chicken", 52, 52)
            if pic is not None:
                p2 = pygame.transform.rotate(pic, -math.degrees(ang))
                s.blit(p2, p2.get_rect(center=r.center))
                return
            c, sn = math.cos(ang), math.sin(ang)
            rot = lambda px, py: (r.centerx + px * c - py * sn, r.centery + px * sn + py * c)
            pts = [rot(-8 + math.cos(a) * 17, math.sin(a) * 14) for a in [i * math.tau / 16 for i in range(16)]]
            pygame.draw.polygon(s, (205, 120, 40), pts)                        # 튀김옷 덩어리
            pygame.draw.line(s, (240, 230, 210), rot(6, 0), rot(22, 0), 6)    # 뼈
            pygame.draw.circle(s, (240, 230, 210), [int(v) for v in rot(24, -4)], 4)
            pygame.draw.circle(s, (240, 230, 210), [int(v) for v in rot(24, 4)], 4)
            for a in (0.6, 2.2, 3.9):                                          # 바삭한 무늬
                pygame.draw.circle(s, (240, 170, 70), [int(v) for v in rot(-6 + math.cos(a) * 8, math.sin(a) * 8)], 3)
            return
        pygame.draw.rect(s, (255, 220, 110), r, border_radius=4)
        for i in range(1, 4):                           # 꼬리 잔상
            ty = r.top - i * 14
            pygame.draw.line(s, (255, 200, 90), (self.x - 2 + i, ty), (self.x - 2 + i, ty - 10), 2)

    def hit(self, rect):
        return self.rect.colliderect(rect)


class TowerMeme(Hazard):
    """추락탑 길목을 지나가는 밈. 빨간 길로 미리 보여주고 → 쌩 지나가고 → 쉬고를 되풀이 (지나갈 때만 아픔)"""

    def __init__(self, tower, img, way, at, start, end, size, go, first):
        self.tower, self.img, self.way, self.at = tower, img, way, at
        self.start, self.end, self.size, self.go = start, end, size, go
        self.beat = -float(first)

    def update(self, g, dt):
        self.beat += dt / TOWER_BEAT
        if not self.tower.falling:
            self.dead = True

    @property
    def move(self):
        """0 ~ 1 = 지나가는 중, 0보다 작으면 경고 중, None = 쉬는 중"""
        if self.beat < 0:
            return None
        b = self.beat % (TOWER_WARN + self.go + TOWER_REST) - TOWER_WARN
        return b / self.go if b < self.go else None

    @property
    def rect(self):
        w = self.size * {"drop": 0.7, "roach": 1.77, "charge": 0.65}.get(self.img, 1.0)
        d = self.start + (self.end - self.start) * max(0.0, self.move or 0.0)
        x, y = (self.at, d) if self.way == "down" else (d, self.at - self.size / 2)
        return pygame.Rect(int(x - w / 2), int(y - self.size / 2) - self.tower.cam, int(w), int(self.size))

    @keep_colors
    def draw(self, g, s):
        m = self.move
        if m is None:
            return
        a, b = min(self.start, self.end), max(self.start, self.end)
        half, cam = self.size // 2, self.tower.cam
        lane = pygame.Rect(self.at - half, a - half - cam, self.size, b - a + self.size) if self.way == "down" \
            else pygame.Rect(a - half, self.at - self.size - cam, b - a + self.size, self.size)
        surf = pygame.Surface(lane.size, pygame.SRCALPHA)
        surf.fill((255, 30, 90, int(90 + 60 * math.sin(self.beat * 12)) if m < 0 else 45))
        pygame.draw.rect(surf, (255, 235, 240, 230 if m < 0 else 90), surf.get_rect(), 2)
        s.blit(surf, lane.topleft)
        if m < 0:
            t = text_outline("!", 30)
            s.blit(t, (lane.centerx - t.get_width() // 2, lane.centery - t.get_height() // 2))
            return
        r = self.rect
        pic = meme_image(self.img, r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
        else:
            draw_label(s, "뭉탱이", r)

    def hit(self, rect):
        m = self.move
        return m is not None and m >= 0 and self.rect.inflate(-10, -10).colliderect(rect)


class Actor(Hazard):
    """화면에 서 있는 실제 사진 한 장 (안 아픔). 죄송합니다 케인, 타지리, 웃는 케인. 사진은 빨간 표시 위에 그려서 색이 안 덮임"""
    harmful = False

    def __init__(self, img, x, y, h, flip=False):
        self.img, self.h, self.flip = img, h, flip
        self.x, self.y = x, -h
        self.tx, self.ty = x, y
        self.tilt = self.tilt_to = 0.0     # 기울이기 (도), 꾸벅 인사할 때
        self.shaking = 0.0
        self.leaving = False
        self.age = 0.0
        self.caption = ""                  # 짤 글자

    def leave(self):
        self.leaving = True
        self.caption = ""
        self.ty = -self.h

    def update(self, g, dt):
        self.age += dt
        self.shaking = max(0.0, self.shaking - dt)
        k = min(1.0, dt * 8)
        self.x += (self.tx - self.x) * k
        self.y += (self.ty - self.y) * k
        self.tilt += (self.tilt_to - self.tilt) * min(1.0, dt * 12)
        if self.leaving and self.y < -self.h * 0.6:
            self.dead = True

    def draw_top(self, g, s):
        meme_image(self.img, 3, 3)                       # 원래 그림 불러오기 (비율 알아내려고)
        raw = _images.get(self.img)
        x = self.x + (math.sin(self.age * 50) * 3 if self.shaking > 0 else 0)
        if raw is None:
            draw_label(s, {"tajiri": "타지리"}.get(self.img, "케인"), pygame.Rect(int(x - 60), int(self.y - 60), 120, 120))
            return
        pic = meme_image(self.img, self.h * raw.get_width() / raw.get_height(), self.h)
        if self.flip:
            pic = pygame.transform.flip(pic, True, False)
        if abs(self.tilt) > 0.5:
            pic = pygame.transform.rotate(pic, self.tilt)
        s.blit(pic, pic.get_rect(center=(int(x), int(self.y))))
        if self.caption:                                 # 짤 글자: 빨간 표시보다 위에, 검은 판 깔고 크게
            with raw_colors():
                t = text_outline(self.caption, 40, (150, 215, 255))
                plate = pygame.Surface((max(660, t.get_width() + 40), 72), pygame.SRCALPHA)
                plate.fill((8, 6, 20, 225))
                s.blit(plate, plate.get_rect(center=(W // 2, 274)))
                s.blit(t, t.get_rect(center=(W // 2, 274)))


class Backdrop(Hazard):
    """놀이터 뒤에 까는 실제 사진 (안 아픔)"""
    harmful = False

    def __init__(self, img):
        self.img = img

    def update(self, g, dt):
        pass

    def draw_back(self, g, s):
        pic = meme_image(self.img, W, FLOOR_Y)
        if pic is not None:
            s.blit(pic, (0, 0))


class SorryScreen(Actor):
    """죄송합니다 영상 화면 그대로 (크로마키 앞 양복 케인, 왼쪽 아래 느타리리). 꾸벅 인사 ↔ 안 죄송해"""

    def __init__(self):
        super().__init__("sorry_screen", W / 2, 150, 190)
        self.no = False
        self.since = 9.0                                 # 자세 바꾼 지 몇 초
        self.bowing = False

    def pose(self, no):
        self.no, self.bowing, self.since = no, not no, 0.0

    def update(self, g, dt):
        super().update(g, dt)
        self.since += dt

    def draw_top(self, g, s):
        if self.no:
            i = 4 + int(self.since * 7) % 2
        else:
            i = min(3, int(self.since / 0.09)) if self.bowing and self.since < 0.95 else 0
        w = self.h * 16 / 9
        x = self.x + (math.sin(self.age * 50) * 3 if self.shaking > 0 else 0)
        r = pygame.Rect(0, 0, int(w), int(self.h))
        r.center = int(x), int(self.y)
        pic = sheet_image("sorry_screen", 6, 480, 270, i, w, self.h)
        if pic is None:
            draw_label(s, "케인", r)
            return
        s.blit(pic, r)
        with raw_colors():
            pygame.draw.rect(s, (255, 255, 255), r.inflate(6, 6), 3)


class Tajiri(Actor):
    """녹즙 뿌리는 타지리. 노래 영상처럼 팔로 입 가리고 → 푸우! 를 뿌릴 때마다 되풀이"""

    def __init__(self, x):
        super().__init__("tajiri_mist", x, 140, 236)
        self.shots = []                                  # (뿌리는 때, 오른쪽을 보나)

    def mouth(self, right):
        return self.tx + (52 if right else -52), self.ty - 18

    def draw_top(self, g, s):
        i = 7                                            # 평소 = 씨익
        for t, right in self.shots:
            if self.age > t + 0.42:
                continue
            if self.age >= t:
                i = 4 + min(2, int((self.age - t) / 0.12))
                self.flip = right
            elif t - self.age < 0.55:
                i = min(3, int((1 - (t - self.age) / 0.55) * 4))
                self.flip = right
            break
        w = self.h * 4 / 3
        pic = sheet_image("tajiri_mist", 8, 320, 240, i, w, self.h, self.flip)
        if pic is None:
            draw_label(s, "타지리", pygame.Rect(int(self.x - 60), int(self.y - 60), 120, 120))
            return
        s.blit(pic, pic.get_rect(center=(int(self.x), int(self.y))))


class Neuta(Hazard):
    """느타리리님 (의자 팔걸이). 맵이 끝날 때까지 항상 화면 왼쪽 아래에 있음. grow() 하면 그 자리에서 더 자라났다가 돌아옴"""

    BASE = 110

    def __init__(self):
        self.w = 0.0
        self.jobs = [[self.BASE, 1.0, 9999.0]]           # [커질 크기, 빨간 표시 시간, 유지 시간]

    @property
    def harmful(self):
        return self.w > 20

    def box(self, w):
        return pygame.Rect(0, int(FLOOR_Y - w * 0.89), int(w), int(w * 0.89))

    def grow(self, w, warn, stay=0.45):
        self.jobs = [[w, warn, stay], [self.BASE, 0.0, 9999.0]]

    def update(self, g, dt):
        to, warn, stay = self.jobs[0]
        if warn > 0:
            self.jobs[0][1] = warn - dt
            if warn <= dt:
                g.sfx("chair")
            return
        self.w += (to - self.w) * min(1.0, dt * 22)
        self.jobs[0][2] = stay - dt
        if stay <= dt and len(self.jobs) > 1:
            self.jobs.pop(0)

    @keep_colors
    def draw(self, g, s):
        to, warn, _ = self.jobs[0]
        if warn > 0:
            Warn.draw(_FakeWarn(self.box(to), warn, 1.0), g, s)

    @keep_colors
    def draw_top(self, g, s):
        r = self.box(self.w)
        if r.w < 4:
            return
        pic = meme_image("armrest", r.w, r.h)
        if pic is None:
            draw_label(s, "느타리", r)
        else:
            s.blit(pic, r)

    def hit(self, rect):
        r = self.box(self.w)
        if self.w > self.BASE + 12:                      # 자라났을 땐 빨갛던 자리 전부, 평소엔 그림 모양대로 (판 + 기둥)
            return pygame.Rect(0, r.y + 8, r.w - 8, r.h).colliderect(rect)
        pad, post = pygame.Rect(4, r.y + 4, r.w - 12, r.h // 2 - 4), pygame.Rect(r.w // 5, r.centery, r.w // 5, r.h // 2)
        return pad.colliderect(rect) or post.colliderect(rect)


class Blast(Hazard):
    """위험한 자리 전체가 그대로 공격이 됨: 빨간 표시(글자까지) → 같은 자리가 색으로 꽉 참"""

    def __init__(self, rect, warn, active, label="", color=PINK, snd="zap", size=40):
        self.rect = pygame.Rect(rect)
        self.warn, self.active, self.label, self.color, self.snd, self.size = warn, active, label, color, snd, size
        self.t = 0.0

    @property
    def harmful(self):
        return self.warn <= self.t < self.warn + self.active

    def update(self, g, dt):
        was = self.harmful
        self.t += dt
        if not was and self.harmful:
            g.shake = max(g.shake, 0.25)
            g.sfx(self.snd)
        if self.t >= self.warn + self.active:
            self.dead = True

    @keep_colors
    def draw(self, g, s):
        r = self.rect
        if self.t < self.warn:
            Warn.draw(_FakeWarn(r, self.warn - self.t, self.warn), g, s)
            return
        surf = pygame.Surface(r.size, pygame.SRCALPHA)
        surf.fill(tuple(self.color) + (170,))
        s.blit(surf, r.topleft)
        pygame.draw.rect(s, (255, 255, 255), r, 3)
        if self.label:
            t = text_outline(self.label, self.size)
            n = 2 if r.w > W / 2 else 1                  # 넓은 자리는 글자를 양쪽에 (가운데 사진 안 가리게)
            for i in range(n):
                s.blit(t, t.get_rect(center=(r.x + r.w * (i + 0.5) / n, r.centery)))

    def hit(self, rect):
        return self.harmful and self.rect.inflate(-6, -6).colliderect(rect)


class WallBanana(Hazard):
    """벽에 테이프로 붙여 놓은 바나나. 부들부들하다가 떨어짐 (붙어 있을 땐 안 아픔)"""

    def __init__(self, x, y, hang, h=110):
        self.x, self.y, self.hang, self.h, self.w = x, y, hang, h, h * 0.72
        self.vy = 0.0
        self.age = 0.0

    @property
    def harmful(self):
        return self.hang <= 0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2), int(self.w), int(self.h))

    def update(self, g, dt):
        self.age += dt
        self.hang -= dt
        if self.hang > 0:
            return
        self.vy = min(1000.0, self.vy + 5000 * dt)
        self.y += self.vy * dt
        if self.y + self.h / 2 >= FLOOR_Y:
            self.dead = True
            g.burst(self.x, FLOOR_Y - 6, (255, 225, 80), 14)
            g.shake = max(g.shake, 0.2)
            g.sfx("thud")

    def draw_top(self, g, s):
        r = self.rect
        if 0 < self.hang < 0.5:
            r.x += int(math.sin(self.age * 60) * 4)
        pic = meme_image("banana_tape", r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
        else:
            draw_label(s, "바나나", r)

    def hit(self, rect):
        return self.rect.inflate(-24, -20).colliderect(rect)


class SpinBanana(Hazard):
    """빙글빙글 돌면서 옆으로 날아가는 바나나"""

    def __init__(self, x, y, vx, size=64):
        self.x, self.y, self.vx, self.size = x, y, vx, size
        self.age = 0.0

    def update(self, g, dt):
        self.age += dt
        self.x += self.vx * dt
        if (self.vx > 0 and self.x > W + self.size) or (self.vx < 0 and self.x < -self.size):
            self.dead = True

    def draw(self, g, s):
        pic = meme_image("banana", self.size, self.size * 0.875)
        if pic is None:
            draw_label(s, "바나나", pygame.Rect(int(self.x - 30), int(self.y - 20), 60, 40))
            return
        pic = pygame.transform.rotate(pic, -self.age * 700 * (1 if self.vx > 0 else -1))
        s.blit(pic, pic.get_rect(center=(int(self.x), int(self.y))))

    def hit(self, rect):
        return circle_rect_hit(self.x, self.y, self.size * 0.36, rect)


GREEN = (90, 230, 70)                  # 녹즙 색


class Mist(Hazard):
    """타지리 입에서 바닥까지 뿜는 녹즙. 빨간 부채꼴 표시 → 그 자리 그대로 녹즙. puddle 초 동안 바닥에 고여 있음"""

    def __init__(self, mouth, tx, half, warn, active=0.45, puddle=0.0):
        self.mouth, self.tx, self.half = mouth, tx, half
        self.warn, self.active, self.puddle = warn, active, puddle
        self.pts = [mouth, (tx - half, FLOOR_Y), (tx + half, FLOOR_Y)]
        self.drops = [(random.random() ** 0.5, random.random(), random.randint(3, 8)) for _ in range(90)]
        self.t = 0.0

    @property
    def spraying(self):
        return self.warn <= self.t < self.warn + self.active

    @property
    def harmful(self):
        return self.t >= self.warn

    @property
    def pool(self):
        return pygame.Rect(int(self.tx - self.half), FLOOR_Y - 14, int(self.half * 2), 14)

    def update(self, g, dt):
        was = self.harmful
        self.t += dt
        if not was and self.harmful:
            g.shake = max(g.shake, 0.25)
            g.sfx("mist")
        if self.t >= self.warn + self.active + self.puddle:
            self.dead = True

    @keep_colors
    def draw(self, g, s):
        mx, my = self.mouth
        if not self.harmful or self.spraying:
            surf = pygame.Surface((W, FLOOR_Y), pygame.SRCALPHA)
            if self.spraying:
                pygame.draw.polygon(surf, GREEN + (120,), self.pts)
            else:
                blink = 0.5 + 0.5 * math.sin((self.t / self.warn) * 30)
                pygame.draw.polygon(surf, (255, 40, 90, int(50 + 70 * blink)), self.pts)
                pygame.draw.polygon(surf, (255, 120, 160, 200), self.pts, 2)
            s.blit(surf, (0, 0))
        if self.spraying:
            k = min(1.0, (self.t - self.warn) / 0.12)
            for d, side, r in self.drops:                # 녹즙 방울
                d = (d + self.t * 1.5) % 1.0 * k
                bx = self.tx + (side * 2 - 1) * self.half
                pygame.draw.circle(s, GREEN if r % 2 else (170, 255, 120), (int(mx + (bx - mx) * d), int(my + (FLOOR_Y - my) * d)), r)
        elif self.harmful:
            pygame.draw.rect(s, GREEN, self.pool, border_radius=7)
            pygame.draw.rect(s, (200, 255, 160), self.pool, 2, border_radius=7)

    def hit(self, rect):
        if not self.spraying:
            return self.harmful and self.pool.inflate(-8, 0).colliderect(rect)
        mx, my = self.mouth
        k = (rect.centery - my) / (FLOOR_Y - my)         # 그 높이에서 부채꼴이 어디부터 어디까지인지
        return k > 0 and abs(rect.centerx - (mx + (self.tx - mx) * k)) < self.half * min(1.0, k) + 4


class BigMist(Mist):
    """한방에 쏴악: 끊지 않고 한 번에 넓게 쏟아지는 큰 녹즙 줄기. a~b 바닥까지 전부 (빨간 부채꼴 표시 → 그대로 쏟아짐)"""

    def __init__(self, mouth, a, b, warn, active=0.6):
        super().__init__(mouth, (a + b) / 2, (b - a) / 2, warn, active)
        self.lines = [(random.random(), random.uniform(0, math.tau), random.randint(4, 11)) for _ in range(34)]

    def update(self, g, dt):
        was = self.harmful
        super().update(g, dt)
        if not was and self.harmful:
            g.shake = max(g.shake, 0.6)

    @keep_colors
    def draw(self, g, s):
        if not self.spraying:
            super().draw(g, s)
            return
        t = self.t - self.warn
        k = min(1.0, t / 0.1)                            # 입에서 바닥까지 쫙 뻗음
        thin = clamp((self.active - t) / 0.15, 0.15, 1)     # 끝날 때 가늘어짐
        mx, my = self.mouth
        at = lambda u, d: (int(mx + (self.tx + (u * 2 - 1) * self.half - mx) * d), int(my + (FLOOR_Y - my) * d))
        surf = pygame.Surface((W, FLOOR_Y), pygame.SRCALPHA)
        pygame.draw.polygon(surf, GREEN + (int(175 * thin),), [self.mouth, at(0, k), at(1, k)])
        s.blit(surf, (0, 0))
        for i, (u, ph, w) in enumerate(self.lines):      # 물줄기 결
            u = clamp(u + math.sin(ph + self.t * 22) * 0.018, 0, 1)
            col = ((40, 150, 50), (170, 255, 120), (225, 255, 190))[i % 3]
            pygame.draw.line(s, col, at(u, 0.06), at(u, k), max(1, int(w * thin * (0.6 if i % 3 else 1))))
        if k >= 1:                                       # 바닥에 튀는 거품
            for u, ph, w in self.lines:
                x, _ = at(u, 1)
                pygame.draw.circle(s, (200, 255, 160), (x, int(FLOOR_Y - 6 - abs(math.sin(ph + self.t * 16)) * 34)), w)


class SideMist(Hazard):
    """옆으로 쭉 뿜는 녹즙 (y0~y1 높이 전부). 높게 오면 숙이듯 바닥에 있기, 낮게 오면 점프"""

    def __init__(self, mouth, right, y0, y1, warn, active=0.4):
        self.mouth, self.d, self.y0, self.y1 = mouth, 1 if right else -1, y0, y1
        self.warn, self.active, self.t = warn, active, 0.0
        self.drops = [(random.random(), random.random(), random.randint(4, 11)) for _ in range(120)]

    @property
    def harmful(self):
        return self.t >= self.warn

    @property
    def zone(self):
        return pygame.Rect(0, int(self.y0), W, int(self.y1 - self.y0))

    def update(self, g, dt):
        was = self.harmful
        self.t += dt
        if not was and self.harmful:
            g.shake = max(g.shake, 0.35)
            g.sfx("mist")
        if self.t >= self.warn + self.active:
            self.dead = True

    @keep_colors
    def draw(self, g, s):
        if not self.harmful:
            Warn.draw(_FakeWarn(self.zone, self.warn - self.t, self.warn), g, s)
            return
        mx, my = self.mouth
        far = W + 40 if self.d > 0 else -40
        k = min(1.0, (self.t - self.warn) / 0.12)
        x1, x2 = mx + self.d * 110, mx + (far - mx) * k
        surf = pygame.Surface((W, FLOOR_Y), pygame.SRCALPHA)
        pygame.draw.polygon(surf, GREEN + (150,), [(mx, my - 6), (x1, self.y0), (x2, self.y0), (x2, self.y1), (x1, self.y1), (mx, my + 6)])
        s.blit(surf, (0, 0))
        for d, v, r in self.drops:                       # 녹즙 방울
            d = (d + self.t * 1.8) % 1.0 * k
            x = mx + (far - mx) * d
            wide = min(1.0, abs(x - mx) / 110)
            y = my + (self.y0 + r + (self.y1 - self.y0 - r * 2) * v - my) * wide
            pygame.draw.circle(s, GREEN if r % 2 else (170, 255, 120), (int(x), int(y)), r)

    def hit(self, rect):
        return self.harmful and self.zone.inflate(0, -6).colliderect(rect)


class KaneRun(Hazard):
    """타지리 매니저 케인 (2023년 9월 PWS): 링에 난입해서 달려와 붙잡고 서 있다가 → 녹즙을 대신 맞고 → 눈이 따가워서 이리저리 비틀비틀"""

    BW, BH = 58, 84                                      # 맞는 크기 (바닥에서)

    def __init__(self, d, stop, warn, speed):
        self.d, self.speed = d, speed
        self.x = -70.0 if d > 0 else W + 70.0
        self.goal = stop
        self.wait = self.wait0 = warn                    # 출발까지 남은 시간
        self.img = "kane_run"
        self.moves = []                                  # [(갈 곳, 기다리는 시간, 속도)]
        self.leaving = False
        self.age = 0.0

    @property
    def harmful(self):
        return True

    def blind(self, moves):                              # 녹즙 맞음
        self.img = "kane_eye"
        self.moves = list(moves)
        self.next()

    def next(self):
        if self.moves:
            self.goal, self.wait, self.speed = self.moves.pop(0)
            self.wait0 = self.wait
            self.d = 1 if self.goal > self.x else -1
            self.leaving = not -60 < self.goal < W + 60

    def update(self, g, dt):
        self.age += dt
        if self.wait > 0:
            self.wait -= dt
            if self.wait <= 0:
                g.sfx("dash")
            return
        step = self.speed * dt
        if abs(self.goal - self.x) <= step:
            self.x = self.goal
            if self.leaving:
                self.dead = True
            else:
                self.next()
        else:
            self.x += self.d * step

    def draw(self, g, s):
        if abs(self.goal - self.x) < 2:
            return
        a, b = sorted((self.x, self.goal))               # 달려갈 자리 전체가 빨갛게
        a, b = max(0, a - self.BW / 2), min(W, b + self.BW / 2)
        r = pygame.Rect(int(a), FLOOR_Y - self.BH - 10, int(b - a), self.BH + 10)
        Warn.draw(_FakeWarn(r, max(0.01, self.wait), max(0.01, self.wait0)), g, s)

    @keep_colors
    def draw_top(self, g, s):
        run = self.img == "kane_run"
        h = 150 if run else 138
        w = h * (201 if run else 277) / 300
        y = FLOOR_Y + 4 - h / 2 + (abs(math.sin(self.age * 14)) * -7 if self.wait <= 0 and abs(self.goal - self.x) > 2 else 0)
        pic = meme_image(self.img, w, h)
        if pic is None:
            draw_label(s, "케인", pygame.Rect(int(self.x - 45), int(FLOOR_Y - 90), 90, 90))
            return
        if (self.d < 0) == run:                          # 달리는 사진은 오른쪽, 눈 가린 사진은 왼쪽을 봄
            pic = pygame.transform.flip(pic, True, False)
        s.set_clip(pygame.Rect(0, 0, W, FLOOR_Y))
        s.blit(pic, pic.get_rect(center=(int(self.x), int(y))))
        s.set_clip(None)

    def hit(self, rect):
        return pygame.Rect(int(self.x - self.BW / 2), FLOOR_Y - self.BH, self.BW, self.BH).colliderect(rect)


class Flyer(Hazard):
    """'보고호~' 하고 로켓처럼 날아다니는 케인 (한쪽 팔 든 짤). 날아갈 길은 안 보이고, 나오는 쪽 가장자리에서 느낌표만 깜빡임"""

    R = 46
    SND = "bogoho"

    def __init__(self, pts, warn, speed):
        self.warn, self.speed = warn, speed
        self.pts = [pts[0]]
        for a, b in zip(pts, pts[1:]):                   # 길을 20픽셀 간격 점으로 잘게 나누기
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 20))
            self.pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
        self.dist = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.dist.append(self.dist[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.t = 0.0
        self.i = 0

    @property
    def d(self):
        return max(0.0, self.t - self.warn) * self.speed

    @property
    def harmful(self):
        return self.t >= self.warn

    @property
    def pos(self):
        i = min(self.i, len(self.pts) - 2)
        k = clamp((self.d - self.dist[i]) / max(1.0, self.dist[i + 1] - self.dist[i]), 0, 1)
        a, b = self.pts[i], self.pts[i + 1]
        return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k

    def update(self, g, dt):
        was = self.harmful
        self.t += dt
        if not was and self.harmful:
            g.sfx(self.SND)
        while self.i < len(self.pts) - 2 and self.dist[self.i + 1] < self.d:
            self.i += 1
        if self.d >= self.dist[-1]:
            self.dead = True

    @keep_colors
    def draw(self, g, s):
        if not self.harmful and math.sin(self.t * 24) > -0.3:                # 나오는 자리 신호
            x, y = clamp(self.pts[0][0], 34, W - 34), clamp(self.pts[0][1], 40, FLOOR_Y - 34)
            pygame.draw.circle(s, (255, 40, 90), (int(x), int(y)), 26)
            t = text_outline("!", 34)
            s.blit(t, t.get_rect(center=(int(x), int(y))))

    @keep_colors
    def draw_top(self, g, s):
        if not self.harmful:
            return
        x, y = self.pos
        dx, dy = self.heading
        t = text_outline("보고호~", 26, (255, 230, 90))
        s.blit(t, t.get_rect(center=(int(x), int(y - 72 if y > 110 else y + 72))))
        pic = meme_image("bogoho", 72, 234)
        if pic is None:
            draw_label(s, "케인", pygame.Rect(int(x - 45), int(y - 45), 90, 90))
            return
        pic = pygame.transform.rotate(pic, math.degrees(math.atan2(-dx, -dy)))   # 든 팔이 날아가는 쪽을 가리키게
        s.blit(pic, pic.get_rect(center=(int(x - dx * 34), int(y - dy * 34))))      # 불꽃은 몸 뒤로

    @property
    def heading(self):
        a, b = self.pts[max(0, self.i - 1)], self.pts[min(len(self.pts) - 1, self.i + 2)]
        n = max(1.0, math.hypot(b[0] - a[0], b[1] - a[1]))
        return (b[0] - a[0]) / n, (b[1] - a[1]) / n

    def hit(self, rect):
        if not self.harmful:
            return False
        (x, y), (dx, dy) = self.pos, self.heading
        return any(circle_rect_hit(x + dx * k, y + dy * k, self.R - 16, rect) for k in (-36, 0, 40))


class Standee(Hazard):
    """등신대처럼 쑥 밀고 들어오는 실제 사진 (저스틴 썩, 유썩). 빨간 자리가 먼저 뜨고 → src에서 dst로 쑥 → 잠깐 서 있다가 되돌아감"""

    def __init__(self, img, src, dst, h, warn, stay, zone, snd="dash", caption=""):
        self.img, self.src, self.dst, self.h = img, src, dst, h
        self.warn, self.stay, self.zone, self.snd, self.caption = warn, stay, pygame.Rect(zone), snd, caption
        self.t = 0.0

    @property
    def out(self):                                       # 0 = 숨음, 1 = 다 나옴
        t = self.t - self.warn
        return clamp(min(t / 0.14, (0.14 + self.stay + 0.2 - t) / 0.2), 0, 1)

    @property
    def harmful(self):
        return self.out > 0.05

    @property
    def rect(self):
        meme_image(self.img, 3, 3)                       # 원래 그림 불러오기 (비율 알아내려고)
        raw = _images.get(self.img)
        w = self.h * (raw.get_width() / raw.get_height() if raw else 0.9)
        k = self.out
        r = pygame.Rect(0, 0, int(w), int(self.h))
        r.center = int(self.src[0] + (self.dst[0] - self.src[0]) * k), int(self.src[1] + (self.dst[1] - self.src[1]) * k)
        return r

    def update(self, g, dt):
        was = self.harmful
        self.t += dt
        if not was and self.harmful:
            g.shake = max(g.shake, 0.3)
            g.sfx(self.snd)
        if self.t > self.warn + self.stay + 0.34:
            self.dead = True

    @keep_colors
    def draw(self, g, s):
        if self.t < self.warn + 0.14:                    # 다 나올 때까지는 위험 자리 전체가 빨갛게
            Warn.draw(_FakeWarn(self.zone, max(0.01, self.warn - self.t), self.warn), g, s)

    @keep_colors
    def draw_top(self, g, s):
        if not self.harmful:
            return
        r = self.rect
        old = s.get_clip()
        s.set_clip(pygame.Rect(-40, -40, W + 80, FLOOR_Y + 40).clip(old))      # 바닥 아래는 안 보이게
        pic = meme_image(self.img, r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
        else:
            draw_label(s, "썩", r)
        if self.caption:
            t = text_outline(self.caption, 40)
            s.blit(t, t.get_rect(center=(r.centerx, r.bottom - 34)))
        s.set_clip(old)

    def hit(self, rect):
        r = self.rect
        return self.harmful and r.inflate(-r.w * 0.3, -24).colliderect(rect)


class RockMount(Hazard):
    """맵이 끝날 때까지 계속 서 있는 바위산 (직접 그린 거). 안 아프지만 길을 막아서 뛰어 올라타거나 넘어야 함. 턱 → 꼭대기 두 단"""
    harmful = False
    SHAPE = [(-0.5, 0), (-0.47, 0.38), (-0.42, 0.44), (-0.27, 0.44), (-0.24, 0.9), (-0.17, 1.0), (0.16, 1.0), (0.23, 0.92),
             (0.27, 0.44), (0.4, 0.44), (0.47, 0.36), (0.5, 0)]

    def __init__(self, g, x, w, h):
        self.x, self.w, self.h = x, w, h
        self.flip = random.choice((-1, 1))
        self.boxes = []
        for bw, bh in ((w * 0.92, h * 0.44), (w * 0.48, h)):          # 턱, 꼭대기 (밟을 수 있음)
            so = Solid((int(x - bw / 2), int(FLOOR_Y - bh), int(bw), int(bh)))
            so.hidden = True
            g.solids.append(so)
            self.boxes.append(so)

    def update(self, g, dt):                             # 옆은 막힘
        for so in self.boxes:
            r, half = so.rect, PLAYER_SIZE / 2
            if g.py > r.top + 1 and r.left - half < g.px < r.right + half:
                g.px = r.left - half if g.px < r.centerx else r.right + half

    @keep_colors
    def draw(self, g, s):
        pt = lambda u, v: (int(self.x + u * self.flip * self.w), int(FLOOR_Y - v * self.h))
        pygame.draw.polygon(s, (112, 100, 92), [pt(*p) for p in self.SHAPE])
        pygame.draw.polygon(s, (74, 66, 64), [pt(0.04, 0), pt(0.1, 0.62), pt(0.06, 1.0)] + [pt(*p) for p in self.SHAPE[6:]])   # 그늘진 쪽
        pygame.draw.lines(s, (205, 192, 176), False, [pt(*p) for p in self.SHAPE], 3)
        for u, v, u2, v2 in ((-0.12, 0.8, -0.17, 0.42), (-0.03, 0.55, 0.0, 0.16), (0.15, 0.7, 0.19, 0.4), (-0.36, 0.3, -0.33, 0.1)):   # 갈라진 금
            pygame.draw.line(s, (54, 48, 48), pt(u, v), pt(u2, v2), 2)


class AnkleRush(Hazard):
    """앵클 락: 유썩이 바닥 밑에서 머리랑 어깨만 내밀고 발목 잡으러 쫓아옴 (점프로 넘기)"""

    def __init__(self, d, warn, speed):
        self.d, self.warn, self.speed = d, warn, speed
        self.x = -130.0 if d > 0 else W + 130.0
        self.t = 0.0

    @property
    def harmful(self):
        return self.t >= self.warn

    def update(self, g, dt):
        was = self.harmful
        self.t += dt
        if not self.harmful:
            return
        if not was:
            g.sfx("usuk")
        self.x += self.d * self.speed * dt
        if (self.d > 0 and self.x > W + 130) or (self.d < 0 and self.x < -130):
            self.dead = True

    @keep_colors
    def draw(self, g, s):
        left = pygame.Rect(0, FLOOR_Y - 92, W, 92)       # 아직 안 지나간 바닥
        if self.harmful:
            x = int(clamp(self.x, 0, W))
            left = pygame.Rect(x, left.y, W - x, 92) if self.d > 0 else pygame.Rect(0, left.y, x, 92)
        if left.w > 8:
            Warn.draw(_FakeWarn(left, max(0.01, self.warn - self.t), self.warn), g, s)

    @keep_colors
    def draw_top(self, g, s):
        if not self.harmful:
            return
        r = pygame.Rect(int(self.x - 107), FLOOR_Y - 90, 214, 180)
        old = s.get_clip()
        s.set_clip(pygame.Rect(-40, -40, W + 80, FLOOR_Y + 40).clip(old))
        pic = meme_image("yusuk_kurt", r.w, r.h)
        if pic is not None:
            s.blit(pic, r.topleft)
        else:
            draw_label(s, "유썩", r)
        s.set_clip(old)

    def hit(self, rect):
        x = int(self.x)
        return self.harmful and (pygame.Rect(x - 24, FLOOR_Y - 82, 48, 82).colliderect(rect) or pygame.Rect(x - 62, FLOOR_Y - 22, 124, 22).colliderect(rect))


class PhotoQuiz(Backdrop):
    """유썩TV 사진 문제: 풀밭 사진 + 오른쪽 위에 남은 시간"""

    def __init__(self):
        super().__init__("yusuk_field")
        self.left, self.rate = 10.0, 0.0

    def start(self, sec):                                # 10초를 sec초 만에 셈
        self.left, self.rate = 10.0, 10.0 / sec

    def update(self, g, dt):
        self.left = max(0.0, self.left - self.rate * dt)

    @keep_colors
    def draw_top(self, g, s):
        r = pygame.Rect(W // 2 - 80, 150, 160, 62)
        pygame.draw.rect(s, (0, 0, 0), r)
        t = text_outline(f"0:{math.ceil(self.left):02d}", 44)
        s.blit(t, t.get_rect(center=r.center))


class FallTower:
    """뭉탱이월드 추락탑: 화면 2장 길이 탑을 시간 안에 떨어져 내려가기. 바닥에 닿으면 한 바퀴 끝.
    round = 몇 바퀴째 (0 = 아직 시작 전, 둘째 바퀴는 좌우가 뒤집힘), cam = 화면이 내려온 만큼, falling = 떨어지는 중"""

    def __init__(self):
        self.round = 0
        self.cam = 0
        self.falling = False
        self.beat = 0.0
        self.left = 0.0              # 남은 박자
        self.stones = []             # (Solid, 탑에서의 y)
        self.sky = None

    def start(self, g):
        """맨 위에서 새 바퀴 시작"""
        flip = self.round % 2 == 1
        self.left = self.time = TOWER_TIME[min(self.round, len(TOWER_TIME) - 1)]
        self.round += 1
        self.cam = 0
        self.falling = True
        floor = g.solids[0]
        floor.gone, floor.blink = False, 0.0
        g.solids = [floor]
        self.stones = [(floor, FLOOR_Y + TOWER_LEN)]
        for x, y, w, h in TOWER_STONES:
            self.stones.append((g.add_solid((W - x - w if flip else x, y, w, h)), y))
        for img, way, at, a, b, size, go, first in (TOWER_MEMES2 if flip else TOWER_MEMES):
            if flip and way == "down":
                at = W - at
            elif flip:
                a, b = W - a, W - b
            g.add(TowerMeme(self, img, way, at, a, b, size, go, first))
        g.py, g.vy = 0.0, min(g.vy, 600.0)
        self.place()

    def place(self):
        for so, y in self.stones:
            so.rect.y = y - self.cam

    def update(self, g, dt):
        was = int(self.beat)
        self.beat += dt / TOWER_BEAT
        tick = int(self.beat) != was
        if tick:
            g.sfx("towerhigh" if int(self.beat) % 2 else "towerlow")
        if not self.round:
            return
        d = g.py - 230                             # 화면이 나를 따라 내려감 (위로는 안 올라감)
        if d > 0:
            step = min(TOWER_LEN - self.cam, math.ceil(max(d * min(1.0, dt * 9), g.py - 430)))
            self.cam += step
            g.py -= step
            for it in g.heals:
                it.y -= step
            self.place()
        if not self.falling:
            return
        self.left -= dt / TOWER_BEAT
        if tick and self.left < 6:                 # 얼마 안 남으면 째깍째깍
            g.sfx("tick")
        if g.on_ground and g.standing_on_floor():
            self.falling = False
        elif self.left <= 0:                       # 시간 초과: 한 대 맞고 바닥으로
            g.get_hit()
            self.cam = TOWER_LEN
            self.place()
            g.px, g.py, g.vy, g.on_ground, g.jumps = W / 2, float(FLOOR_Y), 0.0, True, 0
            self.falling = False

    def block_side(self, g, prev_x):
        """벽 옆면에 막히기: 벽 밖에 있다가 안으로 들어가려고 하면 옆에 딱 붙음"""
        half = PLAYER_SIZE / 2
        for so, _ in self.stones[1:]:
            r = so.rect
            if r.h > TOWER_WALL and g.py > r.top + 1 and g.py - PLAYER_SIZE < r.bottom:
                if prev_x <= r.left - half < g.px:
                    return r.left - half
                if prev_x >= r.right + half > g.px:
                    return r.right + half
        return g.px

    @staticmethod
    def make_sky():
        """밤 놀이공원 하늘 (화면보다 천천히 움직임)"""
        n = H + TOWER_LEN // 2
        s = pygame.Surface((W, n)).convert()
        for y in range(0, n, 4):
            k = y / n
            s.fill((int(12 + 14 * k), int(18 + 44 * k), int(52 + 42 * k)), (0, y, W, 4))
        for i in range(110):
            x, y, r = (i * 379 + 57) % W, (i * i * 97 + i * 61) % (n - 160), 1 + i % 2
            pygame.draw.circle(s, (150, 190, 225) if i % 3 else (225, 240, 255), (x, y), r)
        pygame.draw.circle(s, (226, 238, 250), (130, 210), 38)
        pygame.draw.circle(s, (15, 27, 62), (148, 200), 34)
        for i in range(9):                         # 천막 지붕들
            x, top = i * 128 - 20, n - 70 - (i * 37) % 60
            pygame.draw.polygon(s, (11, 30, 56), [(x - 20, n - 34), (x + 64, top), (x + 148, n - 34)])
            pygame.draw.rect(s, (11, 30, 56), (x, n - 36, 128, 36))
        return s

    @keep_colors
    def draw(self, g, s):
        if self.sky is None:
            self.sky = self.make_sky()
        up = self.cam // 2
        s.blit(self.sky, (0, -up))
        lamp = ((130, 230, 255), (255, 244, 170), (185, 160, 255))
        n = int(self.beat)
        cx, cy, r = 770, 560 - up, 190             # 대관람차 (박자에 맞춰 전구가 돎)
        for i in range(12):
            a = self.beat * 0.06 + i * math.tau / 12
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            pygame.draw.line(s, (36, 74, 112), (cx, cy), (x, y), 3)
            pygame.draw.circle(s, lamp[(i + n) % 3], (int(x), int(y)), 6)
        pygame.draw.circle(s, (36, 74, 112), (cx, cy), r, 4)
        for k, y0 in enumerate((40, 420)):         # 전구 줄
            pts = [(x, y0 - up + 60 * math.sin(x / W * math.pi)) for x in range(0, W + 1, 64)]
            pygame.draw.lines(s, (36, 74, 112), False, pts, 2)
            for i, (x, y) in enumerate(pts):
                pygame.draw.circle(s, lamp[(i + n + k) % 3], (int(x), int(y) + 6), 4)
        t = text_outline("뭉탱이월드", 84, (62, 112, 160), (14, 26, 60))
        s.blit(t, (W // 2 - t.get_width() // 2, 290 - up))
        for so, _ in self.stones[1:]:              # 주황 발판
            r = so.rect
            if -r.h < r.y < H:
                pygame.draw.rect(s, TOWER_ORANGE, r)
                pygame.draw.rect(s, TOWER_EDGE, (r.x, r.y, r.w, 4))
        glow = pygame.Surface((90, 90), pygame.SRCALPHA)   # 내 자리가 잘 보이게 뒤에서 비추는 불빛
        for r, a in ((44, 28), (32, 46), (22, 70)):
            pygame.draw.circle(glow, (225, 245, 255, a), (45, 45), r)
        s.blit(glow, (int(g.px) - 45, int(g.py - PLAYER_SIZE / 2) - 45))
        if self.falling:                           # 남은 시간 막대 (오른쪽 위)
            left = max(0.0, self.left)
            col = (255, 70, 120) if left < 6 else (130, 230, 255)
            pygame.draw.rect(s, (10, 16, 40), (W - 224, 50, 208, 16), border_radius=8)
            pygame.draw.rect(s, col, (W - 220, 54, int(200 * left / self.time), 8), border_radius=4)
            t = text_outline(f"남은 시간 {left * TOWER_BEAT:.1f}초", 20)
            s.blit(t, (W - 18 - t.get_width(), 68))


class Solid:
    """바닥/발판 (blink 동안 깜빡이다가 사라짐)"""

    def __init__(self, rect, is_floor=False):
        self.rect = pygame.Rect(rect)
        self.is_floor = is_floor
        self.hidden = False                              # True면 밟히기만 하고 그림은 따로 그림 (바위산)
        self.gone = False
        self.blink = 0.0
        self.gone_t = 0.0

    def update(self, dt):
        self.gone_t = self.gone_t + dt if self.gone else 0.0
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
        self.picked = set()          # 맵 고르기 화면에서 체크한 맵
        self.pick_cur = 0            # 키보드로 가리키는 칸
        self.pool = None             # 이번 판에 나올 맵 (None = 전부 랜덤)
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
        self.basement_text = True
        self.tower = None            # 추락탑 (뭉탱이월드 추락탑 때만)
        duck_music(False)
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
        self.glitch = 0.0            # 해킹 화면 지지직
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
        lines = self.pattern_lines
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

    def sfx(self, name):
        play_sound(name)

    # ═════════════════════ 패턴들 (yield 숫자 = 그만큼 기다리기) ═════════════════════
    def p_rain(self):
        """밈 1: 보글보글 비눗방울인 척 → 변화구! → 김성근 응원가 '예 예 예 예예예' 박자 맞춰 글자 비"""
        txt = PATTERN_TEXT["rain"]
        self.say(0)
        for rnd in range(3):
            xs = random.sample(range(80, W - 80, 120), 2 + rnd)
            for x in xs:
                self.warn((x - 34, 0, 68, FLOOR_Y), 0.6)
            yield 0.6
            for x in xs:
                self.add(Bubble(x, FLOOR_Y + 20, 30, -300 - rnd * 40))
            self.sfx("bubble")
            yield 0.9
            if rnd == 1:
                self.say(1)
        yield 0.5
        # ── 변화구! ──
        for h in self.hazards:
            if isinstance(h, Bubble):
                h.pop(self)
        self.pattern_name = txt.get("name2", txt["name"])
        self.pattern_name_t = 2.6
        self.popup("변화구!!", W / 2, 200, (255, 230, 90), 84, 1.3)
        self.flash, self.shake = 0.3, 0.5
        self.sfx("switch")
        self.say(2)
        yield 1.1
        # 예 · 예 · 예 · 예예예  (박자 맞춰서)
        beat = 0.4
        for bar in range(3):
            if bar == 1:
                self.say(3)
            singles = random.sample(range(70, W - 70, 110), 3)
            d = random.choice((-1, 1))
            x0 = random.randrange(180, W - 180)
            events = [(0, singles[0]), (1, singles[1]), (2, singles[2]),
                      (3, x0 - d * 110), (3.5, x0), (4, x0 + d * 110)]
            prev = 0
            for bt, x in events:
                yield (bt - prev) * beat
                prev = bt
                self.drop_ye(x)
            yield (5.5 - prev) * beat
        self.say(4)
        x = clamp(self.px, 110, W - 110)
        self.warn((x - 100, 0, 200, FLOOR_Y), 0.9)
        yield 0.9
        self.add(Box(x, -110, 200, 180, vy=1100, label="사랑해", img="rain"))
        self.sfx("ye")
        yield 1.4

    def drop_ye(self, x, lead=0.6):
        self.warn((x - 40, 0, 80, FLOOR_Y), lead)
        self.add(Later(lead, lambda: Box(x, -50, 80, 80, vy=1000, label=self.word(), img="rain"), "ye"))

    def p_charge(self):
        """밈 2: 춘잣! 버스 정류장에 사람들이 뭉탱이로 서 있는데, 춘잣맨이 "지 혼자!" 퀵무브로 사이를 휙 새치기
        마지막은 3연속 춘잣"""
        self.say(0)
        crowd = self.add(Crowd())
        yield 0.6
        side = random.choice((-1, 1))
        for i in range(6):
            if i == 3:
                self.say(1)                        # 빠르게 춘잣!
            tell = 0.7 if i < 3 else 0.45
            self.warn((0, FLOOR_Y - 62, W, 62), tell)
            self.add(Chaser(side, tell))
            self.popup("춘잣!", 70 if side < 0 else W - 70, FLOOR_Y - 100, (255, 230, 90), 30, 0.8)
            self.sfx("chunjat")
            yield tell + 1.2
            side = random.choice((-1, 1))
        self.say(2)                                # 퀵무브로 춘잣! (3연속)
        self.warn((0, FLOOR_Y - 62, W, 62), 0.6)
        for k in range(3):
            self.add(Chaser(side, 0.6 + k * 0.62))
        self.popup("3연속 춘잣!", W / 2, FLOOR_Y - 130, (255, 230, 90), 34, 1.2)
        self.sfx("chunjat")
        yield 3.0
        crowd.leave()
        yield 0.6

    def p_laser(self):
        """밈 3: 너 내가 이런 거 하지 말라고 했지?! 카페 댓글에 혀 짤이 도배돼서 스크롤처럼 내려옴 → 화난 얼굴이 버럭!
        (버럭하면 바닥으로 충격파가 퍼지고 화면의 혀 짤은 싹 사라짐)"""
        self.say(0)
        for i in range(6):                         # ① 혀 짤 도배 (한 줄씩)
            x = clamp(self.px + random.uniform(-90, 90), 50, W - 50) if i % 2 == 0 else random.uniform(50, W - 50)
            self.tongue(x, 0.7, 520)
            yield 0.55
        yield 0.6
        self.say(1)                                # ② 버럭!
        face = self.add(Glare(W / 2, 170))
        yield 0.5
        yield from self.shout(face, 0.8, 1)
        yield 0.8
        for i in range(4):                         # ③ 더 빠르게, 두 줄씩
            for x in (random.uniform(50, W / 2 - 40), random.uniform(W / 2 + 40, W - 50)):
                self.tongue(x, 0.6, 640)
            yield 0.75
        self.say(2)
        face.move_to(clamp(self.px, 150, W - 150))
        yield 0.3
        yield from self.shout(face, 0.7, 2)        # 마지막은 두 번 연속 버럭
        face.leave()
        yield 0.9
        smile = self.add(Actor("laser_smile", W / 2, 135, 180))   # ④ 갑자기 웃으면서 "하라고 했지 ㅎㅎ" → "하라고 했었나?"
        yield 0.5
        cols = [W * (i + 0.5) / 14 for i in range(14)]
        for rnd in range(2):                       # 대사마다 혀 짤이 한 칸만 빼고 다 내려옴
            smile.caption = self.pattern_lines[3 + rnd]
            self.sfx("switch")
            yield 1.5                              # 대사 먼저 읽을 시간
            near = [i for i in range(13) if 90 < abs((cols[i] + cols[i + 1]) / 2 - self.px) < 330]
            hole = random.choice(near)
            for i, x in enumerate(cols):
                if i not in (hole, hole + 1):
                    self.tongue(x, 1.15, 900)
            yield 2.3
        yield 0.6
        smile.leave()
        yield 0.8

    def tongue(self, x, warn, vy):
        """x 줄에 혀 짤 하나 (세로 빨간 경고 → 위에서 스크롤돼서 내려옴)"""
        self.warn((x - 34, 0, 68, FLOOR_Y), warn + 0.35)
        self.add(Later(warn, lambda: Tongue(x, vy), "tongue"))

    def shout(self, face, warn, times):
        """화난 얼굴 부들부들 → 버럭! 혀 짤 싹 지우고 바닥 양쪽으로 충격파 (점프)"""
        for k in range(times):
            face.charge = warn
            fx = face.tx
            self.warn((0, FLOOR_Y - 50, W, 50), warn)
            self.sfx("glare")
            yield warn
            for h in self.hazards:
                if isinstance(h, Tongue):
                    h.dead = True
                    self.burst(h.x, clamp(h.y, 40, FLOOR_Y - 20), PINK, 6)
            self.popup("하지 말라고 했지?!", fx, face.y + face.r + 30, (255, 90, 120), 30, 0.9)
            self.shake = max(self.shake, 0.5)
            self.sfx("thud")
            self.add(Wave(fx - 20, -1, 560))
            self.add(Wave(fx + 20, 1, 560))
            yield 0.9

    def p_collapse(self):
        """밈 4: 바닥이 꺼지면 아래는 방음부스 지하실. 위에서 상황극 총·망치(원본: 망치와 총으로 처리), 배급 치킨이
        내 쪽으로, 또는 발판에 맞아서 무너뜨림"""
        self.say(0)
        plats = [self.add_solid((90 + i * 230, 380 - (i % 2) * 55, 150, 16)) for i in range(4)]
        yield 0.4
        floor = self.solids[0]
        floor.blink = 1.6
        self.popup("바닥 조심!", W / 2, FLOOR_Y - 40, (255, 200, 120), 30, 1.6)
        yield 2.0
        self.say(1)
        for rnd in range(7):
            for p in plats:                       # 오래 사라진 발판은 다시 생김
                if p.gone and p.gone_t > 1.6:
                    p.gone = False
            ok = [p for p in plats if not p.gone and p.blink <= 0]
            standing = None
            for p in ok:
                r = p.rect
                if r.left - 10 <= self.px <= r.right + 10 and abs(self.py - r.top) < 4:
                    standing = p
            target = None
            if len(ok) >= 2:
                target = standing if standing and random.random() < 0.7 else random.choice(ok)
            if target:                            # 발판 쏘기 → 무너짐
                x = target.rect.centerx + random.uniform(-40, 40)
                self.shoot(x, 0.7, target, random.choice(("bullet", "hammer", "chicken")))
            if rnd >= 2:                          # 아무 데나 한 발 더
                x = random.randrange(60, W - 60)
                self.shoot(x, 0.75, None, ("bullet", "hammer", "chicken")[rnd % 3])
            yield 1.45
            if rnd == 3:
                self.say(2)
        yield 0.8
        for p in plats:
            p.gone, p.blink = False, 0.0
        yield 0.4
        floor.gone = False
        floor.blink = 0
        self.burst(W / 2, FLOOR_Y, PLATFORM_COLOR, 20)
        yield 0.8
        for p in plats:
            p.blink = 0.6
        yield 0.8
        self.solids = [s for s in self.solids if s.is_floor]

    def shoot(self, x, warn, target=None, kind="bullet"):
        """x 위치에 위에서 아래로 총알 / 망치 / 배급 치킨 한 개 (세로 빨간 경고 → 탕! / 휙!)"""
        hw = {"bullet": 22, "hammer": 28}.get(kind, 32)    # 큰 건 경고도 두껍게
        bottom = target.rect.top if target else FLOOR_Y
        start = 92.0 + 40 if kind == "bullet" else -40.0
        speed = {"bullet": BULLET_SPEED, "hammer": HAMMER_SPEED}.get(kind, CHICKEN_SPEED)
        self.warn((x - hw, 0, hw * 2, bottom), warn + (bottom - start) / speed)   # 떨어지는 동안도 표시
        if kind == "bullet":
            gun = self.add(Gun(x, warn))

            def fire():
                gun.fired = 0.25
                return Bullet(x, start, target)
            self.add(Later(warn, fire, "gun"))
        else:
            if kind == "chicken":
                self.popup("배급!", x, 60, (255, 220, 140), 24, 0.9)
            self.add(Later(warn, lambda: Bullet(x, start, target, kind), kind))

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
        """밈 6: 통통 튀는 노란 테니스공"""
        self.say(0)
        n = 4
        for i in range(n):
            x = random.choice((120, W - 120)) + random.uniform(-50, 50)
            y = random.uniform(110, 230)
            self.warn((x - 40, y - 40, 80, 80), 0.6, circle=True)
            yield 0.6
            self.add(Ball(x, y, random.choice((-1, 1)) * random.uniform(220, 330), -200, 34,
                          label=self.word(), img="bounce", gravity=1400, bounce=True, life=9.0 - i * 0.9,
                          color=TENNIS_COLOR, snd="tennis"))
            self.sfx("tennis")
            yield 0.5
            if i == 1:
                self.say(1)
        yield 2.5
        self.say(2)
        yield 3.5

    def p_conveyor(self):
        """밈 7: 의자자님. 케인이 자리 비우면 의자자님이 대리방송 → 도네가 쉼 없이 들어옴(위에서 떨어짐)
        → 집 다녀오기: 마하 9 (케인이 엄청 빠르게 돌아옴). 느타리리님은 죄송합니다 패턴으로 옮김"""
        self.say(0)                                # 의자자님 한판 해요
        cx = W * 0.25 if self.px > W / 2 else W * 0.75   # 내가 없는 쪽에 의자자님이 앉아 있음
        self.warn((cx - 34, FLOOR_Y - 66, 68, 66), 0.8)
        yield 0.8
        chair = self.add(Chair(1, 0.0))
        chair.x, chair.seen_floor = cx, True
        self.popup("대리방송 중", cx, FLOOR_Y - 90, (255, 220, 120), 26, 1.4)
        yield 1.0
        for i in range(7):                         # 도네가 쉼 없이 들어옴
            x = clamp(self.px + random.uniform(-60, 60), 60, W - 60) if i % 2 == 0 else random.uniform(60, W - 60)
            self.warn((x - 30, 0, 60, FLOOR_Y), 0.7)
            self.add(Later(0.6, lambda x=x: Box(x, -30, 64, 34, vy=820, label=self.word()), "coin"))
            yield 0.5
        yield 0.6
        self.say(1)                                # 집 다녀오기: 마하 9
        for k in range(3):
            side = random.choice((-1, 1))
            self.warn((0, FLOOR_Y - 52, W, 52), 0.7)
            self.popup("마하 9", 90 if side < 0 else W - 90, FLOOR_Y - 90, (150, 210, 255), 28, 0.8)
            yield 0.7
            self.add(Runner(side, 1500))
            self.sfx("dash")
            yield 0.9
        chair.speed = 500.0                        # 의자자님 퇴근
        self.sfx("chair")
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

    def p_mung(self):
        """뭉탱이 (무빙맨 원본 손동작 그대로, 3번 반복 + 갈수록 빨라짐)
        뭉탱이로 있다가~ : 두 손이 내 자리로 와서 손바닥 마주 보고 빙글빙글 (빨간 표시 보고 비키기)
        유링게숭        : 양옆으로 확 펼쳐짐 (바닥 쪽이라 점프로 넘기) → 끝에서 어깨 높이로 올라가 손바닥 쫙
        아이그냥        : 높은 데서 다시 가운데로 모임 (가만히 있으면 안 맞음) → 다시 빙글빙글
        3번째는 원본처럼 "유링게숭 아이"에서 뚝 끊기고 손이 사라짐"""
        low, high = FLOOR_Y - 48, FLOOR_Y - 205
        cx = clamp(self.px, 150, W - 150)
        hands = [self.add(MungHand(cx - 30, -80, True)), self.add(MungHand(cx + 30, -80, False))]
        for h in hands:
            h.roll(cx, high)
        for rnd in range(3):
            fast = 1 + rnd * 0.15
            # 1) 뭉탱이로 있다가~
            self.say(0)
            self.sfx("squish")
            self.warn((cx - 120, FLOOR_Y - 150, 240, 150), 0.75 / fast)
            yield 0.75 / fast
            for h in hands:
                h.roll(cx, low)
            self.sfx("squish")
            self.warn((0, FLOOR_Y - 105, W, 105), 0.9 / fast)
            yield 0.9 / fast
            # 2) 유링게숭
            self.say(1)
            self.sfx("scatter")
            for h in hands:
                h.kind, h.wiggle = "open", True
                ex = 70 if h.left else W - 70
                h.move_to(ex, low, abs(ex - h.x) / (950 * fast))
            yield max(h.dur for h in hands)
            for h in hands:
                h.move_to(h.x, high, 0.22)
            yield 0.35
            if rnd == 2:                 # 원본도 3번째는 "유링게숭 아이" 하다가 뚝!
                self.say(3, 1.0)
                for h in hands:
                    h.kind, h.wiggle = "side", False
                    h.move_to(W / 2 + (-60 if h.left else 60), high, 0.9)
                yield 0.22
                for h in hands:
                    h.vanish()
                self.burst(hands[0].x, high, PINK_LIGHT, 10)
                self.burst(hands[1].x, high, PINK_LIGHT, 10)
                yield 0.8
                break
            # 3) 아이그냥
            self.say(2)
            self.warn((0, high - 55, W, 110), 0.45 / fast)
            yield 0.45 / fast
            cx = clamp(self.px, 150, W - 150)
            self.sfx("swat")
            for h in hands:
                h.kind, h.wiggle = "side", False
                tx = cx + (-30 if h.left else 30)
                h.move_to(tx, high, abs(tx - h.x) / (950 * fast))
            yield max(h.dur for h in hands)
            for h in hands:
                h.roll(cx, high)

    def p_roach(self):
        """새 패턴: 방송 도중 나타난 불청객 (바퀴벌레가 바닥을 막 기어다님)"""
        self.say(0)
        roaches = []
        for i in range(2):
            side = random.choice((-1, 1))
            ex = 30 if side < 0 else W - 30
            self.warn((ex - 40, FLOOR_Y - 60, 80, 80), 0.6, circle=True)
            yield 0.6
            roaches.append(self.add(Roach(-30 if side < 0 else W + 30, FLOOR_Y, -side)))
            self.sfx("roach")
            yield 0.9
        self.say(1)
        self.popup("흐악!", W / 2, 200, (255, 120, 170), 64, 1.0)
        self.sfx("shriek")
        for i in range(2):
            fx = random.randrange(80, W - 80)
            if abs(fx - self.px) < 90:
                fx = int(clamp(fx + 260, 80, W - 80))
            self.warn((fx - 30, 0, 60, FLOOR_Y), 0.7)
            yield 0.7
            roaches.append(self.add(Roach(fx, -20, random.choice((-1, 1)), fall=True)))
            yield 0.8
        yield 1.5
        self.say(2, 3.0)
        words = PATTERN_TEXT["roach"]["words"] or [""]
        for i, wd in enumerate(words):
            side = -1 if i % 2 == 0 else 1
            low = i % 2 == 0
            y0, h = (FLOOR_Y - 56, 56) if low else (FLOOR_Y - 165, 80)
            self.warn((0, y0, W, h), 0.7)
            yield 0.7
            w = max(110, len(wd) * 30 + 30)
            self.add(Box(-w if side < 0 else W + w, y0 + h / 2, w, h, vx=-side * 880, label=wd, img="roach_text", shatter=False))
            self.sfx("dash")
            yield 0.85
        for r in roaches:
            r.leave()
        yield 1.4

    def p_train(self):
        """새 패턴: 열차를 놓친 승객을 보고 활짝 웃는 나 — 열차는 발판 위로, 뛰어오는 승객은 점프"""
        self.say(0)
        for i in range(3):
            self.add_solid((92 + i * 330, 360, 180, 16))
        yield 0.6
        side = random.choice((-1, 1))
        self.warn((0, FLOOR_Y - 80, W, 80), 1.3)
        self.popup("발판 위로!", W / 2, 300, (255, 200, 120), 30, 1.2)
        yield 1.3
        self.add(Train(side, 620, 680))
        self.sfx("train")
        yield 2.6
        self.say(1)
        side = -side
        self.warn((0, FLOOR_Y - 80, W, 80), 1.1)
        yield 1.1
        self.add(Train(side, 520, 760))
        self.sfx("train")
        yield 0.5
        self.runner(side, 430)
        yield 2.3
        self.say(2)
        side = random.choice((-1, 1))
        self.warn((0, FLOOR_Y - 80, W, 80), 1.0)
        yield 1.0
        self.add(Train(side, 700, 860))
        self.sfx("train")
        yield 0.6
        self.runner(side, 470)
        yield 0.55
        self.runner(side, 540)
        yield 2.6

    def runner(self, side, speed):
        ex = 40 if side < 0 else W - 40
        self.warn((ex - 40, FLOOR_Y - 60, 80, 60), 0.4)
        self.popup("못탔어ㅋㅋ", clamp(ex, 90, W - 90), FLOOR_Y - 110, (150, 210, 255), 26, 0.9)
        self.add(Later(0.4, lambda: Runner(side, speed)))

    def p_hack(self):
        """새 패턴: 클로버핏 비트코인 해킹 — 다운로드 막대 + 클로버 → 해킹!! 지지직 → 코인이 날아감"""
        self.say(0)
        self.add(Progress(3.6))
        for i in range(4):                         # 다운로드 중에 클로버가 떨어짐
            xs = [clamp(self.px + random.uniform(-50, 50), 60, W - 60)] + random.sample(range(80, W - 80, 140), 1 + i // 2)
            for x in xs:
                self.warn((x - 30, 0, 60, FLOOR_Y), 0.6)
            yield 0.6
            for x in xs:
                self.add(Ball(x, -30, 0, 820, 24, kind="clover"))
            self.sfx("tick")
            yield 0.3
        self.say(1)                                # 해킹!!
        self.glitch, self.flash, self.shake = 0.9, 0.35, 0.7
        self.popup("해킹!!", W / 2, 230, (255, 60, 60), 90, 1.2)
        self.sfx("hack")
        yield 0.5
        for rnd in range(3):                       # 깨진 화면 조각
            for i in range(4 + rnd):
                w, h = random.randint(90, 200), random.randint(60, 150)
                self.add(GlitchBox((random.randint(0, W - w), random.randint(60, FLOOR_Y - h), w, h), 0.65, 0.35))
            yield 1.1
            self.glitch = max(self.glitch, 0.25)
            self.sfx("hack")
        self.say(2)                                # 코인이 날아간다~
        for k in range(3):
            cx, cy = W / 2 + random.uniform(-200, 200), 130
            self.warn((cx - 40, cy - 40, 80, 80), 0.5, circle=True)
            yield 0.5
            off = random.uniform(0, math.tau)
            for i in range(10):
                a = off + math.tau * i / 10
                self.add(Ball(cx, cy, math.cos(a) * 270, math.sin(a) * 270, 13, kind="coin"))
            self.sfx("coin")
            yield 0.6
        for i in range(4):
            x = random.choice((100, W - 100))
            self.add(Ball(x, 120, random.choice((-1, 1)) * random.uniform(200, 300), -100, 20, kind="coin",
                          gravity=1300, bounce=True, life=4.0 - i * 0.4, snd="coin"))
            yield 0.35
        yield 3.4

    def p_contract(self):
        """새 패턴: 한탕이 등장! → 채팅 헉 도배 (빈 곳에 서기) → 계약서 깠다구!"""
        self.say(0)
        ht = self.add(Hopper(random.choice((-1, 1))))
        yield 0.3
        for i in range(4):                         # 한탕이가 내 자리로 통통
            x1 = clamp(self.px, 60, W - 60)
            dur = random.uniform(0.55, 1.0)        # 뛰어오는 속도도, 다음에 뛸 때까지 쉬는 시간도 매번 다름
            self.warn((x1 - 50, FLOOR_Y - 70, 100, 70), dur)
            ht.hop_to(x1, dur)
            yield dur + random.uniform(0.12, 0.8)
        ht.leave()
        self.say(1)                                # 헉 도배: 한 곳만 빼고 쏟아짐
        cols = list(range(35, W, 70))
        for rnd in range(3):
            near = [i for i in range(len(cols) - 1) if abs((cols[i] + cols[i + 1]) / 2 - self.px) <= 300]
            hole = random.choice(near or [0])
            safe = (cols[hole], cols[hole + 1])
            order = cols if rnd % 2 == 0 else cols[::-1]
            k = 0
            for x in order:
                if x in safe:
                    continue
                lead = 0.85 + k * 0.035
                self.warn((x - 33, 0, 66, FLOOR_Y), lead)
                self.add(Later(lead, lambda x=x: Box(x, -40, 60, 60, vy=1100, label=self.word() or "헉")))
                k += 1
            self.sfx("tick")
            yield 2.0
        self.say(2)                                # 계약서 팔랑팔랑
        for i in range(6):
            self.add(Paper(random.uniform(80, W - 80), vy=random.uniform(140, 190)))
            self.sfx("paper")
            yield 0.35
        yield 0.9
        x = clamp(self.px, 100, W - 100)           # 큰 계약서가 내 위로 → 깐다
        self.warn((x - 85, 0, 170, FLOOR_Y), 0.9)
        yield 0.9
        self.add(Paper(x, 160, 210, vy=900, sway=0, big=True))
        yield 2.0

    def p_leak(self):
        """누수 물맵: 에어컨 물방울 → 물 차오름(발판으로 피난) → 출렁출렁 → 큰 파도 점프"""
        self.say(0)
        ac = self.add(Aircon(W / 2))
        yield 0.8
        for i in range(3):                              # ① 에어컨 물방울
            yield from self.ac_drip(ac, FLOOR_Y)
        yield 0.3
        self.say(1)                                     # ② 물이 차오름 → 발판 위로
        plats = [self.add_solid((70 + i * 242, 370, 170, 16)) for i in range(4)]
        for p in plats:
            self.burst(p.rect.centerx, p.rect.top, PLATFORM_COLOR, 8)
        self.warn((0, 432, W, FLOOR_Y - 432), 1.3)
        yield 1.3
        flood = self.add(Flood())
        flood.rise(432, 1.4)
        self.sfx("flood")
        self.shake = max(self.shake, 0.4)
        yield 1.5
        yield from self.ac_drip(ac, 432)
        self.say(2)                                     # ③ 출렁출렁 (한쪽이 확 올라감)
        side = random.choice((-1, 1))
        tilt = 250
        ww = int(W / 2 * (1 - 56 / tilt)) + 16           # 물이 발판 위로 넘치는 범위
        for i in range(3):
            wr = (0, 432 - tilt, ww, tilt) if side < 0 else (W - ww, 432 - tilt, ww, tilt)
            self.warn(wr, 0.85)
            ac.move_to(self.px)
            yield 0.25
            self.warn((ac.tx - 24, ac.ty + 20, 48, 372 - ac.ty - 20), 0.6)
            self.add(Later(0.6, lambda x=ac.tx: self._ac_drop(x), "drip"))
            yield 0.6
            flood.slosh(tilt if side < 0 else -tilt, 0.3)
            self.sfx("wave")
            yield 0.8
            flood.slosh(0, 0.35)
            yield 0.4
            side = -side
        yield 0.2
        self.say(3)                                     # ④ 마지막 큰 파도 (점프!)
        d = random.choice((-1, 1))
        self.warn((0, 260, 90, 172) if d > 0 else (W - 90, 260, 90, 172), 1.0)
        self.popup(">>>" if d > 0 else "<<<", 70 if d > 0 else W - 70, 230, (150, 210, 255), 34, 1.0)
        yield 1.0
        flood.big_wave(d, 150)
        self.sfx("wave")
        self.shake = max(self.shake, 0.5)
        yield 2.0
        flood.rise(FLOOR_Y + 40, 1.0)                    # 물 빠짐
        ac.leave()
        yield 1.1
        flood.dead = True
        for p in plats:
            p.blink = 0.6
        yield 0.8
        self.solids = [s for s in self.solids if s.is_floor]

    def ac_drip(self, ac, bottom):
        """에어컨이 내 위로 와서 물방울 하나"""
        ac.move_to(self.px + random.uniform(-40, 40))
        yield 0.25
        self.warn((ac.tx - 24, ac.ty + 20, 48, bottom - ac.ty - 20), 0.6)
        self.add(Later(0.6, lambda x=ac.tx: self._ac_drop(x), "drip"))
        yield 0.6

    def _ac_drop(self, x):
        d = Drop(x, None, 820)
        d.y = 140.0
        return d

    def p_mungtower(self):
        """뭉탱이월드 추락탑: 바닥이 열리면 화면 2장짜리 탑을 시간 안에 떨어져 내려가기. 두 바퀴 (둘째는 좌우 뒤집힘)
        빠른 길목엔 밈이 지나가고, 돌아가는 길은 안전하고, 막다른 주머니에 빠지면 시간을 잃음"""
        self.say(0)
        floor = self.solids[0]
        self.flash = 0.3
        tw = self.tower = FallTower()
        duck_music(True)                          # 배경음악이랑 박자가 안 섞이게 잠깐 줄임
        for i in range(len(TOWER_TIME)):
            floor.blink = 1.6 if i == 0 else 1.1
            self.popup("바닥 열린다!" if i == 0 else "한 바퀴 더!", W / 2, FLOOR_Y - 60, (255, 244, 170), 34, 1.2)
            self.sfx("switch")
            while not tw.falling:
                yield 0.02
            self.popup("밑으로 떨어져!", W / 2, 90, (255, 244, 170), 36, 1.2)
            while tw.falling:
                yield 0.02
            self.shake = max(self.shake, 0.3)
            self.sfx("thud")
            yield 0.5
        self.popup("도착!", W / 2, 220, (255, 244, 170), 46, 1.2)
        yield 0.9

    def huk(self, kane, warn, first=False):        # 헉: 빈칸 하나만 빼고 전부 위험 → 옆으로 달려서 빈칸으로
        kane.pose(True)
        kane.shaking = warn
        self.say(5, 1.2)
        spots = [x for x in (self.px + d * random.uniform(120, 260) for d in (-1, 1)) if 230 < x < W - 90]
        x = random.choice(spots) if spots else clamp(self.px, 230, W - 90)
        for a, b in ((0, x - 85), (x + 85, W)):
            self.add(Blast((int(a), 0, int(b - a), FLOOR_Y), warn, 0.28, "헉", snd="nosorry", size=64))
        if first:
            self.popup("빈칸으로!", x, FLOOR_Y - 100, (255, 230, 90), 30, warn)
        yield warn + 0.28 + 0.35

    @staticmethod
    def coin_mix(n):                               # 랜덤으로 섞되 둘 다 나오고, 같은 게 세 번 연속은 안 나오게
        while True:
            seq = [random.random() < 0.5 for _ in range(n)]
            if len(set(seq)) == 2 and all(len(set(seq[i:i + 3])) == 2 for i in range(n - 2)):
                return seq

    def p_sorry(self):
        """죄송합니다 / 안 죄송해. 크로마키 앞에 양복 입고 선 케인 (원본 영상 그대로, 왼쪽 아래 느타리리)
        죄송합니다 = 위쪽 전부 위험 → 바닥에 가만히.  안 죄송해! = 바닥 위험 → 점프.  헉 = 빈칸 하나만 안전 → 달려가기.
        순서는 매번 랜덤. 느타리리님은 맵 내내 왼쪽 아래에 있음"""
        neuta = self.add(Neuta())
        kane = self.add(SorryScreen())
        yield 0.7
        seen = set()
        for no in self.coin_mix(5):                # ① 죄송 / 안 죄송 랜덤
            yield from self.sorry(kane, no, 1.0, first=no not in seen)
            seen.add(no)
        lane = W / 8                               # ② 꾸벅 파도: 인사하면 바닥으로 파도가 지나감 → 점프
        for k in range(3):
            kane.pose(False)
            self.say(0, 1.0)
            for i in range(8):
                n = (i, 7 - i, int(abs(i - 3.5)))[k]     # 왼쪽부터 / 오른쪽부터 / 가운데서 양쪽으로
                self.add(Blast((int(i * lane), FLOOR_Y - 46, int(lane) + 1, 46), 0.8 + n * 0.15, 0.2, snd="wave"))
            yield 0.8 + (7 if k < 2 else 3) * 0.15 + 0.6
        for w in (300, 430, 560):                  # ③ 느타리리님이 왼쪽 아래 그 자리에서 더 자라남 → 오른쪽으로 피하기
            self.say(4, 1.2)
            warn = 1.05 + (w - 300) / 650
            neuta.grow(w, warn)
            yield warn + 0.95
        for no in self.coin_mix(5):                # ④ 섞어서 빠르게
            yield from self.sorry(kane, no, 0.72)
        seen = False
        for no in self.coin_mix(4):                # ⑤ 지금부터는.. → 안 죄송해(점프) / 헉(빈칸) 중에 랜덤
            self.say(2)
            kane.pose(False)
            self.warn((0, 0, W, FLOOR_Y - 70), 0.7)
            self.sfx("tick")
            yield 0.7
            if no:
                yield from self.sorry(kane, True, 0.8)
            else:
                yield from self.huk(kane, 1.0, first=not seen)
                seen = True
        kane.leave()
        neuta.dead = True
        yield 0.8

    def sorry(self, kane, no, warn, first=False):
        kane.pose(no)
        kane.shaking = warn if no else 0.0
        if first or no:
            self.say(1 if no else 0, 1.2)
        if no:
            self.add(Blast((0, FLOOR_Y - 54, W, 54), warn, 0.28, "안 죄송해!", snd="nosorry", size=32))
        else:
            self.add(Blast((0, 0, W, FLOOR_Y - 70), warn, 0.28, "죄송합니다", snd="sorry", size=52))
        if first:
            self.popup("점프!" if no else "바닥에 가만히!", W / 2, FLOOR_Y - 100, (255, 230, 90), 30, warn)
        yield warn + 0.28 + 0.35

    def standee_up(self, x, warn, stay=0.4):   # 저스틴 썩 등신대가 바닥에서 쑥
        self.add(Standee("standee", (x, FLOOR_Y + 160), (x, FLOOR_Y - 148), 300, warn, stay, (x - 112, 0, 224, FLOOR_Y)))

    def standee_push(self, d, warn, reach, stay=0.45):   # 등신대를 옆에서 부스로 밀어 넣기 (d = 1이면 왼쪽에서)
        h, half = 440, 208
        x = reach - half if d > 0 else W - reach + half
        self.add(Standee("standee", (-half - 20 if d > 0 else W + half + 20, FLOOR_Y - h / 2 + 6), (x, FLOOR_Y - h / 2 + 6), h, warn, stay,
                         (0 if d > 0 else W - reach, 0, reach, FLOOR_Y)))

    def p_justin(self):
        """저스틴 썩 등신대. 등신대가 쑥 → 옆에서 밀고 들어옴 → 벽 바나나 → 바나나 던지기 → 바나나냐 클로버냐 → 에취! H·T·X → 왕바나나"""
        self.say(0)
        for k in range(5):                         # ① 바닥에서 쑥 (뒤로 갈수록 하나 더)
            x = clamp(self.px, 115, W - 115)
            self.standee_up(x, 0.95 - k * 0.04)
            if k >= 2:
                self.standee_up(x + (330 if x < W / 2 else -330), 1.2 - k * 0.04)
            yield 1.4 if k < 2 else 1.6
        d = 1 if self.px < W / 2 else -1
        for k in range(4):                         # ② 부스에 넣듯이 옆에서 밀고 들어옴
            self.standee_push(d, 1.2 - k * 0.06, 600 + k * 40)
            yield 1.7
            d = -d
        self.say(1)                                # ③ 벽에 테이프로 붙인 바나나
        xs = [94 + i * 167 for i in range(6)]
        for rnd in range(2):
            for k, x in enumerate(random.sample(xs, 4 + rnd)):
                hang = 0.95 + k * 0.12
                self.warn((x - 42, 0, 84, FLOOR_Y), hang + 0.35)
                self.add(WallBanana(x, 84, hang))
            yield 2.1
        sun = self.add(Actor("standee", W - 130, FLOOR_Y - 300, 230))
        yield 0.5
        d = -1
        for k in range(6):                         # ④ 등신대가 바나나 던지기: 낮게 = 점프, 높게 = 가만히
            low = k % 2 == 0 if k < 2 else random.random() < 0.6
            y = FLOOR_Y - 26 if low else FLOOR_Y - 118
            sun.tx = 130 if d > 0 else W - 130
            sun.shaking = 0.75
            self.warn((0, y - 26, W, 52), 0.8)
            yield 0.8
            self.sfx("dash")
            self.add(SpinBanana(-40 if d > 0 else W + 40, y, d * 1150))
            yield 0.65
            d = -d
        self.say(2)                                # ⑤ 바나나 든 손 쪽이냐, 클로버 든 손 쪽이냐
        sun.tx = W / 2
        yield 0.6
        for k in range(4):
            left = self.px < W / 2 if k % 2 == 0 else random.random() < 0.5
            sun.tilt_to = 12 if left else -12      # 때릴 쪽으로 기울임
            self.add(Blast((0 if left else W // 2, 0, W // 2, FLOOR_Y), 1.35 - k * 0.05, 0.3, "바나나" if left else "클로버",
                           (255, 215, 60) if left else (70, 190, 90), "thud", 48))
            yield 1.75
        sun.tilt_to = 0
        cell = W / 8
        for rnd in range(3):                       # ⑥ 에취! = H (바닥, 점프) → T → X (한 칸씩 번갈아)
            self.say(3, 0.9)
            sun.shaking = 0.9
            self.add(Blast((0, FLOOR_Y - 48, W, 48), 0.95 - rnd * 0.05, 0.16, "H", size=36))
            yield 1.3
            self.say(4, 1.6)
            for k, txt in enumerate("TX"):
                for i in range((k + rnd) % 2, 8, 2):
                    self.add(Blast((int(i * cell), 0, int(cell), FLOOR_Y), 0.8, 0.24, txt, size=60))
                yield 1.0
        sun.leave()
        self.say(1)                                # ⑦ 왕바나나 + 양쪽 등신대
        x = clamp(self.px, 130, W - 130)
        self.warn((x - 90, 0, 180, FLOOR_Y), 1.3)
        self.add(WallBanana(x, 120, 1.0, 230))
        self.standee_up(x + (340 if x < W / 2 else -340), 1.3)
        yield 2.2

    def spray(self, taj, tx, half, warn, active=0.45, puddle=0.0):
        """타지리 입에서 tx 쪽 바닥으로 녹즙 (뿌릴 때마다 영상 속 동작을 되풀이)"""
        right = tx > taj.tx
        taj.shots.append((taj.age + warn, right))
        self.add(Mist(taj.mouth(right), tx, half, warn, active, puddle))

    def splash(self, taj, a, b, warn, active=0.6):
        """한방에 쏴악: a~b 바닥 전체에 큰 녹즙 줄기 하나"""
        right = (a + b) / 2 > taj.tx
        taj.shots.append((taj.age + warn, right))
        self.add(BigMist(taj.mouth(right), a, b, warn, active))

    def p_tajiri(self):
        """타지리가 녹즙(그린 미스트) 뿌리기. 노래 영상의 푸우! 동작만 여러 번
        조준 → 한방에 쏴악 (점점 넓게) → 부채꼴 번갈아 → 케인 난입 (매니저 케인이 녹즙 대신 맞은 날) → 타지리 둘이서 → 녹즙 비"""
        self.say(0)
        taj = self.add(Tajiri(W - 150))
        yield 0.8
        self.say(1)
        for k in range(3):                         # ① 나한테 푸우 (바닥에 잠깐 고여 있음)
            self.spray(taj, clamp(self.px, 90, W - 90), 85, 0.85, puddle=0.9)
            yield 1.2
        for k in range(2):                         # ② 한방에 쏴악 (내 자리에 넓게)
            x = clamp(self.px, 90, W - 90)
            self.splash(taj, max(0, x - 190), min(W, x + 190), 1.0)
            yield 1.8
        taj.tx = W / 2                             # ③ 화면을 거의 다 덮게 쏴악. 안 빨간 쪽으로 피하기
        yield 0.6
        for k in range(3):
            gap = random.uniform(130, 250)
            left = self.px > gap + 90 and (self.px > W - gap - 90 or random.random() < 0.5)
            if left:
                self.splash(taj, self.px - gap, W, 1.15, 0.7)
            else:
                self.splash(taj, 0, self.px + gap, 1.15, 0.7)
            yield 2.15
        for k in range(4):                         # ④ 부채꼴로 한 칸씩 걸러서, 번갈아
            for i in range(k % 2, 6, 2):
                self.spray(taj, W * (i + 0.5) / 6, W / 12 - 6, 0.95, 0.28)
            yield 1.3
        side = random.choice((-1, 1))              # ⑤ 케인 난입: 달려와서 붙잡음 → 녹즙이 빗나가서 케인이 맞음 → 눈 따가워서 비틀비틀
        for rnd in range(2):
            taj.tx, taj.ty = W / 2 + side * (W / 2 - 80), FLOOR_Y - 112
            self.popup("케인 난입!", W / 2, 170, (255, 230, 90), 40, 1.1)
            kane = self.add(KaneRun(side, taj.tx - side * 190, 0.95, random.uniform(620, 760)))
            yield 2.3
            order = random.sample(("high", "low"), 2)
            for i, kind in enumerate(order):       # 높게 = 바닥에 있기, 낮게 = 점프
                y0, y1 = (FLOOR_Y - 250, FLOOR_Y - 58) if kind == "high" else (FLOOR_Y - 50, FLOOR_Y)
                taj.shots.append((taj.age + 0.95, side < 0))
                self.add(SideMist((taj.tx - side * 52, taj.ty - 18), side < 0, y0, y1, 0.95, 0.32))
                yield 1.0 if i else 1.45
            moves, x = [], kane.x
            for i in range(4):                     # 어디로 갈지 매번 다름 (가끔 내 쪽으로)
                to = clamp(self.px if i % 2 == 0 else x + random.choice((-1, 1)) * random.uniform(220, 380), 60, W - 60)
                if abs(to - x) < 160:
                    to = x + (240 if x < W / 2 else -240)
                moves.append((to, random.uniform(0.5, 0.75), random.uniform(480, 640)))
                x = to
            moves.append((-90 if x < W / 2 else W + 90, 0.5, 600))
            kane.blind(moves)
            while not kane.dead:
                yield 0.05
            side = -side
        taj.tx, taj.ty = W - 150, 140              # ⑥ 타지리 둘이서 양쪽에서
        two = self.add(Tajiri(150))
        yield 0.7
        for k in range(4):
            x = clamp(self.px, 90, W - 90)
            self.spray((taj, two)[k % 2], x, 80, 0.85, 0.3)
            self.spray((two, taj)[k % 2], x + (240 if x < W / 2 else -240), 80, 1.15, 0.3)
            yield 1.6
        self.say(2)                                # ⑦ 녹즙 비 (안 빨간 칸으로)
        cell = W // 8
        for rnd in range(3):
            for t in (taj, two):
                t.shots.append((t.age + 1.15 - rnd * 0.1, t is two))
            near = [i for i in range(8) if abs((i + 0.5) * cell - self.px) < 300]
            safe = random.choice(near)
            for i in range(8):
                if i != safe:
                    self.add(Blast((i * cell, 0, cell, FLOOR_Y), 1.15 - rnd * 0.1, 0.35, "녹즙", GREEN, "mist", 34))
            yield 1.75
        taj.leave()
        two.leave()
        yield 0.7

    def rocks(self):                               # 바위산 두 개를 맵 처음부터 끝까지 세워 두기 (내가 선 자리는 피해서)
        out = []
        for side in (-1, 1):
            x = W / 2 + side * random.uniform(200, 260)
            w = random.uniform(140, 165)
            if abs(x - self.px) < w / 2 + 40:
                x = self.px + (w / 2 + 40) * (1 if x >= self.px else -1)
            out.append(self.add(RockMount(self, x, w, random.uniform(84, 100))))
        return out

    def p_bogoho(self):
        """죽을만큼 보고호 (케범수): 한쪽 팔 든 케인 로켓이 날아다님. 길은 안 보여주고 나오는 쪽에 느낌표만.
        나오는 때·쪽·높이가 매번 조금씩 다르고, 바위산 두 개가 처음부터 끝까지 길을 막고 서 있음"""
        rnd = random.uniform
        hills = self.rocks()
        self.say(0)
        yield 1.0
        self.say(1)
        for k in range(3):                         # 발사! 바닥에서 위로 쭉 (살짝 비스듬하게)
            x = clamp(self.px, 60, W - 60)
            for x in ((x,) if k < 2 else (x, x + (260 if x < W / 2 else -260))):
                self.add(Flyer([(x, FLOOR_Y + 130), (x, FLOOR_Y), (x + rnd(-130, 130), -170)], rnd(0.8, 1.1), 880))
            yield rnd(1.2, 1.75)
        for k in range(4):                         # ① 내 자리로 휙 내려왔다가 올라가기
            x0 = clamp(self.px + rnd(-60, 60), 120, W - 120)
            low, wide = rnd(40, 85), rnd(270, 390)
            pts = []
            for i in range(41):
                x = -80 + (W + 160) * i / 40
                pts.append((x, FLOOR_Y - low - 320 * min(1.0, abs(x - x0) / wide) ** 1.6))
            self.add(Flyer(pts[::random.choice((-1, 1))], rnd(0.8, 1.15), 775))
            yield rnd(1.8, 2.6)
        for k in range(3):                         # ② 양쪽에서 물결치면서 (두 번째는 조금 늦게)
            ph, late = rnd(0, math.tau), rnd(0, 0.45)
            for side in random.sample((1, -1), 2):
                mid, amp = rnd(300, 345), rnd(95, 125)
                pts = [(-80 + (W + 160) * i / 60, mid + side * amp * math.sin(i / 60 * math.tau * 1.5 + ph)) for i in range(61)]
                self.add(Flyer(pts[::side], 1.0 + late, 645))
                late = 0
            yield rnd(2.8, 3.4)
        self.say(2)                                # ③ 사방으로 튕기면서 날아다니기
        x, y = (70.0, 90.0) if self.px > W / 2 else (W - 70.0, 90.0)
        vx, vy = (1.0 if x < W / 2 else -1.0) * rnd(0.75, 0.95), rnd(0.52, 0.72)
        pts = [(x, y)]
        for _ in range(8):                         # 벽에 닿을 때마다 조금 다른 각도로 꺾이는 점
            tx = ((W - 50) if vx > 0 else 50) - x
            ty = ((FLOOR_Y - 46) if vy > 0 else 50) - y
            t = min(tx / vx, ty / vy)
            x, y = x + vx * t, y + vy * t
            pts.append((x, y))
            if t == tx / vx:
                vx = -vx
            else:
                vy = -math.copysign(rnd(0.52, 0.72), vy)
        fly = self.add(Flyer(pts, 1.0, 560))
        while not fly.dead:
            yield 0.05
        yield 0.5
        for h in hills:
            h.dead = True

    def p_yusuk(self):
        """유썩TV. 유! 썩! 챈트 → 사진 문제에서 튀어나오기 (안전한 칸으로는 앵클 락이 옴) → 앵클 락 → 저먼 수플렉스 3연속 → 앵글 슬램 → 전부 섞어서"""
        self.say(0)
        kurt = self.add(Actor("yusuk_thumb", W / 2, 190, 210))
        yield 0.6
        for k in range(6):                         # ① 유! 썩! (점점 빨라지고, 뒤 세 번은 앵클 락이 겹침)
            kurt.shaking = 0.4
            kurt.tx = clamp(self.chant(0.77 - k * 0.02, 0.44), 130, W - 130)
            if k >= 3:
                self.add(AnkleRush(1 if self.px > W / 2 else -1, 1.12, 1050))
            yield 1.4 if k < 3 else 1.95
        kurt.leave()
        quiz = self.add(PhotoQuiz())
        cell = W // 4
        for rnd in range(3):                       # ② 사진 문제: 0초에 유썩 셋이 튀어나옴. 남은 한 칸으로도 앵클 락이 지나감 (제자리 점프)
            self.say(1, 1.5)
            sec = 2.1 - rnd * 0.2
            quiz.start(sec)
            now = int(clamp(self.px // cell, 0, 3))
            safe = random.choice([i for i in range(4) if abs(i - now) == 1])
            bad = [i for i in range(4) if i != safe]
            random.shuffle(bad)
            d, speed = random.choice((-1, 1)), 1050
            far = (safe + 0.5) * cell + 130 if d > 0 else W + 130 - (safe + 0.5) * cell
            self.add(AnkleRush(d, max(0.5, sec + 0.34 - far / speed), speed))
            for k, i in enumerate(bad):            # 하나씩 빨개지고, 0초에 한꺼번에
                if k:
                    yield 0.3
                x = (i + 0.5) * cell
                self.add(Standee("yusuk_kurt", (x, FLOOR_Y + 120), (x, FLOOR_Y - 104), 215, sec - k * 0.3, 0.45, (i * cell, 0, cell, FLOOR_Y), "usuk"))
            yield sec - 0.6
            self.say(2, 1.2)
            yield 0.95
        quiz.dead = True
        self.say(3)                                # ③ 앵클 락: 발목 잡으러 옴. 하나 → 연달아 둘 → 양쪽에서
        d = random.choice((-1, 1))
        self.add(AnkleRush(d, 0.7, 1100))
        yield 1.3
        for n in range(2):
            self.add(AnkleRush(-d, 0.7 + n * 0.72, 1100))
        yield 2.1
        for side in (1, -1):
            self.add(AnkleRush(side, 0.75 if side == d else 1.5, 1100))
        yield 2.3
        self.say(4)                                # ④ 저먼 수플렉스 3연속: 내 자리부터 가운데 쪽으로 쾅 쾅 쾅
        for k in range(3):
            x = clamp(self.px, 128, W - 128)
            d = 1 if x < W / 2 else -1
            for n in range(3):
                self.kurt_slam(x + d * 300 * n, 0.72 + n * 0.34, 0.16)
            yield 1.75
        self.say(5)                                # ⑤ 앵글 슬램: 내 자리로 쾅 → 바닥이 울림 (점프) → 바로 다음
        for k in range(4):
            self.kurt_slam(clamp(self.px, 128, W - 128), 0.88 - k * 0.03, 0.2)
            self.add(Blast((0, FLOOR_Y - 40, W, 40), 1.32 - k * 0.03, 0.12, "쾅!", snd="thud", size=30))
            yield 1.65
        self.say(0)                                # ⑥ 마지막: 유! 썩! → 앵글 슬램 → 울림 → 앵클 락 쉴 틈 없이
        for k in range(3):
            self.chant(0.74, 0.44)
            yield 1.35
            self.kurt_slam(clamp(self.px, 128, W - 128), 0.86, 0.2)
            self.add(Blast((0, FLOOR_Y - 40, W, 40), 1.3, 0.12, "쾅!", snd="thud", size=30))
            self.add(AnkleRush(1 if self.px > W / 2 else -1, 1.62, 1100))
            yield 2.0
        yield 0.6

    def add_solid(self, rect):
        so = Solid(rect)
        self.solids.append(so)
        return so

    # 쿵쿵(stomp), 유썩TV(yusuk), 저스틴 썩(justin)은 뺌. 다시 넣으려면 아래 목록에 이름만 적으면 돼
    PATTERNS = ["rain", "charge", "laser", "collapse", "bounce", "conveyor", "bomb", "mung", "roach",
                "train", "hack", "contract", "leak", "mungtower", "sorry", "tajiri", "bogoho"]

    def next_pattern(self):
        pool = self.pool or self.PATTERNS
        n = min(2, len(pool) - 1)                 # 최근 맵은 빼기 (고른 맵이 적으면 덜 뺌)
        recent = self.last_keys[-n:] if n else []
        choices = [k for k in pool if k not in recent]
        key = random.choice(choices)
        self.last_keys.append(key)
        self.pattern_key = key
        self.pattern_name = PATTERN_TEXT[key]["name"]
        ls = PATTERN_TEXT[key]["lines"]           # 대사 세트가 여러 개면 이번 판에 쓸 세트 하나 고르기
        self.pattern_lines = random.choice(ls) if ls and isinstance(ls[0], list) else ls
        self.pattern_name_t = 2.2
        self.pattern_hit = False
        self.pattern = getattr(self, "p_" + key)()
        self.pattern_wait = 0.0

    def end_pattern(self):
        self.pattern = None
        self.conveyor = 0.0
        self.basement_text = True
        if self.tower:
            self.tower = None
            duck_music(False)
        self.solids = [s for s in self.solids if s.is_floor]
        for s in self.solids:
            s.gone, s.blink = False, 0.0
            s.rect = pygame.Rect(0, FLOOR_Y, W, H - FLOOR_Y)
        for h in self.hazards:
            if isinstance(h, (Chaser, Crowd, Chair, Roach, Glare, Hopper, Aircon, Actor)) and not h.dead:
                h.leave()
        if not self.pattern_hit:
            bonus = WOW_BASE * (1 + int(self.score // 1250))
            self.score += bonus
            self.popup(random.choice(WOW_TEXTS), W / 2, 220, (255, 230, 90), 64, 1.6)
            self.sfx("wow")
            self.popup(f"+{bonus}", W / 2, 290, (255, 255, 255), 34, 1.6)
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
        self.sfx("jump")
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
        self.glitch = max(0.0, self.glitch - dt)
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
            self.popup(txt, W / 2, 160, (255, 120, 170), 50, 2.5)
            self.flash = 0.4
            self.sfx("speedup")

        self.update_player(wdt, keys)               # 캐릭터도 같은 배속

        # 패턴 진행
        if self.tower:
            self.tower.update(self, wdt)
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
                self.sfx("heal")
                self.burst(it.x, it.y - 16, HEAL_COLOR, 14)
        self.heals = [it for it in self.heals if not it.dead]

        self.update_fx(dt)

        # 맞았나?
        if self.inv <= 0:
            hb = pr                       # 그려진 네모 그대로가 히트박스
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
        prev_y, prev_x = self.py, self.px
        self.px = clamp(self.px + self.vx * dt, PLAYER_SIZE / 2, W - PLAYER_SIZE / 2)
        if self.tower:
            self.px = self.tower.block_side(self, prev_x)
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
        if self.tower:                            # 추락탑: 열린 바닥으로 떨어지면 탑 맨 위로
            if self.py > H + PLAYER_SIZE:
                self.tower.start(self)
        elif self.py > H + 60:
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
        self.sfx("hit" if self.hp > 0 else "gameover")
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
            if self.pool is None and self.score > self.best:   # 맵 골라서 한 판은 최고 기록에 안 넣음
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

    # ---------- 맵 고르기 ----------
    def open_select(self):
        self.state = SELECT

    def toggle_pick(self, i):
        self.pick_cur = i
        self.picked ^= {self.PATTERNS[i]}

    def start_all(self):                       # 원래대로 전부 랜덤
        self.pool = None
        self.reset()
        self.state = PLAYING

    def start_picked(self):                    # 고른 맵만 (전부 골랐으면 원래 게임이랑 똑같음)
        if not self.picked:
            return
        pool = [k for k in self.PATTERNS if k in self.picked]
        self.pool = pool if len(pool) < len(self.PATTERNS) else None
        self.reset()
        self.state = PLAYING

    def click(self, x, y):
        if self.state == SELECT:
            for i in range(len(self.PATTERNS)):
                if pick_cell(i).collidepoint(x, y):
                    self.toggle_pick(i)
                    return
            if GO_BTN.collidepoint(x, y):
                self.start_picked()
            elif CLEAR_BTN.collidepoint(x, y):
                self.picked.clear()
            elif BACK_BTN.collidepoint(x, y):
                self.state = TITLE
        elif PICK_BTN.collidepoint(x, y):
            if self.state in (TITLE, PAUSED) or (self.state == GAME_OVER and self.dead_t > 0.8):
                self.open_select()

    def select_key(self, k):
        n = len(self.PATTERNS)
        move = {pygame.K_LEFT: -1, pygame.K_a: -1, pygame.K_RIGHT: 1, pygame.K_d: 1,
                pygame.K_UP: -PICK_COLS, pygame.K_w: -PICK_COLS, pygame.K_DOWN: PICK_COLS, pygame.K_s: PICK_COLS}
        if k in move:
            if 0 <= self.pick_cur + move[k] < n:
                self.pick_cur += move[k]
        elif k == pygame.K_SPACE:
            self.toggle_pick(self.pick_cur)
        elif k == pygame.K_RETURN:
            if not self.picked:                # 아무것도 안 골랐으면 가리키는 맵으로 바로 시작
                self.toggle_pick(self.pick_cur)
            self.start_picked()
        elif k == pygame.K_x:
            self.picked.clear()
        elif k in (pygame.K_t, pygame.K_c, pygame.K_BACKSPACE):
            self.state = TITLE

    # ---------- 키 ----------
    def key_down(self, k):
        global sound_on
        if k == pygame.K_m:
            sound_on = not sound_on
            self.popup("소리 켬" if sound_on else "소리 끔", W / 2, 120, (200, 230, 255), 28, 1.0)
            try:
                pygame.mixer.music.set_volume(0.6 if sound_on else 0.0)
            except Exception:
                pass
            return
        if self.state == SELECT:
            self.select_key(k)
        elif self.state == TITLE:
            if k in (pygame.K_SPACE, pygame.K_RETURN):
                self.start_all()
            elif k == pygame.K_c:
                self.open_select()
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
            elif k == pygame.K_c:
                self.open_select()
        elif self.state == GAME_OVER:
            if self.dead_t > 0.8 and k in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                self.reset()
                self.state = PLAYING
            elif k == pygame.K_t:
                self.state = TITLE
            elif self.dead_t > 0.8 and k == pygame.K_c:
                self.open_select()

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

    def draw_basement(self, s, ox, oy):
        """바닥 아래 = 방음부스 지하실 (바닥이 없어지면 보임)"""
        top = FLOOR_Y + oy
        pygame.draw.rect(s, (16, 10, 26), (0, top, W, H - FLOOR_Y + 20))
        for row in range(4):
            y = top + 14 + row * 22
            pygame.draw.line(s, (40, 28, 58), (0, y), (W, y), 2)
            for x in range((row % 2) * 30, W, 60):
                pygame.draw.line(s, (40, 28, 58), (x + ox, y - 22), (x + ox, y), 2)
        # 바닥이 없는 구간에 '지하실' 글자
        cover = sorted((so.rect.left, so.rect.right) for so in self.solids if so.is_floor and not so.gone)
        gaps, x = [], 0
        for a, b in cover:
            if a > x:
                gaps.append((x, a))
            x = max(x, b)
        if x < W:
            gaps.append((x, W))
        for a, b in gaps:
            if b - a < 60 or not self.basement_text:
                continue
            if b - a > 500:
                for cx in (a + (b - a) * 0.16, b - (b - a) * 0.16):
                    t = text_outline("방음부스 지하실", 22, (150, 130, 190))
                    s.blit(t, (cx - t.get_width() / 2, top + 22))
            else:
                t = text_outline("지하실", 20, (150, 130, 190))
                s.blit(t, ((a + b) / 2 - t.get_width() / 2, top + 22))

    def draw_solids(self, s, ox, oy):
        if self.tower:
            self.tower.draw(self, s)
        else:
            self.draw_basement(s, ox, oy)
        for so in self.solids:
            if so.gone or so.hidden:
                continue
            if so.blink > 0 and int(so.blink * 14) % 2 == 0:
                continue
            r = so.rect.move(ox, oy)
            if so.is_floor:
                with raw_colors():                       # 바닥 속은 배경색으로 가림
                    pygame.draw.rect(s, BG if LINE_STYLE else FLOOR_COLOR, r)
                pygame.draw.line(s, PINK if so.blink > 0 else PLATFORM_COLOR, r.topleft, r.topright, 4)
                if self.conveyor:
                    s.set_clip(r)
                    d = 1 if self.conveyor > 0 else -1
                    off = (self.clock_t * abs(self.conveyor) * 0.8 * d) % 60
                    for x in range(-60, W + 60, 60):
                        cx = x + off
                        pts = [(cx, r.top + 10), (cx + 14 * d, r.top + 18), (cx, r.top + 26)]
                        pygame.draw.lines(s, (255, 220, 120), False, pts, 3)
                    s.set_clip(None)
            else:
                if self.tower:                           # 주황 발판은 위에서 이미 그림
                    continue
                pygame.draw.rect(s, PINK if so.blink > 0 else PLATFORM_COLOR, r, border_radius=4)

    @keep_colors                         # 내 캐릭터는 원래 색 (주황으로 꽉 찬 네모)
    def draw_player(self, s, ox, oy):
        if self.inv > 0 and int(self.inv * 14) % 2 == 0:
            return
        pr = self.player_rect.move(ox, oy)          # 히트박스랑 똑같은 크기 (테두리로 안 키움)
        pygame.draw.rect(s, PLAYER_COLOR, pr)
        ex = pr.centerx + self.face * 3
        pygame.draw.rect(s, (40, 20, 10), (ex - 2, pr.y + 6, 4, 7))
        pygame.draw.rect(s, (40, 20, 10), (ex + 5 * self.face - 2, pr.y + 6, 4, 7))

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
        """하트 한 개 (한 줄 선으로 이어진 모양)"""
        k = r / 15.0
        pts = []
        for i in range(32):
            t = math.tau * i / 32
            pts.append((x + 16 * math.sin(t) ** 3 * k,
                        y - 2 - (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * k))
        pygame.draw.polygon(s, col, pts)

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
        bt = text_outline(f"고른 맵 {len(self.pool)}개" if self.pool else f"최고 {self.best:,}", 20, (180, 230, 255))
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
        for h in self.hazards if self.state not in (TITLE, SELECT) else ():
            if hasattr(h, "draw_back"):            # 패턴 배경 사진
                h.draw_back(self, s)
        if self.state == TITLE:
            self.draw_title(s)
            return
        if self.state == SELECT:
            self.draw_select(s)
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
        for h in self.hazards:                    # 사진은 빨간 표시보다 위에 (사진에 색이 안 덮이게)
            if hasattr(h, "draw_top"):
                h.draw_top(self, world)
        for p in self.particles:
            a = p.life / p.max_life
            sz = max(1, int(p.size * a))
            pygame.draw.rect(world, p.color, (int(p.x + ox) - sz // 2, int(p.y + oy) - sz // 2, sz, sz))
        if self.glitch > 0:                        # 해킹! 화면 지지직
            for _ in range(7):
                hh = random.randint(6, 40)
                y = random.randint(0, H - hh)
                band = world.subsurface((0, y, W, hh)).copy()
                world.blit(band, (random.randint(-40, 40), y))
            for _ in range(5):
                c = random.choice(((0, 255, 200), (255, 0, 140), (255, 255, 255)))
                pygame.draw.rect(world, c, (random.randint(0, W), random.randint(0, H), random.randint(20, 160), random.randint(2, 6)))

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
            self.button(s, PICK_BTN, "맵 고르기 (C)")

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
                elif self.pool:
                    self.center(s, f"고른 맵 {len(self.pool)}개  (최고 기록엔 안 들어가)", 28, H / 2 + 50, (180, 230, 255))
                else:
                    self.center(s, f"최고 기록  {self.best:,}", 28, H / 2 + 50, (180, 230, 255))
                self.center(s, f"R / 스페이스: {RETRY_TEXT}     T: 처음 화면", 22, H / 2 + 130, (220, 220, 240))
                self.button(s, PICK_BTN, "맵 고르기 (C)")

    def draw_title(self, s):
        t = self.clock_t
        with raw_colors():
            pygame.draw.rect(s, BG if LINE_STYLE else FLOOR_COLOR, (0, FLOOR_Y, W, H - FLOOR_Y))
        pygame.draw.line(s, PLATFORM_COLOR, (0, FLOOR_Y), (W, FLOOR_Y), 4)
        # 데모 네모가 통통
        hop = abs(math.sin(t * 3)) * 120
        r = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
        r.midbottom = (W * 0.15, FLOOR_Y - hop)
        with raw_colors():                       # 내 캐릭터는 원래 색
            pygame.draw.rect(s, PLAYER_COLOR, r)
        for i in range(6):
            x = (i * 260 + t * 220) % (W + 200) - 100
            box = pygame.Rect(0, 0, 60, 60)
            box.center = (x, 250 + math.sin(t * 2 + i) * 40)
            pygame.draw.rect(s, PINK, box)
            pygame.draw.rect(s, PINK_LIGHT, box.inflate(-8, -8), 2)
        bob = math.sin(t * 2.5) * 6
        self.center(s, GAME_TITLE, 80, 70 + bob, (255, 255, 255))
        self.center(s, "쏟아지는 밈을 피해서 점수를 올려라!", 24, 175, (255, 200, 225))
        if int(t * 2) % 2 == 0:
            self.center(s, "스페이스 / 엔터로 시작", 34, 320, (140, 230, 255))
        self.center(s, "A·D / ←→ 이동     스페이스·W·↑ 점프 (공중에서 한 번 더 = 더블 점프)     P 왕잠시     M 소리", 16, 385, (220, 210, 240))
        self.center(s, f"최고 기록  {self.best:,}   ({grade_of(self.best)})", 22, 420, (180, 230, 255))
        self.center(s, "※ 비공식 팬게임", 16, H - 34, (170, 160, 190))
        self.button(s, PICK_BTN, "맵 고르기 (C)")

    # ---------- 맵 고르기 화면 ----------
    def button(self, s, r, txt, on=False, dim=False):
        """주황 테두리 버튼. on = 속까지 꽉 찬 주황, dim = 지금은 못 누름"""
        with raw_colors():
            col = (110, 70, 35) if dim else LINE_COLOR
            pygame.draw.rect(s, LINE_COLOR if on else BG, r, border_radius=10)
            pygame.draw.rect(s, col, r, 3, border_radius=10)
            t = font(22).render(txt, True, BG if on else col)
            s.blit(t, t.get_rect(center=r.center))

    def wrap_name(self, txt, size, max_w):     # 긴 밈 이름을 띄어쓰기에서 줄 나누기
        rows = [""]
        for w in txt.split(" "):
            new = (rows[-1] + " " + w).strip()
            if rows[-1] and font(size).size(new)[0] > max_w:
                rows.append(w)
            else:
                rows[-1] = new
        return rows

    def draw_select(self, s):
        self.center(s, "맵 고르기", 44, 14)
        self.center(s, "하고 싶은 맵을 눌러서 골라! 여러 개 골라도 돼", 18, 70, (255, 200, 225))
        for i, key in enumerate(self.PATTERNS):
            r, on = pick_cell(i), key in self.picked
            with raw_colors():
                pygame.draw.rect(s, LINE_COLOR if on else BG, r, border_radius=10)
                pygame.draw.rect(s, LINE_COLOR, r, 2, border_radius=10)
                if i == self.pick_cur:
                    pygame.draw.rect(s, (255, 255, 255), r.inflate(8, 8), 2, border_radius=13)
                size = 15
                rows = self.wrap_name(PATTERN_TEXT[key]["name"], size, r.w - 12)
                while len(rows) > 2 and size > 10:     # 긴 이름은 두 줄에 들어갈 때까지 작게
                    size -= 1
                    rows = self.wrap_name(PATTERN_TEXT[key]["name"], size, r.w - 12)
                icon, name = None, PICK_ICONS.get(key)
                if name:
                    meme_image(name, 3, 3)                 # 원래 그림 불러오기 (비율 알아내려고)
                    raw = _images.get(name)
                    if raw is not None:
                        k = min(90 / raw.get_width(), 46 / raw.get_height())
                        icon = meme_image(name, raw.get_width() * k, raw.get_height() * k)
                if icon:
                    s.blit(icon, icon.get_rect(center=(r.centerx, r.y + 30)))
                mid = r.y + 75 if icon else r.centery
                for j, row in enumerate(rows):
                    t = font(size).render(row, True, BG if on else LINE_COLOR)
                    s.blit(t, t.get_rect(center=(r.centerx, mid + (j - (len(rows) - 1) / 2) * 18)))
        n = len(self.picked)
        self.button(s, BACK_BTN, "처음 화면 (T)")
        self.button(s, CLEAR_BTN, "전부 지우기 (X)", dim=n == 0)
        self.button(s, GO_BTN, f"고른 맵 {n}개로 시작! (엔터)" if n else "맵을 하나 이상 골라줘", on=n > 0, dim=n == 0)
        self.center(s, "←→↑↓ 움직이기     스페이스 고르기/빼기     엔터 시작     ※ 골라서 하면 최고 기록엔 안 들어가", 15, 516, (220, 210, 240))


# ───────────────────────── 실행 ─────────────────────────
def duck_music(on):
    """추락탑 나올 때 배경음악 줄이기 / 되돌리기"""
    try:
        pygame.mixer.music.set_volume((0.12 if on else 0.6) if sound_on else 0.0)
    except Exception:
        pass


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
    try:
        pygame.mixer.pre_init(RATE, -16, 1, 512)
    except Exception:
        pass
    pygame.init()
    window = pygame.display.set_mode((W, H), pygame.RESIZABLE)
    pygame.display.set_caption(GAME_TITLE)
    try:
        pygame.key.stop_text_input()   # 한글 입력기(IME) 때문에 키가 씹히는 거 방지
    except Exception:
        pass
    start_music()
    init_sounds()
    screen = pygame.Surface((W, H))
    game = Game()
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 1 / 30)   # 렉 걸려도 한 번에 멀리 안 튀게
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False
            elif e.type == pygame.KEYDOWN:
                game.key_down(e.key)
            elif e.type == pygame.KEYUP:
                game.key_up(e.key)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:   # 창 크기가 달라도 게임 좌표로 바꿔서 전달
                ww, wh = window.get_size()
                k = min(ww / W, wh / H)
                game.click((e.pos[0] - (ww - W * k) / 2) / k, (e.pos[1] - (wh - H * k) / 2) / k)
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
            window.blit(pygame.transform.scale(screen, (sw, sh)), ((ww - sw) // 2, (wh - sh) // 2))   # 빠른 확대 (smoothscale은 느려서 입력이 밀림)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
