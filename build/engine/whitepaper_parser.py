import re

def slug(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s

def parse_whitepaper(text: str) -> dict:
    sections = {}
    current = "general"
    buf = []

    def flush():
        nonlocal buf, current
        content = "\n".join(buf).strip()
        if content:
            sections[current] = content
        buf = []

    for line in text.splitlines():
        m = re.match(r"^\s*#\s+(.+?)\s*$", line)
        if m:
            flush()
            current = slug(m.group(1))
        else:
            buf.append(line)
    flush()
    return sections
