import json
import os
import re
import sys

from pyjsparser import parse


def get_entry_files(config_path):
    with open(config_path, "r") as f:
        config_content = f.read()

    try:
        parsed_js = parse(config_content)
        # AST を辿って entry プロパティの値を取得
        for item in parsed_js["body"]:
            if (
                item["type"] == "ExpressionStatement"
                and item["expression"]["type"] == "AssignmentExpression"
                and item["expression"]["left"]["type"] == "MemberExpression"
                and item["expression"]["left"]["object"]["name"] == "module"
                and item["expression"]["left"]["property"]["name"] == "exports"
                and item["expression"]["right"]["type"] == "ObjectExpression"
            ):
                for prop in item["expression"]["right"]["properties"]:
                    if prop["key"]["name"] == "entry":
                        entry_array = prop["value"]["elements"]
                        files = []
                        for entry in entry_array:
                            if entry["type"] == "Literal":
                                files.append(entry["value"])
                            elif entry["type"] == "ObjectExpression":
                                for obj_prop in entry["properties"]:
                                    if obj_prop["key"]["name"] == "path":
                                        files.append(obj_prop["value"]["value"])
                        return files
    except Exception as e:
        print(f"Error parsing vivliostyle.config.js: {e}")
        sys.exit(1)

    print("Error: Could not find entry array in vivliostyle.config.js")
    sys.exit(1)


def combine_files(directory, config_path):
    combined_content = ""
    files = get_entry_files(config_path)
    for filename in files:
        filepath = os.path.join(directory, filename)
        if not os.path.exists(filepath):
            print(f"Error: File not found: {filepath}")
            sys.exit(1)
        with open(filepath, "r") as f:
            content = f.read()
            combined_content += content
            combined_content += "\n"
    return combined_content


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python conmd.py <directory>")
        sys.exit(1)
    directory = sys.argv[1]
    if not os.path.isdir(directory):
        print("Error: Directory not found.")
        sys.exit(1)
    config_path = "vivliostyle.config.js"
    combined_content = combine_files(directory, config_path)
    sys.stdout.write(combined_content)
