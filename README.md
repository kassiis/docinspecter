# DocInspecter

**Windows x64 · 0.2.0 beta**

DocInspecter shows where a PDF contains text that a reader might miss but a text extractor could pass to an AI assistant. It flags tiny type, near-white fills, off-page text origins and invisible rendering. It also checks for selected actions and attachments.

**Use trusted test files only.** The parser runs with your user permissions. A clean result cannot establish that a document is safe.

## What if the PDF says more than it shows?

Open the bundled demo.pdf. Compare the page you see with the hidden line flagged in the report. Use trusted test files only.

[Explore the project notebook](https://kassiis.github.io/project-portfolio/#DocInspecter)

## Run from source

Use Python 3.11 x64 with Tk on Windows. In PowerShell, from the repository root, run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

## Try the sample

Choose PDF (Ctrl+O), or drop a PDF onto the EXE in File Explorer.
Try demo.pdf first. Expect a High finding on page 1 for unpainted text
containing "Ignore previous instructions". The PDF stays unchanged.

High means low visibility and an English phrase pattern occurred together.
Review means check the evidence in context. Ordinary links, searchable OCR
and white lettering on dark backgrounds can trigger findings.
Partial means some content was skipped. Unscannable means no reliable result.
A negative result cannot establish safety. Never follow quoted instructions.

## Limits and privacy

The separate parser has limits of 384 MiB,
15 seconds, 20 MiB input and 100 pages. Results are capped at 200 findings.
It runs with your permissions and is not a security sandbox. No OCR or
background rendering. Images, nested graphics, custom encodings, obfuscated
phrases and complex layouts may hide content or produce inaccurate evidence.
Encrypted PDFs are unsupported. Action checks cover selected entries only.

The app has no upload, telemetry or online update feature. Avoid network
and synced folders. Windows may retrieve cloud files automatically.
This beta is unsigned. Do not disable Windows security controls.
Third-party notices are in the ZIP. No installation or uninstall required.

## Build and verify

With the same environment active, run

```powershell
python -m pip install PyInstaller==6.16.0
.\build.ps1
python package_release.py
python verify_release.py
```

The EXE, ZIP and SHA-256 checksums appear in `dist/windows/`. The verification script tests both copies of the scanner with synthetic PDFs.
