#!/usr/bin/env python3
"""Finish "Musk's 11 Predictions" with Donni's real voice and the Suno song.

Run from this folder after putting voice.mp3 (Donni's clone read of script.txt) and song.mp3 (the Suno track) here,
and the five Sound Kit clips in sfx/ (named by their Sound Kit id). It:
  1. transcribes voice.mp3 with word times (faster-whisper),
  2. lines every beat of the film up with the moment Donni starts saying it (beats_voice.json),
  3. speeds up / slows down each stretch of the 3D picture so it lands on his read,
  4. re-renders the captions/stickers/stamps overlay on the new timing,
  5. re-cues the sound effects, ducks the song under the voice, and
  6. writes "Musks 11 Predictions FINAL.mp4" (1080x1920, 30 fps) + a ~20 MB copy for the file host.
Needs: python3, ffmpeg, node with playwright (npx playwright install chromium once), pip faster-whisper.
"""
import json, os, re, subprocess, sys, difflib

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
def run(cmd): print("+", " ".join(cmd)[:160]); subprocess.run(cmd, check=True)

# 1. word times
if not os.path.exists("words.json"):
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    segs, _ = m.transcribe("voice.mp3", word_timestamps=True, vad_filter=False)
    words = [{"w": w.word, "s": w.start, "e": w.end} for s in segs for w in s.words]
    json.dump(words, open("words.json", "w"))
words = json.load(open("words.json"))

# 2. align beats to the read
old = json.load(open("beats_scratch.json"))
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
NUM = {"2023": "twentytwentythree", "2024": "twentytwentyfour", "2025": "twentytwentyfive", "2036": "twentythirtysix", "80": "eighty", "10": "ten", "20": "twenty"}
def toks(text): return [NUM.get(norm(t), norm(t)) for t in re.split(r"[\s\-:]+", text) if norm(t)]
script_toks, owner = [], []
for i, b in enumerate(old):
    for t in toks(b["say"]): script_toks.append(t); owner.append(i)
heard = [NUM.get(norm(w["w"]), norm(w["w"])) for w in words]
sm = difflib.SequenceMatcher(a=script_toks, b=heard, autojunk=False)
first = {}
for a0, b0, n in sm.get_matching_blocks():
    for k in range(n):
        i = owner[a0 + k]
        if i not in first: first[i] = words[b0 + k]["s"]
# fill any beat the matcher missed by spacing it between its neighbours
starts = []
for i in range(len(old)):
    if i in first: starts.append(first[i]); continue
    prev = starts[-1] if starts else 0.0
    nxt = next((first[j] for j in range(i + 1, len(old)) if j in first), words[-1]["e"])
    starts.append(prev + (nxt - prev) * 0.5)
lead = 0.35  # picture leads the voice slightly, like the scratch timing
new = []
for i, b in enumerate(old):
    t0 = max(0.0, starts[i] - lead) if i else old[0]["t0"]
    t1 = (max(0.0, starts[i + 1] - lead) if i + 1 < len(old) else words[-1]["e"] + 3.2)
    new.append({"id": b["id"], "say": b["say"], "t0": round(t0, 3), "t1": round(max(t1, t0 + 0.8), 3)})
json.dump(new, open("beats_voice.json", "w"), indent=1)
print("beats aligned:", len(first), "of", len(old), "matched; new length", new[-1]["t1"])

# 3. re-time the 3D picture beat by beat (old stretch -> new stretch), then 30 fps, 1080x1920, light bloom
old_end = old[-1]["t1"] + 0.6
edges_old = [0.0] + [b["t0"] for b in old[1:]] + [old_end]
edges_new = [0.0] + [b["t0"] for b in new[1:]] + [new[-1]["t1"] + 0.6]
parts = []
for i in range(len(edges_old) - 1):
    o0, o1, n0, n1 = edges_old[i], edges_old[i + 1], edges_new[i], edges_new[i + 1]
    f = (n1 - n0) / max(0.05, (o1 - o0))
    parts.append(f"[0:v]trim=start={o0:.3f}:end={o1:.3f},setpts=(PTS-STARTPTS)*{f:.5f}[p{i}]")
cat = "".join(f"[p{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=0,fps=15[c]"
post = "[c]minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale=1080:1920:flags=lanczos,format=gbrp,split[b][g];[g]gblur=sigma=22[gl];[b][gl]blend=all_mode=screen:all_opacity=0.32,unsharp=5:5:0.5,format=yuv420p[v]"
run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scene3d.mp4", "-filter_complex", ";".join(parts) + ";" + cat + ";" + post, "-map", "[v]", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "scene_retimed.mp4"])

# 4. overlay on the new timing
run(["node", "ovrender_voice.js"])

# 5. audio: sound effects on the new beats, song ducked under the voice
run([sys.executable, "mix.py", "beats_voice.json"])
dur = new[-1]["t1"] + 0.6
run(["ffmpeg", "-y", "-loglevel", "error", "-i", "voice.mp3", "-stream_loop", "-1", "-i", "song.mp3", "-i", "sfx_bed.wav", "-filter_complex",
     f"[0:a]aresample=48000,asplit[v1][v2];"
     f"[1:a]aresample=48000,volume=0.55,atrim=0:{dur:.2f},afade=t=out:st={dur - 2.5:.2f}:d=2.5[m];"
     f"[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[md];"
     f"[v2][md][2:a]amix=inputs=3:normalize=0,atrim=0:{dur:.2f},loudnorm=I=-14:TP=-1.5:LRA=9[a]",
     "-map", "[a]", "-c:a", "pcm_s16le", "mix_final.wav"])

# 6. composite + delivery copy
run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scene_retimed.mp4", "-framerate", "30", "-i", "ovframes/o%05d.png", "-i", "mix_final.wav",
     "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]", "-map", "[v]", "-map", "2:a", "-t", f"{dur:.2f}",
     "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "Musks 11 Predictions FINAL.mp4"])
br = int(19.0 * 8 * 1024 / dur - 128)
run(["ffmpeg", "-y", "-loglevel", "error", "-i", "Musks 11 Predictions FINAL.mp4", "-c:v", "libx264", "-preset", "slow", "-b:v", f"{br}k", "-pass", "1", "-an", "-f", "mp4", os.devnull])
run(["ffmpeg", "-y", "-loglevel", "error", "-i", "Musks 11 Predictions FINAL.mp4", "-c:v", "libx264", "-preset", "slow", "-b:v", f"{br}k", "-pass", "2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "deliver_final.mp4"])
print("done:", dur, "seconds")
