"""소리 딜레이: VB-Cable로 받은 유튜브 소리를 delay초 늦게 스피커로 틀어줌.

음성인식(2단계)은 add_listener()로 '진짜 시간' 소리를 따로 받아가면 돼.
"""

import math
import threading
import time

import numpy as np


class AudioDelayLine:
    """링버퍼. write()는 진짜 시간 소리, read()는 delay만큼 늦은 소리."""

    def __init__(self, samplerate, channels, delay_sec, max_sec=15.0):
        self.sr = samplerate
        self.ch = channels
        self.max_sec = max_sec
        self.size = int(samplerate * max_sec)
        self.buf = np.zeros((self.size, channels), np.float32)
        self.write_pos = 0          # 지금까지 쓴 샘플 수 (계속 증가)
        self.read_pos = None
        self.delay_samples = 0
        self.resync_threshold = int(0.08 * samplerate)
        self.underruns = 0
        self.listeners = []
        self._lock = threading.Lock()
        self.set_delay(delay_sec)

    def set_delay(self, sec):
        sec = max(0.0, min(sec, self.max_sec - 1.0))
        with self._lock:
            self.delay_samples = int(sec * self.sr)

    def add_listener(self, fn):
        """fn(block) : 진짜 시간 소리 블록 (음성인식용)."""
        self.listeners.append(fn)

    def reset(self):
        with self._lock:
            self.buf[:] = 0
            self.write_pos = 0
            self.read_pos = None

    def _fit_channels(self, block):
        block = np.asarray(block, np.float32)
        if block.ndim == 1:
            block = block[:, None]
        if block.shape[1] == self.ch:
            return block
        if block.shape[1] == 1:
            return np.repeat(block, self.ch, axis=1)
        if self.ch == 1:
            return block.mean(axis=1, keepdims=True)
        return block[:, : self.ch]

    def write(self, block):
        block = self._fit_channels(block)
        n = len(block)
        with self._lock:
            if n > self.size:
                self.write_pos += n - self.size
                block = block[-self.size:]
                n = self.size
            start = self.write_pos % self.size
            first = min(n, self.size - start)
            self.buf[start:start + first] = block[:first]
            self.buf[: n - first] = block[first:]
            self.write_pos += n
        for fn in self.listeners:
            fn(block)

    def read(self, n):
        out = np.zeros((n, self.ch), np.float32)
        with self._lock:
            # 지금 나갈 n샘플 = 방금 들어온 n샘플보다 delay만큼 전
            target = self.write_pos - self.delay_samples - n
            if target < 0:  # 아직 버퍼 채우는 중
                return out
            if self.read_pos is None or abs(self.read_pos - target) > self.resync_threshold:
                self.read_pos = target
            avail = self.write_pos - self.read_pos
            m = max(0, min(n, avail))
            if m < n:
                self.underruns += 1
            if m > 0:
                s = self.read_pos % self.size
                first = min(m, self.size - s)
                out[:first] = self.buf[s:s + first]
                out[first:m] = self.buf[: m - first]
            self.read_pos += n
        return out

    def fill_ratio(self):
        return min(1.0, self.write_pos / max(1, self.delay_samples))


def find_input_device(sd, keyword):
    """이름에 keyword가 들어간 입력 장치 (MME > DirectSound > WASAPI 순으로 선호)."""
    preferred = ["MME", "Windows DirectSound", "Windows WASAPI"]
    hostapis = sd.query_hostapis()
    found = []
    for idx, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0 and keyword.lower() in dev["name"].lower():
            api = hostapis[dev["hostapi"]]["name"]
            rank = preferred.index(api) if api in preferred else len(preferred)
            found.append((rank, idx, dev))
    if not found:
        return None, None
    _, idx, dev = min(found, key=lambda x: (x[0], x[1]))
    return idx, dev


class AudioRouter:
    """VB-Cable 입력 -> AudioDelayLine -> 스피커 출력."""

    def __init__(self, cfg, line):
        self.cfg = cfg
        self.line = line
        self.in_stream = None
        self.out_stream = None
        self.in_channels = cfg.channels
        self.muted = False
        self.status = "꺼짐"
        self.warning = ""

    def start(self, use_input=True):
        try:
            import sounddevice as sd
        except Exception as e:
            self.status = f"sounddevice 못 불러옴: {e}"
            return False

        cfg = self.cfg
        try:
            out_dev = None
            in_name = "데모 소리"
            if use_input:
                idx, info = find_input_device(sd, cfg.audio_input_keyword)
                if idx is None:
                    self.status = f"'{cfg.audio_input_keyword}' 장치를 못 찾았어 (VB-Cable 설치 확인!)"
                    return False
                in_name = info["name"]
                out_dev = sd.query_hostapis(info["hostapi"])["default_output_device"]
                if out_dev is not None and out_dev < 0:
                    out_dev = None
                self.in_channels = max(1, min(cfg.channels, info["max_input_channels"]))
                self.in_stream = sd.InputStream(
                    device=idx, samplerate=cfg.samplerate, channels=self.in_channels,
                    dtype="float32", blocksize=cfg.audio_block, callback=self._in_cb)

            self.out_stream = sd.OutputStream(
                device=out_dev, samplerate=cfg.samplerate, channels=cfg.channels,
                dtype="float32", blocksize=cfg.audio_block, callback=self._out_cb)
            out_name = sd.query_devices(self.out_stream.device)["name"]
            if "CABLE" in out_name.upper():
                self.warning = "출력이 VB-Cable로 돼 있어! 기본 출력 장치를 스피커로 바꿔줘 (무한루프 위험)"

            if self.in_stream:
                self.in_stream.start()
            self.out_stream.start()
            self.status = f"{in_name} -> {out_name}"
            return True
        except Exception as e:
            self.status = f"오디오 오류: {e}"
            self.stop()
            return False

    def _in_cb(self, indata, frames, time_info, status):
        self.line.write(indata.copy())

    def _out_cb(self, outdata, frames, time_info, status):
        data = self.line.read(frames)
        outdata[:] = 0 if self.muted else data

    def stop(self):
        for s in (self.in_stream, self.out_stream):
            if s is not None:
                try:
                    s.stop()
                    s.close()
                except Exception:
                    pass
        self.in_stream = self.out_stream = None


class DemoAudioFeeder(threading.Thread):
    """데모 모드: 매 초마다 '삑' 소리를 진짜 시간으로 넣어줌 (DemoVideo 번쩍임이랑 같은 타이밍)."""

    def __init__(self, line, start_time, freq=880.0, volume=0.25):
        super().__init__(daemon=True)
        self.line = line
        self.start_time = start_time
        self.freq = freq
        self.volume = volume
        self._stop_event = threading.Event()

    def run(self):
        sr = self.line.sr
        block = sr // 100
        t0 = time.perf_counter()
        written = 0
        while not self._stop_event.is_set():
            target = int((time.perf_counter() - t0) * sr)
            while written + block <= target:
                t = t0 + (written + np.arange(block)) / sr - self.start_time
                beep = ((t % 1.0) < 0.08) * np.sin(2 * math.pi * self.freq * t) * self.volume
                self.line.write(beep.astype(np.float32))
                written += block
            time.sleep(0.005)

    def stop(self):
        self._stop_event.set()
