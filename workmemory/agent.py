from __future__ import annotations

import logging
import os
import platform
import time
from datetime import datetime
import ctypes
from ctypes import wintypes

import psutil

from .database import get_settings, initialize, record_activity, record_screen_context
from .screen_ocr import extract_active_window_topics

logging.basicConfig(level=os.environ.get("WORKMEMORY_LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("workmemory.agent")


def user_is_active(max_idle_seconds: int = 120) -> bool:
    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return True
    tick = ctypes.windll.kernel32.GetTickCount()
    idle_ms = (tick - info.dwTime) & 0xFFFFFFFF
    return idle_ms <= max_idle_seconds * 1000


def foreground_window() -> tuple[str, str, str | None, int] | None:
    if platform.system() != "Windows":
        return None
    try:
        import win32gui
        import win32process

        hwnd = win32gui.GetForegroundWindow()
        title = win32gui.GetWindowText(hwnd).strip()
        if not hwnd or not title:
            return None
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        process = psutil.Process(pid)
        name = process.name()
        try:
            executable = process.exe()
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            executable = None
        return name, title, executable, hwnd
    except Exception:
        log.exception("Unable to inspect foreground window")
        return None


def run() -> None:
    initialize()
    log.info("WorkMemory agent started; platform=%s", platform.system())
    previous: tuple[str, str, str | None, int] | None = None
    segment_start = datetime.now().replace(microsecond=0)
    last_screen_context = 0.0
    while True:
        settings = get_settings()
        paused = settings.get("tracking_paused", "false").lower() == "true"
        if paused:
            if previous:
                record_activity(previous[0], previous[0], previous[2], previous[1], segment_start, datetime.now().replace(microsecond=0))
                previous = None
            else:
                segment_start = datetime.now().replace(microsecond=0)
            time.sleep(1)
            continue
        current = foreground_window()
        exclusions = {item.strip().casefold() for item in settings.get("excluded_apps", "").split(",") if item.strip()}
        if current and current[0].casefold() in exclusions:
            current = None
        now = datetime.now().replace(microsecond=0)
        if current != previous:
            if previous:
                record_activity(previous[0], previous[0], previous[2], previous[1], segment_start, now)
            previous, segment_start = current, now
        if current and settings.get("screen_context_enabled", "false").lower() == "true" and user_is_active():
            interval = min(max(int(settings.get("screen_context_interval_seconds", "60")), 30), 600)
            if time.monotonic() - last_screen_context >= interval:
                last_screen_context = time.monotonic()
                try:
                    excerpt = extract_active_window_topics(current[3])
                    if excerpt:
                        record_screen_context(current[0], current[0], current[1], now, excerpt)
                        log.info("Saved short screen context for %s", current[0])
                except Exception as exc:
                    log.warning("Screen context OCR unavailable: %s", exc)
        time.sleep(min(max(int(settings.get("poll_interval_seconds", "2")), 1), 30))


if __name__ == "__main__":
    run()
