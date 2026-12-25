"""为本地短片生成带时间标记的检查图，适用于交付前复核，非数据库脚本，无 schema。

可直接运行 python review_frames.py INPUT OUTPUT.png [--at 秒 ...]。
需要 Python 3.10+、Pillow、ffmpeg、ffprobe。可用 FFMPEG 和 FFPROBE 指定程序绝对路径。
只读媒体，完整解码首条视频及可选的首条音轨。不改业务数据，不联网，拒绝覆盖。
输出到已有目录的新文件，可换名重跑。原片无需备份或回滚。长视频可能触发超时。
退出码为零后打开 PNG，核对时间、文字、转场与数据。工具无法判定审美或听感。
"""

import argparse
from bisect import bisect_right
import json
import math
import os
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont


def executable(name):
    override = os.getenv(name.upper())
    local = Path.home() / ".local" / "bin" / (name + (".exe" if os.name == "nt" else ""))
    return override or (str(local) if local.is_file() else shutil.which(name) or name)


def run(name, args):
    return subprocess.run([executable(name), "-v", "error", *args],
                          stdout=subprocess.PIPE, check=True, timeout=180).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--at", nargs="+", type=float, metavar="SECONDS")
    args = parser.parse_args()
    source = str(args.source.resolve(strict=True))
    if args.sheet.suffix.lower() != ".png" or args.sheet.exists() or not args.sheet.parent.is_dir():
        parser.error("请指定已有目录下未使用的 PNG 文件名")
    if args.at and len(args.at) > 30:
        parser.error("检查图一次最多取 30 个时刻，请拆分为多张")

    meta = json.loads(run("ffprobe", ["-show_entries", "stream=codec_type,codec_name,width,height,"
                                     "duration,avg_frame_rate:format=duration", "-of", "json", source]))
    video = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
    if not video:
        parser.error("没有视频轨道")
    # Use presentation times, including variable GIF delays, instead of assuming a frame rate.
    raw = run("ffprobe", ["-select_streams", "v:0", "-show_frames", "-show_entries",
                          "frame=best_effort_timestamp_time,duration_time,pkt_duration_time",
                          "-of", "json", source])
    frames = json.loads(raw)["frames"]
    if not frames or any("best_effort_timestamp_time" not in f for f in frames):
        parser.error("没有可用的帧时间戳")
    base = float(frames[0]["best_effort_timestamp_time"])
    pts = [float(f["best_effort_timestamp_time"])-base for f in frames]
    last = frames[-1]
    tail = float(last.get("duration_time") or last.get("pkt_duration_time") or 0)
    end = pts[-1] + tail if tail > 0 else float(video.get("duration") or meta["format"].get("duration") or pts[-1])
    if args.at and any(not math.isfinite(t) or t < 0 or (t >= end and t > pts[-1]) for t in args.at):
        parser.error(f"抽帧时间须位于片内，视频时长约 {end:.3f} 秒")
    times = args.at or [pts[-1]*i/11 for i in range(12)]
    indices = sorted({max(0, bisect_right(pts, t)-1) for t in times})

    portrait = video["height"] > video["width"]
    w, h = (270, 480) if portrait else (480, 270)
    cols = min(4 if portrait else 3, len(indices))
    rows = math.ceil(len(indices)/cols)
    select = "+".join(f"eq(n\\,{n})" for n in indices)
    vf = (f"select={select},scale={w}:{h}:force_original_aspect_ratio=decrease,"
          f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,format=rgb24")
    # No -frames:v cap. The decoder must still reach EOF after the last requested sample.
    pixels = run("ffmpeg", ["-nostdin", "-xerror", "-i", source, "-map", "0:v:0",
                            "-vf", vf, "-fps_mode", "passthrough", "-f", "rawvideo", "pipe:1",
                            "-map", "0:a:0?", "-map", "0:v:0", "-f", "null", os.devnull])
    stride = w*h*3
    if len(pixels) != stride*len(indices):
        raise RuntimeError("实际解码帧数与取样计划不符")
    sheet = Image.new("RGB", (w*cols, (h+31)*rows), "#16181b")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16) if hasattr(ImageFont, "load_default_imagefont") else ImageFont.load_default()
    for i, n in enumerate(indices):
        x, y = i%cols*w, i//cols*(h+31)
        sheet.paste(Image.frombytes("RGB", (w, h), pixels[i*stride:(i+1)*stride]), (x, y))
        draw.text((x+9, y+h+5), f"{pts[n]:.3f} s    #{n}", fill="white", font=font)
    with args.sheet.open("xb") as stream:
        sheet.save(stream, "PNG")
    print(json.dumps({"streams": meta["streams"], "seconds": end, "frames": len(pts),
                      "sampled_frames": indices, "sheet": str(args.sheet.resolve())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
