"""Mix voiceover + music + SFX cues (from build_info.json) into one track, normalised to -14 LUFS.
usage: python3 tools/mix_audio.py [music_name] -> audio/final_mix.wav"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *p: os.path.join(ROOT, *p)
info = json.load(open(P("build_info.json")))
fps, end = info["fps"], info["end_frame"]
dur = (end) / fps
music = sys.argv[1] if len(sys.argv) > 1 else "smooth_grooves"
SFX_GAIN = 0.8  # overall trim on cue volumes (user prefers soft effects)
inputs = ["-i", P("audio", "vo_tight.wav"), "-i", P("assets", "music", music + ".mp3")]
fc = [
    "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[vo][key]",
    f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{dur:.3f},afade=t=in:d=0.4,"
    f"afade=t=out:st={dur - 1.6:.3f}:d=1.6,volume=0.20[mus]",
    "[mus][key]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=350[duck]",
]
labels = ["[vo]", "[duck]"]
for i, (f, name, vol) in enumerate(info["sfx"]):
    path = P("assets", "sfx", name + ".mp3")
    inputs += ["-i", path]
    ms = max(0, int(round((f - 1) / fps * 1000)))
    fc.append(f"[{i + 2}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol * SFX_GAIN:.3f},adelay={ms}|{ms}[s{i}]")
    labels.append(f"[s{i}]")
fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,atrim=0:{dur:.3f},"
          "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]")
cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[out]", "-ac", "2", P("audio", "final_mix.wav")]
subprocess.run(cmd, check=True)
print("mixed", len(info["sfx"]), "cues ->", P("audio", "final_mix.wav"), f"{dur:.2f}s")
