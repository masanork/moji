import os

import fitz  # PyMuPDF


def pdf_to_png(pdf_file):
    """
    PDFファイルの各ページをPNG画像に変換します。
    ファイル名は「ファイル名1.png」、「ファイル名2.png」...のようになります。
    """
    try:
        doc = fitz.open(pdf_file)
        base_name = os.path.splitext(pdf_file)[0]
        for i in range(len(doc)):
            page = doc.load_page(i)  # ページをロード
            pix = page.get_pixmap()  # ピクセルマップを取得
            output_filename = f"{base_name}{i + 1}.png"
            pix.save(output_filename)
            print(f"ページ {i + 1} を {output_filename} に保存しました。")
        doc.close()
        print("PDFファイルの変換が完了しました。")
    except FileNotFoundError:
        print(f"エラー：ファイル '{pdf_file}' が見つかりません。")
    except Exception as e:
        print(f"エラー：PDFファイルの処理中にエラーが発生しました: {e}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="PDFファイルをPNG画像に変換します。")
    parser.add_argument("pdf_file", help="変換するPDFファイルのパス")
    args = parser.parse_args()

    pdf_file_path = args.pdf_file
    pdf_to_png(pdf_file_path)
