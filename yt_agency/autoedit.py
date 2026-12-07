#!/usr/bin/env python3
"""無音区間を自動カットして一次編集（ジェットカット）する。要 ffmpeg。
使い方: python3 autoedit.py in.mp4 out.mp4 [--db -35] [--min-silence 0.5] [--pad 0.1]
仕上げ（テロップ・BGM・演出）は人が行う前提の下ごしらえ。
"""
import argparse, re, subprocess, sys

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(r.stdout.strip())

def silences(path, db, min_s):
    r = run(["ffmpeg", "-i", path, "-af", f"silencedetect=noise={db}dB:d={min_s}", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends))

def keep_segments(sil, total, pad):
    segs, cur = [], 0.0
    for s, e in sil:
        if s - cur > 0.05: segs.append((cur, min(s + pad, total)))
        cur = max(e - pad, 0)
    if total - cur > 0.05: segs.append((cur, total))
    return segs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--db", type=float, default=-35); ap.add_argument("--min-silence", type=float, default=0.5)
    ap.add_argument("--pad", type=float, default=0.1)
    a = ap.parse_args()
    total = duration(a.src)
    segs = keep_segments(silences(a.src, a.db, a.min_silence), total, a.pad)
    if not segs: sys.exit("残す区間がありません")
    v = "".join(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}];" for i, (s, e) in enumerate(segs))
    j = "".join(f"[v{i}][a{i}]" for i in range(len(segs)))
    fc = f"{v}{j}concat=n={len(segs)}:v=1:a=1[v][a]"
    r = run(["ffmpeg", "-y", "-i", a.src, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", a.dst])
    if r.returncode: sys.exit(r.stderr[-800:])
    kept = sum(e - s for s, e in segs)
    print(f"{total:.1f}s → {kept:.1f}s（{total-kept:.1f}s カット, {len(segs)}区間）")

if __name__ == "__main__":
    main()
