# Tire hair Short (Blender)

YouTube Short about tire hairs ("vent spews"), built in Blender 5.2 from Python and rendered with Cycles on GitHub Actions.

## Render
Rendering starts only when a tag is pushed:

- `preview-tirehair-N`: 432x768 preview, 16 samples, published as a pre-release
- `render-tirehair-N`: final 1080x1920, published as a release

Frames render in 20 parallel CPU jobs; a last job adds `audio/final_mix.wav` and encodes the MP4.

## Rebuild locally
```bash
blender -b --factory-startup --python blender/build.py     # -> tirehair.blend (fonts + HDRI packed)
python3 tools/mix_audio.py                                  # -> audio/final_mix.wav (needs assets/sfx + assets/music, not in git)
blender -b tirehair.blend --python blender/render_frames.py -- out 25 20 100 400 900   # review stills
```

## Layout
- `blender/build.py`: builds every set, cameras (timeline markers), captions scene and compositor
- `blender/sets.py`, `blender/sets2.py`: one function per set, animated against `audio/words_final.json`
- `blender/captions.py`: word-by-word captions (Montserrat Black, OFL)
- `tools/tighten.py`: shortens pauses in the raw voiceover
- `assets/hdri/studio_small_09_1k.hdr`: Poly Haven (CC0)

Music ("Smooth Grooves") and sound effects are from Mixkit (free licence); only the final mix is committed.
Earlier Remotion videos live in this repo's history and releases render-1..render-7.
