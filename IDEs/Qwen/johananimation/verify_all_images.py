import glob
import os

from PIL import Image

for d in sorted(glob.glob(r"C:\Users\Code66\IDEs\Qwen\johananimation\_ep02_fix\scene*")):
    print("==", os.path.basename(d))
    for p in sorted(glob.glob(os.path.join(d, "*.jpg"))):
        try:
            im = Image.open(p)
            print("  ", os.path.basename(p), im.size, im.format)
        except Exception as e:
            print("  ", os.path.basename(p), "ERR", e)

for p in sorted(glob.glob(r"C:\Users\Code66\IDEs\Qwen\johananimation\_ep02_fix\*.jpg")):
    im = Image.open(p)
    print("hero", os.path.basename(p), im.size, im.format)
