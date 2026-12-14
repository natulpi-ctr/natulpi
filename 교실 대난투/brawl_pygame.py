# -*- coding: utf-8 -*-
"""
🔔 교실 대난투 (파이게임 버전)

- 위에서 내려다보는 학교 맵, 방(칸)마다 나뉘어 있음
    맵 5개: 본관 / 도서관 동 / 운동장 / 예술동 / 옥상 (또는 랜덤)
- 최대 4명: 1P(사람) + 2P(사람, 선택) + 빈 자리는 봇
- 혼자 할 땐 내가 있는 방만 밝게 보이고, 다른 방 적은 안 보임 (2명 모드는 전체 공개)
- 칸 단위로 움직이고, 공격은 정해진 칸에만 들어감
- 직업(동아리)마다 기본 공격 + 특수 공격이 달라
    야구부: 배트 앞 3칸 + 밀치기   / 특수 홈런: 앞 3칸 24 + 3칸 날려버리기
    씨름부: 주먹 앞 1칸            / 특수 박치기: 3칸 돌진 + 2칸 밀치기 + 기절
    양궁부: 새총 일직선 7칸        / 특수 관통샷: 10칸 책상 뚫고 다 맞힘
    과학부: 물풍선 3x3칸 + 느려짐  / 특수 얼음 폭탄: 3x3칸 꽁꽁
    태권도부: 발차기 앞 2칸        / 특수 돌려차기: 주변 8칸 + 밀치기
    펜싱부: 플뢰레 앞 3칸          / 특수 연속 찌르기: 앞 3칸 3번
    테니스부: 테니스공 8칸(벽에 튕김) / 특수 트리플 서브: 앞 + 대각선 공 3개
    방송부: 확성기 부채꼴 4칸      / 특수 고막 방송: 부채꼴 9칸 + 기절
    농구부: 농구공 십자 5칸        / 특수 덩크슛: 3칸 점프 → 착지 주변 8칸 + 밀치기
    복싱부: 잽 앞 1칸 (엄청 빠름)  / 특수 어퍼컷: 앞 1칸 26 + 1초 기절
    낚시부: 낚싯대 앞 2~3칸        / 특수 낚아채기: 7칸 안 첫 적을 내 앞으로 끌어오기
    미술부: 물감 총 6칸 + 느려짐   / 특수 물감 웅덩이: 3x3칸 4초 동안 계속 아픔
    축구부: 축구공 6칸 + 밀치기    / 특수 강슛: 3칸 날려버리기 (벽에 꽝 하면 더 아픔)
- 체력이랑 이동 속도는 다 똑같아
- 아이템은 가끔: 우유(회복) / 운동화(잠깐 빨라짐)
- 실행:  pip install pygame  →  python brawl_pygame.py

조작법
  ★ 한 칸씩 움직이고, 공격은 정해진 칸에만 맞음 (내 앞에 점선 칸으로 보여줌)
  [혼자]  WASD/방향키 이동, J/Space 공격(꾹 = 연속), K/Shift/L 특수 공격
  [2명]   1P: WASD 이동, F 공격, G 특수
          2P: 방향키 이동, . 공격, / 특수  (숫자패드 1 / 2 도 됨)
  처음 화면: M 방식, T 시간, P 맵, B 봇 수, L 봇 실력, Z 1P 직업, X 2P 직업
  R 다시 하기, ESC 처음 화면 / 종료
"""
import math
import random
from collections import deque

import pygame

V2 = pygame.math.Vector2

# ───────────────────────── 맵 (한 글자 = 한 칸) ─────────────────────────
# #: 벽   .: 바닥   D: 책상/피아노/뜀틀/컴퓨터   T: 실험대/테이블/무대   L: 사물함/책장/골대
# *: 수풀(화분) - 안에 들어가면 멀리서 안 보임   S: 부활 자리   +: 아이템 나오는 자리
# 방 꾸미기: p 바닥, d 'D' 모양, t 'T' 모양, l 'L' 모양, deco 특별 장식, lab 이름 위치
MAPS = [
    dict(n='본관', rows=[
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
        '##############################################'],
         rooms=[
             dict(n='1반 교실', x=1, y=1, w=13, h=10, f=(205, 168, 112), p='wood', d='desk', t='table', l='locker'),
             dict(n='과학실', x=15, y=1, w=13, h=10, f=(176, 196, 206), p='tile', d='desk', t='lab', l='locker'),
             dict(n='음악실', x=29, y=1, w=16, h=10, f=(142, 104, 178), p='carpet', d='piano', t='table', l='locker', deco='border'),
             dict(n='복도', x=1, y=12, w=44, h=4, f=(160, 166, 176), p='tile', d='desk', t='table', l='locker', deco='stripes', lab=(5, 0.15)),
             dict(n='급식실', x=1, y=17, w=20, h=14, f=(226, 214, 182), p='check', d='desk', t='table', l='locker'),
             dict(n='체육관', x=22, y=17, w=23, h=14, f=(214, 146, 78), p='wood', d='gym', t='table', l='locker', deco='court')]),
    dict(n='도서관 동', rows=[
        '##############################################',
        '#*.................*#*..*#*TTTTTTTTTTTTTTTTT*#',
        '#.LLLLL.LLLLL.LLLL..#....#...................#',
        '#...................#....#...........+.......#',
        '#.LLLLL.LLLLL.LLLL.......#...................#',
        '#........+...............#.D.D.D.D...D.D.D.D.#',
        '#.LLLLL.LLLLL.LLLL..#........................#',
        '#...................#......D.D.D.D...D.D.D.D.#',
        '#...TT....TT....TT..#.##.#...................#',
        '#...TT....TT....TT..#....#.D.D.D.D...D.D.D.D.#',
        '#........................#...................#',
        '#.S...............*......#.D.D.D.D...D.D.D.D.#',
        '#...................#....#................S..#',
        '#LLLL.....LLLL......#....#...................#',
        '#*.................*#....#*.................*#',
        '#########..##########..+.#########..##########',
        '#*.................*#....#*.................*#',
        '#...................#....#...................#',
        '#.DDDD..DDDD..DDDD..#....#..DD..DD...DD..DD..#',
        '#...................#...S#..DD..DD...DD..DD..#',
        '#.DDDD..DDDD..DDDD..#....#...................#',
        '#........+..........#....#.........+.........#',
        '#.DDDD..DDDD..DDDD...........................#',
        '#.....................##....DD..DD...DD..DD..#',
        '#.DDDD..DDDD..DDDD..#....#..DD..DD...DD..DD..#',
        '#...................#....#...................#',
        '#S..................#....#LL...............LL#',
        '#...................#........................#',
        '#....LLLLLLLLLL.....#....#S......*.....*.....#',
        '#...................#....#...................#',
        '#*.................*#*..*#*.................*#',
        '##############################################'],
         rooms=[
             dict(n='도서관', x=1, y=1, w=19, h=14, f=(150, 112, 78), p='wood', d='desk', t='read', l='shelf'),
             dict(n='컴퓨터실', x=1, y=16, w=19, h=15, f=(150, 170, 190), p='tile', d='pc', t='lab', l='rack'),
             dict(n='복도', x=21, y=1, w=4, h=30, f=(160, 166, 176), p='tile', d='desk', t='table', l='locker', deco='stripes', lab=(0.4, 1.3)),
             dict(n='강당', x=26, y=1, w=19, h=14, f=(168, 64, 64), p='carpet', d='chair', t='stage', l='locker', deco='border'),
             dict(n='교무실', x=26, y=16, w=19, h=15, f=(190, 200, 170), p='check', d='desk', t='table', l='locker')]),
    dict(n='운동장', rows=[
        '##############################################',
        '#*..............................*#*TTTTTTTT.*#',
        '#................................#...........#',
        '#...DD......................DD...#...........#',
        '#...DD.........+............DD.......D...D...#',
        '#......................................+.....#',
        '#L..............................L#...D...D...#',
        '#L.........*..........*.........L#...........#',
        '#L..............................L#........S..#',
        '#..........TTT......TTT..........#*.........*#',
        '#.S..............................######..#####',
        '#..............+.................#LLLL...LLLL#',
        '#..............................S.#...........#',
        '#..........TTT......TTT..........#.DD..D..DD.#',
        '#L..............................L#.DD.....DD.#',
        '#L.........*..........*.........L#...........#',
        '#L..............................L.....+......#',
        '#..................................D..DD..D..#',
        '#...DD.........+............DD...#...........#',
        '#...DD......................DD...#.DD..S..DD.#',
        '#................................#.DD.....DD.#',
        '#......S.........................#...........#',
        '#*..............................*#*LLL...LLL*#',
        '########...#############...###########...#####',
        '#*..........................................*#',
        '#....**..........**..........**.........**...#',
        '#....*........TT....*......*..*..*.......*...#',
        '#..S.................+....................S..#',
        '#..........**..........**.......TT.**........#',
        '#.......*...*..........*............*.*......#',
        '#*.............*...............*............*#',
        '##############################################'],
         rooms=[
             dict(n='운동장', x=1, y=1, w=32, h=22, f=(196, 160, 110), p='dirt', d='gym', t='bench', l='goal', deco='field'),
             dict(n='매점', x=34, y=1, w=11, h=9, f=(230, 200, 150), p='check', d='box', t='counter', l='locker'),
             dict(n='창고', x=34, y=11, w=11, h=12, f=(140, 130, 120), p='tile', d='box', t='table', l='shelf'),
             dict(n='화단', x=1, y=24, w=44, h=7, f=(110, 170, 90), p='grass', d='box', t='bench', l='locker')]),
    dict(n='예술동', rows=[
        '##############################################',
        '#*............*#*.....LLL...*#*TTTTT....TTTT*#',
        '#..TT..TT..TT..#.............#...............#',
        '#..............#..DD.....DD..#...............#',
        '#..TT..TT..TT..#..DD.....DD..#..DD...DD...DD.#',
        '#......+..............+......#...............#',
        '#............................#S..............#',
        '#..TT..TT..TT..#....TTTTT....#..DD...DD...DD.#',
        '#..............#.....................+.......#',
        '#S.............#......S......................#',
        '#LLLL......LL.*#*...........*#*.............*#',
        '####...##############...#############...######',
        '#*....................+.....................*#',
        '#............................................#',
        '#.S...#.....#.....*......*.....#.....#....S..#',
        '#............................................#',
        '#............................................#',
        '#..+..#.....#.....*......*.....#.....#.......#',
        '#............................................#',
        '#*.........................................+*#',
        '#########...##################...#############',
        '#*...................*#*....................*#',
        '#.....................#......................#',
        '#..TTT....TTT....TTT..#..DDD..DDD....DDD..DD.#',
        '#..TTT....TTT....TTT..#......................#',
        '#..............................TTTTTT........#',
        '#S.........+...................TTTTTT.....S..#',
        '#..TTT....TTT....TTT..#......................#',
        '#..TTT....TTT....TTT..#..DDD..DDD....DDD..DD.#',
        '#.....................#...........+..........#',
        '#LLLLL..........LLLL.*#*LLL..............LLL*#',
        '##############################################'],
         rooms=[
             dict(n='미술실', x=1, y=1, w=14, h=10, f=(222, 200, 160), p='wood', d='desk', t='table', l='shelf'),
             dict(n='방송실', x=16, y=1, w=13, h=10, f=(78, 88, 128), p='carpet', d='pc', t='stage', l='rack'),
             dict(n='조리실', x=30, y=1, w=15, h=10, f=(232, 226, 214), p='check', d='box', t='counter', l='locker'),
             dict(n='중앙 홀', x=1, y=12, w=44, h=8, f=(186, 176, 160), p='tile', d='desk', t='table', l='locker', deco='border', lab=(17.5, 0.15)),
             dict(n='탁구장', x=1, y=21, w=21, h=10, f=(86, 132, 186), p='wood', d='gym', t='table', l='locker'),
             dict(n='동아리방', x=23, y=21, w=22, h=10, f=(196, 150, 118), p='carpet', d='chair', t='table', l='locker')]),
    dict(n='옥상', rows=[
        '##############################################',
        '#*.....LL............................LL.....*#',
        '#......LL............................LL......#',
        '#..............DD............DD..............#',
        '#..S......................................S..#',
        '#........*.........+......+.........*........#',
        '#..LLLL................................LLLL..#',
        '#..LLLL.......DD......LL......DD.......LLLL..#',
        '#............................................#',
        '#..........*..........LL..........*..........#',
        '#...+....................................+...#',
        '#..........*..........LL..........*..........#',
        '#............................................#',
        '#..LLLL.......DD......LL......DD.......LLLL..#',
        '#..LLLL................................LLLL..#',
        '#........*..........................*........#',
        '#..S...........DD............DD...........S..#',
        '#............................................#',
        '#......LL............................LL......#',
        '#*.....LL............................LL.....*#',
        '########...##########....##########...########',
        '#*...........*#*..............*#*...........*#',
        '#.............#..**..**..**..**#.............#',
        '#....TTTT.....#................#.....TTTT....#',
        '#..............................#.............#',
        '#S......D.............S........#.....D......S#',
        '#.............#..............................#',
        '#......+......#..**..**..**..**.......+......#',
        '#.............#................#.............#',
        '#...........L.#.......+........#.L...........#',
        '#*..........L*#*..............*#*L..........*#',
        '##############################################'],
         rooms=[
             dict(n='옥상', x=1, y=1, w=44, h=19, f=(92, 148, 104), p='roof', d='ac', t='table', l='tank', lab=(19.5, 0.15)),
             dict(n='계단실', x=1, y=21, w=13, h=10, f=(168, 170, 176), p='tile', d='box', t='table', l='locker'),
             dict(n='텃밭', x=15, y=21, w=16, h=10, f=(118, 168, 92), p='grass', d='box', t='bench', l='locker'),
             dict(n='창고', x=32, y=21, w=13, h=10, f=(146, 136, 124), p='tile', d='box', t='table', l='shelf')])]
TW, TH = 46, 32
MAP, ROOMS, CUR_MAP = MAPS[0]['rows'], MAPS[0]['rooms'], 0

# ───────────────────────── 무기 / 아이템 / 밸런스 ─────────────────────────
# 칸 단위 게임: 한 칸씩 움직이고, 공격은 무기마다 정해진 칸에만 들어감
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]     # 0 오른쪽, 1 아래, 2 왼쪽, 3 위
DIRANG = [math.atan2(d[1], d[0]) for d in DIRS]
WEAP = [   # 기본 공격 (직업마다 하나씩, 무제한)
    dict(n='주먹', melee=True, dmg=15, cd=0.45, push=False, info='바로 앞 1칸'),
    dict(n='야구 배트', melee=True, dmg=16, cd=0.6, push=True, info='앞 3칸 휘두르기 + 1칸 밀치기'),
    dict(n='새총', melee=False, dmg=13, cd=0.5, rng=7, spd=14, info='일직선 7칸 (책상·벽에 막힘)'),
    dict(n='물풍선', melee=False, dmg=17, cd=0.75, rng=4, slow=2.0, info='최대 4칸 앞에 3x3칸 펑 + 느려짐'),
    dict(n='발차기', melee=True, dmg=14, cd=0.5, push=False, info='앞으로 2칸 쭉'),
    dict(n='플뢰레', melee=True, dmg=12, cd=0.55, push=False, info='앞으로 일직선 3칸 찌르기'),
    dict(n='테니스공', melee=False, dmg=13, cd=0.55, rng=8, spd=13, info='일직선 8칸, 벽에 맞으면 한 번 튕겨 돌아옴'),
    dict(n='확성기', melee=True, dmg=13, cd=0.5, push=False, info='앞 1칸 + 그 뒤 3칸 (부채꼴 4칸)'),
    dict(n='농구공', melee=False, dmg=15, cd=0.65, rng=3, info='최대 3칸 앞 (적 있으면 그 자리) 십자 5칸 펑'),
    dict(n='잽', melee=True, dmg=8, cd=0.28, push=False, info='바로 앞 1칸을 엄청 빠르게 (공격 속도 1등)'),
    dict(n='낚싯대', melee=True, dmg=15, cd=0.55, push=False, info='앞 2~3칸 (바로 앞 칸은 안 맞음)'),
    dict(n='물감 총', melee=False, dmg=10, cd=0.5, rng=6, spd=12, slow=1.5, info='일직선 6칸, 맞으면 1.5초 느려짐'),
    dict(n='축구공', melee=False, dmg=12, cd=0.6, rng=6, spd=11, info='일직선 6칸 굴러가서 처음 맞은 적 + 1칸 밀치기')]
# 아이템은 가끔만: 우유(회복), 운동화(잠깐 빨라짐)
ITEMS = [None, dict(n='우유', heal=30), dict(n='운동화', spd=5.0)]
ITEM_P = [0, 55, 45]      # 아이템 나올 확률(가중치)
# 직업 (동아리): 기본 공격(w)과 특수 공격이 달라. step = 한 칸 가는 시간, cd = 특수 공격 다시 쓰는 시간
JOBS = [
    dict(n='야구부', w=1, hp=100, step=0.19, cd=8, dmg=24, sk='홈런', info='앞 3칸 풀스윙 24 + 3칸 날려버리기'),
    dict(n='씨름부', w=0, hp=100, step=0.19, cd=7, dmg=20, sk='박치기', info='3칸 돌진! 부딪힌 적 20 + 2칸 밀치기 + 기절'),
    dict(n='양궁부', w=2, hp=100, step=0.19, cd=8, dmg=18, sk='관통샷', info='일직선 10칸, 책상 뚫고 줄에 선 적 다 맞힘'),
    dict(n='과학부', w=3, hp=100, step=0.19, cd=9, dmg=8, sk='얼음 폭탄', info='2칸 앞 3x3칸 꽁꽁 (1.5초) + 8'),
    dict(n='태권도부', w=4, hp=100, step=0.19, cd=7, dmg=16, sk='돌려차기', info='내 주변 8칸 전부 16 + 1칸 밀치기'),
    dict(n='펜싱부', w=5, hp=100, step=0.19, cd=8, dmg=9, sk='연속 찌르기', info='앞 3칸을 3번 빠르게 (한 번에 9, 다 맞으면 27)'),
    dict(n='테니스부', w=6, hp=100, step=0.19, cd=8, dmg=14, sk='트리플 서브', info='앞 + 양쪽 대각선으로 공 3개 (각 14, 6칸)'),
    dict(n='방송부', w=7, hp=100, step=0.19, cd=9, dmg=12, sk='고막 방송', info='앞 부채꼴 9칸에 12 + 1초 기절'),
    dict(n='농구부', w=8, hp=100, step=0.19, cd=8, dmg=22, sk='덩크슛', info='최대 3칸 점프 (책상·사람 넘음) → 착지 주변 8칸 22 + 밀치기'),
    dict(n='복싱부', w=9, hp=100, step=0.19, cd=7, dmg=26, sk='어퍼컷', info='바로 앞 1칸 26 + 1초 기절'),
    dict(n='낚시부', w=10, hp=100, step=0.19, cd=8, dmg=10, sk='낚아채기', info='일직선 7칸 첫 적을 내 앞 2번째 칸으로 끌어오기 + 10'),
    dict(n='미술부', w=11, hp=100, step=0.19, cd=9, dmg=7, sk='물감 웅덩이', info='2칸 앞 3x3칸 웅덩이 4초: 0.5초마다 7 + 느려짐'),
    dict(n='축구부', w=12, hp=100, step=0.19, cd=8, dmg=16, sk='강슛', info='일직선 9칸, 16 + 3칸 날려버리기 (벽에 꽝 하면 +12 + 기절)')]
RJ = len(JOBS)   # 이 번호 = 랜덤
JOB_COL = [(255, 200, 40), (255, 120, 40), (255, 230, 60), (170, 235, 255), (255, 90, 160), (120, 220, 255), (215, 245, 66), (190, 120, 255), (255, 150, 50),
           (255, 80, 80), (120, 200, 255), (255, 92, 160), (240, 240, 240)]
WEAP_SHORT = ['주먹', '배트', '새총', '물풍선', '발차기', '플뢰레', '테니스공', '확성기', '농구공', '잽', '낚싯대', '물감 총', '축구공']
PAINT = [(255, 92, 160), (255, 210, 60), (80, 170, 255), (110, 220, 120)]   # 물감 색
DASH_STEP = 0.07                                   # 박치기 돌진: 칸당 시간
LOCK, STUN = 0.12, 0.18                            # 공격 후 못 움직이는 시간, 맞으면 멈칫하는 시간
RESPAWN, INV, ITEM_RE, R = 3.0, 1.5, 16.0, 0.36
BOT_CD, BOT_REACT = [1.8, 1.3, 1.0], [0.6, 0.35, 0.15]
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
SPAWNS, SPOTS, WANDER = [], [], []


def load_map(i):
    """맵 바꾸기: 방 구역, 부활 자리, 아이템 자리 다시 계산"""
    global MAP, ROOMS, CUR_MAP
    CUR_MAP = max(0, min(len(MAPS) - 1, i))
    MAP, ROOMS = MAPS[CUR_MAP]['rows'], MAPS[CUR_MAP]['rooms']
    for y in range(TH):
        for x in range(TW):
            ROOMID[y][x] = next((k for k, r in enumerate(ROOMS) if r['x'] <= x < r['x'] + r['w'] and r['y'] <= y < r['y'] + r['h']), -1)
    SPAWNS[:] = [V2(x + 0.5, y + 0.5) for y in range(TH) for x in range(TW) if MAP[y][x] == 'S']
    SPOTS[:] = [V2(x + 0.5, y + 0.5) for y in range(TH) for x in range(TW) if MAP[y][x] == '+']
    WANDER[:] = [V2(r['x'] + r['w'] // 2 + 0.5, r['y'] + r['h'] // 2 + 0.5) for r in ROOMS if not solid_c(MAP[r['y'] + r['h'] // 2][r['x'] + r['w'] // 2])] + SPAWNS + SPOTS


load_map(0)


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


def wallish(x, y):
    return tile(x, y) in '#L'


def attack_cells(cx, cy, d, w):
    """근접 공격 칸: 맨손 = 앞 1칸, 배트 = 앞 3칸"""
    dx, dy = DIRS[d]
    fx, fy = cx + dx, cy + dy
    if w == 10:   # 낚싯대: 앞 2~3칸
        out = []
        for i in (1, 2, 3):
            x, y = cx + dx * i, cy + dy * i
            if wallish(x, y):
                break
            if i >= 2:
                out.append((x, y))
        return out
    if wallish(fx, fy):
        return []
    out = [(fx, fy)]
    if w == 1:
        for s in (1, -1):
            x, y = fx - dy * s, fy + dx * s
            if not wallish(x, y):
                out.append((x, y))
    if w == 4 and not wallish(fx + dx, fy + dy):   # 발차기: 앞 2칸
        out.append((fx + dx, fy + dy))
    if w == 5:   # 플뢰레: 앞 3칸
        for i in (2, 3):
            x, y = cx + dx * i, cy + dy * i
            if wallish(x, y):
                break
            out.append((x, y))
    if w == 7:   # 확성기: 부채꼴 4칸
        return cone_cells(cx, cy, d, 2)
    return out


def cone_cells(cx, cy, d, n):
    """부채꼴: 1칸, 3칸, 5칸… (가운데가 벽이면 거기서 끝)"""
    dx, dy = DIRS[d]
    out = []
    for i in range(1, n + 1):
        mx, my = cx + dx * i, cy + dy * i
        if wallish(mx, my):
            break
        for s_ in range(-(i - 1), i):
            x, y = mx - dy * s_, my + dx * s_
            if not wallish(x, y):
                out.append((x, y))
    return out


def cross_cells(tx, ty):
    return [(x, y) for x, y in ((tx, ty), (tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)) if not wallish(x, y)]


def diag_cells(cx, cy, dx, dy, n):
    out, x, y = [], cx, cy
    for _ in range(n):
        x, y = x + dx, y + dy
        if solid_c(tile(x, y)):
            break
        out.append((x, y))
    return out


def serve_cells(cx, cy, d):
    dx, dy = DIRS[d]
    return line_cells(cx, cy, d, 6) + diag_cells(cx, cy, dx - dy, dy + dx, 6) + diag_cells(cx, cy, dx + dy, dy - dx, 6)


def ring_cells(cx, cy):
    """돌려차기: 내 주변 8칸"""
    return [(x, y) for y in range(cy - 1, cy + 2) for x in range(cx - 1, cx + 2) if (x, y) != (cx, cy) and not wallish(x, y)]


def pierce_cells(cx, cy, d):
    """관통샷: 책상은 뚫고 벽·사물함에서 멈춤"""
    out, x, y = [], cx, cy
    for _ in range(10):
        x, y = x + DIRS[d][0], y + DIRS[d][1]
        if wallish(x, y):
            break
        out.append((x, y))
    return out


def ice_target(cx, cy, d):
    x, y = cx, cy
    for _ in range(2):
        nx, ny = x + DIRS[d][0], y + DIRS[d][1]
        if wallish(nx, ny):
            break
        x, y = nx, ny
    return x, y


def line_cells(cx, cy, d, n):
    out, x, y = [], cx, cy
    for _ in range(n):
        x, y = x + DIRS[d][0], y + DIRS[d][1]
        if solid_c(tile(x, y)):
            break
        out.append((x, y))
    return out


def blast_cells(tx, ty):
    return [(x, y) for y in range(ty - 1, ty + 2) for x in range(tx - 1, tx + 2) if not wallish(x, y)]


def quant(mv, cur):
    """스틱/키 방향 → 4방향 중 하나 (-1 = 안 누름)"""
    if mv.length() < 0.35:
        return -1
    ax, ay = abs(mv.x), abs(mv.y)
    if abs(ax - ay) < 0.2 and cur >= 0:
        cx, cy = DIRS[cur]
        if cx and (cx > 0) == (mv.x > 0):
            return cur
        if cy and (cy > 0) == (mv.y > 0):
            return cur
    if ax >= ay:
        return 0 if mv.x > 0 else 2
    return 1 if mv.y > 0 else 3


def cell_of(p):
    return int(math.floor(p.pos.x)), int(math.floor(p.pos.y))


def ang_diff(a, b):
    d = (a - b) % (math.pi * 2)
    return abs(d - math.pi * 2 if d > math.pi else d)


def dir_of(r):
    return V2(math.cos(r), math.sin(r))


def nrm(v):
    return v.normalize() if v.length_squared() > 1e-9 else V2(0, 0)


# ───────────────────────── 플레이어 ─────────────────────────
class Player:
    def __init__(self, slot, name, bot, pick=None):
        self.slot, self.name, self.bot = slot, name, bot
        pick = RJ if pick is None else pick
        self.pick = pick                                      # 고른 직업 (RJ = 랜덤)
        self.job = pick if pick < RJ else random.randrange(RJ)
        self.skcd = self.frz = self.spin = 0.0
        self.combo, self.combo_t, self.dunk = 0, 0.0, False
        self.want, self.want_t = -1, 0.0
        self.charge = self.kb = self.kbd = 0
        self.pos, self.frm = V2(0, 0), V2(0, 0)
        self.cell, self.prev = (0, 0), (0, 0)
        self.mt, self.md, self.moving = 0.0, 1.0, False
        self.dir, self.face = 0, 0.0
        self.hp = JOBS[self.job]['hp']
        self.dead, self.respawn = True, 0.5
        self.inv = self.cd = self.buf = self.dash_cd = self.lock = self.stun = 0.0
        self.dash = 0
        self.slow = self.shoes = self.swing = self.hurt = 0.0
        self.weapon = JOBS[self.job]['w']
        self.kills = self.deaths = 0
        self.brain = None


class Ctl:
    def __init__(self, mv=None, atk_h=False, atk=False, dash=False, turn=-1, skill=False, tap=-1):
        self.mv = mv if mv is not None else V2(0, 0)
        self.atk_h, self.atk, self.dash, self.turn, self.skill = atk_h, atk, dash, turn, skill
        self.tap = tap   # 이번에 새로 누른 방향 (-1 = 없음)


KEYSETS = {
    'one': dict(u=[pygame.K_w, pygame.K_UP], d=[pygame.K_s, pygame.K_DOWN], l=[pygame.K_a, pygame.K_LEFT], r=[pygame.K_d, pygame.K_RIGHT],
                a=[pygame.K_j, pygame.K_SPACE], k=[pygame.K_k, pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_l, pygame.K_e]),
    'p1': dict(u=[pygame.K_w], d=[pygame.K_s], l=[pygame.K_a], r=[pygame.K_d], a=[pygame.K_f, pygame.K_c], k=[pygame.K_g, pygame.K_v, pygame.K_h, pygame.K_b]),
    'p2': dict(u=[pygame.K_UP], d=[pygame.K_DOWN], l=[pygame.K_LEFT], r=[pygame.K_RIGHT],
               a=[pygame.K_PERIOD, pygame.K_KP1, pygame.K_RETURN, pygame.K_KP_ENTER], k=[pygame.K_SLASH, pygame.K_KP2, pygame.K_RSHIFT, pygame.K_COMMA, pygame.K_KP3]),
}


class KeyCtl:
    def __init__(self, scheme, game):
        self.k, self.g = KEYSETS[scheme], game
        self.order = []   # 누르고 있는 방향키 (나중에 누른 게 앞)

    def read(self):
        held, pr = self.g.held, self.g.pressed
        H = lambda c: any(held[k] for k in self.k[c])
        P = lambda c: any(k in pr for k in self.k[c])
        # 방향키: 나중에 누른 키가 이김 (누르고 있다가 다른 키 누르면 바로 그쪽으로)
        tap = None
        for c in 'udlr':
            if not H(c):
                self.order = [x for x in self.order if x != c]
                if P(c):
                    tap = c   # 아주 짧게 톡 누른 것도 한 번은 들어가게
            elif P(c) or c not in self.order:
                self.order = [c] + [x for x in self.order if x != c]
        kd = self.order[0] if self.order else tap
        mv = V2(dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0))[kd]) if kd else V2(0, 0)
        tap_d = -1
        for c in 'udlr':
            if P(c):
                tap_d = dict(u=3, d=1, l=2, r=0)[c]
        return Ctl(mv, H('a'), P('a'), skill=P('k'), tap=tap_d)


# ───────────────────────── 게임 ─────────────────────────
class Game:
    def __init__(self):
        self.rule = dict(mode='time', len=180, ko=10, bots=2, lvl=1, map=0)
        self.picks = [0, RJ]     # 1P, 2P 직업 (RJ = 랜덤)
        self.players = [None] * 4
        self.ctl = [None] * 4
        self.proj, self.feed, self.parts, self.texts, self.marks = [], [], [], [], []
        self.items, self.zones = [], []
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
        self.use_map(0)
        self.demo()

    def use_map(self, i):
        """맵 바꾸기 (아이템 자리, 미리 그린 맵까지)"""
        load_map(i)
        self.items = [dict(x=s.x, y=s.y, type=0, t=random.uniform(0.5, 3)) for s in SPOTS]
        self.fade = [0.0] * len(ROOMS)
        self.map_S = 0
        self.proj, self.marks, self.parts, self.zones = [], [], [], []

    def prep_map(self):
        """경기 전에 맵 고르기 (랜덤이면 지금이랑 다른 맵)"""
        if self.rule['map'] < len(MAPS):
            self.use_map(self.rule['map'])
        else:
            self.use_map(random.choice([i for i in range(len(MAPS)) if i != CUR_MAP]))

    # ── 진행 ──
    def setup(self, mode):
        self.mode = mode
        self.players = [None] * 4
        self.ctl = [None] * 4
        self.prep_map()
        if mode == 'duo':
            self.players[0], self.players[1] = Player(0, '1P', False, self.picks[0]), Player(1, '2P', False, self.picks[1])
            self.ctl[0], self.ctl[1] = KeyCtl('p1', self), KeyCtl('p2', self)
            humans = 2
        else:
            self.players[0] = Player(0, '나', False, self.picks[0])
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
        self.proj, self.feed, self.parts, self.texts, self.marks, self.zones = [], [], [], [], [], []
        for p in self.players:
            if p:
                p.dead = True
                p.job = p.pick if p.pick < RJ and not p.bot else random.randrange(RJ)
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

    def occupied(self, x, y, p):
        return any(q and q is not p and not q.dead and (q.cell == (x, y) or (q.moving and q.prev == (x, y))) for q in self.players)

    def who(self, x, y, p):
        for q in self.players:
            if q and q is not p and not q.dead and (q.cell == (x, y) or (q.moving and q.prev == (x, y))):
                return q
        return None

    def enemy_at(self, x, y, p):
        for q in self.players:
            if q and q is not p and not q.dead and cell_of(q) == (x, y):
                return q
        return None

    def start_move(self, p, d, dur):
        nx, ny = p.cell[0] + DIRS[d][0], p.cell[1] + DIRS[d][1]
        if solid_c(tile(nx, ny)) or self.occupied(nx, ny, p):
            return False
        p.prev, p.frm, p.cell = p.cell, V2(p.pos), (nx, ny)
        p.mt, p.md, p.moving = 0.0, dur, True
        return True

    def basket_target(self, cx, cy, d, p):
        """농구공: 최대 3칸 (적 있으면 그 자리)"""
        x, y = cx, cy
        for _ in range(3):
            nx, ny = x + DIRS[d][0], y + DIRS[d][1]
            if wallish(nx, ny):
                break
            x, y = nx, ny
            if p and self.enemy_at(x, y, p):
                break
        return x, y

    def dunk_target(self, cx, cy, d, p):
        """덩크: 3칸 → 2칸 → 1칸 중 착지할 수 있는 가장 먼 칸 (책상·사람은 넘어감, 벽은 못 넘음)"""
        for n in (3, 2, 1):
            if any(wallish(cx + DIRS[d][0] * i, cy + DIRS[d][1] * i) for i in range(1, n + 1)):
                continue
            x, y = cx + DIRS[d][0] * n, cy + DIRS[d][1] * n
            if not solid_c(tile(x, y)) and not self.occupied(x, y, p):
                return x, y
        return cx, cy

    def weap_cells(self, p, cx, cy, d):
        """기본 공격이 맞는 칸 (미리보기·봇이 같이 씀)"""
        w = p.weapon
        if WEAP[w]['melee']:
            return attack_cells(cx, cy, d, w)
        if w in (2, 6, 11, 12):
            return line_cells(cx, cy, d, WEAP[w]['rng'])
        if w == 8:
            return cross_cells(*self.basket_target(cx, cy, d, p))
        return blast_cells(*self.balloon_target(cx, cy, d, p))

    def balloon_target(self, cx, cy, d, p):
        """벽 앞이나 처음 만나는 적 자리에 떨어짐"""
        x, y = cx, cy
        for _ in range(WEAP[3]['rng']):
            nx, ny = x + DIRS[d][0], y + DIRS[d][1]
            if wallish(nx, ny):
                break
            x, y = nx, ny
            if self.enemy_at(x, y, p):
                break
        return x, y

    def spawn(self, p, quiet=False):
        best, bs = SPAWNS[0], -1
        for s in SPAWNS:
            if self.occupied(int(s.x), int(s.y), p):
                continue
            m = min([q.pos.distance_to(s) for q in self.players if q and q is not p and not q.dead] or [99])
            sc = m + random.random() * 2
            if sc > bs:
                bs, best = sc, s
        p.pos, p.cell, p.moving = V2(best), (int(best.x), int(best.y)), False
        p.hp, p.dead, p.inv = JOBS[p.job]['hp'], False, INV
        p.weapon, p.dash = JOBS[p.job]['w'], 0
        p.cd = p.slow = p.shoes = p.lock = p.stun = p.frz = 0
        p.charge = p.kb = 0
        p.skcd = 1.5
        p.brain = None
        p.dir = quant(V2(TW / 2, TH / 2) - p.pos, 0)
        p.face = DIRANG[p.dir]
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
                    it['type'] = random.choices(range(1, len(ITEMS)), ITEM_P[1:])[0]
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
        self.step_proj(dt)
        self.step_zones(dt)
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
        p.spin = max(0, p.spin - dt)
        if p.dead:
            if live:
                p.respawn -= dt
                if p.respawn <= 0:
                    self.spawn(p)
            return
        for a in ('inv', 'cd', 'dash_cd', 'slow', 'shoes', 'buf', 'lock', 'stun', 'skcd', 'frz', 'want_t'):
            setattr(p, a, max(0.0, getattr(p, a) - dt))
        mv, turn = c.mv, c.turn
        if c.tap >= 0:   # 짧게 톡 누른 방향도 기억했다가 칸 끝나면 감
            p.want, p.want_t = c.tap, 0.25
        # 직업 특수 공격
        if c.skill and p.skcd <= 0 and p.stun <= 0 and not p.charge and not p.combo and not p.dunk:
            self.skill(p, turn if turn >= 0 else quant(mv, -1))
        if p.combo > 0:   # 펜싱 연속 찌르기
            p.lock = max(p.lock, 0.05)
            p.combo_t -= dt
            if p.frz > 0:
                p.combo = 0
            elif p.combo_t <= 0:
                p.combo -= 1
                p.combo_t = 0.14
                self.stab(p)
        # 한 칸씩 이동 (칸 끝에서 남은 시간은 다음 칸으로 넘겨서 끊기지 않게)
        spare = 0.0
        if p.moving:
            p.mt += dt / p.md
            to = V2(p.cell[0] + 0.5, p.cell[1] + 0.5)
            if p.mt >= 1:
                spare = (p.mt - 1) * p.md
                p.moving, p.pos = False, to
                if p.dunk:
                    p.dunk, spare = False, 0.0
                    self.land(p)
            else:
                p.pos = p.frm.lerp(to, p.mt)
        if not p.moving and not p.dead:
            if p.kb > 0:   # 밀려나는 중
                p.kb -= 1
                if not self.start_move(p, p.kbd, 0.09):
                    p.kb = 0
            elif p.charge > 0:   # 씨름부 박치기 돌진
                p.charge -= 1
                nx, ny = p.cell[0] + DIRS[p.dir][0], p.cell[1] + DIRS[p.dir][1]
                q = self.who(nx, ny, p)
                if q:
                    p.charge = 0
                    if self.damage(q, JOBS[1]['dmg'], p, p.dir, 11, 2):
                        q.stun = max(q.stun, 0.8)
                elif not self.start_move(p, p.dir, DASH_STEP):
                    p.charge = 0
            elif p.dash > 0:
                p.dash -= 1
                if not self.start_move(p, p.dir, DASH_STEP):
                    p.dash = 0
            elif p.stun <= 0 and p.lock <= 0:
                d = turn if turn >= 0 else quant(mv, p.dir)
                if d < 0 and p.want_t > 0:
                    d = p.want
                p.want_t = 0
                if d >= 0:
                    p.dir = d
                    if turn < 0 and self.start_move(p, d, JOBS[p.job]['step'] * (1.6 if p.slow > 0 else 1) * (0.7 if p.shoes > 0 else 1)) and spare > 0:
                        p.mt = min(spare / p.md, 0.9)   # 남은 시간만큼 바로 이어서 움직임
                        p.pos = p.frm.lerp(V2(p.cell[0] + 0.5, p.cell[1] + 0.5), p.mt)
        p.face = DIRANG[p.dir]
        if c.atk:
            p.buf = 0.2
        if (c.atk_h or p.buf > 0) and p.cd <= 0 and p.stun <= 0:
            p.buf = 0
            self.attack(p, turn)
        # 아이템 줍기 (그 칸에 들어가면)
        cx, cy = cell_of(p)
        for it in self.items:
            if not it['type'] or (int(it['x']), int(it['y'])) != (cx, cy):
                continue
            I = ITEMS[it['type']]
            if 'heal' in I:
                if p.hp >= JOBS[p.job]['hp']:
                    continue
                p.hp = min(JOBS[p.job]['hp'], p.hp + I['heal'])
            else:
                p.shoes = I['spd']
            self.puff(V2(it['x'], it['y']), 10, (255, 230, 90), 3, 0.4, 0.08)
            if self.is_mine(p) and self.state != 'title':
                extra = f" (+{I['heal']})" if 'heal' in I else ' (잠깐 빨라짐!)'
                self.show_small((f"{p.name} " if self.mode == 'duo' else '') + f"{I['n']} 획득!{extra}", 2)
            it['type'], it['t'] = 0, ITEM_RE

    def add_marks(self, cells, c, life, a=120):
        for x, y in cells:
            self.marks.append(dict(x=x, y=y, c=c, life=life, max=life, a=a))

    def attack(self, p, turn):
        """공격: 정해진 칸에만 들어감"""
        w = WEAP[p.weapon]
        cx, cy = cell_of(p)
        d = turn if turn >= 0 else p.dir
        if w['melee'] and turn < 0:   # 도움: 앞 칸에 아무도 없고 옆에 붙은 적이 있으면 그쪽으로 돌아서 때림
            def hits(dd):
                return any(self.enemy_at(x, y, p) for x, y in attack_cells(cx, cy, dd, p.weapon))
            if not hits(d):
                for dd in range(4):
                    if dd != d and hits(dd):
                        d = dd
                        break
        p.dir, p.face, p.inv = d, DIRANG[d], 0   # 공격하면 부활 무적 풀림
        p.cd = w['cd'] * (BOT_CD[self.rule['lvl']] if p.bot else 1)
        p.swing = 0.22
        if not p.moving:   # 걷는 중엔 공격해도 안 멈춤
            p.lock = LOCK
        if w['melee']:
            cells = attack_cells(cx, cy, d, p.weapon)
            self.add_marks(cells, (255, 120, 40) if p.weapon == 1 else (190, 120, 255) if p.weapon == 7 else (255, 70, 70), 0.28)
            for x, y in cells:
                q = self.enemy_at(x, y, p)
                if q:
                    self.damage(q, w['dmg'], p, d if w['push'] else -1, p.weapon)
        elif p.weapon == 2:
            self.add_marks(line_cells(cx, cy, d, w['rng']), (255, 230, 90), 0.22, 50)
            self.proj.append(dict(k=2, pos=V2(cx + 0.5, cy + 0.5), v=V2(DIRS[d]) * w['spd'], life=(w['rng'] + 0.5) / w['spd'], o=p.slot, h=0, dmg=w['dmg'], wi=2, bn=0))
        elif p.weapon == 6:   # 테니스공: 벽에 맞으면 한 번 튕김
            self.add_marks(line_cells(cx, cy, d, w['rng']), (215, 245, 66), 0.22, 50)
            self.proj.append(dict(k=5, pos=V2(cx + 0.5, cy + 0.5), v=V2(DIRS[d]) * w['spd'], life=(w['rng'] + 0.5) / w['spd'], o=p.slot, h=0, dmg=w['dmg'], wi=6, bn=1))
        elif p.weapon in (11, 12):   # 물감 총 / 축구공
            sk = p.weapon == 12
            self.add_marks(line_cells(cx, cy, d, w['rng']), (240, 240, 240) if sk else PAINT[0], 0.22, 50)
            self.proj.append(dict(k=8 if sk else 7, pos=V2(cx + 0.5, cy + 0.5), v=V2(DIRS[d]) * w['spd'], life=(w['rng'] + 0.5) / w['spd'], o=p.slot, h=0,
                                  dmg=w['dmg'], wi=p.weapon, bn=0, slow=w.get('slow', 0), kick=1 if sk else 0, d=d))
        elif p.weapon == 8:   # 농구공: 십자 5칸
            tx, ty = self.basket_target(cx, cy, d, p)
            T = 0.16 + (abs(tx - cx) + abs(ty - cy)) * 0.08
            self.add_marks(cross_cells(tx, ty), (255, 150, 50), 0.4, 60)
            self.proj.append(dict(k=6, pos=V2(cx + 0.5, cy + 0.5), frm=V2(cx + 0.5, cy + 0.5), to=V2(tx + 0.5, ty + 0.5), life=T, T=T, o=p.slot, h=0, tx=tx, ty=ty, dmg=w['dmg']))
        elif p.weapon == 3:
            tx, ty = self.balloon_target(cx, cy, d, p)
            T = 0.14 + (abs(tx - cx) + abs(ty - cy)) * 0.08
            self.add_marks(blast_cells(tx, ty), (70, 170, 255), 0.45, 60)   # 떨어질 칸 미리 보여줌 (피할 수 있게)
            self.proj.append(dict(k=3, pos=V2(cx + 0.5, cy + 0.5), frm=V2(cx + 0.5, cy + 0.5), to=V2(tx + 0.5, ty + 0.5), life=T, T=T, o=p.slot, h=0, tx=tx, ty=ty))

    def skill(self, p, d):
        """직업 특수 공격"""
        J = JOBS[p.job]
        cx, cy = cell_of(p)
        if d < 0:
            d = p.dir
        if not p.moving:
            p.dir = d
        d = p.dir
        p.face, p.skcd, p.inv = DIRANG[d], J['cd'], 0
        col = JOB_COL[p.job]
        if self.is_mine(p) and self.state != 'title':
            self.show_small((f"{p.name} " if self.mode == 'duo' else '') + J['sk'] + '!', 1.2)
        if p.job == 0:   # 홈런: 앞 3칸 풀스윙, 3칸 날려버리기
            p.swing, p.lock = 0.3, LOCK * 2
            cells = attack_cells(cx, cy, d, 1)
            self.add_marks(cells, col, 0.45, 150)
            for x, y in cells:
                q = self.enemy_at(x, y, p)
                if q:
                    self.damage(q, J['dmg'], p, d, 10, 3)
        elif p.job == 1:   # 박치기
            p.charge, p.dash = 3, 0
            self.add_marks(line_cells(cx, cy, d, 3), col, 0.35, 80)
        elif p.job == 2:   # 관통샷
            p.swing, p.lock = 0.22, LOCK
            cells = pierce_cells(cx, cy, d)
            self.add_marks(cells, col, 0.4, 140)
            for x, y in cells:
                q = self.enemy_at(x, y, p)
                if q:
                    self.damage(q, J['dmg'], p, -1, 12)
        elif p.job == 3:   # 얼음 폭탄
            p.swing, p.lock = 0.22, LOCK
            tx, ty = ice_target(cx, cy, d)
            T = 0.18 + (abs(tx - cx) + abs(ty - cy)) * 0.08
            self.add_marks(blast_cells(tx, ty), col, 0.4, 60)
            self.proj.append(dict(k=4, pos=V2(cx + 0.5, cy + 0.5), frm=V2(cx + 0.5, cy + 0.5), to=V2(tx + 0.5, ty + 0.5), life=T, T=T, o=p.slot, h=0, tx=tx, ty=ty))
        elif p.job == 4:   # 돌려차기: 주변 8칸, 바깥으로 밀치기
            p.swing, p.spin, p.lock = 0.3, 0.3, LOCK
            self.add_marks(ring_cells(cx, cy), col, 0.4, 130)
            self.ring_hit(p, cx, cy, J['dmg'], 14)
        elif p.job == 5:   # 연속 찌르기: 지금 한 번 + 0.14초마다 두 번 더
            p.combo, p.combo_t, p.lock = 2, 0.14, 0.3
            self.stab(p)
        elif p.job == 6:   # 트리플 서브: 앞 + 대각선 2개
            p.swing, p.lock = 0.22, LOCK
            self.add_marks(serve_cells(cx, cy, d), col, 0.3, 60)
            dx, dy = DIRS[d]
            for v in (V2(dx, dy), V2(dx - dy, dy + dx), V2(dx + dy, dy - dx)):
                n = v.length()
                self.proj.append(dict(k=5, pos=V2(cx + 0.5, cy + 0.5), v=v * (13 / n), life=(6 * n + 0.4) / 13, o=p.slot, h=0, dmg=J['dmg'], wi=16, bn=0))
        elif p.job == 7:   # 고막 방송: 부채꼴 9칸 + 기절
            p.swing, p.lock = 0.3, LOCK * 2
            cells = cone_cells(cx, cy, d, 3)
            self.add_marks(cells, col, 0.5, 140)
            for x, y in cells:
                q = self.enemy_at(x, y, p)
                if q and self.damage(q, J['dmg'], p, -1, 17) and not q.dead:
                    q.stun = max(q.stun, 1.0)
        elif p.job == 9:   # 어퍼컷: 앞 1칸 (앞에 없으면 옆에 붙은 적 쪽으로)
            hit = lambda dd: any(self.enemy_at(x, y, p) for x, y in attack_cells(cx, cy, dd, 0))
            if not p.moving and not hit(d):
                for dd in range(4):
                    if hit(dd):
                        d = p.dir = dd
                        p.face = DIRANG[d]
                        break
            p.swing, p.lock = 0.3, LOCK * 2
            cells = attack_cells(cx, cy, d, 0)
            self.add_marks(cells, col, 0.45, 150)
            for x, y in cells:
                q = self.enemy_at(x, y, p)
                if q and self.damage(q, J['dmg'], p, -1, 19) and not q.dead:
                    q.stun = max(q.stun, 1.0)
        elif p.job == 10:   # 낚아채기: 첫 적을 내 앞 2번째 칸으로
            p.swing, p.lock = 0.3, LOCK * 2
            cells = line_cells(cx, cy, d, 7)
            self.add_marks(cells, col, 0.35, 90)
            q = None
            for x, y in cells:
                q = self.enemy_at(x, y, p)
                if q:
                    break
            if q and self.damage(q, J['dmg'], p, -1, 20) and not q.dead and not q.dunk:
                qx, qy = cell_of(q)
                dest = None
                for i in range(2, 8):
                    x, y = cx + DIRS[d][0] * i, cy + DIRS[d][1] * i
                    if (x, y) == (qx, qy):
                        break
                    if not solid_c(tile(x, y)) and not self.occupied(x, y, q):
                        dest = (x, y)
                        break
                if dest:
                    n = abs(dest[0] - qx) + abs(dest[1] - qy)
                    q.prev, q.frm, q.cell = (qx, qy), V2(q.pos), dest
                    q.mt, q.md, q.moving, q.kb, q.charge, q.combo = 0.0, max(0.06, n * 0.035), True, 0, 0, 0
                q.stun = max(q.stun, 0.7)
        elif p.job == 11:   # 물감 웅덩이
            p.swing, p.lock = 0.22, LOCK
            tx, ty = ice_target(cx, cy, d)
            self.zones.append(dict(x=tx, y=ty, t=4.0, o=p.slot, tk=0.25))
            self.puff(V2(tx + 0.5, ty + 0.5), 22, random.choice(PAINT), 4, 0.5, 0.1)
        elif p.job == 12:   # 강슛
            p.swing, p.lock = 0.3, LOCK
            self.add_marks(line_cells(cx, cy, d, 9), col, 0.25, 70)
            self.proj.append(dict(k=8, pos=V2(cx + 0.5, cy + 0.5), v=V2(DIRS[d]) * 16, life=9.5 / 16, o=p.slot, h=0, dmg=J['dmg'], wi=22, bn=0, kick=3, slam=True, d=d))
        else:   # 덩크슛: 점프해서 착지
            tx, ty = self.dunk_target(cx, cy, d, p)
            self.puff(V2(cx + 0.5, cy + 0.5), 8, (230, 230, 230), 2, 0.35, 0.1)
            p.prev, p.frm, p.cell = (cx, cy), V2(p.pos), (tx, ty)
            p.mt, p.md, p.moving, p.dunk, p.charge, p.kb = 0.0, 0.36, True, True, 0, 0

    def ring_hit(self, p, cx, cy, dmg, wi):
        """주변 8칸 맞히고 바깥으로 1칸 밀치기"""
        for x, y in ring_cells(cx, cy):
            q = self.enemy_at(x, y, p)
            if q:
                dx, dy = x - cx, y - cy
                pd = (0 if dx > 0 else 2) if abs(dx) >= abs(dy) else (1 if dy > 0 else 3)
                self.damage(q, dmg, p, pd, wi, 1)

    def stab(self, p):
        """펜싱 한 번 찌르기 (앞 3칸)"""
        cx, cy = cell_of(p)
        p.swing = 0.14
        cells = attack_cells(cx, cy, p.dir, 5)
        self.add_marks(cells, JOB_COL[5], 0.25, 130)
        for x, y in cells:
            q = self.enemy_at(x, y, p)
            if q:
                self.damage(q, JOBS[5]['dmg'], p, -1, 15)

    def land(self, p):
        """덩크 착지"""
        cx, cy = cell_of(p)
        p.lock, p.swing = LOCK, 0.3
        self.add_marks(ring_cells(cx, cy), JOB_COL[8], 0.45, 140)
        self.puff(V2(cx + 0.5, cy + 0.5), 22, (255, 160, 60), 5, 0.5, 0.1)
        self.ring_hit(p, cx, cy, JOBS[8]['dmg'], 18)

    def damage(self, q, dmg, src, push, wi, pn=1):
        if q.dead or q.inv > 0:
            return False
        q.hp -= dmg
        q.hurt, q.stun = 0.15, STUN
        self.puff(q.pos, 7, (255, 240, 180), 4, 0.3, 0.09)
        self.texts.append(dict(x=q.pos.x, y=q.pos.y - 0.6, t='-%d' % dmg, life=0.8, c=(255, 90, 90) if self.is_mine(q) else (255, 255, 255)))
        if q.hp <= 0:
            q.hp, q.dead, q.respawn = 0, True, RESPAWN
            q.deaths += 1
            q.dash = q.charge = q.kb = q.combo = 0
            q.frz, q.dunk = 0, False
            q.moving = False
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
        elif push >= 0 and not q.dunk:   # 밀치기 (pn칸, 점프 중엔 안 밀림)
            x, y = cell_of(q)
            q.pos, q.cell, q.moving, q.dash, q.charge = V2(x + 0.5, y + 0.5), (x, y), False, 0, 0
            q.kbd, q.kb = push, pn - 1
            if not self.start_move(q, push, 0.09):
                q.kb = 0
        return True

    def step_proj(self, dt):
        keep = []
        for b in self.proj:
            b['life'] -= dt
            dead = False
            if b['k'] in (2, 5, 7, 8):
                n = max(1, int(math.ceil(b['v'].length() * dt / 0.2)))
                for _ in range(n):
                    st = b['v'] * (dt / n)
                    b['pos'] += st
                    x, y = int(math.floor(b['pos'].x)), int(math.floor(b['pos'].y))
                    if solid_c(tile(x, y)):
                        self.puff(b['pos'], 5, (200, 200, 200), 2, 0.25, 0.06)
                        if b.get('bn'):   # 테니스공 튕김
                            b['bn'], b['pos'], b['v'] = 0, b['pos'] - st, -b['v']
                            b['life'] = 5.5 / b['v'].length()
                            continue
                        dead = True
                        break
                    own = self.players[b['o']]
                    q = self.enemy_at(x, y, own)
                    if q and q.slot != b['o']:
                        if b.get('kick'):
                            self.kick_hit(q, b, own or q)
                        elif self.damage(q, b.get('dmg', WEAP[2]['dmg']), own or q, -1, b.get('wi', 2)) and b.get('slow') and not q.dead:
                            q.slow = max(q.slow, b['slow'])
                        dead = True
                        break
                if b['life'] <= 0:
                    dead = True
            else:
                t = min(1.0, max(0.0, 1 - b['life'] / b['T']))
                b['pos'] = b['frm'].lerp(b['to'], t)
                b['h'] = 4 * 1.1 * t * (1 - t)
                if b['life'] <= 0:
                    dead = True
                    self.burst(b)
            if not dead:
                keep.append(b)
        self.proj = keep

    def kick_hit(self, q, b, src):
        """축구공: 밀치기 (강슛은 벽에 꽝 하면 더 아픔)"""
        qx, qy = cell_of(q)
        dx, dy = DIRS[b['d']]
        free = 0
        for i in range(1, b['kick'] + 1):
            x, y = qx + dx * i, qy + dy * i
            if solid_c(tile(x, y)) or self.occupied(x, y, q):
                break
            free += 1
        if self.damage(q, b['dmg'], src, b['d'], b['wi'], b['kick']) and b.get('slam') and free < b['kick'] and not q.dead:
            pos = V2(q.pos.x + dx * free, q.pos.y + dy * free)
            self.puff(pos, 16, (255, 255, 255), 5, 0.45, 0.1)
            self.texts.append(dict(x=pos.x, y=pos.y - 0.9, t='벽꽝!', life=0.9, c=(255, 225, 77)))
            if self.damage(q, 12, src, -1, 22) and not q.dead:
                q.stun = max(q.stun, 1.0)

    def step_zones(self, dt):
        """물감 웅덩이: 0.5초마다 7 + 느려짐"""
        for z in self.zones:
            z['t'] -= dt
            z['tk'] -= dt
            if z['tk'] > 0:
                continue
            z['tk'] = 0.5
            src = self.players[z['o']]
            cells = blast_cells(z['x'], z['y'])
            for q in self.players:
                if q and not q.dead and q.slot != z['o'] and cell_of(q) in cells:
                    if self.damage(q, JOBS[11]['dmg'], src or q, -1, 21) and not q.dead:
                        q.slow = max(q.slow, 1.0)
        self.zones = [z for z in self.zones if z['t'] > 0]

    def burst(self, b):   # 물풍선 / 얼음 폭탄 터짐: 3x3칸, 농구공: 십자 5칸
        if b['k'] == 6:
            cells = cross_cells(b['tx'], b['ty'])
            self.add_marks(cells, (255, 150, 50), 0.4, 130)
            self.puff(V2(b['tx'] + 0.5, b['ty'] + 0.5), 14, (255, 160, 60), 4, 0.4, 0.09)
            src = self.players[b['o']]
            for q in self.players:
                if q and not q.dead and q.slot != b['o'] and cell_of(q) in cells:
                    self.damage(q, b['dmg'], src or q, -1, 8)
            return
        ice = b['k'] == 4
        cells = blast_cells(b['tx'], b['ty'])
        self.add_marks(cells, (170, 235, 255) if ice else (70, 170, 255), 0.7 if ice else 0.45, 150 if ice else 120)
        self.puff(V2(b['tx'] + 0.5, b['ty'] + 0.5), 26, (220, 245, 255) if ice else (90, 180, 255), 5, 0.6, 0.11)
        src = self.players[b['o']]
        for q in self.players:
            if q and not q.dead and q.slot != b['o'] and cell_of(q) in cells:
                if ice:
                    if self.damage(q, JOBS[3]['dmg'], src or q, -1, 13) and not q.dead:
                        q.frz, q.stun, q.dash, q.charge = 1.5, max(q.stun, 1.5), 0, 0
                else:
                    if q.inv <= 0:
                        q.slow = max(q.slow, WEAP[3]['slow'])
                    self.damage(q, WEAP[3]['dmg'], src or q, -1, 3)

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
        """맵은 한 번만 그려서 재사용 (방마다 바닥·가구 모양이 달라)"""
        S = max(8, int(S))
        surf = pygame.Surface((TW * S, TH * S))
        surf.fill((43, 47, 60))
        shade = lambda c, k: tuple(max(0, min(255, int(v * k))) for v in c)
        hsh = lambda x, y: ((x * 73856093) ^ (y * 19349663)) & 0xffffffff

        def room_of(x, y):
            ri = ROOMID[y][x]
            if ri < 0:
                rs = rooms_of(x + 0.5, y + 0.5)
                ri = rs[0] if rs else 0
            return ROOMS[ri]
        for y in range(TH):
            for x in range(TW):
                if MAP[y][x] == '#':
                    continue
                Rm = room_of(x, y)
                f, X, Y, p = Rm['f'], x * S, y * S, Rm['p']
                pygame.draw.rect(surf, f, (X, Y, S, S))
                if p == 'wood':
                    for i in range(4):
                        pygame.draw.rect(surf, shade(f, 0.94 if (i + x) % 2 else 1.03), (X, Y + i * S // 4, S, S // 4 - 1))
                elif p == 'tile':
                    pygame.draw.rect(surf, shade(f, 0.96 if (x + y) % 2 else 1.02), (X, Y, S, S))
                    pygame.draw.rect(surf, shade(f, 0.85), (X, Y, S, S), 1)
                elif p == 'check':
                    pygame.draw.rect(surf, shade(f, 0.9 if (x + y) % 2 else 1.05), (X, Y, S, S))
                elif p == 'carpet':
                    for i in range(4):
                        pygame.draw.rect(surf, shade(f, 1.12), (X + S // 6 + (i % 2) * S // 2, Y + S // 6 + (i // 2) * S // 2, 2, 2))
                elif p == 'dirt':
                    h = hsh(x, y)
                    for i in range(4):
                        pygame.draw.rect(surf, shade(f, 0.86 if (h >> i) & 1 else 1.1), (X + (h >> (i * 3)) % max(1, S - 3), Y + (h >> (i * 3 + 7)) % max(1, S - 3), 2, 2))
                elif p == 'roof':   # 옥상 초록 바닥
                    if x % 4 == 0:
                        pygame.draw.rect(surf, shade(f, 0.8), (X, Y, 2, S))
                    if y % 4 == 0:
                        pygame.draw.rect(surf, shade(f, 0.8), (X, Y, S, 2))
                    if y % 8 == 3:
                        pygame.draw.rect(surf, shade(f, 1.15), (X, Y + S // 2 - 1, S, 2))
                elif p == 'grass':
                    pygame.draw.rect(surf, shade(f, 1.06 if x % 4 < 2 else 0.95), (X, Y, S, S))
                    h = hsh(x, y)
                    if h % 7 == 0:
                        pygame.draw.circle(surf, [(255, 216, 77), (255, 143, 177), (255, 255, 255)][h % 3], (X + S // 2, Y + S // 2), max(2, S // 10))
        # 칸 나눔 줄 (칸 단위로 움직이니까 잘 보이게)
        line = pygame.Surface((S, S), pygame.SRCALPHA)
        pygame.draw.rect(line, (0, 0, 0, 34), (0, 0, S, S), 1)
        for y in range(TH):
            for x in range(TW):
                if MAP[y][x] != '#':
                    surf.blit(line, (x * S, y * S))
        # 방마다 특별 장식
        for Rm in ROOMS:
            deco, rx, ry, rw, rh = Rm.get('deco'), Rm['x'], Rm['y'], Rm['w'], Rm['h']
            if deco in ('court', 'field'):
                wd = 3 if deco == 'field' else 2
                pygame.draw.rect(surf, (240, 240, 240), ((rx + 1) * S, (ry + 1) * S, (rw - 2) * S, (rh - 2) * S), wd)
                cx = int((rx + rw / 2) * S)
                pygame.draw.line(surf, (240, 240, 240), (cx, (ry + 1) * S), (cx, (ry + rh - 1) * S), wd)
                pygame.draw.circle(surf, (240, 240, 240), (cx, int((ry + rh / 2) * S)), int((3.2 if deco == 'field' else 2.2) * S), wd)
                if deco == 'field':
                    for gx in (rx + 1, rx + rw - 6):
                        pygame.draw.rect(surf, (240, 240, 240), (gx * S, int((ry + rh / 2 - 5) * S), 5 * S, 10 * S), wd)
            elif deco == 'border':
                pygame.draw.rect(surf, (200, 170, 100), (int((rx + .5) * S), int((ry + .5) * S), (rw - 1) * S, (rh - 1) * S), 3)
            elif deco == 'stripes':
                if rw >= rh:
                    for x in range(rx + 1, rx + rw - 1, 2):
                        pygame.draw.rect(surf, shade(Rm['f'], 1.15), (x * S, int((ry + rh / 2) * S) - 2, S, 4))
                else:
                    for y in range(ry + 1, ry + rh - 1, 2):
                        pygame.draw.rect(surf, shade(Rm['f'], 1.15), (int((rx + rw / 2) * S) - 2, y * S, 4, S))
        # 가구
        for y in range(TH):
            for x in range(TW):
                ch, X, Y = MAP[y][x], x * S, y * S
                if ch not in 'DTL':
                    continue
                Rm = room_of(x, y)
                same = lambda dx, dy: tile(x + dx, y + dy) == ch
                if ch == 'D':
                    st = Rm.get('d', 'desk')
                    if st == 'piano':
                        if not same(-1, 0) and not same(1, 0):
                            pygame.draw.rect(surf, (90, 59, 38), (X + S // 4, Y + S // 4, S // 2, S // 2))
                        else:
                            pygame.draw.rect(surf, (22, 22, 28), (X, Y + 2, S, S - 4))
                            pygame.draw.rect(surf, (244, 244, 244), (X, Y + S * 5 // 8, S, S // 4))
                    elif st == 'gym':
                        pygame.draw.rect(surf, (233, 226, 210), (X + 1, Y + 2, S - 2, S - 4))
                        pygame.draw.rect(surf, (192, 57, 43), (X + 1, Y + 2, S - 2, S // 5))
                    elif st == 'pc':
                        pygame.draw.rect(surf, (217, 221, 227), (X + 1, Y + 2, S - 2, S - 4))
                        pygame.draw.rect(surf, (35, 39, 47), (X + S // 5, Y + S // 7, S * 3 // 5, S * 2 // 5))
                        pygame.draw.rect(surf, (79, 179, 255) if (x + y) % 3 else (110, 224, 122), (X + S // 4, Y + S // 5, S // 2, S * 2 // 7))
                    elif st == 'chair':
                        pygame.draw.rect(surf, (122, 31, 43), (X + S // 7, Y + S // 7, S * 5 // 7, S * 5 // 7))
                        pygame.draw.rect(surf, (184, 51, 74), (X + S // 5, Y + S // 3, S * 3 // 5, S // 3))
                    elif st == 'ac':   # 실외기
                        pygame.draw.rect(surf, (207, 213, 220), (X + 1, Y + 2, S - 2, S - 4))
                        pygame.draw.circle(surf, (125, 135, 147), (X + S // 2, Y + S // 2 + 1), max(3, S * 11 // 40), 2)
                        pygame.draw.line(surf, (125, 135, 147), (X + S // 4, Y + S // 2 + 1), (X + S * 3 // 4, Y + S // 2 + 1), 2)
                    elif st == 'box':
                        pygame.draw.rect(surf, (185, 138, 82), (X + 1, Y + 1, S - 2, S - 2))
                        pygame.draw.rect(surf, (138, 98, 54), (X + 1, Y + 1, S - 2, S - 2), 2)
                        pygame.draw.rect(surf, (232, 211, 168), (X + S // 2 - 2, Y + 1, 4, S - 2))
                    else:
                        pygame.draw.rect(surf, (0, 0, 0), (X + 4, Y + 6, S - 6, S - 6))
                        pygame.draw.rect(surf, (139, 90, 43), (X + 2, Y + 3, S - 4, S - 7))
                        pygame.draw.rect(surf, (232, 226, 208), (X + S // 4, Y + S // 3, S // 3, S // 4))
                elif ch == 'T':
                    st = Rm.get('t', 'table')
                    if st == 'lab':
                        pygame.draw.rect(surf, (233, 238, 242), (X, Y, S, S))
                        pygame.draw.rect(surf, (32, 38, 46), (X + 1, Y + 1, S - 2, S - 2))
                    elif st == 'read':
                        pygame.draw.rect(surf, (154, 106, 58), (X, Y + 1, S, S - 2))
                        if (x * 5 + y) % 3 == 0:
                            pygame.draw.rect(surf, [(231, 76, 60), (52, 152, 219), (39, 174, 96)][(x + y) % 3], (X + S // 4, Y + S // 3, S // 2, S // 3))
                    elif st == 'stage':
                        pygame.draw.rect(surf, (107, 74, 46), (X, Y, S, S))
                        for i in range(4):
                            pygame.draw.rect(surf, (138, 98, 64), (X, Y + i * S // 4, S, S // 5))
                        if not same(0, -1):
                            pygame.draw.rect(surf, (176, 30, 53), (X, Y, S, S // 4))
                    elif st == 'bench':
                        pygame.draw.rect(surf, (74, 122, 58), (X, Y + S // 5, S, S * 3 // 5))
                        for i in range(3):
                            pygame.draw.rect(surf, (106, 160, 79), (X, Y + S // 4 + i * S // 5, S, max(2, S // 8)))
                    elif st == 'counter':
                        pygame.draw.rect(surf, (214, 90, 49), (X, Y, S, S))
                        pygame.draw.rect(surf, [(255, 216, 77), (79, 179, 255), (255, 143, 177), (110, 224, 122)][(x * 3) % 4], (X + S // 5, Y + S // 3, S // 4, S // 3))
                    else:
                        pygame.draw.rect(surf, (127, 182, 217), (X, Y + 1, S, S - 2))
                        if (x * 7 + y) % 3 == 0:
                            pygame.draw.circle(surf, (255, 255, 255), (X + S // 2, Y + S // 2), S // 5)
                            pygame.draw.circle(surf, (243, 156, 18), (X + S // 2, Y + S // 2), S // 10)
                else:
                    st = Rm.get('l', 'locker')
                    if st == 'shelf':
                        pygame.draw.rect(surf, (94, 60, 34), (X, Y, S, S))
                        h = hsh(x, y)
                        for row in range(2):
                            for i in range(4):
                                c = [(231, 76, 60), (52, 152, 219), (241, 196, 15), (39, 174, 96), (155, 89, 182)][(h >> (i + row * 4)) % 5]
                                pygame.draw.rect(surf, c, (X + 2 + i * S // 4, Y + 3 + row * S // 2, max(2, S // 5), S * 2 // 5))
                    elif st == 'rack':
                        pygame.draw.rect(surf, (31, 36, 48), (X, Y, S, S))
                        for i in range(4):
                            pygame.draw.rect(surf, (50, 58, 76), (X + 2, Y + 2 + i * S // 4, S - 4, S // 6))
                            pygame.draw.rect(surf, (110, 224, 122) if (x + y + i) % 3 else (255, 90, 90), (X + S - 6, Y + 3 + i * S // 4, 2, 2))
                    elif st == 'tank':   # 물탱크
                        l_, r_, u_, d_ = same(-1, 0), same(1, 0), same(0, -1), same(0, 1)
                        x0, y0 = X + (0 if l_ else 2), Y + (0 if u_ else 2)
                        pygame.draw.rect(surf, (61, 127, 196), (x0, y0, X + S - (0 if r_ else 2) - x0, Y + S - (0 if d_ else 2) - y0))
                        if not r_ and not d_:
                            pygame.draw.circle(surf, (232, 238, 245), (X + S // 5, Y + S // 5), max(2, S // 6))
                    elif st == 'goal':
                        pygame.draw.rect(surf, (225, 225, 225), (X, Y, S, S))
                        for i in range(3, S, 5):
                            pygame.draw.line(surf, (170, 170, 170), (X + i, Y), (X + i, Y + S))
                            pygame.draw.line(surf, (170, 170, 170), (X, Y + i), (X + S, Y + i))
                    else:
                        pygame.draw.rect(surf, (79, 109, 143), (X, Y, S, S))
                        pygame.draw.rect(surf, (102, 136, 173), (X, Y, S, max(2, S // 7)))
                        pygame.draw.line(surf, (59, 84, 112), (X + S // 2, Y + 3), (X + S // 2, Y + S), 2)
        # 벽
        for y in range(TH):
            for x in range(TW):
                if MAP[y][x] != '#':
                    continue
                X, Y = x * S, y * S
                pygame.draw.rect(surf, (91, 98, 118), (X, Y, S, S))
                pygame.draw.rect(surf, (108, 116, 137), (X, Y, S, max(2, S // 10)))
                if y + 1 < TH and MAP[y + 1][x] != '#':
                    pygame.draw.rect(surf, (58, 63, 78), (X, Y + int(S * 0.62), S, S - int(S * 0.62)))
        for Rm in ROOMS:
            img = self.font(max(12, int(S * 0.7))).render(Rm['n'], True, (255, 255, 255))
            img.set_alpha(80)
            lx, ly = Rm.get('lab', (1.4, 0.15))
            surf.blit(img, ((Rm['x'] + lx) * S, (Rm['y'] + ly) * S))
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
            self.item_icon(sc, ['', 'milk', 'shoes'][it['type']], x, y, S * 0.7)
        # 공격 칸 번쩍
        cellsurf = pygame.Surface((S, S), pygame.SRCALPHA)
        alive_m = []
        for m in self.marks:
            m['life'] -= 1 / 60
            if m['life'] <= 0:
                continue
            alive_m.append(m)
            if not see_pt(m['x'] + 0.5, m['y'] + 0.5):
                continue
            k = m['life'] / m['max']
            cellsurf.fill((*m['c'], int(m['a'] * k)))
            pygame.draw.rect(cellsurf, (*m['c'], int(230 * k)), (1, 1, S - 2, S - 2), 2)
            sc.blit(cellsurf, (sx(m['x']), sy(m['y'])))
        self.marks = alive_m
        # 물감 웅덩이
        for z in self.zones:
            k = min(1.0, z['t'] / 0.6)
            for x, y in blast_cells(z['x'], z['y']):
                if not see_pt(x + 0.5, y + 0.5):
                    continue
                h = ((x * 73856093) ^ (y * 19349663)) & 0xffffffff
                blob = pygame.Surface((S, S), pygame.SRCALPHA)
                pygame.draw.ellipse(blob, (*PAINT[h % 4], int(140 * k)), (1, 3, S - 2, S - 6))
                pygame.draw.circle(blob, (*PAINT[(h >> 3) % 4], int(180 * k)), (S // 2 + (h >> 5) % 7 - 3, S // 2 + (h >> 9) % 7 - 3), max(2, S // 6))
                sc.blit(blob, (sx(x), sy(y)))
        # 내 공격 범위 미리보기
        if self.state in ('play', 'count'):
            for p in self.players:
                if not self.is_mine(p) or p.dead:
                    continue
                cx, cy = cell_of(p)
                cells = self.weap_cells(p, cx, cy, p.dir)
                cellsurf.fill((*PCOL[p.slot], 34))
                pygame.draw.rect(cellsurf, (*[min(255, int(v * 1.3)) for v in PCOL[p.slot]], 210), (2, 2, S - 4, S - 4), 2)
                for x, y in cells:
                    sc.blit(cellsurf, (sx(x), sy(y)))
        for b in self.proj:
            if not see_pt(b['pos'].x, b['pos'].y):
                continue
            x, y = sx(b['pos'].x), sy(b['pos'].y)
            if b['k'] == 2:
                pygame.draw.circle(sc, (220, 220, 220), (int(x), int(y)), max(2, int(S * 0.1)))
            elif b['k'] == 7:   # 물감
                pygame.draw.circle(sc, PAINT[b['o'] % 4], (int(x), int(y)), max(3, int(S * 0.13)))
            elif b['k'] == 8:   # 축구공
                self.soccer(sc, x, y, S * 0.16)
            elif b['k'] == 5:   # 테니스공
                pygame.draw.circle(sc, (215, 245, 66), (int(x), int(y)), max(3, int(S * 0.13)))
                pygame.draw.circle(sc, (122, 143, 18), (int(x), int(y)), max(3, int(S * 0.13)), 1)
            else:
                pygame.draw.ellipse(sc, (30, 30, 30), (x - S * 0.2, y - S * 0.1, S * 0.4, S * 0.2))
                if b['k'] == 4:   # 얼음 폭탄
                    r2, yy = S * (0.2 + b['h'] * 0.06), y - b['h'] * S
                    pts = [(x, yy - r2), (x + r2, yy), (x, yy + r2), (x - r2, yy)]
                    pygame.draw.polygon(sc, (191, 240, 255), pts)
                    pygame.draw.polygon(sc, (255, 255, 255), pts, 2)
                elif b['k'] == 6:   # 농구공
                    self.ball(sc, x, y - b['h'] * S, S * (0.18 + b['h'] * 0.05))
                else:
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

    def soccer(self, sc, x, y, r):
        x, y, r = int(x), int(y), max(3, int(r))
        pygame.draw.circle(sc, (255, 255, 255), (x, y), r)
        pygame.draw.circle(sc, (34, 34, 34), (x, y), r, 1)
        pygame.draw.polygon(sc, (34, 34, 34), [(x + math.cos(i * 1.2566 - 1.57) * r * 0.42, y + math.sin(i * 1.2566 - 1.57) * r * 0.42) for i in range(5)])

    def ball(self, sc, x, y, r):
        x, y, r = int(x), int(y), max(3, int(r))
        pygame.draw.circle(sc, (240, 138, 36), (x, y), r)
        pygame.draw.circle(sc, (90, 44, 6), (x, y), r, 1)
        pygame.draw.line(sc, (90, 44, 6), (x - r, y), (x + r, y), 1)
        pygame.draw.line(sc, (90, 44, 6), (x, y - r), (x, y + r), 1)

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
        elif ty == 'milk':
            pygame.draw.rect(sc, (255, 255, 255), (x - s * 0.25, y - s * 0.25, s * 0.5, s * 0.62))
            pygame.draw.rect(sc, (59, 138, 217), (x - s * 0.25, y + s * 0.05, s * 0.5, s * 0.18))
        elif ty == 'shoes':
            pygame.draw.rect(sc, (255, 90, 90), (x - s * 0.38, y - s * 0.05, s * 0.76, s * 0.32), border_radius=max(1, int(s * 0.12)))
            pygame.draw.rect(sc, (255, 138, 138), (x - s * 0.38, y - s * 0.3, s * 0.36, s * 0.35), border_radius=max(1, int(s * 0.1)))

    def draw_player(self, sc, p, x, y, S):
        air = math.sin(math.pi * min(1.0, max(0.0, p.mt))) if (p.dunk and p.moving) else 0.0   # 덩크 점프 높이
        r = R * S * (1 + air * 0.25)
        pygame.draw.ellipse(sc, (15, 15, 20), (x - r * 1.05, y + r * 0.1, r * 2.1, r * 1.1))
        y -= air * S * 0.7
        C = PCOL[p.slot]
        dark = tuple(int(v * 0.55) for v in C)
        if p.inv > 0 and int(self.time * 12) % 2:
            C = tuple(int(v * 0.6 + 100) for v in C)
        if self.is_mine(p):
            pygame.draw.ellipse(sc, (255, 255, 255), (x - r * 1.35, y - r * 0.25, r * 2.7, r * 1.6), 2)
        f = dir_of(p.face + ((1 - p.spin / 0.3) * math.pi * 2 if p.spin > 0 else 0))
        side = V2(-f.y, f.x)
        P = lambda a, b: (int(x + f.x * a * r + side.x * b * r), int(y + f.y * a * r + side.y * b * r))
        sw = max(0.0, 1 - p.swing / 0.22) if p.swing > 0 else 1
        if p.weapon == 1:
            a0 = (-80 + sw * 150) if p.swing > 0 else 30
            bd = f.rotate(a0)
            h0 = V2(P(0.6, 0.55))
            pygame.draw.line(sc, (201, 139, 74), h0, h0 + bd * r * 1.7, max(3, int(r * 0.28)))
        elif p.weapon == 2:
            self.item_icon(sc, 2, *P(1.05, 0), r * 1.1)
        elif p.weapon == 3 and p.swing <= 0:
            pygame.draw.circle(sc, (79, 179, 255), P(1.0, 0.5), int(r * 0.38))
        elif p.weapon == 4 and p.swing > 0:   # 발차기
            kick = math.sin(sw * math.pi) * 1.1
            pygame.draw.line(sc, (244, 244, 244), P(0.2, 0.25), P(0.6 + kick, 0.25), max(3, int(r * 0.34)))
            pygame.draw.circle(sc, (255, 217, 176), P(0.6 + kick, 0.25), max(2, int(r * 0.22)))
        elif p.weapon == 5:   # 펜싱 칼
            st = math.sin(min(1.0, max(0.0, 1 - p.swing / 0.14)) * math.pi) * 1.2 if p.swing > 0 else 0
            pygame.draw.line(sc, (232, 238, 245), P(0.7 + st, 0.62), P(2.3 + st, 0.3), max(2, int(r * 0.1)))
            pygame.draw.circle(sc, (201, 162, 39), P(0.85 + st, 0.6), max(2, int(r * 0.2)))
        elif p.weapon == 6:   # 테니스 라켓
            pygame.draw.line(sc, (40, 40, 40), P(0.8, 0.62), P(1.4, 0.75), max(2, int(r * 0.12)))
            pygame.draw.circle(sc, (231, 76, 60), P(1.75, 0.8), max(3, int(r * 0.4)), 2)
        elif p.weapon == 7:   # 확성기
            k = 1 + math.sin(sw * math.pi) * 0.25 if p.swing > 0 else 1
            pygame.draw.polygon(sc, (245, 245, 245), [P(0.7, -0.12), P(0.7 + 0.8 * k, -0.45 * k), P(0.7 + 0.8 * k, 0.45 * k), P(0.7, 0.12)])
            pygame.draw.polygon(sc, (85, 85, 85), [P(0.7, -0.12), P(0.7 + 0.8 * k, -0.45 * k), P(0.7 + 0.8 * k, 0.45 * k), P(0.7, 0.12)], 1)
        elif p.weapon == 8 and p.swing <= 0:   # 농구공
            self.ball(sc, *P(1.0, 0.55), r * 0.36)
        elif p.weapon == 10:   # 낚싯대
            k = math.sin(sw * math.pi) if p.swing > 0 else 0
            pygame.draw.line(sc, (122, 74, 34), P(0.7, 0.62), P(2.2 + k * 0.6, 0.2 - k * 0.3), max(2, int(r * 0.12)))
            pygame.draw.line(sc, (230, 230, 230), P(2.2 + k * 0.6, 0.2 - k * 0.3), P(2.3 + k * 1.4, 0.5), 1)
        elif p.weapon == 11:   # 붓
            pygame.draw.line(sc, (201, 139, 74), P(0.75, 0.6), P(1.6, 0.75), max(2, int(r * 0.14)))
            pygame.draw.circle(sc, PAINT[p.slot % 4], P(1.7, 0.77), max(2, int(r * 0.2)))
        elif p.weapon == 12 and p.swing <= 0:   # 축구공
            self.soccer(sc, *P(1.05, 0.2), r * 0.32)
        punch = math.sin(sw * math.pi) * 0.7 if p.weapon in (0, 9) and p.swing > 0 else 0
        skin = (255, 217, 176)
        glove = p.weapon == 9   # 복싱 글러브
        for a, b in ((0.72 + punch, 0.62), (0.72, -0.62)):
            pygame.draw.circle(sc, (214, 48, 49) if glove else skin, P(a, b), max(2, int(r * (0.34 if glove else 0.26))))
            pygame.draw.circle(sc, (90, 70, 60), P(a, b), max(2, int(r * (0.34 if glove else 0.26))), 1)
        pygame.draw.circle(sc, C, (int(x), int(y)), int(r))
        pygame.draw.circle(sc, dark, (int(x), int(y)), int(r), max(2, int(S * 0.05)))
        pygame.draw.circle(sc, skin, P(0.3, 0), int(r * 0.55))
        for s in (-1, 1):
            pygame.draw.circle(sc, (34, 34, 34), P(0.5, s * 0.24), max(1, int(r * 0.11)))
        if p.hurt > 0:
            pygame.draw.circle(sc, (255, 255, 255), (int(x), int(y)), int(r), 0)
        if p.weapon == 4:   # 태권도 머리띠
            pygame.draw.line(sc, (192, 57, 43), P(-0.05, -0.6), P(-0.05, 0.6), max(2, int(r * 0.18)))
        if p.slow > 0:
            pygame.draw.circle(sc, (90, 180, 255), (int(x), int(y)), int(r * 1.15), 2)
        if p.stun > 0.3 and p.frz <= 0:   # 기절 (머리 위 별)
            for i in range(3):
                t = self.time * 5 + i * 2.1
                cx_, cy_ = int(x + math.cos(t) * r * 0.9), int(y - r * 1.1 + math.sin(t) * r * 0.3)
                pygame.draw.polygon(sc, (255, 225, 77), [(cx_, cy_ - 5), (cx_ + 2, cy_ - 1), (cx_ + 5, cy_), (cx_ + 2, cy_ + 1), (cx_, cy_ + 5), (cx_ - 2, cy_ + 1), (cx_ - 5, cy_), (cx_ - 2, cy_ - 1)])
        if p.frz > 0:   # 꽁꽁 언 얼음
            ice = pygame.Surface((int(r * 2.6), int(r * 2.6)), pygame.SRCALPHA)
            ice.fill((190, 240, 255, 140))
            pygame.draw.rect(ice, (255, 255, 255, 230), ice.get_rect(), 2)
            sc.blit(ice, (x - r * 1.3, y - r * 1.3))

    def draw_tags(self, sc, p, x, y, S):
        bw, bh = max(30, S * 1.0), max(4, S * 0.13)
        by = y - R * S - max(8, S * 0.3)
        pygame.draw.rect(sc, (0, 0, 0), (x - bw / 2 - 1, by - 1, bw + 2, bh + 2))
        k = max(0, min(1, p.hp / JOBS[p.job]['hp']))
        pygame.draw.rect(sc, (76, 217, 100) if k > 0.5 else (255, 204, 0) if k > 0.25 else (255, 59, 48), (x - bw / 2, by, bw * k, bh))
        self.text(sc, ('▼ ' if self.is_mine(p) else '') + p.name + ' · ' + JOBS[p.job]['n'], max(11, int(S * 0.45)), (x, by - S * 0.3), tuple(min(255, int(v * 1.25)) for v in PCOL[p.slot]))

    def draw_hud(self, sc, W, H, top):
        f = self.font
        # 위 줄: 점수
        rows = sorted([p for p in self.players if p], key=lambda p: (-p.kills, p.deaths))
        x = 10
        for p in rows:
            r = pygame.Rect(x, 8, 232, 32)
            pygame.draw.rect(sc, (60, 56, 30) if self.is_mine(p) else (36, 38, 48), r, border_radius=8)
            pygame.draw.circle(sc, PCOL[p.slot], (x + 16, 24), 8)
            self.text(sc, f"{p.name}·{JOBS[p.job]['n'][:2]}", 15, (x + 30, 14), center=False, shadow=False)
            self.text(sc, f'{p.kills} KO', 16, (x + 202, 24), (255, 225, 77), shadow=False)
            x += 240
        tt = (f"{int(self.clock) // 60}:{int(math.ceil(self.clock)) % 60:02d}" if self.rule['mode'] == 'time' else f"{self.rule['ko']} KO 먼저!")
        if self.rule['mode'] == 'time':
            s = max(0, int(math.ceil(self.clock)))
            tt = f'{s // 60}:{s % 60:02d}'
        self.text(sc, tt, 26, (W - 70, 24), (255, 107, 107) if self.rule['mode'] == 'time' and self.clock < 15 and self.state == 'play' else (255, 255, 255))
        # 아래: 내 상태
        mine = [p for p in self.players if self.is_mine(p)]
        for i, p in enumerate(mine):
            bw, bh = 290, 58
            bx = 10 if i == 0 else W - bw - 10
            by = H - bh - 10
            s = pygame.Surface((bw, bh), pygame.SRCALPHA)
            s.fill((0, 0, 0, 160))
            sc.blit(s, (bx, by))
            pygame.draw.rect(sc, PCOL[p.slot], (bx, by + 8, 5, bh - 16))
            mh = JOBS[p.job]['hp']
            k = max(0, min(1, p.hp / mh))
            pygame.draw.rect(sc, (70, 70, 80), (bx + 14, by + 8, bw - 28, 16), border_radius=6)
            if k > 0:
                pygame.draw.rect(sc, (76, 217, 100) if k > 0.5 else (255, 204, 0) if k > 0.25 else (255, 59, 48), (bx + 14, by + 8, (bw - 28) * k, 16), border_radius=6)
            J = JOBS[p.job]
            self.text(sc, f"{p.name} · {J['n']}  {int(math.ceil(p.hp))}/{mh}", 13, (bx + bw / 2, by + 16), shadow=False)
            self.text(sc, WEAP[p.weapon]['n'], 16, (bx + 16, by + 32), center=False, shadow=False)
            sk = max(0.0, min(1.0, 1 - p.skcd / J['cd']))   # 특수 공격 게이지
            gx, gy, gw = bx + 100, by + 34, 120
            pygame.draw.rect(sc, (60, 50, 80), (gx, gy, gw, 16), border_radius=6)
            pygame.draw.rect(sc, (190, 110, 255) if sk >= 1 else (120, 80, 170), (gx, gy, gw * sk, 16), border_radius=6)
            self.text(sc, J['sk'] + (' OK!' if sk >= 1 else f' {int(math.ceil(p.skcd))}'), 13, (gx + gw / 2, gy + 8), shadow=False)
            if p.dead and self.state == 'play':
                self.text(sc, f'{max(1, int(math.ceil(p.respawn)))}초 뒤 부활', 24, (bx + bw / 2, by - 20))
        # 킬 로그
        fy = top + 10
        for fe in self.feed[-4:]:
            a = self.players[fe['a']].name if fe['a'] >= 0 and self.players[fe['a']] else ''
            b = self.players[fe['b']].name if self.players[fe['b']] else '?'
            ic = JOBS[fe['w'] - 10]['sk'] if fe['w'] >= 10 else WEAP_SHORT[fe['w']]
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
            self.text(sc, f"{i + 1}. {p.name} ({JOBS[p.job]['n']})", 20, (r.x + 54, ry - 12), center=False, shadow=False)
            self.text(sc, f'{p.kills} KO  ·  {p.deaths} 다운', 20, (r.right - 110, ry), (255, 225, 77), shadow=False)
        self.text(sc, 'R 다시 하기   ·   ESC 처음 화면', 20, (W / 2, r.bottom - 20))

    def draw_title(self, sc):
        W, H = sc.get_size()
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((5, 12, 8, 175))
        sc.blit(dim, (0, 0))
        cw, ch = 660, 800
        r = pygame.Rect(W / 2 - cw / 2, H / 2 - ch / 2, cw, ch)
        pygame.draw.rect(sc, (30, 66, 50), r, border_radius=18)
        pygame.draw.rect(sc, (138, 90, 43), r, 6, border_radius=18)
        self.text(sc, '교실 대난투', 64, (W / 2, r.y + 60), (255, 225, 77))
        for i, c in enumerate(PCOL):
            pygame.draw.circle(sc, c, (int(W / 2 - 45 + i * 30), r.y + 112), 10)
        self.text(sc, '최대 4명 대난투! 직업(동아리)마다 공격이 달라', 18, (W / 2, r.y + 145))
        ru = self.rule
        lines = [
            ('M', '방식', '시간제' if ru['mode'] == 'time' else 'KO 먼저'),
            ('T', '시간 / 목표', f"{ru['len'] // 60}분" if ru['mode'] == 'time' else f"{ru['ko']} KO"),
            ('P', '맵', (MAPS[ru['map']]['n'] if ru['map'] < len(MAPS) else '랜덤')),
            ('B', '봇 수', f"{ru['bots']}명" if ru['bots'] else '없음'),
            ('L', '봇 실력', ['쉬움', '보통', '어려움'][ru['lvl']]),
            ('Z', '1P 직업', JOBS[self.picks[0]]['n'] if self.picks[0] < RJ else '랜덤'),
            ('X', '2P 직업', JOBS[self.picks[1]]['n'] if self.picks[1] < RJ else '랜덤')]
        y = r.y + 180
        for k, n, v in lines:
            self.text(sc, f'[{k}]  {n}', 20, (r.x + 120, y), center=False, shadow=False)
            self.text(sc, v, 22, (r.x + 420, y + 12), (255, 225, 77), shadow=False)
            y += 34
        J = JOBS[self.picks[0]] if self.picks[0] < RJ else None
        if J:
            self.text(sc, f"1P {J['n']}: {WEAP[J['w']]['n']} ({WEAP[J['w']]['info']})", 15, (W / 2, y + 6), (225, 210, 255), shadow=False)
            self.text(sc, f"특수 {J['sk']}: {J['info']}", 15, (W / 2, y + 26), (225, 210, 255), shadow=False)
            # 공격 범위 칸 그림 (기본 / 특수)
            for i, sp in enumerate((False, True)):
                px = int(W / 2 - 206 + i * 220)
                draw_job_pic(sc, job_pic(self.picks[0], sp), px, y + 44, 16, self.font(14))
                self.text(sc, (J['sk'] if sp else WEAP[J['w']]['n']), 14, (px + 96, y + 136), (225, 210, 255), shadow=False)
            self.text(sc, '파란 동그라미 = 나(오른쪽 봄) · 칠한 칸 = 맞는 칸 · 점선 = 날아가는 길 · 화살표 = 밀려남' + (' · 갈색 = 책상' if self.picks[0] in (2, 8) else ' · 회색 = 벽' if self.picks[0] in (6, 12) else ' · 흰 점 = 걸린 적' if self.picks[0] == 10 else ''), 13, (W / 2, y + 156), (180, 205, 190), shadow=False)
            y += 132
        y += 48
        for k, n in (('1', '혼자 하기 (vs 봇)'), ('2', '한 키보드로 2명')):
            b = pygame.Rect(r.x + 70, y, cw - 140, 46)
            pygame.draw.rect(sc, (255, 225, 77) if k == '1' else (59, 123, 255), b, border_radius=14)
            self.text(sc, f'{k} 키 : {n}', 22, b.center, (26, 26, 26) if k == '1' else (255, 255, 255), shadow=False)
            y += 58
        self.text(sc, '1P: WASD 이동 · J 공격 · K/Shift/L 특수   (2명: 1P F 공격 G 특수, 2P 방향키 . 공격 / 특수)', 15, (W / 2, r.bottom - 26), (210, 230, 215), shadow=False)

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
        elif k == pygame.K_p:
            ru['map'] = (ru['map'] + 1) % (len(MAPS) + 1)
            if ru['map'] < len(MAPS):
                self.use_map(ru['map'])
                self.demo()
        elif k == pygame.K_z:
            self.picks[0] = (self.picks[0] + 1) % (RJ + 1)
        elif k == pygame.K_x:
            self.picks[1] = (self.picks[1] + 1) % (RJ + 1)
        elif k in (pygame.K_1, pygame.K_KP1, pygame.K_RETURN):
            self.setup('solo')
        elif k in (pygame.K_2, pygame.K_KP2):
            self.setup('duo')


# ───────────────────────── 직업 공격 범위 그림 ─────────────────────────
def job_pic(j, sp):
    # 12x5칸 그림 정보 (나는 왼쪽, 오른쪽을 봄)
    J = JOBS[j]
    o = dict(me=1, hit=[], path=[], push=[], desk=[], wall=[], tgt=None, dash=False, label='', c=JOB_COL[j] if sp else (255, 90, 90))

    def row(a, b, y):
        o['hit'].extend((x, y) for x in range(a, b + 1))
    if not sp:
        w = J['w']
        if w == 0:
            row(2, 2, 2)
        elif w == 1:
            for y in (1, 2, 3):
                row(2, 2, y)
            o['push'].append((2, 2, 1, 0, 1))
        elif w == 2:
            row(2, 8, 2)
        elif w == 3:
            for y in (1, 2, 3):
                row(4, 6, y)
            o['path'], o['tgt'] = [(4, 2)], (5, 2)
        elif w == 4:
            row(2, 3, 2)
        elif w == 5:
            row(2, 4, 2)
        elif w == 6:
            row(2, 9, 2)
            o['wall'] = [(10, y) for y in range(5)]
            o['push'].append((9, 2, -1, 0, 3))
        elif w == 7:
            row(2, 2, 2)
            for y in (1, 2, 3):
                row(3, 3, y)
        elif w == 8:
            o['path'], o['tgt'] = [(4, 2)], (4, 2)
            row(3, 5, 2)
            row(4, 4, 1)
            row(4, 4, 3)
        elif w == 9:
            row(2, 2, 2)
            o['label'] = '빠름!'
        elif w == 10:
            row(3, 4, 2)
        elif w == 11:
            row(2, 7, 2)
            o['label'] = '느려짐'
        else:
            row(2, 7, 2)
            o['push'].append((7, 2, 1, 0, 1))
    elif j == 0:
        for y in (1, 2, 3):
            row(2, 2, y)
            o['push'].append((2, y, 1, 0, 3))
    elif j == 1:
        row(2, 4, 2)
        o['push'].append((4, 2, 1, 0, 2))
        o['dash'] = True
    elif j == 2:
        row(2, 11, 2)
        o['desk'] = [(5, 2), (8, 2)]
    elif j == 3:
        for y in (1, 2, 3):
            row(2, 4, y)
        o['path'], o['tgt'] = [(3, 2)], (3, 2)
    elif j == 4:
        o['me'] = 2
        o['hit'] = [(x, y) for y in (1, 2, 3) for x in (1, 2, 3) if (x, y) != (2, 2)]
        o['push'] = [(3, 2, 1, 0, 1), (1, 2, -1, 0, 1), (2, 1, 0, -1, 1), (2, 3, 0, 1, 1)]
    elif j == 5:
        row(2, 4, 2)
        o['label'] = 'x3'
    elif j == 6:
        row(2, 7, 2)
        o['hit'] += [(2, 1), (3, 0), (2, 3), (3, 4)]
    elif j == 7:
        row(2, 2, 2)
        for y in (1, 2, 3):
            row(3, 3, y)
        for y in range(5):
            row(4, 4, y)
        o['label'] = '기절'
    elif j == 9:
        row(2, 2, 2)
        o['label'] = '기절 1초'
    elif j == 10:
        o['path'], o['tgt'] = [(8, 2)], (8, 2)
        row(8, 8, 2)
        o['push'].append((8, 2, -1, 0, 5))
    elif j == 11:
        o['path'], o['tgt'] = [(3, 2)], (3, 2)
        for y in (1, 2, 3):
            row(2, 4, y)
        o['label'] = '4초'
    elif j == 12:
        row(2, 6, 2)
        o['push'].append((6, 2, 1, 0, 3))
        o['wall'] = [(10, y) for y in range(5)]
    else:
        o['desk'] = [(2, 2)]
        o['path'], o['tgt'] = [(4, 2)], (4, 2)
        o['hit'] = [(x, y) for y in (1, 2, 3) for x in (3, 4, 5) if (x, y) != (4, 2)]
        o['push'] = [(5, 2, 1, 0, 1), (4, 1, 0, -1, 1), (4, 3, 0, 1, 1)]
    return o


def draw_job_pic(sc, o, X, Y, cs, font=None):
    pygame.draw.rect(sc, (22, 36, 29), (X, Y, 12 * cs, 5 * cs), border_radius=6)
    for y in range(5):
        for x in range(12):
            pygame.draw.rect(sc, (45, 62, 54), (X + x * cs, Y + y * cs, cs, cs), 1)
    for x, y in o['hit']:
        pygame.draw.rect(sc, tuple(int(v * 0.65) for v in o['c']), (X + x * cs + 1, Y + y * cs + 1, cs - 2, cs - 2))
        pygame.draw.rect(sc, o['c'], (X + x * cs + 1, Y + y * cs + 1, cs - 2, cs - 2), 1)
    for x, y in o['wall']:   # 벽
        pygame.draw.rect(sc, (91, 98, 112), (X + x * cs, Y + y * cs, cs, cs))
    for x, y in o['desk']:   # 책상 (뚫고 지나감)
        pygame.draw.rect(sc, (139, 90, 43), (X + x * cs + 4, Y + y * cs + 4, cs - 8, cs - 8))
    mx, my = X + (o['me'] + 0.5) * cs, Y + 2.5 * cs
    if o['path']:   # 날아가는 길 (점선)
        ex = X + (o['path'][-1][0] + 0.5) * cs
        for k in range(int(mx), int(ex), 6):
            pygame.draw.line(sc, (230, 230, 230), (k, my), (min(k + 3, ex), my), 1)
    if o['tgt']:
        pygame.draw.circle(sc, (255, 255, 255), (int(X + (o['tgt'][0] + 0.5) * cs), int(Y + (o['tgt'][1] + 0.5) * cs)), 3)
    if o['dash']:
        pygame.draw.line(sc, (230, 230, 230), (mx + 6, my), (X + 4.2 * cs, my), 2)
    for x, y, dx, dy, n in o['push']:   # 밀려나는 화살표
        x0, y0 = X + (x + 0.5) * cs, Y + (y + 0.5) * cs
        x1, y1 = x0 + dx * n * cs, y0 + dy * n * cs
        pygame.draw.line(sc, (255, 255, 255), (x0, y0), (x1, y1), 2)
        pygame.draw.polygon(sc, (255, 255, 255), [(x1 + dx * 3, y1 + dy * 3), (x1 - dx * 4 - dy * 4, y1 - dy * 4 - dx * 4), (x1 - dx * 4 + dy * 4, y1 - dy * 4 + dx * 4)])
    if o['label'] and font:
        t = font.render(o['label'], True, (255, 255, 255))
        sc.blit(t, (X + 9.5 * cs - t.get_width() / 2, Y + 2.5 * cs - t.get_height() / 2))
    pygame.draw.circle(sc, (59, 123, 255), (int(mx), int(my)), int(cs * 0.4))
    pygame.draw.polygon(sc, (255, 255, 255), [(mx + 5, my), (mx - 1, my - 4), (mx - 1, my + 4)])


# ───────────────────────── 봇 ─────────────────────────
def bot_think(g, p, dt):
    b = p.brain
    if b is None:
        b = p.brain = dict(t=0, path=[], tgt=None, goal=None, seen=0, idle=0)
    lvl, w = g.rule['lvl'], WEAP[p.weapon]
    cx, cy = cell_of(p)
    b['t'] -= dt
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
        b['t'] = 0.35
        if tgt:
            goal = tgt.pos
        else:
            want = [it for it in g.items if it['type'] and ((p.hp < JOBS[p.job]['hp'] * 0.6 and it['type'] == 1) or it['type'] == 2)]
            if want:
                it = min(want, key=lambda it: p.pos.distance_to((it['x'], it['y'])))
                goal = V2(it['x'], it['y'])
            else:
                if b['goal'] is None or p.pos.distance_to(b['goal']) < 1.2 or random.random() < 0.02:
                    b['goal'] = random.choice(WANDER)
                goal = b['goal']
        b['path'] = find_path(p.cell[0] + 0.5, p.cell[1] + 0.5, goal.x, goal.y)
    while b['path'] and (int(b['path'][0].x), int(b['path'][0].y)) == p.cell:
        b['path'].pop(0)
    out = Ctl()
    if b['path']:
        n = b['path'][0]
        sgn = lambda v: (v > 0) - (v < 0)
        out.mv = V2(sgn(int(n.x) - p.cell[0]), sgn(int(n.y) - p.cell[1]))
    if p.moving:
        b['idle'] = 0
    elif out.mv.length() > 0:
        b['idle'] += dt
        if b['idle'] > 0.8:
            out.mv, b['t'], b['idle'] = V2(random.choice(DIRS)), 0, 0
    if tgt:
        tc = cell_of(tgt)
        react = b['seen'] > BOT_REACT[lvl]
        atk_dir = -1
        for d in [p.dir, 0, 1, 2, 3]:
            if tc in g.weap_cells(p, cx, cy, d):
                atk_dir = d
                break
        if atk_dir >= 0:
            out.mv, out.turn = V2(0, 0), atk_dir
            out.atk = react and p.cd <= 0
        md = abs(tc[0] - cx) + abs(tc[1] - cy)
        if p.weapon == 10 and md == 1 and atk_dir < 0:   # 낚싯대는 너무 붙으면 한 칸 물러남
            out.mv = V2(cx - tc[0], cy - tc[1])
        if p.hp < 30 and tgt.hp > 50 and md <= 2 and random.random() < 0.02 * (lvl + 1):
            out.mv, out.turn, out.atk = V2(((cx > tc[0]) - (cx < tc[0])) or 1, 0), -1, False
        # 특수 공격 (봇 실력에 따라 자주/가끔)
        if p.skcd <= 0 and react and random.random() < [0.04, 0.1, 0.25][lvl]:
            sd = bot_skill(g, p, tc, cx, cy, md)
            if sd is not None:
                out.skill = True
                if sd >= 0:
                    out.turn, out.mv, out.atk = sd, V2(0, 0), False
    return out


def bot_skill(g, p, tc, cx, cy, md):
    """봇이 특수 공격 쓸지: 방향(0~3), 방향 상관없음(-1), 안 씀(None)"""
    if p.job == 4:
        return -1 if tc in ring_cells(cx, cy) else None
    if p.combo or p.dunk:
        return None
    for d in [p.dir, 0, 1, 2, 3]:
        if p.job == 0 and tc in attack_cells(cx, cy, d, 1):
            return d
        if p.job == 1 and tc in line_cells(cx, cy, d, 3):
            return d
        if p.job == 2 and md >= 2 and tc in pierce_cells(cx, cy, d):
            return d
        if p.job == 3 and tc in blast_cells(*ice_target(cx, cy, d)):
            return d
        if p.job == 5 and tc in attack_cells(cx, cy, d, 5):
            return d
        if p.job == 6 and md >= 2 and tc in serve_cells(cx, cy, d):
            return d
        if p.job == 7 and tc in cone_cells(cx, cy, d, 3):
            return d
        if p.job == 8 and md >= 2 and tc in ring_cells(*g.dunk_target(cx, cy, d, p)):
            return d
        if p.job == 9 and tc in attack_cells(cx, cy, d, 0):
            return d
        if p.job == 10 and md >= 2 and tc in line_cells(cx, cy, d, 7):
            return d
        if p.job == 11 and tc in blast_cells(*ice_target(cx, cy, d)):
            return d
        if p.job == 12 and md >= 2 and tc in line_cells(cx, cy, d, 9):
            return d
    return None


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
