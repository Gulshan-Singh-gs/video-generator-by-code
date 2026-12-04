import glob
import os

from PIL import Image

for p in glob.glob(r"C:\Users\Code66\IDEs\Qwen\johananimation\_ep02_fix\scene1\*.jpg"):
    try:
        im = Image.open(p)
        print(os.path.basename(p), im.size, im.format)
    except Exception as e:
        print(os.path.basename(p), "ERR", e)
