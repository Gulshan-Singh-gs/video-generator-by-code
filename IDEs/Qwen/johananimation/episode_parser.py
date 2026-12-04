"""Parse a production-prompt script (3.txt-7.txt or laws/NN.txt) into the data
the batch runner needs: the law number/name and the seven scene prompts +
narration lines. Handles both the E3-style verbose format and the docx-split
format (which is a strict subset)."""
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Scene:
    number: int
    name: str
    narration: str
    prompt: str
    onscreen: str = ""


@dataclass
class EpisodeScript:
    number: int
    law_title: str
    scenes: list[Scene] = field(default_factory=list)
    source: Path | None = None


def _first_line_after(text: str, marker: str) -> str:
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if marker in ln:
            # return following non-empty line
            for nxt in lines[i + 1 :]:
                if nxt.strip():
                    return nxt.strip()
    return ""


def parse_episode_script(path: Path) -> EpisodeScript:
    text = path.read_text(encoding="utf-8", errors="replace")

    # Detect law/episode number + title
    m = re.search(r"(?i)#\s*(?:LAW|EPISODE)\s*(\d{1,2})", text)
    number = int(m.group(1)) if m else 0
    # title: line "**Law:** X" or "# LAW NN — X" or "# EPISODE NN — X"
    title = ""
    tm = re.search(r"(?i)\*\*Law:\*\*\s*(.+)", text)
    if tm:
        title = tm.group(1).strip()
    else:
        tm2 = re.search(r"(?i)^#\s*(?:LAW|EPISODE)\s*\d{1,2}\s*[—\-:]\s*(.+)$", text, re.M)
        if tm2:
            title = tm2.group(1).strip()
    # fallback title first non-empty
    if not title:
        for ln in text.splitlines():
            if ln.strip() and not ln.startswith(("#", "**")):
                title = ln.strip()
                break

    # Extract scenes
    scenes: list[Scene] = []
    # Split by SCENE headings
    block_re = re.compile(r"(?i)^\s*###?\s*SCENE\s+(\d+)\s*[—\-:]\s*(.*?)$", re.M)
    matches = list(block_re.finditer(text))
    for idx, mm in enumerate(matches):
        num = int(mm.group(1))
        name = mm.group(2).strip()
        start = mm.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        block = text[start:end]

        narration = ""
        nm = re.search(r"(?i)\*\*Narration:\*\*\s*\n\s*[\"“](.*?)[\"”]\s*\n", block, re.S)
        if not nm:
            nm = re.search(r"(?i)NARRATION:\s*[\"“](.*?)[\"”]", block, re.S)
        if nm:
            narration = nm.group(1).strip()
        prompt = ""
        pm = re.search(r"(?i)\*\*Exact image-generation prompt:\*\*\s*\n(.*?)(?=\n\s*\*\*|\n\s*SCENE|\Z)", block, re.S)
        if not pm:
            pm = re.search(r"(?i)EXACT IMAGE-GENERATION PROMPT:\s*(.+?)(?=\n\s*(?:COMPOSITION|ANIMATION|AUDIO|SCENE)|\Z)", block, re.S)
        if pm:
            prompt = pm.group(1).strip()
        onscreen = ""
        om = re.search(r"(?i)On-screen typography[^\n]*\n(.*?)(?=\n\s*(?:Audio|\*\*|\Z))", block, re.S)
        if om:
            onscreen = om.group(1).strip()

        scenes.append(Scene(number=num, name=name, narration=narration, prompt=prompt, onscreen=onscreen))

    # If no SCENE headings (parsing failed), bail with a clear message
    if not scenes:
        raise ValueError(f"Could not parse scenes from {path}")

    return EpisodeScript(number=number, law_title=title or f"Law {number}", scenes=scenes, source=path)
