import os
from PIL import Image, ImageOps, ImageChops

SOURCE_FOLDER = r"D:\MAIN_IMAGES_ONLY_2602_remaining\MAIN_IMAGES_ONLY_2602"
TARGET_SIZE = 800
PADDING_PERCENT = 0.04
OCCUPANCY_RATIO = 0.93
BACKGROUND_COLOR = (255, 255, 255)

QUALITY_JPEG = 90
QUALITY_WEBP = 90
DIFF_THRESHOLD = 12

def resize_to_max_side(img_rgba, max_side):
    w, h = img_rgba.size
    longest = max(w, h)
    scale = max_side / float(longest)
    new_w = int(round(w * scale))
    new_h = int(round(h * scale))
    return img_rgba.resize((new_w, new_h), Image.LANCZOS)

def get_bbox_simple(img_rgba):
    # robust-ish: difference from white (works for most studio images)
    rgb = img_rgba.convert("RGB")
    white = Image.new("RGB", rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, white).convert("L")
    mask = diff.point(lambda p: 255 if p > DIFF_THRESHOLD else 0).convert("L")
    return mask.getbbox()

def process_one(path):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        ext = os.path.splitext(path)[1].lower()

        img = im.convert("RGBA")

        bbox = get_bbox_simple(img)
        if bbox:
            img = img.crop(bbox)

        inner = int(TARGET_SIZE * (1 - 2 * PADDING_PERCENT))
        subject_max = int(inner * OCCUPANCY_RATIO)

        # ✅ key fix: UPSCALE OR DOWNSCALE to hit target
        img = resize_to_max_side(img, subject_max)

        canvas = Image.new("RGBA", (TARGET_SIZE, TARGET_SIZE), BACKGROUND_COLOR + (255,))
        x = (TARGET_SIZE - img.width) // 2
        y = (TARGET_SIZE - img.height) // 2
        canvas.paste(img, (x, y), img)

        out = canvas.convert("RGB")

        if ext in (".jpg", ".jpeg"):
            out.save(path, format="JPEG", quality=QUALITY_JPEG, optimize=True, progressive=True)
        elif ext == ".png":
            out.save(path, format="PNG", optimize=True)
        elif ext == ".webp":
            out.save(path, format="WEBP", quality=QUALITY_WEBP, method=6)
        else:
            out.save(path)

        print(f"✔ {os.path.basename(path)}  (subject={img.width}x{img.height})")

def main():
    for root, _, files in os.walk(SOURCE_FOLDER):
        for fn in files:
            if fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                process_one(os.path.join(root, fn))

if __name__ == "__main__":
    main()