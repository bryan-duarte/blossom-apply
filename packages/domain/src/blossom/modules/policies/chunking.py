import re

from blossom.modules.policies.contract import DocumentSection

MAX_CHUNK_CHARS = 3200
CHUNK_OVERLAP_CHARS = 400
HEADING_PATTERN = re.compile(r"^(#{1,3})\s+(.+?)\s*$", re.MULTILINE)


def split_into_sections(text: str, title: str) -> list[DocumentSection]:
    sections: list[DocumentSection] = []
    heading = title
    position = 0
    for match in HEADING_PATTERN.finditer(text):
        sections.extend(_sized_sections(heading, text[position : match.start()]))
        heading = match.group(2)
        position = match.end()
    sections.extend(_sized_sections(heading, text[position:]))
    return sections


def _sized_sections(heading: str, body: str) -> list[DocumentSection]:
    content = body.strip()
    if not content:
        return []
    step = MAX_CHUNK_CHARS - CHUNK_OVERLAP_CHARS
    starts = range(0, max(len(content) - CHUNK_OVERLAP_CHARS, 1), step)
    return [
        DocumentSection(heading=heading, content=content[start : start + MAX_CHUNK_CHARS])
        for start in starts
    ]
