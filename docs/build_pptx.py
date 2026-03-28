from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


@dataclass(frozen=True)
class SlideBlock:
    kind: str  # "text" | "code"
    lines: list[str]


@dataclass(frozen=True)
class SlideContent:
    title: str
    subtitle: str | None
    blocks: list[SlideBlock]


def _strip_front_matter(md: str) -> str:
    lines = md.splitlines()
    if not lines or lines[0].strip() != "---":
        return md
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[i + 1 :])
    return md


def _split_slides(md: str) -> list[str]:
    parts: list[str] = []
    current: list[str] = []
    for line in md.splitlines():
        if line.strip() == "---":
            parts.append("\n".join(current).strip("\n"))
            current = []
        else:
            current.append(line)
    parts.append("\n".join(current).strip("\n"))
    return [p for p in parts if p.strip()]


def _parse_slide(slide_md: str) -> SlideContent:
    title = ""
    subtitle: str | None = None
    blocks: list[SlideBlock] = []

    in_code = False
    code_lines: list[str] = []
    text_lines: list[str] = []

    def flush_text() -> None:
        nonlocal text_lines
        if any(l.strip() for l in text_lines):
            blocks.append(SlideBlock(kind="text", lines=text_lines))
        text_lines = []

    def flush_code() -> None:
        nonlocal code_lines
        if code_lines:
            blocks.append(SlideBlock(kind="code", lines=code_lines))
        code_lines = []

    for raw in slide_md.splitlines():
        line = raw.rstrip("\n")

        if line.strip().startswith("```"):
            if in_code:
                in_code = False
                flush_code()
            else:
                flush_text()
                in_code = True
            continue

        if in_code:
            code_lines.append(line)
            continue

        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue
        if subtitle is None and line.startswith("## "):
            subtitle = line[3:].strip()
            continue

        text_lines.append(line)

    flush_text()
    flush_code()

    if not title:
        title = "Slide"

    return SlideContent(title=title, subtitle=subtitle, blocks=blocks)


def _add_bullets(text_frame, lines: list[str]) -> None:
    text_frame.clear()
    first = True
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("From `") and line.endswith("`:"):
            # Simple “lead-in” line
            p = text_frame.paragraphs[0] if first else text_frame.add_paragraph()
            first = False
            p.text = line
            p.level = 0
            continue

        stripped = line.lstrip()
        indent = len(line) - len(stripped)

        bullet = False
        content = stripped
        if stripped.startswith("- "):
            bullet = True
            content = stripped[2:]

        p = text_frame.paragraphs[0] if first else text_frame.add_paragraph()
        first = False
        p.text = content
        p.level = 1 if bullet else 0
        if bullet:
            # Map “  - ” / “    - ” style indentation to deeper levels.
            p.level = min(3, max(1, indent // 2))


def build_pptx(source_md: Path, out_pptx: Path) -> None:
    md = source_md.read_text(encoding="utf-8")
    md = _strip_front_matter(md)
    slide_texts = _split_slides(md)
    slides = [_parse_slide(s) for s in slide_texts]

    prs = Presentation()
    prs.slide_width = Inches(13.333)  # 16:9
    prs.slide_height = Inches(7.5)

    title_layout = prs.slide_layouts[0]
    content_layout = prs.slide_layouts[1]

    for i, s in enumerate(slides):
        if i == 0:
            slide = prs.slides.add_slide(title_layout)
            slide.shapes.title.text = s.title
            if s.subtitle and len(slide.placeholders) > 1:
                slide.placeholders[1].text = s.subtitle
            continue

        slide = prs.slides.add_slide(content_layout)
        slide.shapes.title.text = s.title

        body = None
        for shape in slide.placeholders:
            if shape.is_placeholder and shape.has_text_frame and shape.placeholder_format.idx in (1, 2):
                body = shape
                break
        if body is None:
            continue

        # Put “text” blocks into the main body placeholder, then add code blocks below it.
        body_tf = body.text_frame
        body_text_lines: list[str] = []
        code_blocks: list[list[str]] = []
        for block in s.blocks:
            if block.kind == "text":
                body_text_lines.extend(block.lines)
            else:
                code_blocks.append(block.lines)

        _add_bullets(body_tf, body_text_lines)
        for p in body_tf.paragraphs:
            for run in p.runs:
                run.font.size = Pt(20)

        if not code_blocks:
            continue

        # Add code as a separate textbox with a subtle background.
        left = Inches(0.9)
        width = Inches(11.6)
        top = Inches(4.3)
        height = Inches(2.6)
        box = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, left, top, width, height)
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(245, 245, 245)
        box.line.color.rgb = RGBColor(210, 210, 210)

        tf = box.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.margin_left = Inches(0.2)
        tf.margin_right = Inches(0.2)
        tf.margin_top = Inches(0.1)
        tf.margin_bottom = Inches(0.1)

        code_text = "\n\n".join("\n".join(b).rstrip() for b in code_blocks).rstrip()
        p = tf.paragraphs[0]
        p.text = code_text
        p.alignment = PP_ALIGN.LEFT
        for run in p.runs:
            run.font.name = "Consolas"
            run.font.size = Pt(14)

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_pptx)


if __name__ == "__main__":
    build_pptx(Path("docs/presentation.md"), Path("docs/presentation.pptx"))
