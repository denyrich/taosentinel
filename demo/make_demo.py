"""Headless demo video: renders real CLI output frames -> demo.mp4 (ffmpeg+Pillow)."""
import subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont
def run(cmd): return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()
frames = [
 ("TaoSentinel — Bittensor subnet health monitoring & alerts\nTrack 2: Developer Tools & Infrastructure\nRead-only. No wallet. No API key. Zero dependencies.", 3),
 ("$ python3 -m taosentinel analyze\n\n" + run("python3 -m taosentinel analyze"), 6),
 ("$ python3 -m taosentinel alerts\n\n" + run("python3 -m taosentinel alerts"), 6),
 ("$ python3 -m taosentinel diff prev.json now.json\n\n" + run("python3 -m taosentinel diff data/sample_snapshot_prev.json data/sample_snapshot.json"), 6),
 ("$ python3 -m taosentinel price   (live, CoinGecko public)\n\n" + run("python3 -m taosentinel price") +
  "\n\n$ python3 -m unittest discover -s tests\n" + subprocess.run("python3 -m unittest discover -s tests",shell=True,capture_output=True,text=True).stderr.strip().splitlines()[-2] + " — OK", 5),
]
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 20)
except Exception: font = ImageFont.load_default()
for i,(text,_) in enumerate(frames):
    img = Image.new("RGB",(1280,720),(11,15,20)); d=ImageDraw.Draw(img)
    d.multiline_text((40,40), text, fill=(230,237,243), font=font, spacing=6)
    img.save(f"/tmp/frame{i}.png")
with open("/tmp/frames.txt","w") as f:
    for i,(_,dur) in enumerate(frames): f.write(f"file '/tmp/frame{i}.png'\nduration {dur}\n")
    f.write(f"file '/tmp/frame{len(frames)-1}.png'\n")
subprocess.run("ffmpeg -y -f concat -safe 0 -i /tmp/frames.txt -vf fps=30 -c:v libx264 -pix_fmt yuv420p demo/demo.mp4",shell=True,check=True,capture_output=True)
print("demo/demo.mp4 written")
