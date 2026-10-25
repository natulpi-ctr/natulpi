import os

import numpy as np
import pygame

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from jamak.audio_delay import AudioDelayLine
from jamak.capture import FrameDelayBuffer, to_surface


def test_audio_delay_line_delays_by_exact_samples():
    line = AudioDelayLine(samplerate=1000, channels=1, delay_sec=0.1)  # 100샘플 딜레이
    signal = np.arange(1, 301, dtype=np.float32)
    out = []
    for i in range(0, 300, 10):
        line.write(signal[i:i + 10])
        out.append(line.read(10)[:, 0])
    out = np.concatenate(out)
    # 처음 100샘플은 조용하고, 그 다음은 원래 신호가 100샘플 늦게 나와야 함
    assert np.all(out[:100] == 0)
    assert np.array_equal(out[100:], signal[:200])


def test_audio_delay_line_wraps_ring_buffer():
    line = AudioDelayLine(samplerate=100, channels=2, delay_sec=0.5, max_sec=2.0)  # 버퍼 200샘플
    signal = np.arange(1, 1001, dtype=np.float32)
    out = []
    for i in range(0, 1000, 7):
        block = signal[i:i + 7]
        line.write(block)
        out.append(line.read(len(block)))
    out = np.concatenate(out)
    assert out.shape[1] == 2
    # 블록(7)이 딜레이(50) 경계에 걸친 첫 블록은 조용히 넘어가고, 56번째부터 정확히 50샘플 늦게
    assert np.all(out[:56] == 0)
    assert np.array_equal(out[56:, 0], signal[6:950])
    assert np.array_equal(out[56:, 1], signal[6:950])


def test_audio_delay_change_resyncs():
    line = AudioDelayLine(samplerate=1000, channels=1, delay_sec=0.1)
    for i in range(50):
        line.write(np.full(10, i, np.float32))
        line.read(10)
    line.set_delay(0.3)
    line.write(np.full(10, 50, np.float32))
    out = line.read(10)[:, 0]
    # 지금(50)보다 300샘플(=30블록) 전 값이 나와야 함
    assert np.all(out == 50 - 30)


def test_audio_listener_gets_live_audio():
    line = AudioDelayLine(samplerate=1000, channels=1, delay_sec=1.0)
    got = []
    line.add_listener(lambda b: got.append(b.copy()))
    line.write(np.ones(10, np.float32))
    assert len(got) == 1 and got[0].sum() == 10


def test_frame_delay_buffer_returns_old_frame():
    buf = FrameDelayBuffer(max_frames=100)
    for t in range(10):
        buf.push(float(t), f"frame{t}")
    assert buf.get(now=5.0, delay=3.0) == "frame2"
    assert buf.get(now=9.5, delay=3.0) == "frame6"
    # 딜레이를 늘려도 마지막 프레임 유지 (깜빡임 없음)
    assert buf.get(now=9.5, delay=8.0) == "frame6"


def test_frame_delay_buffer_empty_until_filled():
    buf = FrameDelayBuffer(max_frames=100)
    buf.push(10.0, "a")
    assert buf.get(now=11.0, delay=3.0) is None
    assert 0.3 < buf.fill_ratio(now=11.0, delay=3.0) < 0.35


def test_to_surface_scales():
    pygame.init()
    img = np.zeros((90, 160, 3), np.uint8)
    img[:, :, 0] = 255
    surf = to_surface(img, (480, 270))
    assert surf.get_size() == (480, 270)
    assert surf.get_at((10, 10))[:3] == (255, 0, 0)


def test_big_pip_window_over_slot_counts_as_overlap():
    from jamak.game import Game
    g = Game(demo=True)
    try:
        big = pygame.Rect(0, 0, 800, 450)  # 크롬 PiP가 슬롯(480x270)보다 큰 경우
        big.center = g.slot.center
        assert g._overlap(big) >= g.cfg.snap_overlap
        far = pygame.Rect(0, 0, 800, 450)
        assert g._overlap(far) < g.cfg.snap_overlap
    finally:
        g.shutdown()
