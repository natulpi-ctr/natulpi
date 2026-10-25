"""게임 설정값 모음. 여기 숫자만 바꿔도 대부분 조절 가능!"""

from dataclasses import dataclass


@dataclass
class Config:
    # 화면
    screen_size: tuple = (1280, 720)
    slot_size: tuple = (480, 270)      # 오른쪽 아래 영상 슬롯 (16:9)
    slot_margin: int = 32
    fps: int = 60

    # 딜레이 (그래픽카드 없으면 3초 추천)
    delay_sec: float = 3.0
    min_delay: float = 0.5
    max_delay: float = 10.0

    # 창 캡처
    capture_fps: int = 30
    # 크롬/엣지 PiP 창 제목에 들어가는 글자들 (언어별로 다름)
    pip_title_keywords: tuple = (
        "Picture in picture",
        "Picture-in-picture",
        "Picture in Picture",
        "화면 속 화면",
        "PIP 모드",
        "PiP",
    )
    snap_overlap: float = 0.5          # 슬롯이랑 이만큼 겹치고 놓으면 스냅
    ghost_alpha: int = 1               # 연결된 진짜 PiP 창 투명도 (0~255, 0은 크롬이 렌더링을 멈출 수 있어서 1)

    # 소리 (VB-Cable)
    audio_input_keyword: str = "CABLE Output"
    samplerate: int = 48000
    channels: int = 2
    audio_block: int = 480             # 10ms
