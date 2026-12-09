# Sound-effect bed for "Musk's 11 Predictions": kept Sound Kit clips only, each clip's loudest instant lined up on its frame.
import json, subprocess, sys, glob
BEATS_FILE = sys.argv[1] if len(sys.argv) > 1 else "beats.json"
B = {b["id"]: b for b in json.load(open(BEATS_FILE))}
DUR = max(b["t1"] for b in B.values()) + 0.6
CLIP = {  # id: (file, peak seconds, gain)
    "whoosh": ("sfx/s-mx752felq6099jjm", 0.796, 0.55),   # Electric whoosh
    "slide": ("sfx/s-mx7528p5u0umtyf8", 0.122, 0.6),     # Technology transition slide
    "snap": ("sfx/s-mx752w7el65p78kq", 0.141, 0.7),      # Camera shutter hard click
    "stamp": ("sfx/s-mx7k3vmzzqer4ua8", 0.010, 0.9),     # Shutter, heavy
    "click": ("sfx/s-mx7k4i40qmdm0spo", 0.009, 0.8),     # Mouse click, firm
}
cues = []
def at(name, t): cues.append((name, t))
h2, pi, it, tw, lf, kk, du, en = (B[k]["t0"] for k in ("hook2", "pitch", "intro", "twist", "left", "kick", "due", "end"))
for k in range(4): at("click", h2 + 0.12 + (0 if k == 0 else 0.9 + (k - 1) * 1.1))
at("whoosh", h2 + 2.2)
at("slide", pi + 0.8); at("stamp", pi + 2.05)
at("slide", it + 0.3)
for i in range(11): at("click", B[f"y{i}"]["t0"] + 0.3)
at("whoosh", tw + 1.0); at("stamp", tw + 1.75)
for k in range(4): at("snap", B[f"r{k}"]["t0"] + 0.45)
at("stamp", B["r3"]["t0"] + 1.15)
at("slide", lf + 0.2)
for k in range(3): at("whoosh", B[f"c{k}"]["t0"] + 0.1)
at("stamp", B["c2"]["t0"] + 1.95)
at("snap", kk + 1.2); at("stamp", kk + 1.35); at("stamp", kk + 1.7)
at("click", du + 0.15); at("stamp", du + 1.65)
at("slide", en + 0.2)
ins, flt = [], []
for n, (name, t) in enumerate(cues):
    f, peak, g = CLIP[name]; f = (glob.glob(f + ".*") + glob.glob(f))[0]; d = max(0, int((t - peak) * 1000))
    ins += ["-i", f]; flt.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g},adelay={d}|{d}[a{n}]")
mixin = "".join(f"[a{n}]" for n in range(len(cues)))
flt.append(f"{mixin}amix=inputs={len(cues)}:normalize=0,apad,atrim=0:{DUR},alimiter=limit=0.89[out]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(flt), "-map", "[out]", "-c:a", "pcm_s16le", "sfx_bed.wav"], check=True)
print(len(cues), "cues")
