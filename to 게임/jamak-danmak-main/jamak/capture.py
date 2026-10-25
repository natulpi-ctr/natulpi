"""영상 프레임 딜레이 버퍼 + 캡처 스레드 + 데모용 가짜 영상."""

import colorsys
import math
import threading
import time
from collections import deque

import numpy as np
import pygame


def to_surface(rgb, size):
    """RGB numpy 배열 -> 슬롯 크기 pygame Surface."""
    rgb = np.ascontiguousarray(rgb)
    h, w = rgb.shape[:2]
    surf = pygame.image.frombuffer(rgb.tobytes(), (w, h), "RGB")
    if (w, h) != tuple(size):
        return pygame.transform.smoothscale(surf, size)
    return surf.copy()


class FrameDelayBuffer:
    """프레임을 시간이랑 같이 쌓아뒀다가 delay초 전 프레임을 꺼내줌."""

    def __init__(self, max_frames):
        self._frames = deque(maxlen=max_frames)
        self._lock = threading.Lock()
        self._last = None

    def push(self, ts, frame):
        with self._lock:
            self._frames.append((ts, frame))

    def clear(self):
        with self._lock:
            self._frames.clear()
            self._last = None

    def get(self, now, delay):
        """now - delay 시점의 프레임. 아직 버퍼가 덜 찼으면 None."""
        target = now - delay
        with self._lock:
            frames = self._frames
            while len(frames) >= 2 and frames[1][0] <= target:
                frames.popleft()
            if frames and frames[0][0] <= target:
                self._last = frames[0][1]
            return self._last

    def fill_ratio(self, now, delay):
        with self._lock:
            if not self._frames:
                return 0.0
            return max(0.0, min(1.0, (now - self._frames[0][0]) / max(delay, 1e-6)))


class CaptureThread(threading.Thread):
    """grab() 함수로 계속 찍어서 버퍼에 넣는 스레드."""

    def __init__(self, grab, size, fps, buffer):
        super().__init__(daemon=True)
        self.grab = grab
        self.size = size
        self.interval = 1.0 / fps
        self.buffer = buffer
        self._stop_event = threading.Event()
        self.fps_measured = 0.0
        self.black_frames = 0
        self.error = None

    def run(self):
        next_t = time.perf_counter()
        count, t0 = 0, next_t
        while not self._stop_event.is_set():
            try:
                img = self.grab()
                if img is not None:
                    ts = time.perf_counter()
                    self.black_frames = self.black_frames + 1 if img[::16, ::16].max() < 12 else 0
                    self.buffer.push(ts, to_surface(img, self.size))
                    count += 1
                self.error = None
            except Exception as e:  # 캡처 실패해도 게임은 계속
                self.error = str(e)
                time.sleep(0.2)

            now = time.perf_counter()
            if now - t0 >= 1.0:
                self.fps_measured = count / (now - t0)
                count, t0 = 0, now
            next_t += self.interval
            if next_t < now:
                next_t = now
            time.sleep(max(0.0, next_t - now))

    def stop(self):
        self._stop_event.set()


class DemoVideo:
    """유튜브 없이 테스트하는 가짜 영상. 매 초마다 번쩍 + 삑 (싱크 확인용)."""

    PHRASES = ["공격이다!", "조심해", "폭발한다", "ㅋㅋㅋㅋㅋ", "도망쳐!", "레이저 발사"]

    def __init__(self, size, font_big, font_mid, start_time):
        self.size = size
        self.font_big = font_big
        self.font_mid = font_mid
        self.start = start_time

    def render(self, now):
        t = now - self.start
        w, h = self.size
        surf = pygame.Surface(self.size)
        r, g, b = colorsys.hsv_to_rgb((t * 0.05) % 1.0, 0.55, 0.35)
        surf.fill((int(r * 255), int(g * 255), int(b * 255)))

        bx = w / 2 + math.sin(t * 2.0) * (w / 2 - 30)
        by = h / 2 + math.cos(t * 3.1) * (h / 2 - 30)
        pygame.draw.circle(surf, (255, 220, 90), (int(bx), int(by)), 18)

        clock = self.font_big.render(f"{t:6.1f}s", True, (255, 255, 255))
        surf.blit(clock, clock.get_rect(center=(w / 2, h / 2 - 20)))

        phrase = self.PHRASES[int(t // 2) % len(self.PHRASES)]
        sub = self.font_mid.render(phrase, True, (255, 255, 255))
        box = sub.get_rect(midbottom=(w / 2, h - 14)).inflate(16, 6)
        pygame.draw.rect(surf, (0, 0, 0), box)
        surf.blit(sub, sub.get_rect(center=box.center))

        if (t % 1.0) < 0.08:  # 오디오 삑이랑 같은 타이밍
            pygame.draw.rect(surf, (255, 255, 255), surf.get_rect(), 10)
        return surf
