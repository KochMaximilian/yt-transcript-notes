# How to turn a YouTube video into a note

There are two steps. Only the second one needs an AI.

1. **Fetch.** The script downloads the captions and video info. Free, no AI, no account.
2. **Summarise.** Paste the transcript into any AI chat and paste its answer back into the note.

On a new PC, do the installation below once first.

## Installation (once per PC)

These steps are for Windows with PowerShell and take about five minutes. On macOS or Linux, use `python3` instead of `py`, skip step 3, and activate with `source .venv/bin/activate`.

### 1. Install Python

Python 3.10 or newer is needed. Check whether it is already there:

```powershell
py --version
```

If that prints a version of 3.10 or higher, skip to step 2. Otherwise install it, either with:

```powershell
winget install -e --id Python.Python.3.14
```

or by downloading the installer from https://www.python.org/downloads/ and ticking **Add python.exe to PATH** on the first screen.

Close PowerShell and open a new window afterwards, so it picks up the new install. Then run `py --version` again to check.

### 2. Get the files

Either clone the repository with git:

```powershell
git clone https://github.com/KochMaximilian/yt-transcript-notes.git
cd yt-transcript-notes
```

or, without git, click **Code → Download ZIP** on the GitHub page, extract it somewhere such as `Documents\yt-transcript-notes`, and `cd` into that folder.

Moving to another PC of your own? Copy the folder, but leave out `.venv` and `__pycache__`. A venv only works on the PC it was made on, so make a new one in step 4. Copy `transcripts` too if you want your saved notes on the new PC.

### 3. Allow PowerShell to run the activation script

Windows blocks the venv's activation script by default. Allow it once for your user account:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Answer `Y` if asked.

### 4. Create the venv and install the packages

```powershell
cd <your folder>
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

The prompt should now start with `(.venv)`. The packages install into the `.venv` folder only, not into the system Python.

### 5. Test it

```powershell
python .\get_transcript.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

If it prints `wrote to transcripts\<today's date>: ...`, everything works. Delete that test folder if you like.

To remove everything later, delete the folder. Nothing is installed anywhere else except Python itself.

## 1. Fetch the transcript

Open PowerShell and run:

```powershell
cd <your folder>
.\.venv\Scripts\Activate.ps1
python .\get_transcript.py "https://www.youtube.com/watch?v=..."
```

- Always put quotes around the URL. A `&` in an unquoted link breaks the command in PowerShell.
- The prompt shows `(.venv)` once activation worked.

Everything is saved in the `transcripts` folder, in a subfolder named after today's date. All videos you fetch on the same day end up in the same folder:

```
transcripts\
  2026-12-05\
    <Title>.md
    <Title>\Transcript.md
    <Title>.zip
    <Another video>.md
    ...
  2026-12-06\
    ...
```

- `<Title>.md` is the note. Its `## Notes` section starts empty, and that is where the summary goes.
- `<Title>\Transcript.md` is the full transcript.
- `<Title>.zip` holds both, for Trilium. It is made before you add the summary, so rebuild it in step 3.

**Fetching the same video twice on the same day overwrites its note and deletes your summary.** On a different day it goes into that day's folder instead, and the old one stays untouched.

## 2. Write the summary

1. Open `<Title>\Transcript.md` and copy everything.
2. Open an AI chat (the free claude.ai chat works).
3. Paste the prompt below, then paste the transcript under it, and send.
4. Copy the answer and paste it under `## Notes` in `<Title>.md`. Save.

### Prompt to paste

```
Summarise this transcript as notes that replace watching the video.

- Start with the main point in one or two lines. No intro about what the video is.
- Follow the structure of the speaker's argument, not the order things were said. Use headings that match the speaker's own sections.
- Keep specific numbers and examples that support a point. Drop repeated examples that make the same point.
- Keep the speaker's own caveats and warnings.
- Say which ideas the speaker borrowed from others and which are their own.
- Add a "Left open" section for questions they raised but didn't answer.
- The captions are auto-generated, so names of people, books, games and tools may be garbled. Fix a name only if you are sure. Otherwise list it at the end under "Unclear names" with the garbled text quoted. Do not guess.
- Write in English, in markdown, with no tables.
- Never break a paragraph or list item across several lines. One paragraph = one line.
```

If the transcript header says `asr: no`, the captions were made by a person and names will be correct. You can drop the line about garbled names.

If the chat says the transcript is too long, split it in two. Send the first half with "Part 1 of 2, just read it, don't answer yet", then the second half with the prompt.

## 3. Rebuild the zip and import into Trilium

The zip from step 1 still has the empty Notes section. Rebuild it from the finished note (this fetches nothing):

```powershell
python .\get_transcript.py "transcripts\2026-12-05\<Title>.md" --format zip
```

Tip: type `transcripts\` and press Tab to complete the folder and file names.

Then in Trilium:

1. Right-click the note to import under, then choose **Import into note**.
2. Pick the zip.
3. Leave *Read contents of .zip archives* and *Import HTML, Markdown and TXT as text notes* ticked.

You get one note with the summary and the transcript as a child note under it.

## Other formats

```powershell
python .\get_transcript.py "<url>" --format docx     # Word file instead of zip
python .\get_transcript.py "<url>" --format both     # zip and Word
python .\get_transcript.py "transcripts\<date>\<Title>.md"               # finished note to Word
python .\get_transcript.py "transcripts\<date>\<Title>.md" --format both # finished note to zip and Word
```

Passing a `.md` note never fetches anything, so it is safe to run as often as you like. For a Word file with the summary in it, finish step 2 first.

## When something goes wrong

| Problem | Fix |
|---|---|
| `py` or `python` is not recognized | Python isn't installed, or PowerShell was open during the install. Do installation step 1, then open a new window |
| "running scripts is disabled" when activating | Installation step 3, then activate again |
| `ModuleNotFoundError` | The venv isn't active. Run `.\.venv\Scripts\Activate.ps1` and check for `(.venv)` |
| `.venv` folder missing, or copied from another PC | Delete `.venv` if it is there, then do installation step 4 |
| "no video id found" | The URL is wrong or wasn't quoted |
| Transcript errors or IP blocked | Run it from a normal home or office connection, not a VPN or cloud server. YouTube blocks most datacenter IPs |
| Errors after it worked before | YouTube changed something. Run `pip install -U -r requirements.txt` |
| No transcript available | The video has no captions at all. This script can't handle those |

Only the **fetch** step needs a PC with this installed. The summary step works in any AI chat, on any device.
