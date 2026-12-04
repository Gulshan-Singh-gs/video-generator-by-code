"""Split the 48 Laws docx (laws 08-48) into one prompt file per law.

Each output file follows the same structure as scripts/3.txt-7.txt:
a narrative headline, the central idea, and the seven scenes with their
narration lines and exact image-generation prompts, so the batch runner can
treat every episode uniformly.
"""
import re
import zipfile
from pathlib import Path

import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DOCX = Path(r"C:\Users\Code66\IDEs\Qwen\johananimation\scripts\48_Laws_of_Power_Remaining_Laws_08-48.docx")
OUT = Path(r"C:\Users\Code66\IDEs\Qwen\johananimation\scripts\laws")
OUT.mkdir(parents=True, exist_ok=True)


def extract_paragraphs(docx: Path) -> list[str]:
    with zipfile.ZipFile(docx) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    root = ET.fromstring(xml)
    paras = []
    for p in root.iter(W + "p"):
        text = "".join(t.text or "" for t in p.iter(W + "t"))
        paras.append(text)
    return paras


def main() -> None:
    paras = extract_paragraphs(DOCX)
    # Find the body heading lines: "LAW NN  |  Title"
    law_index = {}
    for i, p in enumerate(paras):
        m = re.match(r"^\s*LAW\s+(\d{1,2})\s*\|", p)
        if m and i >= 40:  # skip the table-of-contents entries at top
            law_index[int(m.group(1))] = i

    if not law_index:
        raise SystemExit("No law headings found in docx")

    numbers = sorted(law_index)
    # The 08-48 chapter bodies start at the second occurrence of each code
    # (first block = TOC; bodies follow). We detect bodies by the paragraph
    # after the heading that is the law title (uppercase).
    body_index = {}
    for n in numbers:
        i = law_index[n]
        # find the next "LAW NN" occurrence (the body heading)
        pat = re.compile(r"^\s*LAW\s+(?:0?%d)\s*$" % n)
        found = None
        for j in range(i + 1, len(paras)):
            if pat.match(paras[j]):
                found = j
                break
        body_index[n] = found if found is not None else i

    for k, n in enumerate(numbers):
        start = body_index[n]
        end = body_index[numbers[k + 1]] if k + 1 < len(numbers) else len(paras)
        title = paras[start + 1].strip() if start + 1 < len(paras) else ""

        # Collect scene blocks + narration + prompt
        scenes = []
        current = None
        for p in paras[start:end]:
            sm = re.match(r"^\s*SCENE\s+(\d+)\s*—", p)
            if sm:
                current = {"num": int(sm.group(1)), "narration": "", "prompt": "", "head": p.strip()}
                scenes.append(current)
            elif current is not None:
                nm = re.match(r"^\s*NARRATION:\s*(.+)$", p, re.I)
                if nm:
                    current["narration"] = nm.group(1).strip().strip("“”\"")
                pm = re.match(r"^\s*EXACT IMAGE-GENERATION PROMPT:\s*(.+)$", p, re.I)
                if pm:
                    current["prompt"] = pm.group(1).strip()

        out = []
        out.append(f"# LAW {n:02d} — {title}")
        out.append("## 48 Laws of Power — Cinematic Shorts Production Prompt")
        out.append("")
        out.append(f"**Law:** {title}")
        out.append(f"**Episode / number:** {n:02d}")
        out.append("")
        out.append("## Narration script and scene-by-scene storyboard")
        out.append("")
        for sc in scenes:
            out.append(f"### SCENE {sc['num']} — {sc['head'].split('—',1)[1].strip() if '—' in sc['head'] else ''}")
            out.append("")
            out.append(f"**Narration:**")
            out.append("")
            out.append(f'"{sc["narration"]}"')
            out.append("")
            out.append("**Exact image-generation prompt:**")
            out.append("")
            out.append(sc["prompt"])
            out.append("")
        out.append("---")
        (OUT / f"{n:02d}.txt").write_text("\n".join(out), encoding="utf-8")
        print(f"wrote {n:02d}.txt | title={title[:40]} | scenes={len(scenes)}")


if __name__ == "__main__":
    main()
