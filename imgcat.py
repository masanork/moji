#!/usr/bin/env python3
import sys

from PIL import Image


def concatenate_images(image_paths):
    """複数の画像を横に連結する。

    Args:
        image_paths: 画像ファイルのパスのリスト。

    Returns:
        連結されたPIL Imageオブジェクト。
    """
    if not image_paths:
        print("エラー：連結する画像ファイルを指定してください。")
        return None

    images = [Image.open(path) for path in image_paths]
    widths, heights = zip(*(i.size for i in images))

    max_height = max(heights)
    total_width = sum(widths)

    new_im = Image.new("RGB", (total_width, max_height))

    x_offset = 0
    for im in images:
        new_im.paste(im, (x_offset, 0))
        x_offset += im.size[0]

    return new_im


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方: python imgcat.py image1.jpg image2.png ...")
        sys.exit(1)

    image_files = sys.argv[1:]
    combined_image = concatenate_images(image_files)

    if combined_image:
        combined_image.save("combined_image.jpg")
        print("combined_image.jpg として保存しました。")
