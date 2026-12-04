"""Decode a persisted tool-result base64 blob into an image file.

The MCP tool-result file format is:
    ### Result
    "AAAA...base64..."

This strips the `### Result` header and the surrounding quotes, then decodes.
"""
import base64
import re
import sys


def main() -> None:
    if len(sys.argv) != 3:
        print("usage: decode_b64.py <input_txt> <output_img>")
        sys.exit(2)
    in_txt, out_img = sys.argv[1], sys.argv[2]
    text = open(in_txt, "r", encoding="utf-8", errors="replace").read()
    # Everything after the first `### Result` marker and first quote
    m = re.search(r'###\s*Result\s*\n"(.*)"\s*$', text, flags=re.S)
    if not m:
        # fallback: find the first base64-looking blob
        m = re.search(r'"([A-Za-z0-9+/=]+)"', text)
    if not m:
        print("ERROR: could not locate base64 payload")
        sys.exit(1)
    b64 = m.group(1)
    data = base64.b64decode(b64)
    with open(out_img, "wb") as fh:
        fh.write(data)
    print(f"wrote {len(data)} bytes -> {out_img}")


if __name__ == "__main__":
    main()
