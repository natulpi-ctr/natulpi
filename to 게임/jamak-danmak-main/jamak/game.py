"""1단계 메인: PiP 창을 슬롯에 끌어다 놓으면 스냅 -> 화면/소리를 delay초 늦게 재생.

진짜 모드 (윈도우): 크롬 유튜브 PiP 창을 찾아서 연결
데모 모드 (--demo): 게임 안의 가짜 PiP 창을 마우스로 끌어서 연결
"""

import time

import pygame

from . import winapi
from .audio_delay import AudioDelayLine, AudioRouter, DemoAudioFeeder
from .capture import CaptureThread, DemoVideo, FrameDelayBuffer
from .config import Config

FONT_NAMES = "malgungothic,applesdgothicneo,nanumgothic,notosanscjkkr,notosanskr,notosanscjk"

BG = (14, 16, 26)
GRID = (26, 30, 46)
ACCENT = (255, 92, 140)
OK = (90, 230, 160)
WARN = (255, 200, 80)
TEXT = (230, 232, 240)
DIM = (130, 136, 160)

HELP_LINES = [
    "방향키/WASD: 이동 (3단계에서 탄막 피하기용)",
    "PiP 창을 오른쪽 아래 슬롯에 끌어다 놓기: 연결",
    "L: 강제 연결   U: 연결 해제   TAB: 창 직접 고르기",
    "- / = : 딜레이 줄이기/늘리기 (0.5초씩)",
    "[ / ] : 소리 싱크 미세조정 (20ms씩)",
    "G: 진짜 창 보이기/숨기기 (비교용)   M: 음소거",
    "H: 도움말 켜기/끄기   ESC: 종료",
]


class Game:
    def __init__(self, cfg=None, demo=False, window_keyword=None, auto_link=False):
        self.cfg = cfg or Config()
        self.demo = demo or not winapi.IS_WINDOWS
        cfg = self.cfg

        pygame.init()
        self.screen = pygame.display.set_mode(cfg.screen_size)
        pygame.display.set_caption("자막 탄막 (Jamak Danmak) - 1단계: 창 연결 & 딜레이")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(FONT_NAMES, 18)
        self.font_small = pygame.font.SysFont(FONT_NAMES, 14)
        self.font_mid = pygame.font.SysFont(FONT_NAMES, 22, bold=True)
        self.font_big = pygame.font.SysFont(FONT_NAMES, 40, bold=True)

        w, h = cfg.screen_size
        sw, sh = cfg.slot_size
        self.slot = pygame.Rect(w - sw - cfg.slot_margin, h - sh - cfg.slot_margin, sw, sh)
        self.playfield = pygame.Rect(24, 64, self.slot.left - 48, h - 64 - 24)

        self.delay = cfg.delay_sec
        self.audio_offset_ms = 0
        self.buffer = FrameDelayBuffer(max_frames=int((cfg.max_delay + 2) * max(cfg.capture_fps, cfg.fps)))
        self.line = AudioDelayLine(cfg.samplerate, cfg.channels, self.delay)
        self.audio = AudioRouter(cfg, self.line)

        self.linked = False
        self.ghost = True
        self.show_help = True
        self.running = True
        self.toast_text, self.toast_until = "", 0.0
        self.player = pygame.Vector2(self.playfield.centerx, self.playfield.centery)
        self.mouse_was_down = False
        self.link_time = 0.0

        if winapi.IS_WINDOWS:
            winapi.bring_to_front(pygame.display.get_wm_info().get("window"))

        self.start_time = time.perf_counter()
        self.capture = None
        self.demo_feeder = None
        self.window_keyword = window_keyword

        if self.demo:
            self.demo_video = DemoVideo(cfg.slot_size, self.font_big, self.font_mid, self.start_time)
            self.fake_pip = pygame.Rect(self.playfield.left + 60, self.playfield.top + 190, sw, sh)
            self.drag_offset = None
        else:
            self.own_hwnd = pygame.display.get_wm_info().get("window")
            self.target_hwnd = None
            self.target_title = ""
            self.manual_pick = False
            self.pick_list = []
            self.pick_idx = -1
            self.orig_exstyle = None
            self.pip_rect = None  # 게임 기준 좌표
            self.next_poll = 0.0
            self.next_follow = 0.0

        if auto_link:
            self.link()

    # ---------- 공통 ----------
    def toast(self, text, sec=2.5):
        self.toast_text, self.toast_until = text, time.perf_counter() + sec

    def apply_delay(self):
        self.delay = max(self.cfg.min_delay, min(self.cfg.max_delay, self.delay))
        self.line.set_delay(self.delay + self.audio_offset_ms / 1000.0)

    def link(self):
        if self.linked:
            return
        if self.demo:
            self._link_demo()
        else:
            self._link_real()

    def unlink(self, restore=True):
        if not self.linked:
            return
        self.linked = False
        if self.capture:
            self.capture.stop()
            self.capture = None
        if self.demo_feeder:
            self.demo_feeder.stop()
            self.demo_feeder = None
        self.audio.stop()
        self.buffer.clear()
        self.line.reset()
        if self.demo:
            self.fake_pip.bottomleft = (self.slot.left - 40, self.slot.top - 20)
        elif restore and winapi.is_window(self.target_hwnd):
            winapi.restore_window(self.target_hwnd, self.orig_exstyle)
            ox, oy = winapi.get_client_origin(self.own_hwnd)
            winapi.move_window(self.target_hwnd, ox + self.slot.left - 60,
                               oy + self.slot.top - self.slot.h - 60, self.slot.w, self.slot.h)
        self.toast("연결 해제!")

    def _after_link(self, use_input):
        self.linked = True
        self.ghost = True
        self.link_time = time.perf_counter()
        self.buffer.clear()
        self.line.reset()
        self.apply_delay()
        if not self.audio.start(use_input=use_input):
            self.toast("소리는 못 켰어: " + self.audio.status, 4)
        else:
            self.toast("연결 완료! 신호 받는 중...")

    # ---------- 데모 모드 ----------
    def _link_demo(self):
        self.drag_offset = None
        self.demo_feeder = DemoAudioFeeder(self.line, self.start_time)
        self.demo_feeder.start()
        self._after_link(use_input=False)

    def _update_demo(self, now):
        live = self.demo_video.render(now)
        self._demo_live = live
        if self.linked:
            self.buffer.push(now, live)

    # ---------- 진짜 모드 ----------
    def _refresh_target(self):
        if self.manual_pick and winapi.is_window(self.target_hwnd):
            return
        self.manual_pick = False
        keywords = (self.window_keyword,) if self.window_keyword else self.cfg.pip_title_keywords
        found = winapi.find_windows(keywords, exclude_hwnd=self.own_hwnd)
        if found:
            self.target_hwnd, self.target_title = found[0]
        else:
            self.target_hwnd, self.target_title = None, ""

    def _cycle_pick(self):
        if self.linked:
            return
        self.pick_list = winapi.list_windows(exclude_hwnd=self.own_hwnd)
        if not self.pick_list:
            return
        self.pick_idx = (self.pick_idx + 1) % len(self.pick_list)
        self.target_hwnd, self.target_title = self.pick_list[self.pick_idx]
        self.manual_pick = True
        self.toast(f"선택: {self.target_title[:40]}")

    def _slot_on_screen(self):
        ox, oy = winapi.get_client_origin(self.own_hwnd)
        return ox + self.slot.left, oy + self.slot.top

    def _link_real(self):
        if not winapi.is_window(self.target_hwnd):
            self.toast("연결할 PiP 창이 없어! 크롬에서 PiP 먼저 켜줘")
            return
        sx, sy = self._slot_on_screen()
        winapi.move_window(self.target_hwnd, sx, sy, self.slot.w, self.slot.h)
        self.orig_exstyle = winapi.make_ghost(self.target_hwnd, self.cfg.ghost_alpha)
        grabber = winapi.PrintWindowGrabber(self.target_hwnd)
        self.capture = CaptureThread(grabber.grab, self.cfg.slot_size, self.cfg.capture_fps, self.buffer)
        self.capture.start()
        self._after_link(use_input=True)

    def _update_real(self, now):
        if self.linked:
            if not winapi.is_window(self.target_hwnd):
                self.toast("PiP 창이 닫혔어")
                self.unlink(restore=False)
                return
            if now >= self.next_follow:  # 게임 창을 옮기면 PiP도 따라오게
                self.next_follow = now + 0.5
                sx, sy = self._slot_on_screen()
                x, y, w, h = winapi.get_window_rect(self.target_hwnd)
                if abs(x - sx) > 2 or abs(y - sy) > 2 or abs(w - self.slot.w) > 2 or abs(h - self.slot.h) > 2:
                    winapi.move_window(self.target_hwnd, sx, sy, self.slot.w, self.slot.h)
            return

        if now >= self.next_poll:
            self.next_poll = now + 0.4
            self._refresh_target()

        self.pip_rect = None
        if winapi.is_window(self.target_hwnd):
            x, y, w, h = winapi.get_window_rect(self.target_hwnd)
            ox, oy = winapi.get_client_origin(self.own_hwnd)
            self.pip_rect = pygame.Rect(x - ox, y - oy, w, h)
            mouse_down = winapi.is_left_mouse_down()
            # 끌고 있다가 슬롯 위에서 놓는 순간 = 스냅
            if self.mouse_was_down and not mouse_down and self._overlap(self.pip_rect) >= self.cfg.snap_overlap:
                self._link_real()
            self.mouse_was_down = mouse_down

    def _overlap(self, rect):
        if rect is None or rect.w <= 0 or rect.h <= 0:
            return 0.0
        # 작은 쪽 넓이 기준: PiP 창이 슬롯보다 커도 슬롯을 덮으면 스냅되게
        inter = rect.clip(self.slot)
        return (inter.w * inter.h) / min(rect.w * rect.h, self.slot.w * self.slot.h)

    def _toggle_ghost(self):
        if not self.linked:
            return
        self.ghost = not self.ghost
        if not self.demo:
            if self.ghost:
                winapi.make_ghost(self.target_hwnd, self.cfg.ghost_alpha)
            else:
                winapi.restore_window(self.target_hwnd, self.orig_exstyle)
        self.toast("진짜(실시간) 창 숨김" if self.ghost else "진짜(실시간) 창 보임 - 딜레이 비교해봐!")

    # ---------- 입력 ----------
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                self.running = False
            elif k == pygame.K_h:
                self.show_help = not self.show_help
            elif k == pygame.K_l:
                self.link()
            elif k == pygame.K_u:
                self.unlink()
            elif k == pygame.K_TAB and not self.demo:
                self._cycle_pick()
            elif k in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.delay -= 0.5
                self.apply_delay()
                self.toast(f"딜레이 {self.delay:.1f}초")
            elif k in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                self.delay += 0.5
                self.apply_delay()
                self.toast(f"딜레이 {self.delay:.1f}초")
            elif k == pygame.K_LEFTBRACKET:
                self.audio_offset_ms -= 20
                self.apply_delay()
                self.toast(f"소리 싱크 {self.audio_offset_ms:+d}ms")
            elif k == pygame.K_RIGHTBRACKET:
                self.audio_offset_ms += 20
                self.apply_delay()
                self.toast(f"소리 싱크 {self.audio_offset_ms:+d}ms")
            elif k == pygame.K_g:
                self._toggle_ghost()
            elif k == pygame.K_m:
                self.audio.muted = not self.audio.muted
                self.toast("음소거" if self.audio.muted else "소리 켬")
        elif self.demo and not self.linked:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.fake_pip.collidepoint(e.pos):
                self.drag_offset = pygame.Vector2(self.fake_pip.topleft) - e.pos
            elif e.type == pygame.MOUSEMOTION and self.drag_offset is not None:
                self.fake_pip.topleft = pygame.Vector2(e.pos) + self.drag_offset
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag_offset is not None:
                self.drag_offset = None
                if self._overlap(self.fake_pip) >= self.cfg.snap_overlap:
                    self.fake_pip.topleft = self.slot.topleft
                    self.link()

    def update(self, dt, now):
        keys = pygame.key.get_pressed()
        move = pygame.Vector2(
            (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a]),
            (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w]),
        )
        if move.length_squared() > 0:
            self.player += move.normalize() * 320 * dt
        self.player.x = max(self.playfield.left + 10, min(self.playfield.right - 10, self.player.x))
        self.player.y = max(self.playfield.top + 10, min(self.playfield.bottom - 10, self.player.y))

        if self.demo:
            self._update_demo(now)
        else:
            self._update_real(now)

    # ---------- 그리기 ----------
    def _text(self, s, pos, color=TEXT, font=None, anchor="topleft"):
        img = (font or self.font).render(s, True, color)
        rect = img.get_rect(**{anchor: pos})
        self.screen.blit(img, rect)
        return rect

    def draw(self, now):
        scr = self.screen
        scr.fill(BG)
        for x in range(0, scr.get_width(), 40):
            pygame.draw.line(scr, GRID, (x, 0), (x, scr.get_height()))
        for y in range(0, scr.get_height(), 40):
            pygame.draw.line(scr, GRID, (0, y), (scr.get_width(), y))

        self._text("JAMAK DANMAK", (24, 16), ACCENT, self.font_mid)
        mode = "데모 모드" if self.demo else "유튜브 PiP 모드"
        self._text(f"자막 탄막 - 1단계: 창 연결 & 딜레이  [{mode}]", (210, 20), DIM)

        pygame.draw.rect(scr, (40, 44, 66), self.playfield, 2, border_radius=8)
        self._text("3단계에서 여기가 탄막 전쟁터가 될 예정", self.playfield.center, (60, 66, 92), anchor="center")
        pygame.draw.circle(scr, ACCENT, self.player, 10)
        pygame.draw.circle(scr, (255, 255, 255), self.player, 3)

        self._draw_slot(now)
        if not self.linked:
            self._draw_pip_hint()
        self._draw_status(now)
        if self.show_help:
            self._draw_help()
        if now < self.toast_until:
            r = self._text(self.toast_text, (scr.get_width() / 2, 70), TEXT, self.font_mid, "midtop")
            pygame.draw.rect(scr, ACCENT, r.inflate(24, 12), 2, border_radius=8)

    def _draw_slot(self, now):
        scr = self.screen
        slot = self.slot
        pygame.draw.rect(scr, (8, 8, 12), slot)

        if self.linked:
            frame = self.buffer.get(now, self.delay)
            if frame is not None:
                scr.blit(frame, slot)
                self._text(f"DELAY {self.delay:.1f}s", (slot.left + 8, slot.top + 6), WARN, self.font_small)
            else:
                fill = self.buffer.fill_ratio(now, self.delay)
                dots = "." * (int(now * 3) % 4)
                self._text("신호 수신 중" + dots, (slot.centerx, slot.centery - 20), OK, self.font_mid, "center")
                bar = pygame.Rect(0, 0, slot.w - 120, 10)
                bar.center = (slot.centerx, slot.centery + 20)
                pygame.draw.rect(scr, (40, 44, 66), bar, border_radius=5)
                pygame.draw.rect(scr, OK, (bar.x, bar.y, int(bar.w * fill), bar.h), border_radius=5)
            if self.demo and not self.ghost:  # 비교용: 실시간 화면을 작게
                live = pygame.transform.smoothscale(self._demo_live, (slot.w // 3, slot.h // 3))
                pos = (slot.right - live.get_width() - 6, slot.top + 6)
                scr.blit(live, pos)
                self._text("LIVE", (pos[0] + 4, pos[1] + 2), ACCENT, self.font_small)
            pygame.draw.rect(scr, OK, slot.inflate(6, 6), 3, border_radius=4)
        else:
            hot = self._current_pip_overlap() >= self.cfg.snap_overlap
            color = OK if hot else ACCENT
            blink = int(now * 2) % 2 == 0
            pygame.draw.rect(scr, color, slot.inflate(6, 6), 3 if hot or blink else 1, border_radius=4)
            self._text("VIDEO SLOT", (slot.centerx, slot.centery - 24), color, self.font_mid, "center")
            msg = "놓으면 연결!" if hot else "유튜브 PiP 창을 여기로 끌어다 놓아줘"
            self._text(msg, (slot.centerx, slot.centery + 12), TEXT, anchor="center")

    def _current_pip_overlap(self):
        if self.demo:
            return self._overlap(self.fake_pip)
        return self._overlap(self.pip_rect)

    def _draw_pip_hint(self):
        scr = self.screen
        if self.demo:
            scr.blit(self._demo_live, self.fake_pip)
            pygame.draw.rect(scr, ACCENT, self.fake_pip, 2)
            bar = pygame.Rect(self.fake_pip.left, self.fake_pip.top - 22, self.fake_pip.w, 22)
            pygame.draw.rect(scr, (50, 54, 78), bar)
            self._text("가짜 PiP (마우스로 끌어봐)", (bar.left + 8, bar.top + 3), TEXT, self.font_small)
        elif self.pip_rect is not None:
            pygame.draw.rect(scr, WARN, self.pip_rect, 2)
            self._text(self.target_title[:30], (self.pip_rect.left + 4, self.pip_rect.top - 18), WARN, self.font_small)

    def _draw_status(self, now):
        x, y = 36, self.playfield.bottom - 150
        lines = []
        if self.demo:
            lines.append(("상태", "연결됨" if self.linked else "가짜 PiP를 슬롯에 놓아줘", OK if self.linked else WARN))
        else:
            if self.linked:
                lines.append(("상태", "연결됨", OK))
            elif self.target_hwnd:
                lines.append(("상태", "PiP 찾음! 슬롯으로 끌어다 놓아줘", WARN))
            else:
                lines.append(("상태", "PiP 창 찾는 중... (크롬에서 PiP 켜기 / TAB으로 직접 선택)", WARN))
            if self.target_title:
                lines.append(("창", self.target_title[:48], TEXT))
        lines.append(("딜레이", f"{self.delay:.1f}초   소리 싱크 {self.audio_offset_ms:+d}ms", TEXT))
        if self.linked:
            if self.capture:
                cap = f"{self.capture.fps_measured:.0f} fps"
                if self.capture.error:
                    cap += f"  오류: {self.capture.error[:40]}"
                elif self.capture.black_frames > 60:
                    cap += "  검은 화면만 와! (README 문제해결 참고)"
                lines.append(("캡처", cap, TEXT))
            lines.append(("소리", self.audio.status[:60], TEXT))
            if self.audio.warning:
                lines.append(("경고", self.audio.warning, WARN))
        lines.append(("FPS", f"{self.clock.get_fps():.0f}", DIM))
        for label, value, color in lines:
            self._text(label, (x, y), DIM, self.font_small)
            self._text(value, (x + 60, y), color, self.font_small)
            y += 20

    def _draw_help(self):
        x, y = 36, 80
        for line in HELP_LINES:
            self._text(line, (x, y), DIM, self.font_small)
            y += 19

    # ---------- 루프 ----------
    def run(self, max_frames=0):
        frames = 0
        try:
            while self.running:
                dt = self.clock.tick(self.cfg.fps) / 1000.0
                now = time.perf_counter()
                for e in pygame.event.get():
                    self.handle_event(e)
                self.update(dt, now)
                self.draw(now)
                pygame.display.flip()
                frames += 1
                if max_frames and frames >= max_frames:
                    break
        finally:
            self.shutdown()

    def shutdown(self):
        # 진짜 PiP 창은 꼭 원래대로 돌려놓기
        self.unlink(restore=True)
        pygame.quit()
