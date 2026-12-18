"""Shorten long pauses in the voiceover and remap word timestamps to the new timeline.

usage: python3 tools/tighten.py audio/vo.wav audio/words.json audio/vo_tight.wav audio/words_tight.json
"""
import json, re, subprocess, sys

src, words_in, dst, words_out = sys.argv[1:5]
DEFAULT_KEEP = 0.30          # seconds of silence left in a shortened pause
MIN_GAP = 0.42               # pauses shorter than this are left alone
# comedic beats keep more air: pause that ends right before this word -> seconds kept
BEATS = {"vent": 0.50, "yes": 0.50, "really": 0.40, "some": 0.42}

out = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", "silencedetect=noise=-38dB:d=0.25", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                           capture_output=True, text=True).stdout)
words = json.load(open(words_in))

def next_word(t):
    for w in words:
        if w["s"] >= t - 0.15:
            return re.sub(r"[^a-z]", "", w["w"].lower())
    return ""

cuts = []  # (cut_start, cut_end) removed from the middle of a pause
for s, e in zip(starts, ends):
    gap = e - s
    keep = BEATS.get(next_word(e), DEFAULT_KEEP)
    if gap < MIN_GAP or gap <= keep or e >= dur - 0.05:
        continue
    lead = keep * 0.45  # a little less silence before the cut than after it
    cuts.append((s + lead, e - (keep - lead)))

keeps, t = [], 0.0
for a, b in cuts:
    keeps.append((t, a)); t = b
keeps.append((t, dur))

def remap(x):
    removed = 0.0
    for a, b in cuts:
        if x >= b: removed += b - a
        elif x > a: return a - removed  # inside a cut: snap to the cut point
    return x - removed

parts = "".join(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={max(0, b-a-0.008):.4f}:d=0.008[p{i}];"
                for i, (a, b) in enumerate(keeps))
fc = parts + "".join(f"[p{i}]" for i in range(len(keeps))) + f"concat=n={len(keeps)}:v=0:a=1[out]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[out]", "-ar", "48000", dst], check=True)

new = [{"w": w["w"], "s": round(remap(w["s"]), 3), "e": round(remap(w["e"]), 3)} for w in words]
assert all(a["s"] <= b["s"] for a, b in zip(new, new[1:])), "word order broken by remap"
json.dump(new, open(words_out, "w"), indent=0)
removed = sum(b - a for a, b in cuts)
print(f"{len(cuts)} pauses shortened, removed {removed:.2f}s: {dur:.2f}s -> {dur - removed:.2f}s")
