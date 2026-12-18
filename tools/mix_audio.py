"""Mix voiceover + music + SFX cues (from build_info.json) into one track, normalised to -14 LUFS.
usage: python3 tools/mix_audio.py [music_name] -> audio/final_mix.wav"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *p: os.path.join(ROOT, *p)
info = json.load(open(P("build_info.json")))
fps, end = info["fps"], info["end_frame"]
dur = (end) / fps
music = sys.argv[1] if len(sys.argv) > 1 else "smooth_grooves"
SFX_GAIN = 0.45  # overall trim on cue volumes (user: effects were too loud)
MUSIC_VOL = 0.07  # user: music was too loud for the voice
inputs = ["-i", P("audio", "vo_tight.wav"), "-i", P("assets", "music", music + ".mp3")]
fc = [
    "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,acompressor=threshold=0.1:ratio=3:attack=5:release=120:makeup=1.5,asplit=2[vo][key]",
    f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{dur:.3f},afade=t=in:d=0.4,"
    f"afade=t=out:st={dur - 1.6:.3f}:d=1.6,volume={MUSIC_VOL}[mus]",
    "[mus][key]sidechaincompress=threshold=0.02:ratio=8:attack=10:release=400[duck]",
]
labels = ["[vo]", "[duck]"]
for i, cue in enumerate(info["sfx"]):
    f, name, vol = cue[:3]
    cut = cue[3] if len(cue) > 3 else None
    ss = cue[4] if len(cue) > 4 else 0.0
    inputs += ["-i", P("assets", "sfx", name + ".mp3")]
    ms = max(0, int(round((f - 1) / fps * 1000)))
    trim = f"atrim=start={ss}" + (f":duration={cut},afade=t=out:st={max(0, cut - 0.15):.3f}:d=0.15" if cut else "") + ",asetpts=PTS-STARTPTS,"
    fc.append(f"[{i + 2}:a]aformat=sample_rates=48000:channel_layouts=stereo,{trim}volume={vol * SFX_GAIN:.3f},adelay={ms}|{ms}[s{i}]")
    labels.append(f"[s{i}]")
fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,atrim=0:{dur:.3f},"
          "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]")
cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[out]", "-ac", "2", P("audio", "final_mix.wav")]
subprocess.run(cmd, check=True)
print("mixed", len(info["sfx"]), "cues ->", P("audio", "final_mix.wav"), f"{dur:.2f}s")
