# yt-transcript-notes

Turn a YouTube video into a markdown note: the video's details, its description links and chapters, and the full transcript. The output imports straight into [Trilium](https://github.com/TriliumNext/Trilium) as a note with the transcript as a child note, or converts to a Word file.

No API key, no account, no AI needed to fetch. You add the summary yourself with any AI chat, using the prompt in [HOW-TO.md](HOW-TO.md).

## What you get

Each run saves into a folder for the day you fetched it:

```
transcripts/
  2026-12-05/
    <Title>.md              note: channel, url, date, duration, links, chapters, empty Notes section
    <Title>/Transcript.md   the full transcript, in paragraphs
    <Title>.zip             both, laid out for Trilium import
```

## Quick start (Windows)

Needs Python 3.10 or newer.

```powershell
git clone https://github.com/KochMaximilian/yt-transcript-notes.git
cd yt-transcript-notes
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python .\get_transcript.py "https://www.youtube.com/watch?v=..."
```

If activation fails with "running scripts is disabled", run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

On macOS or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate` instead.

## Usage

```powershell
python .\get_transcript.py "<url>"                     # note + transcript + zip (default)
python .\get_transcript.py "<url>" --format docx       # Word file instead of zip
python .\get_transcript.py "<url>" --format both       # zip and Word
python .\get_transcript.py "<note>.md"                 # finished note to Word, fetches nothing
python .\get_transcript.py "<note>.md" --format zip    # rebuild the zip after adding a summary
```

Always quote the URL. An unquoted `&` breaks the command in PowerShell.

The full walkthrough is in [HOW-TO.md](HOW-TO.md): installing on a new PC, writing the summary with the prompt, importing into Trilium, and fixes for common errors.

## Limits

- **Captions only.** Videos without captions (manual or auto-generated) can't be fetched.
- **Languages.** Tries English, then German, then Spanish. Edit the `languages=` list in `fetch()` to change this.
- **Home connection.** YouTube blocks transcript requests from most cloud servers and many VPNs. Run it from a normal home or office connection.
- **Auto-generated captions garble names.** People, books and tools are often misheard. The note's `asr: yes` line tells you when to watch for this.

## How it works

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) reads the video's title, channel, date, description and chapters. It downloads no video.
- [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) fetches the captions.
- [python-docx](https://github.com/python-openxml/python-docx) writes the Word file.

Transcripts belong to the video creators. This tool is meant for personal notes; check YouTube's terms and the creator's rights before republishing anything it fetches.

## License

[MIT](LICENSE)
