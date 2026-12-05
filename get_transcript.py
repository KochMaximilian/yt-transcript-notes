"""Fetch a youtube transcript and write it as a trilium-importable note.

    python get_transcript.py "<url>" [--format zip|docx|both]
    python get_transcript.py "transcripts/<date>/<Title>.md"

Output goes to transcripts/<date fetched>/, so everything fetched on one day
sits together:

    transcripts/2026-12-05/<Title>.md
    transcripts/2026-12-05/<Title>/Transcript.md
    transcripts/2026-12-05/<Title>.zip

Passing an existing .md note instead of a url converts it to docx without
fetching anything. That is the intended docx path: fetch, write the summary
into the note, then convert for whoever does not read markdown.
"""

import argparse
import re
import zipfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
TRANSCRIPTS = HERE / "transcripts"
SENTENCES_PER_PARA = 5

URL_RE = re.compile(r"https?://\S+")

# paragraphs are never wrapped. trilium turns every hard wrap into a real line
# break on import, and word does the same.


def video_id(s):
    m = re.search(r"(?:v=|youtu\.be/|/shorts/|/live/|/embed/)([A-Za-z0-9_-]{11})", s)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return s
    raise SystemExit(f"no video id found in: {s}")


def safe_name(s):
    s = re.sub(r'[\\/:*?"<>|]', "", s)
    # truncate before stripping: windows silently drops a trailing space or dot
    # from a folder name, so "<stem> /Transcript.md" would point nowhere
    return re.sub(r"\s+", " ", s)[:80].strip(" .")


def hms(sec):
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


# ---------------------------------------------------------------- fetch


def fetch(url_or_id):
    from youtube_transcript_api import YouTubeTranscriptApi
    from yt_dlp import YoutubeDL

    vid = video_id(url_or_id)
    url = f"https://www.youtube.com/watch?v={vid}"

    with YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True}) as ydl:
        meta = ydl.extract_info(url, download=False)

    fetched = YouTubeTranscriptApi().fetch(vid, languages=["en", "de", "es"])

    flat = re.sub(r"\s+", " ", " ".join(s.text.strip() for s in fetched.snippets))
    sentences = re.split(r"(?<=[.!?]) ", flat)
    paras = [
        " ".join(sentences[i:i + SENTENCES_PER_PARA])
        for i in range(0, len(sentences), SENTENCES_PER_PARA)
    ]

    lang = fetched.language
    if fetched.is_generated and "auto" not in lang.lower():
        lang += " (auto-generated)"  # youtube usually bakes this in already

    d = meta.get("upload_date") or ""
    date = f"{d[:4]}-{d[4:6]}-{d[6:]}" if len(d) == 8 else "unknown"

    # description lines containing a url, kept verbatim so the surrounding text
    # (what the link is) survives without us interpreting anything
    desc = meta.get("description") or ""
    links = [ln.strip() for ln in desc.splitlines() if URL_RE.search(ln)]

    return {
        "title": meta.get("title") or vid,
        "channel": meta.get("uploader", "unknown"),
        "url": url,
        "date": date,
        "mins": (meta.get("duration") or 0) // 60,
        "lang": lang,
        "code": fetched.language_code,
        "asr": fetched.is_generated,
        "words": len(flat.split()),
        "paras": paras,
        "links": links,
        "chapters": meta.get("chapters") or [],
    }


def write_note(v, out, stem):
    note = out / f"{stem}.md"
    with open(note, "w", encoding="utf-8") as f:
        f.write(f"# {v['title']}\n\n")
        f.write(f"- **channel:** {v['channel']}\n")
        f.write(f"- **url:** {v['url']}\n")
        f.write(f"- **published:** {v['date']}\n")
        f.write(f"- **duration:** {v['mins']} min\n")
        f.write(f"- **transcript:** {v['lang']} [{v['code']}]\n")
        f.write(f"- **asr:** {'yes' if v['asr'] else 'no'}\n")
        f.write(f"- **words:** {v['words']}\n")
        f.write("\n## Notes\n\n\n")
        if v["links"]:
            f.write("\n## Description links\n\n")
            for ln in v["links"]:
                f.write(f"- {ln}\n")
        if v["chapters"]:
            f.write("\n## Chapters\n\n")
            for c in v["chapters"]:
                f.write(f"- {hms(c.get('start_time', 0))} {c.get('title', '')}\n")

    child = out / stem
    child.mkdir(exist_ok=True)
    with open(child / "Transcript.md", "w", encoding="utf-8") as f:
        f.write("# Transcript\n\n")
        for p in v["paras"]:
            f.write(p + "\n\n")

    return note, child / "Transcript.md"


def write_zip(note, transcript):
    # layout mirrors trilium's own export: <n>.md alongside <n>/, which imports
    # as one parent note with the transcript as a child
    stem = note.stem
    out = note.with_suffix(".zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(note, note.name)
        z.write(transcript, f"{stem}/{transcript.name}")
    return out


# ---------------------------------------------------------------- docx


def unwrap(block):
    """Rejoin a hard-wrapped block. New notes are written unwrapped, but older
    saved ones are not, and every wrap would otherwise become a line break."""
    return re.sub(r"\s+", " ", " ".join(block)).strip()


def add_hyperlink(para, text, url):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    r_id = para.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    style = OxmlElement("w:rStyle")
    style.set(qn("w:val"), "Hyperlink")
    props.append(style)
    run.append(props)
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    link.append(run)
    para._p.append(link)


def add_runs(para, text):
    """Inline markdown: **bold**, *italic*, [text](url), bare urls."""
    token = re.compile(
        r"\*\*(.+?)\*\*|\*(.+?)\*|\[([^\]]+)\]\((https?://[^)]+)\)|(https?://\S+)"
    )
    pos = 0
    for m in token.finditer(text):
        if m.start() > pos:
            para.add_run(text[pos:m.start()])
        bold, italic, label, href, bare = m.groups()
        if bold is not None:
            para.add_run(bold).bold = True
        elif italic is not None:
            para.add_run(italic).italic = True
        elif label is not None:
            add_hyperlink(para, label, href)
        else:
            add_hyperlink(para, bare, bare)
        pos = m.end()
    if pos < len(text):
        para.add_run(text[pos:])


def md_to_docx(doc, text, indent):
    buf, mode = [], None

    def flush():
        nonlocal buf, mode
        if buf:
            body = unwrap(buf)
            if mode == "bullet":
                add_runs(doc.add_paragraph(style="List Bullet"), body)
            elif mode == "number":
                # the literal number stays as text. word's List Number style
                # keeps counting across separate lists and would silently
                # renumber a later Sources list.
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = indent
                add_runs(p, body)
            else:
                add_runs(doc.add_paragraph(), body)
        buf, mode = [], None

    for line in text.split("\n"):
        s = line.rstrip()
        if not s.strip():
            flush()
            continue
        h = re.match(r"^(#{1,6})\s+(.*)$", s)
        if h:
            flush()
            doc.add_heading(h.group(2).strip(), level=min(len(h.group(1)), 4))
            continue
        b = re.match(r"^\s*[-*]\s+(.*)$", s)
        if b:
            flush()
            buf, mode = [b.group(1)], "bullet"
            continue
        n = re.match(r"^\s*(\d+\.)\s+(.*)$", s)
        if n:
            flush()
            buf, mode = [f"{n.group(1)} {n.group(2)}"], "number"
            continue
        if mode in ("bullet", "number") and line.startswith((" ", "\t")):
            buf.append(s.strip())  # continuation of a wrapped list item
            continue
        if mode in ("bullet", "number"):
            flush()
        buf.append(s.strip())
        mode = mode or "para"
    flush()


def write_docx(note):
    from docx import Document
    from docx.shared import Inches

    if not note.exists():
        raise SystemExit(f"no such note: {note}")

    doc = Document()
    md_to_docx(doc, note.read_text(encoding="utf-8"), Inches(0.25))

    transcript = note.parent / note.stem / "Transcript.md"
    if transcript.exists():
        doc.add_page_break()
        md_to_docx(doc, transcript.read_text(encoding="utf-8"), Inches(0.25))

    out = note.with_suffix(".docx")
    doc.save(out)
    return out


# ---------------------------------------------------------------- main


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="youtube url or id, or an existing .md note")
    ap.add_argument(
        "--format", choices=["zip", "docx", "both"],
        help="default: zip for a url, docx for an existing note",
    )
    args = ap.parse_args()

    if args.source.lower().endswith(".md"):
        # an existing note: rebuild its outputs, fetch nothing
        note = Path(args.source).resolve()
        fmt = args.format or "docx"
        written = []
        if fmt in ("zip", "both"):
            transcript = note.parent / note.stem / "Transcript.md"
            if not transcript.exists():
                raise SystemExit(f"no transcript next to the note: {transcript}")
            written.append(write_zip(note, transcript).name)
        if fmt in ("docx", "both"):
            written.append(write_docx(note).name)
        print(f"wrote {', '.join(written)}")
        return

    args.format = args.format or "zip"

    v = fetch(args.source)
    stem = safe_name(v["title"])
    out = TRANSCRIPTS / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    note, transcript = write_note(v, out, stem)

    written = [note.name, f"{stem}/{transcript.name}"]
    if args.format in ("zip", "both"):
        written.append(write_zip(note, transcript).name)
    if args.format in ("docx", "both"):
        written.append(write_docx(note).name)

    parts = [f"{v['words']} words", f"asr={v['asr']}"]
    if v["links"]:
        parts.append(f"{len(v['links'])} desc links")
    if v["chapters"]:
        parts.append(f"{len(v['chapters'])} chapters")
    print(f"wrote to {out.relative_to(HERE)}: {', '.join(written)} ({', '.join(parts)})")


if __name__ == "__main__":
    main()