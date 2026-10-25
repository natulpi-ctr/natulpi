"""실행: python -m jamak  (데모: python -m jamak --demo)"""

import argparse
import sys

from . import winapi
from .config import Config


def main(argv=None):
    p = argparse.ArgumentParser(prog="jamak", description="자막 탄막 1단계: 유튜브 PiP 창 연결 + 화면/소리 딜레이")
    p.add_argument("--demo", action="store_true", help="유튜브 없이 가짜 영상으로 테스트")
    p.add_argument("--delay", type=float, help="딜레이 초 (기본 3.0)")
    p.add_argument("--window", help="PiP 창 제목에 들어가는 글자 (자동으로 못 찾을 때)")
    p.add_argument("--list-windows", action="store_true", help="열린 창 목록 보기")
    p.add_argument("--list-audio", action="store_true", help="오디오 장치 목록 보기")
    p.add_argument("--frames", type=int, default=0, help=argparse.SUPPRESS)
    p.add_argument("--auto-link", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args(argv)

    winapi.enable_dpi_awareness()
    cfg = Config()
    if args.delay is not None:
        cfg.delay_sec = args.delay

    if args.list_windows:
        if not winapi.IS_WINDOWS:
            print("창 목록은 윈도우에서만 돼!")
        for hwnd, title in winapi.list_windows():
            mark = "*" if any(k in title for k in cfg.pip_title_keywords) else " "
            print(f"{mark} {hwnd:>10}  {title}")
        return
    if args.list_audio:
        import sounddevice as sd
        print(sd.query_devices())
        return

    if not args.demo and not winapi.IS_WINDOWS:
        print("윈도우가 아니라서 데모 모드로 실행할게!")

    from .game import Game  # pygame은 여기서 로드
    Game(cfg, demo=args.demo, window_keyword=args.window, auto_link=args.auto_link).run(max_frames=args.frames)


if __name__ == "__main__":
    sys.exit(main())
