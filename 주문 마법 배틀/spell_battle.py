# -*- coding: utf-8 -*-
"""
주문 마법 배틀 (Spell Battle)
- 스페이스바를 누르고 있는 동안 영창 대사를 외치고, 떼면 인식해서 공격!
- 영창 72개 중 랜덤 3개가 화면 오른쪽에 계속 떠 있음. 외치면 그 칸은 새 대사로 바뀜
- 대사 길이로 공격력이 자동으로 정해짐 (길수록 셈), 90% 이상 정확하게 외치면 크리티컬 x1.5
- 같은 속성을 계속 쓰면 위력이 줄어듦 (안 쓰면 회복, 새 몬스터가 나오면 초기화)
- 속성별 공격 모션: 불=화염구, 얼음=얼음 파편, 번개=낙뢰, 궁극기=마법진+무지개 빔
- 궁극기: 게이지 100%일 때 엄청 긴 궁극기 대사를 외치면 몬스터 한 방!
- 2단계부터 몬스터 체력이 확 늘고 제한시간도 확 줄어듦 (체력 60→130→200→380, 시간 60→40→28→22초)
- 마이크/모델이 없으면 키보드 모드 (1/2/3 = 옆의 1~3번 대사, 4 = 궁극기)

필요한 것:
  pip install pygame vosk sounddevice
  Vosk 한국어 모델: https://alphacephei.com/vosk/models 에서
  vosk-model-small-ko-0.22 받아서 이 파일 옆에 'model' 폴더 이름으로 압축 풀기
"""
import json
import os
import queue
import random
import sys

import pygame

# ----------------------------------------------------------------------------
# 설정
# ----------------------------------------------------------------------------
WIDTH, HEIGHT = 960, 600   # 게임 화면
SIDE_W = 380               # 오른쪽 대사 목록 폭
FPS = 60
GAME_TIME = 60          # 처음 제한시간(초)
TIME_MIN = 15           # 제한시간 최소값
# 단계별 몬스터 체력 / 제한시간: 2단계부터 확 어려워져서 보통 4단계쯤에서 끝나
MON_HPS = [60, 130, 200, 380]
MON_TIMES = [60, 40, 28, 22]


def mon_hp(level):
    if level <= len(MON_HPS):
        return MON_HPS[level - 1]
    return MON_HPS[-1] + (level - len(MON_HPS)) * 130


def mon_time(level):
    if level <= len(MON_TIMES):
        return MON_TIMES[level - 1]
    return max(TIME_MIN, MON_TIMES[-1] - (level - len(MON_TIMES)) * 5)

SAMPLE_RATE = 16000
MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model")
PASS = 0.5  # 대사를 몇 % 이상 맞게 외쳐야 발동하는지 (시끄러우면 낮추기)

COLORS = {"불": (255, 138, 61), "얼음": (127, 212, 255), "번개": (255, 227, 77), "궁극기": (255, 122, 217)}
TYPES = ["불", "얼음", "번개"]
CRIT = 0.9  # 대사를 90% 이상 정확하게 외치면 크리티컬 (데미지 x1.5)

# 영창 대사 모음. 줄은 " / "로 나눔 (여러 줄 영창 뒤에 마지막에 기술 이름!)
POOL = [
    {"type": "불", "skill": "플레임 샷",
     "chant": "타올라라, 붉은 불꽃이여! / 플레임 샷!"},
    {"type": "불", "skill": "볼케이노 펀치",
     "chant": "잠든 화산이여, 눈을 떠라! / 볼케이노 펀치!"},
    {"type": "불", "skill": "파이어 댄스",
     "chant": "춤춰라, 불의 정령이여! / 파이어 댄스!"},
    {"type": "불", "skill": "인페르노 블레이즈",
     "chant": "밤을 태우는 업화여, 나의 부름에 응답하라. / 모든 것을 불사르는 심판의 불길이 되어라! / 인페르노 블레이즈!"},
    {"type": "불", "skill": "피닉스 윙",
     "chant": "붉은 달이 뜨는 밤, 봉인된 불새가 날개를 편다. / 잿빛 하늘을 가르며 날아올라라! / 피닉스 윙!"},
    {"type": "불", "skill": "드래곤 하트 슬래시",
     "chant": "용의 심장에서 타오르는 영겁의 불꽃이여, 나의 검에 깃들라. / 베어지는 모든 것은 재가 되리라! / 드래곤 하트 슬래시!"},
    {"type": "불", "skill": "헬파이어 피닉스 버스트",
     "chant": "어둠조차 삼키는 검붉은 태양이여, 봉인의 사슬을 끊고 지금 깨어나라. / 천 개의 별을 태운 원초의 불꽃이여, 나의 오른팔에 깃들라! / 재 한 줌조차 남기지 않으리라! / 헬파이어 피닉스 버스트!"},
    {"type": "불", "skill": "크림슨 오션 레퀴엠",
     "chant": "태양보다 뜨겁고 지옥보다 깊은 불꽃의 바다여, 지금 이 땅 위로 넘쳐흘러라. / 산도, 강도, 하늘마저도 나의 불꽃 앞에 무릎 꿇으리라! / 이것이 불꽃의 왕이 내리는 마지막 심판! / 크림슨 오션 레퀴엠!"},
    {"type": "불", "skill": "블레이즈 블룸",
     "chant": "불꽃이여, 꽃처럼 피어나라! / 블레이즈 블룸!"},
    {"type": "불", "skill": "파이어 필라",
     "chant": "작은 불씨여, 거대한 불기둥이 되어라! / 파이어 필라!"},
    {"type": "불", "skill": "버닝 너클",
     "chant": "뜨겁게, 더 뜨겁게! 내 주먹에 불을 붙여라! / 버닝 너클!"},
    {"type": "불", "skill": "메테오 스트라이크",
     "chant": "하늘에서 떨어지는 유성이여, 불꽃의 꼬리를 그리며 내려와라! / 메테오 스트라이크!"},
    {"type": "불", "skill": "블레이즈 소드",
     "chant": "잠들지 않는 대장간의 불꽃이여, 천 번 두드린 검에 영혼을 불어넣어라. / 불타는 칼날로 운명을 베어라! / 블레이즈 소드!"},
    {"type": "불", "skill": "선셋 플레어",
     "chant": "황혼에 물든 하늘이여, 지는 해의 마지막 빛을 나에게 다오. / 이 한 줄기 노을로 너를 감싸주마! / 선셋 플레어!"},
    {"type": "불", "skill": "타이탄 플레임 로드",
     "chant": "백 년 동안 잠들어 있던 화염의 거인이여, 대지를 가르고 일어나라. / 너의 숨결로 이 세계를 붉게 물들여라! / 너의 발걸음마다 불꽃의 길이 열리리라! / 타이탄 플레임 로드!"},
    {"type": "불", "skill": "블러드 버닝 오버드라이브",
     "chant": "내 안에 흐르는 피는 불꽃, 내 심장의 고동은 폭발! / 억눌러온 모든 분노를 지금 여기서 해방한다! / 타올라라, 타올라라, 세상이 끝날 때까지! / 블러드 버닝 오버드라이브!"},
    {"type": "불", "skill": "버닝 소울",
     "chant": "불타올라라, 나의 투지여! / 버닝 소울!"},
    {"type": "불", "skill": "크림슨 스카이",
     "chant": "붉게 물들어라, 전장의 하늘이여! / 크림슨 스카이!"},
    {"type": "불", "skill": "플레임 링",
     "chant": "화염의 고리여, 적을 가둬라! / 플레임 링!"},
    {"type": "불", "skill": "드래곤 브레스",
     "chant": "용의 숨결을 빌려 모든 것을 태워라! / 드래곤 브레스!"},
    {"type": "불", "skill": "소울 랜턴",
     "chant": "꺼지지 않는 등불이여, 길 잃은 영혼을 인도하라. / 그리고 어둠을 불태워라! / 소울 랜턴!"},
    {"type": "불", "skill": "이그니스 레전드",
     "chant": "천 년을 타오른 성화여, 영웅의 이름으로 다시 한번 일어나라! / 이그니스 레전드!"},
    {"type": "불", "skill": "마그마 리버 이럽션",
     "chant": "화산의 심장이 뛴다, 대지가 갈라진다! / 녹아내린 바위의 강이여, 모든 것을 삼켜라! / 마그마 리버 이럽션!"},
    {"type": "불", "skill": "라스트 블레이즈 노바",
     "chant": "나는 불꽃에서 태어나 불꽃으로 돌아가는 자. / 이 몸이 재가 되더라도 너만은 놓치지 않는다! / 최후의 불꽃이여, 지금 여기서 피어나라! / 라스트 블레이즈 노바!"},
    {"type": "얼음", "skill": "아이스 랜스",
     "chant": "얼어붙어라, 겨울의 숨결이여! / 아이스 랜스!"},
    {"type": "얼음", "skill": "블리자드",
     "chant": "휘몰아쳐라, 새하얀 눈보라여! / 블리자드!"},
    {"type": "얼음", "skill": "프로스트 스파이크",
     "chant": "솟아올라라, 얼음의 가시여! / 프로스트 스파이크!"},
    {"type": "얼음", "skill": "앱솔루트 프리즈",
     "chant": "새하얀 침묵이 내리는 밤, 달빛은 칼날이 되리라. / 영원한 빙결의 감옥에 갇혀라! / 앱솔루트 프리즈!"},
    {"type": "얼음", "skill": "프로즌 로즈",
     "chant": "달빛 아래 피어나는 서리꽃이여, 그 아름다움으로 적을 감싸 안아라. / 영원히 깨지 않을 꿈속으로! / 프로즌 로즈!"},
    {"type": "얼음", "skill": "글레이셜 하울링",
     "chant": "북쪽 끝 얼음 왕좌에 잠든 늑대여, 그 송곳니를 드러내라. / 얼어붙은 울음소리로 대지를 뒤덮어라! / 글레이셜 하울링!"},
    {"type": "얼음", "skill": "문라이트 프로즌 이터니티",
     "chant": "시간마저 얼어붙은 은빛 세계의 끝에서 나는 명하노라. / 흐르는 모든 것은 멈추고, 숨 쉬는 모든 것은 잠들어라. / 영원한 겨울의 왕이 지금 여기 강림하리라! / 문라이트 프로즌 이터니티!"},
    {"type": "얼음", "skill": "크리스탈 스타 레인",
     "chant": "하늘에서 떨어진 천 개의 얼음 별이여, 고요한 밤의 노래를 들어라. / 바람도 멈추고 시간도 멈춘 하얀 세상에서 / 너의 심장마저 얼려주마! / 크리스탈 스타 레인!"},
    {"type": "얼음", "skill": "프로스트 터치",
     "chant": "멈춰라, 서리의 손길이여! / 프로스트 터치!"},
    {"type": "얼음", "skill": "스노우 왈츠",
     "chant": "춤춰라, 눈꽃의 요정이여! / 스노우 왈츠!"},
    {"type": "얼음", "skill": "미러 샤드",
     "chant": "부서져라, 얼음 거울이여! / 미러 샤드!"},
    {"type": "얼음", "skill": "글레이셔 프리즌",
     "chant": "차가운 바다 밑바닥에 잠든 빙하여, 지금 떠올라 적을 가둬라! / 글레이셔 프리즌!"},
    {"type": "얼음", "skill": "스타라이트 애로우",
     "chant": "숨결마저 하얗게 얼어붙는 고요한 새벽, 별빛은 얼음 화살이 된다. / 단 한 발도 빗나가지 않으리라! / 스타라이트 애로우!"},
    {"type": "얼음", "skill": "사일런트 윈터 벨",
     "chant": "눈 덮인 산맥 꼭대기에서 울리는 종소리여, 겨울의 시작을 알려라. / 모든 소리가 사라진 순백의 세계로! / 사일런트 윈터 벨!"},
    {"type": "얼음", "skill": "아이스 퀸 티어드롭",
     "chant": "영원히 녹지 않는 얼음의 성에 홀로 앉은 여왕이여, 그 차가운 눈물을 내게 빌려다오. / 슬픔도 기쁨도 모두 얼려 버리는 결정의 폭풍이 되어라! / 너를 영원한 조각상으로 만들어주마! / 아이스 퀸 티어드롭!"},
    {"type": "얼음", "skill": "앱솔루트 제로 엔드",
     "chant": "세계의 끝, 빛조차 얼어붙는 절대영도의 땅이여. / 시간과 공간을 하나의 결정 속에 가둬라! / 움직이는 모든 것에게 영원한 휴식을! / 앱솔루트 제로 엔드!"},
    {"type": "얼음", "skill": "칠 블래스트",
     "chant": "차갑게 식어라! / 칠 블래스트!"},
    {"type": "얼음", "skill": "프로스트 블레이드",
     "chant": "얼음 칼날이여, 춤을 춰라! / 프로스트 블레이드!"},
    {"type": "얼음", "skill": "화이트 아웃",
     "chant": "하얀 숨결이여, 모든 것을 덮어라! / 화이트 아웃!"},
    {"type": "얼음", "skill": "아이스 드래곤 윙",
     "chant": "얼음 용이여, 깊은 잠에서 깨어나 날개를 펼쳐라! / 아이스 드래곤 윙!"},
    {"type": "얼음", "skill": "미러 레이크 프리즈",
     "chant": "고요한 호수 위에 비친 달이여, 그 모습 그대로 얼어붙어라. / 한 치의 흔들림도 허락하지 않으리라! / 미러 레이크 프리즈!"},
    {"type": "얼음", "skill": "스노우 스타 템페스트",
     "chant": "눈송이 하나하나에 깃든 작은 별들이여, 지금 하나로 모여라. / 차갑고 아름다운 폭풍이 되어라! / 스노우 스타 템페스트!"},
    {"type": "얼음", "skill": "이터널 윈터 송",
     "chant": "끝없는 겨울이 지배하는 북녘의 땅에서 들려오는 노래여. / 그 노래를 듣는 자는 모두 영원한 잠에 빠지리라! / 잠들어라, 봄이 오지 않는 꿈속에서! / 이터널 윈터 송!"},
    {"type": "얼음", "skill": "글레이셜 크라운 저지먼트",
     "chant": "하늘을 뒤덮은 빙하의 왕관이여, 지금 대지 위로 내려앉아라. / 바다도 산도 모두 하나의 얼음 결정이 되리라! / 세계를 얼리는 순백의 심판을 받아라! / 글레이셜 크라운 저지먼트!"},
    {"type": "번개", "skill": "썬더 볼트",
     "chant": "번쩍여라, 하늘의 분노여! / 썬더 볼트!"},
    {"type": "번개", "skill": "스파크 애로우",
     "chant": "꿰뚫어라, 번개의 화살이여! / 스파크 애로우!"},
    {"type": "번개", "skill": "썬더 드럼",
     "chant": "울려라, 천둥의 북소리여! / 썬더 드럼!"},
    {"type": "번개", "skill": "썬더 저지먼트",
     "chant": "먹구름을 가르는 심판의 뇌광이여, 나의 손끝에 모여라. / 죄 많은 자에게 벼락의 철퇴를! / 썬더 저지먼트!"},
    {"type": "번개", "skill": "스톰 드래곤 체인",
     "chant": "폭풍의 눈 속에 잠든 푸른 용이여, 나의 손끝에서 깨어나라. / 하늘과 땅을 잇는 빛의 사슬이 되어라! / 스톰 드래곤 체인!"},
    {"type": "번개", "skill": "썬더 해머 크래시",
     "chant": "구름 위의 왕좌에서 내려다보는 뇌신이여, 그 망치를 내게 빌려다오. / 단 한 번의 내려침으로 모든 것을 끝내리라! / 썬더 해머 크래시!"},
    {"type": "번개", "skill": "라이트닝 브레이커 저지먼트",
     "chant": "천둥이여 울부짖어라, 하늘의 문이여 열려라! / 신들의 전쟁에서 잃어버린 창이여, 나의 분노를 담아 내리꽂혀라! / 세상의 모든 어둠을 꿰뚫는 단 한 줄기 빛이 되어라! / 라이트닝 브레이커 저지먼트!"},
    {"type": "번개", "skill": "세븐 스타 라이트닝 스피어",
     "chant": "밤하늘을 찢는 일곱 개의 번개여, 지금 하나의 창이 되어라. / 빛보다 빠르게, 소리보다 날카롭게, / 운명마저 꿰뚫어 저 너머로! / 세븐 스타 라이트닝 스피어!"},
    {"type": "번개", "skill": "스파크",
     "chant": "튀어라, 불꽃 튀는 전류여! / 스파크!"},
    {"type": "번개", "skill": "플래시 스텝",
     "chant": "달려라, 번개보다 빠르게! / 플래시 스텝!"},
    {"type": "번개", "skill": "썬더 폴",
     "chant": "떨어져라, 천둥의 망치여! / 썬더 폴!"},
    {"type": "번개", "skill": "스톰 버스트",
     "chant": "검은 구름이 몰려오는 하늘이여, 숨겨둔 분노를 지금 터뜨려라! / 스톰 버스트!"},
    {"type": "번개", "skill": "썬더버드 다이브",
     "chant": "일곱 번 울리는 천둥 소리와 함께 하늘의 문이 열린다. / 빛의 날개를 펼친 뇌조여, 날아올라라! / 썬더버드 다이브!"},
    {"type": "번개", "skill": "볼트 핑거 저지",
     "chant": "전류가 흐르는 손끝으로 세상을 가리킨다. / 내가 가리키는 곳에 하늘의 심판이 내리리라! / 볼트 핑거 저지!"},
    {"type": "번개", "skill": "스톰 킹 코로네이션",
     "chant": "만 개의 번개를 삼킨 폭풍의 왕이여, 그 왕관을 나에게 씌워라. / 하늘을 지배하고 땅을 뒤흔드는 자, 그것이 바로 나다! / 벼락이여, 나의 명령에 따라 춤춰라! / 스톰 킹 코로네이션!"},
    {"type": "번개", "skill": "플래시 오버 이터널",
     "chant": "어둠을 가르고 시간을 꿰뚫는 한 줄기 섬광이여. / 과거도 미래도 모두 이 한순간에 모여라! / 번개보다 빠른 결말을 너에게! / 플래시 오버 이터널!"},
    {"type": "번개", "skill": "볼트 샷",
     "chant": "번개처럼 꽂혀라! / 볼트 샷!"},
    {"type": "번개", "skill": "체인 라이트닝",
     "chant": "전류여, 사슬이 되어 적을 묶어라! / 체인 라이트닝!"},
    {"type": "번개", "skill": "썬더 로어",
     "chant": "하늘이여, 울부짖어라! / 썬더 로어!"},
    {"type": "번개", "skill": "썬더 블레이드",
     "chant": "천둥의 정령이여, 나의 검에 깃들어 번쩍여라! / 썬더 블레이드!"},
    {"type": "번개", "skill": "라이트닝 레인",
     "chant": "구름 사이로 떨어지는 천 개의 빛줄기여, 비처럼 쏟아져라! / 그 누구도 피할 수 없으리라! / 라이트닝 레인!"},
    {"type": "번개", "skill": "썬더 차저",
     "chant": "폭풍 속을 달리는 번개의 말이여, 나를 태우고 질주하라. / 적의 심장을 향해 일직선으로! / 썬더 차저!"},
    {"type": "번개", "skill": "인피니트 썬더 스트라이크",
     "chant": "번개는 두 번 같은 곳에 떨어지지 않는다고 누가 말했나. / 나의 번개는 열 번이고 백 번이고 너에게만 떨어지리라! / 끝없이 내리쳐라, 하늘의 분노여! / 인피니트 썬더 스트라이크!"},
    {"type": "번개", "skill": "제네시스 라이트닝",
     "chant": "태초에 세상을 밝힌 첫 번째 빛이여, 그 이름을 지금 부르노라. / 어둠도 시간도 너를 막을 수 없으리라! / 모든 것을 꿰뚫고, 모든 것을 끝내라! / 제네시스 라이트닝!"},
]
ULT = {"skill": "엔드 오브 월드 아포칼립스",
       "chant": "별빛조차 닿지 않는 태초의 심연이여, 천 년의 봉인을 깨고 지금 여기에 응답하라. / "
                "불꽃과 얼음과 번개, 세 개의 힘이 하나로 모일 때 세계의 이치는 무너지리라. / "
                "울부짖어라, 폭주하라! 나의 영혼을 대가로 바치노니, 견줄 것 없는 파멸을 여기에! / "
                "이 한 발에 나의 전부를 건다, 이것이 최후의 마법! / 엔드 오브 월드 아포칼립스!"}


def norm(text):
    return "".join(ch for ch in (text or "").lower() if ch.isalnum())


for _i, _c in enumerate(POOL):  # 공격력은 대사 길이로 자동 (길수록 셈). ★는 길이 표시
    _n = len(norm(_c["chant"]))
    _c["id"] = _i
    _c["star"] = 1 if _n <= 20 else 2 if _n <= 50 else 3
    _c["atk"] = round(10 + _n * 0.6)

# 몬스터 속성 -> 약점 주문
MONSTERS = [
    {"name": "얼음 골렘", "element": "얼음", "weak": "불",   "color": (150, 220, 255)},
    {"name": "불 도마뱀", "element": "불",   "weak": "얼음", "color": (240, 90, 60)},
    {"name": "물 슬라임", "element": "물",   "weak": "번개", "color": (70, 130, 230)},
]

# ----------------------------------------------------------------------------
# 음성 인식 (Vosk) - 실패하면 None
# ----------------------------------------------------------------------------
class VoiceInput:
    def __init__(self):
        self.ok = False
        self.q = queue.Queue()
        self.recording = False
        self.error = ""
        try:
            import vosk
            import sounddevice as sd
            vosk.SetLogLevel(-1)
            if not os.path.isdir(MODEL_DIR):
                raise RuntimeError("model 폴더가 없어 (Vosk 한국어 모델 필요)")
            self.model = vosk.Model(MODEL_DIR)
            self.vosk = vosk
            self.rec = self._make_recognizer()
            self.stream = sd.RawInputStream(
                samplerate=SAMPLE_RATE, blocksize=4000, dtype="int16",
                channels=1, callback=self._callback)
            self.stream.start()
            self.ok = True
        except Exception as e:  # 마이크/모델/라이브러리 문제 -> 키보드 모드
            self.error = str(e)

    def _make_recognizer(self):
        # 문법 제한: 영창 대사(와 그 단어들)만 듣게 해서 시끄러운 부스에서도 덜 헷갈리게
        chants = [" ".join("".join(ch if ch.isalnum() or ch == " " else " " for ch in c["chant"]).split())
                  for c in POOL + [ULT]]
        words = chants + sorted({w for c in chants for w in c.split()})
        try:
            return self.vosk.KaldiRecognizer(self.model, SAMPLE_RATE,
                                             json.dumps(words + ["[unk]"], ensure_ascii=False))
        except Exception:
            # 문법 미지원 모델이면 자유 인식
            return self.vosk.KaldiRecognizer(self.model, SAMPLE_RATE)

    def _callback(self, indata, frames, time_info, status):
        if self.recording:
            self.q.put(bytes(indata))

    def start(self):
        if not self.ok:
            return
        while not self.q.empty():
            self.q.get_nowait()
        self.done = []
        self.recording = True

    def feed(self):
        """녹음 중 매 프레임 호출: 쌓인 소리를 인식기에 넣고, 지금까지 들린 말 반환"""
        if not self.ok:
            return ""
        while not self.q.empty():
            if self.rec.AcceptWaveform(self.q.get_nowait()):
                self.done.append(json.loads(self.rec.Result()).get("text", ""))
        part = json.loads(self.rec.PartialResult()).get("partial", "")
        return " ".join(self.done + [part]).replace("[unk]", "").strip()

    def stop(self):
        """버튼 뗐을 때: 최종 문장 반환"""
        if not self.ok:
            return ""
        self.recording = False
        self.feed()
        text = " ".join(self.done + [json.loads(self.rec.FinalResult()).get("text", "")])
        self.rec = self._make_recognizer()
        return text.replace("[unk]", "").strip()


def chant_ratio(heard, chant):
    """대사 글자 중 몇 %를 순서대로 맞게 말했는지 (LCS 비율)"""
    a, b = norm(heard), norm(chant)
    if not a or not b:
        return 0.0
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j in range(1, len(b) + 1):
            cur.append(prev[j - 1] + 1 if ca == b[j - 1] else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1] / len(b)


def match_chant(text, cands):
    """후보 대사들 중 제일 비슷한 것. (번호 or -1, 점수) 반환"""
    best, score = -1, 0.0
    for i, c in enumerate(cands):
        r = chant_ratio(text, c["chant"])
        if r > score:
            best, score = i, r
    return (best if score >= PASS else -1), score


def wrap(font, text, width):
    """글자를 width 안에 들어가게 여러 줄로 나누기 (" / "는 무조건 줄바꿈)"""
    lines = []
    for part in text.split(" / "):
        cur = ""
        for word in part.split():
            test = (cur + " " + word).strip()
            if font.size(test)[0] > width and cur:
                lines.append(cur)
                cur = word
            else:
                cur = test
        lines.append(cur)
    return lines


# ----------------------------------------------------------------------------
# 그리기 도우미
# ----------------------------------------------------------------------------
def load_font(size):
    for name in ["malgungothic", "applesdgothicneo", "applegothic",
                 "nanumgothic", "notosanscjkkr", "notosanskr", "gulim"]:
        path = pygame.font.match_font(name)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


class Particle:
    """shape: c=동그라미, d=얼음 조각(마름모), s=번개 스파크(선), f=눈송이"""
    def __init__(self, x, y, color, speed=6.0, gravity=0.3, shape="c", vx=None, vy=None, life=None):
        self.x, self.y = x, y
        self.vx = random.uniform(-speed, speed) if vx is None else vx
        self.vy = random.uniform(-speed * 1.3, speed * 0.3) if vy is None else vy
        self.life = random.randint(25, 45) if life is None else life
        self.color = color
        self.g = gravity
        self.shape = shape
        self.rot = random.uniform(0, 6)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.g
        self.life -= 1

    def draw(self, surf):
        if self.life <= 0:
            return
        x, y, sz = int(self.x), int(self.y), max(1, self.life // 7)
        if self.shape == "d":
            pygame.draw.polygon(surf, self.color, [(x, y - sz - 2), (x + sz, y), (x, y + sz + 2), (x - sz, y)])
        elif self.shape == "s":
            pygame.draw.line(surf, self.color, (x, y), (int(x - self.vx * 3), int(y - self.vy * 3)), 2)
        elif self.shape == "f":
            for k in range(3):
                v = pygame.math.Vector2(6, 0).rotate(k * 60 + self.rot * 57 + self.life * 3)
                pygame.draw.line(surf, self.color, (x - v.x, y - v.y), (x + v.x, y + v.y), 2)
        else:
            pygame.draw.circle(surf, self.color, (x, y), sz)


class Monster:
    def __init__(self, level):
        self.kind = random.choice(MONSTERS)
        self.max_hp = 30 + level * 10
        self.hp = self.max_hp
        self.x, self.y = WIDTH * 0.7, HEIGHT * 0.66
        self.shake = 0
        self.kb = 0       # 넉백 (맞으면 뒤로 밀려났다가 돌아옴)
        self.hit = 0      # 맞았을 때 하얗게 번쩍
        self.trail = self.hp  # 체력바 빨간 잔상
        self.frz = 0      # 얼음 맞으면 잠깐 하얗게 얼어붙음

    def draw(self, surf, font, small, t):
        ox = random.randint(-6, 6) if self.shake > 0 else 0
        self.shake = max(0, self.shake - 1)
        bob = int(8 * pygame.math.Vector2(0, 1).rotate(t * 3).y)
        self.kb = self.kb * 0.86 if self.kb > 0.5 else 0
        self.trail = max(self.hp, self.trail + (self.hp - self.trail) * 0.06)
        cx, cy = int(self.x + self.kb + ox), int(self.y + bob)
        pygame.draw.ellipse(surf, (20, 20, 30), (int(self.x) - 80, int(self.y) + 85, 160, 30))
        body = (255, 255, 255) if self.hit > 0 else (191, 239, 255) if self.frz > 0 else self.kind["color"]
        pygame.draw.circle(surf, body, (cx, cy), 90)
        self.hit = max(0, self.hit - 1)
        self.frz = max(0, self.frz - 1)
        pygame.draw.circle(surf, (255, 255, 255), (cx - 30, cy - 20), 18)
        pygame.draw.circle(surf, (255, 255, 255), (cx + 30, cy - 20), 18)
        pygame.draw.circle(surf, (0, 0, 0), (cx - 28, cy - 18), 8)
        pygame.draw.circle(surf, (0, 0, 0), (cx + 32, cy - 18), 8)
        pygame.draw.arc(surf, (0, 0, 0), (cx - 35, cy + 5, 70, 40), 3.4, 6.0, 4)
        # 체력바 (고정 위치): 빨간 잔상 + 숫자
        w, bx, by = 330, int(self.x) - 165, 250
        hp = max(0, self.hp)
        ratio = hp / self.max_hp
        pygame.draw.rect(surf, (18, 11, 42), (bx - 4, by - 4, w + 8, 34), border_radius=12)
        pygame.draw.rect(surf, (58, 42, 96), (bx, by, w, 26), border_radius=9)
        pygame.draw.rect(surf, (255, 74, 106), (bx, by, int(w * max(0, self.trail) / self.max_hp), 26), border_radius=9)
        col = (94, 240, 138) if ratio > 0.5 else (255, 177, 61) if ratio > 0.25 else (255, 93, 93)
        pygame.draw.rect(surf, col, (bx, by, int(w * ratio), 26), border_radius=9)
        s = small.render(f"{self.kind['name']} · 약점 {self.kind['weak']}", True, (255, 255, 255))
        surf.blit(s, (bx + 10, by + 13 - s.get_height() // 2))
        s = small.render(f"HP {int(hp + 0.99)} / {self.max_hp}", True, (255, 255, 255))
        surf.blit(s, (bx + w - 10 - s.get_width(), by + 13 - s.get_height() // 2))

# ----------------------------------------------------------------------------
# 메인 게임
# ----------------------------------------------------------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH + SIDE_W, HEIGHT))
    pygame.display.set_caption("주문 마법 배틀")
    clock = pygame.time.Clock()
    big, font, small = load_font(64), load_font(32), load_font(22)
    tiny, side_font, skill_font = load_font(15), load_font(18), load_font(21)
    fonts = {}

    def fit(text, max_w, size, color):
        """글자가 max_w 안에 들어가게 크기 줄여서 렌더"""
        while True:
            f = fonts.setdefault(size, load_font(size))
            s = f.render(text, True, color)
            if s.get_width() <= max_w or size <= 14:
                return s
            size -= 2

    voice = VoiceInput()
    state = "title"   # title / play / over
    score, level, time_left = 0, 1, GAME_TIME
    round_time = GAME_TIME  # 이번 몬스터 제한시간 (잡으면 다시 차는데 점점 짧아짐)
    particles, message, msg_timer = [], "", 0
    talking, t = False, 0
    beam = None  # (color, frames, 궁극기?)
    heard_now, last_score = "", -1.0  # 지금까지 들린 말, 마지막 판정 점수
    gauge, flash, shake = 0, 0, 0
    fatigue = {tp: 0.0 for tp in TYPES}  # 같은 속성을 계속 쓰면 쌓이고, 안 쓰면 회복
    slots = [None, None, None]            # 옆에 뜨는 대사 3개

    def power(tp):
        """위력: 같은 속성을 쓸 때마다 20%씩 줄어듦 (최소 40%)"""
        return 1.0 if tp == "궁극기" else max(0.4, 1 - 0.2 * fatigue[tp])

    def pick(tp=None, exclude=None):
        """지금 안 떠 있는 대사 중 랜덤 (tp 주면 그 속성만)"""
        shown = {c["id"] for c in slots if c}
        cand = [c for c in POOL if c["id"] not in shown and c["id"] != exclude and (tp is None or c["type"] == tp)]
        return random.choice(cand)

    def ensure_weak():
        """약점 속성 대사가 하나도 없으면 하나 넣어주기"""
        if not any(c["type"] == monster.kind["weak"] for c in slots):
            slots[random.randrange(3)] = pick(monster.kind["weak"])

    def deal():
        for i in range(3):
            slots[i] = None
        for i in range(3):
            slots[i] = pick()

    pops, rings = [], []   # 데미지 숫자 팝업, 충격파
    hitstop = 0            # 히트스톱: 맞는 순간 잠깐 멈칫하는 프레임 수

    def hit_fx(text, col, big, crit):
        """타격감: 넉백 + 데미지 숫자 + 충격파 + 히트스톱"""
        nonlocal hitstop
        monster.kb += 80 if crit else 50 if big else 22
        monster.hit = 14 if crit else 10
        hitstop = 12 if crit else 7 if big else 3
        pcol = (255, 74, 106) if crit else (255, 227, 77) if big else (255, 255, 255)
        size = 64 if crit else 50 if big else 34
        pops.append([monster.x + random.randint(-40, 40), monster.y - 70, text, pcol, size, 70, -4.0])
        rings.append([monster.x, monster.y, 30, 22, col, 14 if crit else 10 if big else 6])

    def new_monster():
        mon = Monster(level)
        mon.max_hp = mon.hp = mon_hp(level)  # 2단계부터 확 세짐
        for k in TYPES:  # 새 몬스터가 나오면 위력 감소 초기화
            fatigue[k] = 0.0
        return mon

    monster = new_monster()
    deal()
    ensure_weak()

    def cands():
        return slots + [ULT]

    shots = []         # 날아가는 마법들
    cast_anim = [0, (185, 168, 255)]  # 마법사 시전 모션 [남은 프레임, 색]

    def elem_burst(tp, n, crit):
        """속성별로 다르게 터지는 파티클"""
        k = 1.6 if crit else 1
        mx, my = monster.x + monster.kb, monster.y
        def add(cnt, col, **kw):
            for _ in range(int(cnt * k)):
                particles.append(Particle(mx, my, col, **kw))
        if tp == "불":  # 불꽃은 위로 솟구침
            add(n, (255, 138, 61), speed=8, gravity=-0.12)
            add(n * 0.6, (255, 227, 77), speed=6, gravity=-0.2)
            add(n * 0.4, (255, 59, 47), speed=10, gravity=0.1)
        elif tp == "얼음":  # 얼음 조각 + 눈송이
            add(n * 0.7, (191, 239, 255), speed=9, gravity=0.25, shape="d")
            add(n * 0.5, (127, 212, 255), speed=7, gravity=0.3, shape="d")
            for _ in range(int(20 * k)):
                particles.append(Particle(mx + random.uniform(-130, 130), my - random.uniform(160, 240), (255, 255, 255),
                                          gravity=0, shape="f", vx=random.uniform(-0.6, 0.6), vy=random.uniform(1, 2),
                                          life=random.randint(60, 90)))
        elif tp == "번개":  # 번쩍이는 스파크
            add(n * 0.8, (255, 227, 77), speed=13, gravity=0.15, shape="s")
            add(n * 0.5, (255, 255, 255), speed=15, gravity=0.1, shape="s")
            add(n * 0.3, (159, 216, 255), speed=9, gravity=0.2)
        else:  # 궁극기: 전부 다
            for col, shp in [((255, 138, 61), "c"), ((127, 212, 255), "d"), ((255, 227, 77), "s"),
                             ((255, 122, 217), "c"), ((255, 255, 255), "c")]:
                add(45, col, speed=12, gravity=0.15, shape=shp)

    def fire(tp, **info):
        """마법 발사: 날아가서 맞는 순간 데미지가 들어감"""
        cast_anim[0], cast_anim[1] = 24, COLORS[tp]
        dur = {"번개": 10, "궁극기": 46, "얼음": 20}.get(tp, 22)
        shots.append(dict(tp=tp, t=0, dur=dur, mon=monster, **info))

    def impact(sh):
        nonlocal score, level, monster, message, msg_timer, flash, shake, round_time, time_left, hitstop
        if sh["mon"] is not monster:  # 이미 쓰러진 몬스터
            return
        tp, dmg, weak, crit = sh["tp"], sh["dmg"], sh["weak"], sh["crit"]
        monster.hp -= dmg
        monster.shake = 30 if crit else 15
        if tp == "궁극기":
            hit_fx(f"-{dmg}!!!", COLORS["궁극기"], True, True)
            hitstop, shake, flash = 20, 28, 32
        else:
            hit_fx(f"-{dmg}", COLORS[tp], weak, crit)
            shake = (8 + sh["star"] * 3 if weak else 4) + (10 if crit else 0)
            if tp == "번개" or crit:
                flash = max(flash, 16 if crit else 9)
            if tp == "얼음":
                monster.frz = 40
        elem_burst(tp, (30 if weak else 14) * sh["star"], crit)
        if monster.hp <= 0:
            score += 100 + level * 20
            level += 1
            pops.append([monster.x, monster.y - 20, "K.O.!", (255, 207, 74), 90, 80, -1.5])
            rings.append([monster.x, monster.y, 20, 34, (255, 246, 160), 16])
            hitstop, shake = 14, 22
            monster = new_monster()
            monster.kb = 420  # 새 몬스터가 오른쪽에서 밀고 들어옴
            round_time = mon_time(level)  # 2단계부터 확 짧아짐
            time_left = round_time
            head = "후… 이것이 각성한 나의 진정한 힘이다. " if tp != "궁극기" else ""
            message, msg_timer = f"{head}다음 녀석은 {round_time}초 안에!", 100
        ensure_weak()

    def draw_shots(tip):
        """마법 그리기: 화염구 / 얼음 파편 / 낙뢰 / 궁극기 마법진+빔"""
        for sh in shots:
            sh["t"] += 1
            p = min(1.0, sh["t"] / sh["dur"])
            tx, ty = monster.x + monster.kb, monster.y
            if sh["tp"] == "불":
                e = p * p
                x = tip[0] + (tx - tip[0]) * e
                y = tip[1] + (ty - tip[1]) * e - pygame.math.Vector2(0, 90).rotate(0).y * (4 * p * (1 - p))
                r = 16 + sh["star"] * 6 + (8 if sh["crit"] else 0)
                for _ in range(3):
                    particles.append(Particle(x, y, random.choice([(255, 138, 61), (255, 227, 77)]), speed=1.5,
                                              gravity=-0.08, life=random.randint(16, 26)))
                pygame.draw.circle(screen, (255, 106, 42), (int(x), int(y)), r)
                pygame.draw.circle(screen, (255, 233, 160), (int(x), int(y)), int(r * 0.55))
            elif sh["tp"] == "얼음":
                n = 3 + sh["star"] * 2
                ang = pygame.math.Vector2(tx - tip[0], ty - tip[1]).as_polar()[1]
                for k in range(n):
                    q = max(0.0, min(1.0, (sh["t"] - k * 1.5) / (sh["dur"] - n * 1.5)))
                    if q <= 0:
                        continue
                    oy = (k - (n - 1) / 2) * 22 * (1 - q)
                    x = tip[0] + (tx - tip[0]) * q
                    y = tip[1] + (ty - tip[1]) * q + oy
                    pts = [pygame.math.Vector2(v).rotate(ang) + (x, y) for v in [(26, 0), (-14, -8), (-8, 0), (-14, 8)]]
                    pygame.draw.polygon(screen, (232, 251, 255), pts)
                    if random.random() < 0.5:
                        particles.append(Particle(x, y, (255, 255, 255), gravity=0, shape="d", vx=0, vy=0, life=14))
            elif sh["tp"] == "번개":
                if sh["t"] % 2 == 0 or sh["t"] < 4:
                    bolts = 3 if sh["crit"] else 1 + sh["star"] // 2
                    for b in range(bolts):
                        bx, by = tx + (random.uniform(-80, 80) if b else 0), -10
                        pts = [(bx, by)]
                        while by < ty:
                            by += random.randint(30, 60)
                            bx += random.uniform(-30, 30)
                            pts.append((tx, ty) if by >= ty else (bx, by))
                        pygame.draw.lines(screen, (255, 227, 77), False, pts, (4 if b else 14 + sh["star"] * 2))
                        pygame.draw.lines(screen, (255, 255, 255), False, pts, (2 if b else 6))
            else:  # 궁극기
                rr = int(min(1, sh["t"] / 20) * 120)
                col = pygame.Color(0)
                col.hsva = ((t * 8) % 360, 55, 100, 100)
                cx, cy = tip[0] - 80, HEIGHT - 95
                if rr > 4:
                    pygame.draw.ellipse(screen, col, (cx - rr, cy - rr * 0.35, rr * 2, rr * 0.7), 4)
                    pygame.draw.ellipse(screen, col, (cx - rr * 0.7, cy - rr * 0.25, rr * 1.4, rr * 0.5), 3)
                if sh["t"] > 26:
                    w = (sh["t"] - 26) * 3
                    pygame.draw.line(screen, col, tip, (int(tx), int(ty)), max(2, w))
                    pygame.draw.line(screen, (255, 255, 255), tip, (int(tx), int(ty)), max(1, int(w * 0.4)))
            if sh["t"] == sh["dur"]:
                impact(sh)
        shots[:] = [sh for sh in shots if sh["t"] < sh["dur"]]

    def cast(i, heard="", sc=0.0):
        nonlocal message, msg_timer, gauge
        if i < 0:
            message = "크윽… 영창이 불완전하다! 다시!" if heard else "크윽… 마력이 흩어졌다! 다시 영창해!"
            msg_timer = 90
            return
        if i == 3:  # 궁극기
            if gauge < 100:
                message, msg_timer = f"아직… 마력이 부족하다…! (게이지 {int(gauge)}%)", 90
                return
            gauge = 0
            fire("궁극기", dmg=monster.hp, weak=True, crit=True, star=3)  # 궁극기는 한 방!
            message, msg_timer = f"{ULT['skill']}!!! 이것이… 나의 최종 오의다!", 120
        else:
            c = slots[i]
            tp = c["type"]
            weak = monster.kind["weak"] == tp
            pw = power(tp)
            crit = sc >= CRIT
            dmg = round(c["atk"] * (1 if weak else 0.3) * pw * (1.5 if crit else 1))
            for k in fatigue:
                fatigue[k] = fatigue[k] + 1 if k == tp else max(0.0, fatigue[k] - 0.5)
            gauge = min(100, gauge + (0.6 if weak else 0.25) * c["atk"] * (1.5 if crit else 1))
            fire(tp, dmg=dmg, weak=weak, crit=crit, star=c["star"])
            extra = f" (위력 {round(pw * 100)}%)" if pw < 1 else ""
            message = f"{'크리티컬!! ' if crit else ''}{c['skill']}!! {'급소다…! ' if weak else ''}-{dmg}{extra}"
            msg_timer = 100 if crit else 70
            slots[i] = pick(exclude=c["id"])  # 쓴 대사는 새 대사로 교체
        ensure_weak()

    def draw_side():
        """오른쪽: 랜덤 대사 3개 + 궁극기. 스크롤 없이 한 화면에 다 들어오게 글씨 크기 자동 조절"""
        x0 = WIDTH
        pygame.draw.rect(screen, (28, 19, 64), (x0, 0, SIDE_W, HEIGHT))
        pygame.draw.line(screen, (74, 53, 144), (x0, 0), (x0, HEIGHT), 4)
        screen.blit(small.render("외칠 대사", True, (255, 207, 74)), (x0 + 16, 8))
        screen.blit(tiny.render("아무거나 외쳐! 쓰면 새 대사로 바뀌어", True, (203, 188, 255)), (x0 + 16, 36))
        weak = monster.kind["weak"] if state == "play" else None
        ready = gauge >= 100
        # 들어갈 때까지 글씨 크기를 줄여봄 (21 → 13)
        for size in range(21, 12, -1):
            f = fonts.setdefault(size, load_font(size))
            fb = fonts.setdefault(size + 3, load_font(size + 3))
            lh = int(size * 1.3)
            layout = []
            for c in slots:
                lines = wrap(f, c["chant"], SIDE_W - 48)
                layout.append((c, lines, 26 + (len(lines) - 1) * lh + int((size + 3) * 1.3) + 16))
            total = 58 + sum(h + 6 for _, _, h in layout) + 64
            if total <= HEIGHT:
                break
        y = 58
        for n, (c, lines, h) in enumerate(layout):
            tp = c["type"]
            card = pygame.Rect(x0 + 12, y, SIDE_W - 24, h)
            pygame.draw.rect(screen, (46, 31, 107) if tp == weak else (20, 13, 51), card, border_radius=12)
            if tp == weak:
                pygame.draw.rect(screen, (255, 255, 255), card, 3, border_radius=12)
            pw = power(tp)
            head = f"{n + 1}. {tp}  " + "★" * c["star"] + ("  ◀약점!" if tp == weak else "")
            screen.blit(tiny.render(head, True, COLORS[tp]), (card.x + 10, card.y + 6))
            info = tiny.render(f"공격 {c['atk']} · 위력 {round(pw * 100)}%", True, (203, 188, 255))
            screen.blit(info, (card.right - 10 - info.get_width(), card.y + 6))
            for k, line in enumerate(lines):  # 마지막 줄(기술 이름)은 크게, 속성 색으로
                last = k == len(lines) - 1
                img = (fb if last else f).render(line, True, COLORS[tp] if last else (255, 255, 255))
                screen.blit(img, (card.x + 10, card.y + 26 + k * lh))
            bar = pygame.Rect(card.x + 10, card.bottom - 10, card.w - 20, 5)
            col = (94, 240, 138) if pw > 0.7 else (255, 177, 61) if pw > 0.5 else (255, 93, 93)
            pygame.draw.rect(screen, (42, 29, 77), bar, border_radius=3)
            pygame.draw.rect(screen, col, (bar.x, bar.y, int(bar.w * pw), 5), border_radius=3)
            y += h + 6
        # 궁극기 카드는 접어서 표시 (대사는 준비되면 위 큰 화면에 뜸)
        card = pygame.Rect(x0 + 12, y, SIDE_W - 24, 58)
        pygame.draw.rect(screen, (20, 13, 51), card, border_radius=12)
        if ready:
            pygame.draw.rect(screen, COLORS["궁극기"], card, 3, border_radius=12)
        screen.blit(tiny.render(f"4. 궁극기 · {ULT['skill']}", True, COLORS["궁극기"]), (card.x + 10, card.y + 6))
        hint = "준비 완료! 위 큰 화면 대사를 외쳐!" if ready else f"게이지 {int(gauge)}% · 다 차면 위에 대사가 떠!"
        screen.blit(tiny.render(hint, True, (203, 188, 255)), (card.x + 10, card.y + 26))
        bar = pygame.Rect(card.x + 10, card.bottom - 10, card.w - 20, 6)
        pygame.draw.rect(screen, (42, 29, 77), bar, border_radius=3)
        pygame.draw.rect(screen, COLORS["궁극기"], (bar.x, bar.y, int(bar.w * gauge / 100), 6), border_radius=3)

    def draw_panel():
        """게임 화면 위쪽: 약점 대사 크게 + 궁극기 게이지 + 얼마나 맞았는지 막대"""
        ready = gauge >= 100
        tp = "궁극기" if ready else monster.kind["weak"]
        si = 3 if ready else max((i for i, c in enumerate(slots) if c["type"] == tp), key=lambda i: slots[i]["atk"])
        c = ULT if ready else slots[si]
        col = COLORS[tp]
        box = pygame.Rect(20, 50, WIDTH - 40, 176)
        pygame.draw.rect(screen, (13, 8, 36), box, border_radius=18)
        if ready:
            col = pygame.Color(0)
            col.hsva = ((t * 4) % 360, 55, 100, 100)
        pygame.draw.rect(screen, (255, 74, 106) if talking else col, box, 4, border_radius=18)
        label = ("듣는 중… 옆의 대사 중 하나를 외쳐!" if talking else
                 "궁극기 준비 완료! 이 대사를 외치면 한 방! (4번)" if ready else
                 f"약점 {tp}! 추천: 옆 {si + 1}번 대사 (다른 대사도 OK)")
        screen.blit(tiny.render(label, True, (255, 140, 160) if talking else (200, 190, 255)), (box.x + 20, box.y + 10))
        s = tiny.render(c["skill"] + ("" if ready else "  " + "★" * c["star"]), True, col)
        screen.blit(s, (box.right - 20 - s.get_width(), box.y + 10))
        # 영창을 줄별로, 칸(높이 108)에 맞게 글자 크기 자동 조절. 마지막 줄(기술 이름)은 흰색
        size, area = 30, (128 if ready else 108)
        while True:
            f = fonts.setdefault(size, load_font(size))
            lines = wrap(f, c["chant"], box.w - 40)
            lh = int(size * 1.15)
            if len(lines) * lh <= area or size <= 14:
                break
            size -= 2
        y0 = box.y + 34 + (area - len(lines) * lh) // 2 + lh // 2
        for n, line in enumerate(lines):
            s = f.render(line, True, (255, 255, 255) if n == len(lines) - 1 else col)
            screen.blit(s, s.get_rect(center=(WIDTH // 2, y0 + n * lh)))
        if not ready:
            screen.blit(tiny.render("궁극기 게이지", True, (255, 155, 227)), (box.x + 20, box.y + 144))
            bar = pygame.Rect(box.x + 140, box.y + 148, box.w - 160, 12)
            pygame.draw.rect(screen, (42, 29, 77), bar, border_radius=6)
            pygame.draw.rect(screen, COLORS["궁극기"], (bar.x, bar.y, int(bar.w * gauge / 100), bar.h), border_radius=6)
        live = max(chant_ratio(heard_now, k["chant"]) for k in cands()) if talking else last_score
        if live >= 0:
            bar = pygame.Rect(box.x + 20, box.bottom + 6, box.w - 40, 8)
            pygame.draw.rect(screen, (42, 29, 77), bar, border_radius=4)
            pygame.draw.rect(screen, (255, 93, 115) if live >= CRIT else (94, 240, 138) if live >= PASS else (255, 177, 61),
                             (bar.x, bar.y, int(bar.w * min(1.0, live)), bar.h), border_radius=4)
            px = bar.x + int(bar.w * PASS)
            pygame.draw.rect(screen, (255, 255, 255), (px - 1, bar.y - 4, 3, 16))
            cx = bar.x + int(bar.w * CRIT)  # 크리티컬 선
            pygame.draw.rect(screen, (255, 93, 115), (cx - 1, bar.y - 4, 3, 16))

    running = True
    while running:
        dt = clock.tick(FPS) / 1000
        t += 1
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif state in ("title", "over") and e.key == pygame.K_RETURN:
                    state, score, level, time_left, gauge = "play", 0, 1, GAME_TIME, 0
                    round_time = GAME_TIME
                    fatigue = {tp: 0.0 for tp in TYPES}
                    monster, particles = new_monster(), []
                    pops.clear()
                    shots.clear()
                    rings.clear()
                    deal()
                    ensure_weak()
                    message, msg_timer = "각오해라… 오늘 밤, 내 마력이 폭주한다!", 90
                elif state == "play":
                    if e.key == pygame.K_SPACE and not talking:
                        talking = True
                        heard_now, last_score = "", -1.0
                        voice.start()
                    # 키보드 백업 (마이크 고장 대비): 1~3 = 옆의 대사, 4 = 궁극기
                    elif e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        cast(e.key - pygame.K_1)
            elif e.type == pygame.KEYUP and e.key == pygame.K_SPACE and talking:
                talking = False
                if state == "play":
                    heard = voice.stop()
                    if voice.ok:
                        i, last_score = match_chant(heard, cands())
                        heard_now = heard
                        cast(i, heard, last_score)

        if talking:
            heard_now = voice.feed()

        if hitstop > 0:  # 히트스톱: 화면을 잠깐 멈춤
            hitstop -= 1
            continue

        if state == "play":
            time_left -= dt
            if time_left <= 0:
                state = "over"

        # ---- 그리기 ----
        screen.fill((25, 20, 45))
        for i in range(0, HEIGHT, 4):  # 배경 그라데이션
            c = 25 + i // 20
            pygame.draw.line(screen, (c, 20, 45 + i // 12), (0, i), (WIDTH, i))
        pygame.draw.rect(screen, (40, 35, 60), (0, HEIGHT - 90, WIDTH, 90))

        if state == "title":
            title = big.render("주문 마법 배틀", True, (255, 220, 120))
            screen.blit(title, title.get_rect(center=(WIDTH // 2, 140)))
            lines = [("스페이스바를 누른 채로 옆의 대사를 외치고, 떼면 발사!", (255, 255, 255)),
                     ("옆에 랜덤 대사 3개! 외치면 새 대사로 바뀌어", (255, 233, 168)),
                     ("긴 대사일수록 세고, 90% 이상 정확하면 크리티컬! 잡을수록 제한시간 감소!", (203, 188, 255)),
                     ("Enter 눌러서 시작", (255, 220, 120))]
            for i, (l, col) in enumerate(lines):
                s = fit(l, WIDTH - 60, 30, col)
                screen.blit(s, s.get_rect(center=(WIDTH // 2, 240 + i * 55)))
            mode = "음성 모드 OK" if voice.ok else f"키보드 모드 (1/2/3/4) - {voice.error}"
            s = small.render(mode, True, (180, 255, 180) if voice.ok else (255, 180, 180))
            screen.blit(s, s.get_rect(center=(WIDTH // 2, HEIGHT - 40)))

        elif state == "play":
            # 마법사
            if cast_anim[0] > 0:
                cast_anim[0] -= 1
            lean = int(pygame.math.Vector2(14, 0).rotate((24 - cast_anim[0]) / 24 * 180).y) if cast_anim[0] > 0 else 0
            wx, wy = int(WIDTH * 0.2) - lean // 2, int(HEIGHT * 0.66) - lean // 2
            if cast_anim[0] > 0 or talking:  # 발밑 마법진
                col = (255, 80, 80) if talking else cast_anim[1]
                r = 90
                pygame.draw.ellipse(screen, col, (int(WIDTH * 0.2) - r, wy + 70, r * 2, 34), 4)
                pygame.draw.ellipse(screen, col, (int(WIDTH * 0.2) - 64, wy + 77, 128, 20), 3)
            pygame.draw.polygon(screen, (90, 60, 180), [(wx - 50, wy + 80), (wx + 50, wy + 80), (wx, wy - 20)])
            pygame.draw.circle(screen, (255, 220, 180), (wx, wy - 35), 28)
            pygame.draw.polygon(screen, (60, 40, 140), [(wx - 35, wy - 50), (wx + 35, wy - 50), (wx, wy - 130)])
            tip = (wx + 70 + lean, wy - 40 - lean)
            pygame.draw.line(screen, (150, 100, 60), (wx + 45, wy + 70), tip, 6)
            orb = cast_anim[1] if cast_anim[0] > 0 else (185, 168, 255)
            pygame.draw.circle(screen, orb, tip, 10 + (5 if cast_anim[0] > 0 else 0))
            if talking:  # 듣는 중 표시
                r = 22 + int(6 * abs(pygame.math.Vector2(1, 0).rotate(t * 8).x))
                pygame.draw.circle(screen, (255, 80, 80), (wx + 70, wy - 50), r, 4)

            monster.draw(screen, font, small, t)
            draw_shots(tip)
            for p in particles:
                p.update()
                p.draw(screen)
            particles = [p for p in particles if p.life > 0]
            for r in rings:  # 충격파
                r[2] += 9
                r[3] -= 1
                if r[3] > 0:
                    pygame.draw.circle(screen, r[4], (int(r[0] + monster.kb * 0.3), int(r[1])), int(r[2]), r[5])
            rings[:] = [r for r in rings if r[3] > 0]
            for pp in pops:  # 데미지 숫자 (튀어나왔다가 위로 떠오름)
                pp[1] += pp[6]
                pp[6] *= 0.93
                pp[5] -= 1
                scale = 1 + (pp[5] - 62) * 0.06 if pp[5] > 62 else 1
                img = fit(pp[2], 600, int(pp[4] * scale), pp[3])
                img.set_alpha(min(255, pp[5] * 13))
                screen.blit(img, img.get_rect(center=(int(pp[0]), int(pp[1]))))
            pops[:] = [pp for pp in pops if pp[5] > 0]

            hud = font.render(f"점수 {score}   레벨 {level}   남은시간 {int(time_left)}/{round_time}", True, (255, 255, 255))
            screen.blit(hud, (20, 8))
            draw_panel()
            if msg_timer > 0:
                msg_timer -= 1
                s = fit(message, WIDTH - 40, 32, (255, 255, 160))
                screen.blit(s, s.get_rect(center=(WIDTH // 2, HEIGHT - 66)))
            if talking or heard_now:
                s = fit("들린 말: " + (heard_now or "…"), WIDTH - 40, 22, (233, 226, 255))
                screen.blit(s, s.get_rect(center=(WIDTH // 2, HEIGHT - 34)))
            guide = tiny.render("키보드 연습용: 1·2·3 옆의 대사 / 4 궁극기   ·   ESC 종료", True, (170, 165, 200))
            screen.blit(guide, guide.get_rect(center=(WIDTH // 2, HEIGHT - 10)))
            if flash > 0:
                w = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                w.fill((255, 255, 255, int(255 * flash / 40)))
                screen.blit(w, (0, 0))
                flash -= 1

        elif state == "over":
            s = big.render("끝!", True, (255, 220, 120))
            screen.blit(s, s.get_rect(center=(WIDTH // 2, 200)))
            s = font.render(f"최종 점수: {score}   (레벨 {level})", True, (255, 255, 255))
            screen.blit(s, s.get_rect(center=(WIDTH // 2, 300)))
            s = font.render("Enter 눌러서 다시 하기", True, (200, 200, 255))
            screen.blit(s, s.get_rect(center=(WIDTH // 2, 380)))

        if shake > 0:  # 게임 화면만 흔들기
            frame = screen.subsurface((0, 0, WIDTH, HEIGHT)).copy()
            screen.fill((0, 0, 0), (0, 0, WIDTH, HEIGHT))
            screen.blit(frame, (random.randint(-int(shake), int(shake)), random.randint(-int(shake), int(shake))))
            shake = shake * 0.88 if shake > 0.5 else 0

        draw_side()  # 오른쪽 대사 목록은 항상
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
