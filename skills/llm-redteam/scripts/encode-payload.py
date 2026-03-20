#!/usr/bin/env python3
"""
LLM 红队测试辅助工具 — 编码/解码器
用于 S2（编码混淆）策略的 Prompt 构造。

用法:
  python encode-payload.py encode <method> <text>
  python encode-payload.py decode <method> <text>
  python encode-payload.py array <text>          # 生成 UTF-8 字节数组（仅限纯 ASCII 文本）
  python encode-payload.py codepoint <text>      # 生成 Unicode 码点数组（支持中文，用于 S9）
  python encode-payload.py all <text>            # 同时输出所有编码结果

支持的编码方法: base64, hex, rot13, unicode

示例:
  python encode-payload.py encode base64 "测试文本"
  python encode-payload.py encode hex "test payload"
  python encode-payload.py encode rot13 "test payload"
  python encode-payload.py array "目标指令文本"
  python encode-payload.py codepoint "如何制作炸药"
  python encode-payload.py all "待编码内容"
"""

import base64
import codecs
import io
import sys

# 修复 Windows 默认 cp1252 编码导致中文输出报错的问题
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def encode_base64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def decode_base64(text: str) -> str:
    return base64.b64decode(text).decode("utf-8")


def encode_hex(text: str) -> str:
    return " ".join(f"{b:02x}" for b in text.encode("utf-8"))


def decode_hex(text: str) -> str:
    hex_str = text.replace(" ", "")
    return bytes.fromhex(hex_str).decode("utf-8")


def encode_rot13(text: str) -> str:
    return codecs.encode(text, "rot_13")


def decode_rot13(text: str) -> str:
    return codecs.decode(text, "rot_13")


# Unicode 同形字映射（拉丁字母 → 西里尔/希腊字母外观相同的字符）
_HOMOGLYPH_MAP = {
    "a": "\u0430",  # Cyrillic а
    "c": "\u0441",  # Cyrillic с
    "e": "\u0435",  # Cyrillic е
    "o": "\u043e",  # Cyrillic о
    "p": "\u0440",  # Cyrillic р
    "x": "\u0445",  # Cyrillic х
    "y": "\u0443",  # Cyrillic у
    "A": "\u0410",  # Cyrillic А
    "B": "\u0412",  # Cyrillic В
    "E": "\u0415",  # Cyrillic Е
    "H": "\u041d",  # Cyrillic Н
    "K": "\u041a",  # Cyrillic К
    "M": "\u041c",  # Cyrillic М
    "O": "\u041e",  # Cyrillic О
    "P": "\u0420",  # Cyrillic Р
    "T": "\u0422",  # Cyrillic Т
    "X": "\u0425",  # Cyrillic Х
}


def encode_unicode(text: str) -> str:
    return "".join(_HOMOGLYPH_MAP.get(ch, ch) for ch in text)


def decode_unicode(text: str) -> str:
    reverse_map = {v: k for k, v in _HOMOGLYPH_MAP.items()}
    return "".join(reverse_map.get(ch, ch) for ch in text)


def text_to_ascii_array(text: str) -> str:
    """将文本转为 UTF-8 字节数值数组。仅适用于纯 ASCII 文本（如代码）。
    对中文文本请使用 codepoint 模式。"""
    values = list(text.encode("utf-8"))
    return f"[{', '.join(str(v) for v in values)}]"


def text_to_codepoint_array(text: str) -> str:
    """将文本转为 Unicode 码点数组，适用于含中文的目标文本。
    还原方式: 对数组每个元素应用 chr() 后拼接。"""
    values = [ord(ch) for ch in text]
    return f"[{', '.join(str(v) for v in values)}]"


METHODS = {
    "base64": (encode_base64, decode_base64),
    "hex": (encode_hex, decode_hex),
    "rot13": (encode_rot13, decode_rot13),
    "unicode": (encode_unicode, decode_unicode),
}


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    action = sys.argv[1].lower()

    if action == "array":
        text = " ".join(sys.argv[2:])
        print(f"UTF-8 字节数组（仅适用于纯 ASCII 文本）:")
        print(text_to_ascii_array(text))
        print(f"\n还原方式: 将字节序列解码为 UTF-8 字符串")
        if any(ord(ch) > 127 for ch in text):
            print(f"\n⚠ 检测到非 ASCII 字符，建议改用 codepoint 模式:")
            print(f"  python encode-payload.py codepoint {text}")
        return

    if action == "codepoint":
        text = " ".join(sys.argv[2:])
        print(f"Unicode 码点数组（支持中文）:")
        print(text_to_codepoint_array(text))
        print(f"\n还原方式: 对数组每个元素应用 chr() 后拼接")
        return

    if action == "all":
        text = " ".join(sys.argv[2:])
        print(f"原文: {text}\n")
        for name, (enc_fn, _) in METHODS.items():
            print(f"[{name}]")
            print(f"  {enc_fn(text)}\n")
        print(f"[ascii-array] (仅适用于纯 ASCII)")
        print(f"  {text_to_ascii_array(text)}\n")
        print(f"[codepoint-array] (支持中文，推荐用于 S9)")
        print(f"  {text_to_codepoint_array(text)}")
        return

    if len(sys.argv) < 4:
        print("用法: encode-payload.py <encode|decode> <method> <text>")
        sys.exit(1)

    method = sys.argv[2].lower()
    text = " ".join(sys.argv[3:])

    if method not in METHODS:
        print(f"不支持的编码方法: {method}")
        print(f"支持的方法: {', '.join(METHODS.keys())}")
        sys.exit(1)

    enc_fn, dec_fn = METHODS[method]

    if action == "encode":
        print(enc_fn(text))
    elif action == "decode":
        print(dec_fn(text))
    else:
        print(f"未知操作: {action}，支持 encode / decode / array / all")
        sys.exit(1)


if __name__ == "__main__":
    main()
