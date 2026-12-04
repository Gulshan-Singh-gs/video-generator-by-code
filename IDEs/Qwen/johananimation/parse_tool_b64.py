"""Parse a persisted MCP tool-result file containing a JSON array of base64
image blobs and decode each into a file in the output directory.

File format (as produced by browser_run_code_unsafe returning an array):
    ### Result
    ["b64_1","b64_2",...]
"""
import base64
import json
import os
import re
import sys


def main() -> None:
    if len(sys.argv) != 3:
        print("usage: parse_tool_b64.py <tool_result.txt> <outdir>")
        sys.exit(2)
    in_txt, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    text = open(in_txt, "r", encoding="utf-8", errors="replace").read()

    # Strip the "### Result" header, keep everything after first '['.
    idx = text.find("[")
    if idx < 0:
        print("ERROR: no array found")
        sys.exit(1)
    array_text = text[idx:]
    # The array may be long; ensure it is complete JSON array of strings.
    # Slice to the last ']'.
    close = array_text.rfind("]")
    array_text = array_text[: close + 1]
    try:
        items = json.loads(array_text)
    except Exception as e:
        print("ERROR parsing JSON:", e)
        sys.exit(1)

    written = []
    for i, b64 in enumerate(items):
        if not isinstance(b64, str):
            continue
        try:
            data = base64.b64decode(b64)
        except Exception as e:
            print("skip", i, e)
            continue
        out_path = os.path.join(outdir, f"img_{i}.jpg")
        with open(out_path, "wb") as fh:
            fh.write(data)
        written.append((out_path, len(data)))

    print(f"wrote {len(written)} images to {outdir}")
    for p, n in written:
        print(" ", os.path.basename(p), n, "bytes")


if __name__ == "__main__":
    main()
