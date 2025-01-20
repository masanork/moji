import os

import fitz  # PyMuPDF
from PIL import Image


def pdf_to_jpg(pdf_file, zoom=2.0, quality=95):
    """
    PDFファイルの各ページをJPEG画像に変換します。
    ファイル名は「元のファイル名-1.jpg」、「元のファイル名-2.jpg」...のようになります。
    """
    try:
        doc = fitz.open(pdf_file)
        base_name = os.path.splitext(os.path.basename(pdf_file))[
            0
        ]  # 拡張子を除いたファイル名を取得
        output_dir = os.path.dirname(pdf_file)  # 出力ディレクトリを元のPDFと同じにする

        for i in range(len(doc)):
            page = doc.load_page(i)
            mat = fitz.Matrix(zoom, zoom)  # 指定された倍率で拡大
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            output_filename = os.path.join(
                output_dir, f"{base_name}-{i + 1}.jpg"
            )  # ファイル名を修正
            img.save(output_filename, quality=quality)  # qualityで画質調整 (0-100)
            print(f"ページ {i + 1} を {output_filename} に保存しました。")
        doc.close()
        print("PDFファイルの変換が完了しました。")
    except FileNotFoundError:
        print(f"エラー：ファイル '{pdf_file}' が見つかりません。")
    except Exception as e:
        print(f"エラー：PDFファイルの処理中にエラーが発生しました: {e}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="PDFファイルをJPEG画像に変換します。")
    parser.add_argument("pdf_file", help="変換するPDFファイルのパス")
    parser.add_argument(
        "--zoom", type=float, default=2.0, help="画像の拡大率 (デフォルト: 2.0)"
    )
    parser.add_argument(
        "--quality", type=int, default=95, help="JPEG画質 (0-100, デフォルト: 95)"
    )
    args = parser.parse_args()

    pdf_file_path = args.pdf_file
    pdf_to_jpg(pdf_file_path, zoom=args.zoom, quality=args.quality)
