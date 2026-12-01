from __future__ import annotations

import asyncio
import io
import re


def _compact_topic_lines(text: str, maximum: int = 900) -> str:
    lines: list[str] = []
    seen: set[str] = set()
    for raw in text.splitlines():
        line = " ".join(raw.split()).strip(" •·|—-")
        if len(line) < 18 or len(line) > 220:
            continue
        if re.search(r"(?i)\b(password|passcode|kata sandi|pin|otp|verification code)\b", line):
            continue
        line = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[email]", line)
        line = re.sub(r"\b\d{10,}\b", "[angka]", line)
        normalized = line.casefold()
        if normalized in seen:
            continue
        seen.add(normalized)
        lines.append(line)
        if sum(map(len, lines)) + len(lines) - 1 >= maximum:
            break
    return "\n".join(lines)[:maximum]


async def _recognize(png_bytes: bytes) -> str:
    from winrt.windows.graphics.imaging import BitmapDecoder
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream

    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        raise RuntimeError("Paket bahasa OCR Windows belum tersedia untuk bahasa profil Anda.")
    stream = InMemoryRandomAccessStream()
    writer = DataWriter(stream)
    writer.write_bytes(png_bytes)
    await writer.store_async()
    await writer.flush_async()
    writer.detach_stream()
    stream.seek(0)
    decoder = await BitmapDecoder.create_async(stream)
    bitmap = await decoder.get_software_bitmap_async()
    result = await engine.recognize_async(bitmap)
    return "\n".join(" ".join(word.text for word in line.words) for line in result.lines)


def extract_active_window_topics(hwnd: int) -> str:
    """OCR the foreground window in memory and keep a short, redacted text excerpt."""
    import win32gui
    from PIL import ImageGrab

    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    if right <= left or bottom <= top:
        return ""
    # Avoid expensive OCR on windows that cover almost the entire virtual desktop.
    with ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True) as image:
        image.thumbnail((1600, 1100))
        buffer = io.BytesIO()
        image.save(buffer, format="PNG", optimize=True)
    recognized = asyncio.run(_recognize(buffer.getvalue()))
    return _compact_topic_lines(recognized)
