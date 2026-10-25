"""윈도우 창 찾기 / 위치 조절 / 투명화 / 캡처 (ctypes, 윈도우 전용).

윈도우가 아니면 IS_WINDOWS 가 False 이고, 게임은 데모 모드로만 돌아가.
"""

import ctypes
import sys
from ctypes import wintypes

import numpy as np

IS_WINDOWS = sys.platform == "win32"

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
LWA_ALPHA = 0x2
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
DWMWA_EXTENDED_FRAME_BOUNDS = 9
PW_CLIENTONLY = 0x1
PW_RENDERFULLCONTENT = 0x2
VK_LBUTTON = 0x01
DIB_RGB_COLORS = 0
BI_RGB = 0

if IS_WINDOWS:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32")
    dwmapi = ctypes.WinDLL("dwmapi")

    # 64비트에서 핸들이 잘리지 않게 타입 지정
    user32.GetDC.restype = wintypes.HDC
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.LONG]
    user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.COLORREF, ctypes.c_ubyte, wintypes.DWORD]
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                                ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
    dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]

    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def enable_dpi_awareness():
    """화면 배율(125%, 150%)이 있어도 좌표가 안 틀어지게. pygame 창 만들기 전에 불러야 해."""
    if not IS_WINDOWS:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def _window_title(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def list_windows(exclude_hwnd=None):
    """보이는 창 전부 [(hwnd, 제목)]."""
    if not IS_WINDOWS:
        return []
    result = []

    def callback(hwnd, _lparam):
        if hwnd != exclude_hwnd and user32.IsWindowVisible(hwnd):
            title = _window_title(hwnd)
            if title:
                result.append((hwnd, title))
        return True

    user32.EnumWindows(EnumWindowsProc(callback), 0)
    return result


def find_windows(keywords, exclude_hwnd=None):
    """제목에 키워드가 들어간 창들."""
    return [(h, t) for h, t in list_windows(exclude_hwnd) if any(k in t for k in keywords)]


def is_window(hwnd):
    return bool(IS_WINDOWS and hwnd and user32.IsWindow(hwnd))


def _raw_window_rect(hwnd):
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r


def _visible_rect(hwnd):
    """그림자/투명 테두리 빼고 눈에 보이는 영역."""
    r = wintypes.RECT()
    hr = dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(r), ctypes.sizeof(r))
    if hr != 0:
        r = _raw_window_rect(hwnd)
    return r


def get_window_rect(hwnd):
    """(x, y, w, h) 화면 좌표."""
    r = _visible_rect(hwnd)
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def get_client_origin(hwnd):
    """창 안쪽(그림 그리는 영역) 왼쪽 위의 화면 좌표."""
    p = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(p))
    return p.x, p.y


def move_window(hwnd, x, y, w, h):
    """눈에 보이는 영역이 정확히 (x, y, w, h)가 되게 이동/크기조절."""
    raw = _raw_window_rect(hwnd)
    vis = _visible_rect(hwnd)
    pad_l, pad_t = vis.left - raw.left, vis.top - raw.top
    pad_r, pad_b = raw.right - vis.right, raw.bottom - vis.bottom
    user32.SetWindowPos(hwnd, None, x - pad_l, y - pad_t, w + pad_l + pad_r, h + pad_t + pad_b,
                        SWP_NOZORDER | SWP_NOACTIVATE)


def bring_to_front(hwnd):
    """게임 창이 최소화/뒤로 숨지 않게 앞으로 꺼내기."""
    if not is_window(hwnd):
        return
    user32.ShowWindow(wintypes.HWND(hwnd), 9)  # SW_RESTORE
    user32.SetForegroundWindow(wintypes.HWND(hwnd))


def is_left_mouse_down():
    """게임 창 밖(다른 창을 끌 때)에서도 마우스 왼쪽 버튼 상태를 읽음."""
    return bool(IS_WINDOWS and user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000)


def make_ghost(hwnd, alpha=1):
    """창을 거의 투명 + 클릭 통과로. 원래 스타일을 돌려줌 (복구용)."""
    original = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, original | WS_EX_LAYERED | WS_EX_TRANSPARENT)
    user32.SetLayeredWindowAttributes(hwnd, 0, alpha, LWA_ALPHA)
    return original


def restore_window(hwnd, original_exstyle):
    if not is_window(hwnd):
        return
    user32.SetLayeredWindowAttributes(hwnd, 0, 255, LWA_ALPHA)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, original_exstyle)
    user32.SetWindowPos(hwnd, None, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class PrintWindowGrabber:
    """다른 창에 가려져 있어도 그 창 내용을 찍어오는 캡처기 (PrintWindow)."""

    def __init__(self, hwnd):
        self.hwnd = hwnd
        self._size = None
        self._mem_dc = None
        self._bitmap = None
        self._buf = None

    def _prepare(self, w, h):
        self._release()
        screen_dc = user32.GetDC(None)
        self._mem_dc = gdi32.CreateCompatibleDC(screen_dc)
        self._bitmap = gdi32.CreateCompatibleBitmap(screen_dc, w, h)
        user32.ReleaseDC(None, screen_dc)
        self._buf = ctypes.create_string_buffer(w * h * 4)
        self._size = (w, h)

    def grab(self):
        """RGB numpy 배열 (높이, 너비, 3) 또는 None."""
        if not is_window(self.hwnd):
            return None
        r = wintypes.RECT()
        user32.GetClientRect(self.hwnd, ctypes.byref(r))
        w, h = r.right - r.left, r.bottom - r.top
        if w <= 0 or h <= 0:
            return None
        if self._size != (w, h):
            self._prepare(w, h)

        old = gdi32.SelectObject(self._mem_dc, self._bitmap)
        user32.PrintWindow(self.hwnd, self._mem_dc, PW_CLIENTONLY | PW_RENDERFULLCONTENT)
        gdi32.SelectObject(self._mem_dc, old)

        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h  # 위에서 아래로
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        gdi32.GetDIBits(self._mem_dc, self._bitmap, 0, h, self._buf, ctypes.byref(bmi), DIB_RGB_COLORS)

        bgra = np.frombuffer(self._buf, dtype=np.uint8).reshape(h, w, 4)
        return bgra[:, :, 2::-1]  # BGRA -> RGB

    def _release(self):
        if self._bitmap:
            gdi32.DeleteObject(self._bitmap)
            self._bitmap = None
        if self._mem_dc:
            gdi32.DeleteDC(self._mem_dc)
            self._mem_dc = None
        self._size = None

    def close(self):
        self._release()
