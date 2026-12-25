"""检查一次纯插入是否保留原片画面和可选字幕。无数据库或 schema。

可在短片增补后直接运行 python verify_insert.py OLD NEW --at-frame N
--added-frames K [--srt OLD.srt NEW.srt]。N 为插入前的帧数，K 为计划新增帧数。
需要 Python 3.10+、Pillow、同目录 review_frames.py、FFprobe 和 FFmpeg。
只读本地文件，不联网、不改数，可重复执行，无需备份或回滚。先核对退出码和差异帧。
仅适用于同尺寸同恒定帧率的短片，缩略图比较可能漏掉细节，不验证声音与新增内容。
"""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess

from PIL import Image, ImageChops, ImageStat

from review_frames import run


def probe(path):
    """Check presentation times instead of trusting nominal frame rate or cover art."""
    data = json.loads(run("ffprobe", [
        "-select_streams", "V:0", "-show_frames", "-show_entries",
        "stream=width,height,avg_frame_rate,time_base:frame=best_effort_timestamp",
        "-of", "json", str(path)]))
    if not data.get("streams") or not data.get("frames"):
        raise ValueError(f"{path.name} 没有可核对的画面")
    stream = data["streams"][0]
    fps = Fraction(stream["avg_frame_rate"])
    tick = Fraction(stream["time_base"])
    times = [int(frame["best_effort_timestamp"]) for frame in data["frames"]]
    if fps <= 0 or any(abs((v - times[0]) * tick - i / fps) > tick for i, v in enumerate(times)):
        raise ValueError(f"{path.name} 的时间戳不符合恒定帧率，请按实际时间轴检查")
    return (stream["width"], stream["height"], fps), len(times)


def thumbnails(path, count, w, h):
    pixels = run("ffmpeg", [
        "-nostdin", "-xerror", "-i", str(path), "-map", "0:V:0",
        "-vf", f"scale={w}:{h}:flags=area,format=rgb24",
        "-fps_mode", "passthrough", "-f", "rawvideo", "pipe:1"])
    if len(pixels) != count * w * h * 3:
        raise ValueError(f"{path.name} 实际解码帧数和时间戳数量不同")
    return pixels


def compare_frames(before, after, at, added, size):
    """Compare every retained frame in presentation order, allowing encoding noise."""
    stride = size[0] * size[1] * 3
    peak, worst = 0., 0
    for i in range(len(before) // stride):
        j = i if i < at else i + added
        left = Image.frombytes("RGB", size, before[i * stride:(i + 1) * stride])
        right = Image.frombytes("RGB", size, after[j * stride:(j + 1) * stride])
        error = sum(ImageStat.Stat(ImageChops.difference(left, right)).mean) / 3
        if error > peak:
            peak, worst = error, i
    if peak > 3:
        raise ValueError(f"请复核原片第 {worst} 帧（从 0 计），缩略图平均通道差 {peak:.2f}/255")
    return round(peak, 3)


def subtitles(path):
    """Read plain UTF-8 SubRip. Reject malformed or overlapping cues."""
    cues = []
    for block in re.split(r"\n[ \t]*\n+", path.read_text(encoding="utf-8-sig").strip()):
        rows = block.splitlines()
        if len(rows) < 3 or not rows[0].isdigit():
            raise ValueError(f"{path.name} 需要带序号的 UTF-8 SRT")
        stamps = rows[1].split("-->")
        if len(stamps) != 2:
            raise ValueError(f"{path.name} 第 {rows[0]} 条时间码损坏")
        start, end = map(milliseconds, stamps)
        if start >= end or (cues and start < cues[-1][1]):
            raise ValueError(f"{path.name} 第 {rows[0]} 条存在时间倒置或重叠")
        cues.append((start, end, "\n".join(rows[2:])))
    return cues


def milliseconds(text):
    match = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d),(\d{3})", text.strip())
    if not match:
        raise ValueError(f"不支持的 SRT 时间码 {text}")
    h, m, s, ms = map(int, match.groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def compare_cues(old, new, at, added, fps):
    # A subtitle may start just before its first visible frame. Round the
    # boundary only for classification. Compare actual shifts to 1 ms.
    frame_ms = 1000 / fps
    boundary, shift = at * frame_ms, added * frame_ms
    extra = len(new) - len(old)
    if extra < 0:
        raise ValueError("缺少原有字幕")
    split = sum(end <= boundary + 1 for _, end, _ in old)
    if split < len(old) and old[split][0] < boundary - frame_ms - 1:
        raise ValueError("插入点跨越字幕，请单独审核该条")
    for start, end, _ in new[split:split + extra]:
        if start < boundary - frame_ms - 1 or end > boundary + shift + 1:
            raise ValueError("新增字幕越过插入区间")
    for i, (start, end, text) in enumerate(old):
        a, b, actual = new[i if i < split else i + extra]
        offset = 0 if i < split else shift
        if text != actual or max(abs(a - start - offset), abs(b - end - offset)) > 1:
            raise ValueError(f"原片第 {i + 1} 条字幕的文字或时间偏移不符")
    return {"retained": len(old), "inserted": extra}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("edited", type=Path)
    parser.add_argument("--at-frame", required=True, type=int)
    parser.add_argument("--added-frames", required=True, type=int)
    parser.add_argument("--srt", type=Path, nargs=2, metavar=("OLD", "NEW"))
    args = parser.parse_args()
    at, added = args.at_frame, args.added_frames
    old, new = (p.resolve(strict=True) for p in (args.original, args.edited))
    spec, count = probe(old)
    new_spec, total = probe(new)
    if spec != new_spec or not 0 <= at <= count or added <= 0 or count + added != total:
        parser.error(f"尺寸、帧率或帧数不符合纯插入要求。原片 {count} 帧，新片 {total} 帧，计划插入 {added} 帧")
    w, h, fps = spec
    report = {"original_frames": count, "inserted_frames": added, "total_frames": total,
              "insert_seconds": [round(float(t / fps), 3) for t in (at, at + added)]}
    if args.srt:
        report["srt"] = compare_cues(*map(subtitles, args.srt), at, added, fps)
    size = (96, 54) if w >= h else (54, 96)
    report["max_frame_mean_rgb_diff"] = compare_frames(
        thumbnails(old, count, *size), thumbnails(new, total, *size), at, added, size)
    print(json.dumps(report))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, ZeroDivisionError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"未通过增补核对。{exc}") from exc
