import os


def parse_txt_file(file_path: str) -> str:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"文件不存在: {file_path}")

    if not file_path.endswith('.txt'):
        raise ValueError("只支持txt格式文件")

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    return content