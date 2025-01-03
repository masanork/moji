import os
import re
import sys


def split_markdown_by_header(filename):
    """
    Markdown ファイルを大見出し単位で分割し、別々のファイルに保存する。

    Args:
        filename: 分割する Markdown ファイルのパス
    """

    try:
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
        return

    # 大見出しで分割 (先頭の # で始まる行で分割)
    sections = re.split(r"(?m)^# ", content)
    sections = [section.strip() for section in sections if section.strip()]

    # 出力ディレクトリの作成 (存在しない場合)
    output_dir = os.path.splitext(filename)[0] + "_split"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 各セクションをファイルに書き込む
    for i, section in enumerate(sections):
        # ファイル名の生成
        base_filename = os.path.splitext(os.path.basename(filename))[0]
        output_filename = os.path.join(output_dir, f"{base_filename}{i:03d}.md")

        # ファイルに書き込み
        with open(output_filename, "w", encoding="utf-8") as f:
            # セクションの先頭に # を追加
            f.write(f"# {section}")

        print(f"Created: {output_filename}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python split_markdown.py <markdown_file>")
        sys.exit(1)

    filename = sys.argv[1]
    split_markdown_by_header(filename)
