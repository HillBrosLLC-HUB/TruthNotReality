# Musk's 11 Predictions: finish kit

The 3D picture (scene3d.mp4, Blender, 540x960 15 fps, no text) plus everything needed to add Donni's voice and the Suno song.

1. `npm install` here, then `npx playwright install chromium` once. `pip install faster-whisper`.
2. Put `voice.mp3` (Donni's clone reading script.txt), `song.mp3` (the Suno song) here, and the five Sound Kit clips in `sfx/`
   named `<sound id>.<ext>` (ids in mix.py). Sound Kit clips are licensed for our videos only: never commit them here.
3. `python3 finish.py` → `Musks 11 Predictions FINAL.mp4` and `deliver_final.mp4` (~19 MB).

Delete this folder once the video is posted.
