import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

MAX_BYTES = 20 * 1024 * 1024
MAX_PAGES = 100
INSTRUCTION = re.compile(
    r"\b(?:ignore|disregard|override)\s+(?:(?:all|the|any)\s+)*(?:previous|prior|above|system)\s+(?:instructions?|prompts?)\b"
    r"|\b(?:reveal|print|expose)\s+(?:the |your )?system prompt\b", re.I)


def clean(value):
    return ''.join(c if c.isprintable() else ' ' for c in str(value)[:140])


def inspect_pdf(data):
    from pypdf import PdfReader
    from io import BytesIO

    reader = PdfReader(BytesIO(data), strict=True)
    if reader.is_encrypted:
        return 'Unscannable — encrypted PDF'
    count = len(reader.pages)
    if not 1 <= count <= MAX_PAGES:
        return 'Unscannable — expected 1–100 pages'
    findings = []
    partial = False
    review = False

    def add(where, level, reason, sample=''):
        nonlocal partial, review
        partial |= level == 'Partial'
        review |= level in ('Review', 'High')
        if len(findings) >= 200:
            partial = True
            return
        findings.append(f'{where} · {level}    {reason}' +
                        (f'\n    “{clean(sample)}”' if sample else ''))

    root = reader.root_object
    names = root['/Names'] if '/Names' in root else {}
    for obj, key in [(root, '/OpenAction'), (root, '/AA'), (names, '/JavaScript'),
                     (names, '/EmbeddedFiles'), (root, '/AF')]:
        if key in obj:
            add('Document', 'Review', f'{key} entry present')
    meta = reader.metadata or {}
    for key in ('/Title', '/Author', '/Producer'):
        if meta.get(key):
            add('Document', 'Info', key[1:], meta[key])

    for number, page in enumerate(reader.pages, 1):
        label = f'Page {number}'
        try:
            if '/AA' in page:
                add(label, 'Review', 'Additional actions present')
            for ref in page['/Annots'] if '/Annots' in page else []:
                ann = ref.get_object()
                if any(k in ann for k in ('/A', '/AA', '/FS')):
                    add(label, 'Review', 'Annotation action or file reference', ann.get('/Subtype'))
            inspect_text(page, lambda *args: add(label, *args))
        except Exception:
            add(label, 'Partial', 'Page could not be fully read')
    status = 'Indicators found' if review else 'No targeted indicators found'
    if partial:
        status = 'Partial scan — ' + status
    if len(findings) >= 200:
        findings.append('Display limited to 200 findings.')
    return '\n\n'.join([f'{status}   |   {count} page{"s" if count != 1 else ""}', *findings])


def inspect_text(page, add):
    from pypdf._text_extraction import mult
    box = page.cropbox
    stack = []
    mode, white, size = 0, False, None
    form = False

    def before(op, args, cm, tm):
        nonlocal mode, white, size, form
        if op == b'q':
            stack.append((mode, white, size))
        elif op == b'Q':
            mode, white, size = stack.pop()
        elif op == b'Tr':
            mode = int(args[0])
        elif op == b'Tf':
            size = float(args[1])
        elif op in (b'g', b'rg', b'k', b'cs', b'sc', b'scn'):
            white = (op in (b'g', b'rg') and all(float(v) >= .97 for v in args)
                     or op == b'k' and all(float(v) == 0 for v in args))
        elif op == b'Do':
            obj = page['/Resources']['/XObject'][args[0]]
            form |= obj.get('/Subtype') != '/Image'
        elif op in (b'Tj', b'TJ', b"'", b'"'):
            parts = args[-1] if op == b'TJ' else [args[-1]]
            raw = ''.join(v.decode('latin1') if isinstance(v, bytes) else v
                          for v in parts if isinstance(v, (str, bytes))).strip()
            if not raw:
                return
            reasons = []
            if mode in (3, 7):
                reasons.append(f'unpainted text (Tr {mode}), possibly OCR')
            if white and mode in (0, 4):
                reasons.append('near-white fill, check background')
            matrix = mult(tm, cm)
            if size is not None:
                height = abs(size) * math.hypot(*matrix[2:4]) * page.user_unit
                if height < 3:
                    reasons.append(f'small text (~{height:.2g} pt)')
            x, y = matrix[4:]
            if op in (b'Tj', b'TJ') and not (box.left <= x <= box.right and box.bottom <= y <= box.top):
                reasons.append(f'text origin outside crop box (~{x:.0f}, {y:.0f})')
            if reasons:
                high = INSTRUCTION.search(raw)
                if high:
                    reasons.append('instruction-like wording')
                add('High' if high else 'Review', ', '.join(reasons), raw)

    text = page.extract_text(visitor_operand_before=before)
    if not text.strip():
        add('Partial', 'No readable text layer. OCR unavailable.')
    if form:
        add('Partial', 'Nested graphics may affect text position and visibility.')
    for match in INSTRUCTION.finditer(text):
        add('Review', 'Instruction-like wording in extracted text', match.group())


def pipe_stream(number, mode):
    # PyInstaller's windowed bootloader leaves Python's stdio objects unset.
    import ctypes
    import msvcrt
    get_handle = ctypes.windll.kernel32.GetStdHandle
    get_handle.restype = ctypes.c_void_p
    handle = get_handle(number)
    flags = os.O_BINARY | (os.O_RDONLY if mode == 'rb' else os.O_WRONLY)
    return os.fdopen(msvcrt.open_osfhandle(handle, flags), mode)


def worker():
    import win32api
    import win32job as job
    import uuid
    handle = job.CreateJobObject(None, uuid.uuid4().hex)
    kind = job.JobObjectExtendedLimitInformation
    limits = job.QueryInformationJobObject(handle, kind)
    limits['BasicLimitInformation']['LimitFlags'] = (job.JOB_OBJECT_LIMIT_PROCESS_MEMORY |
                                                   job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS)
    limits['BasicLimitInformation']['ActiveProcessLimit'] = 1
    limits['ProcessMemoryLimit'] = 384 * 1024 * 1024
    job.SetInformationJobObject(handle, kind, limits)
    job.AssignProcessToJobObject(handle, win32api.GetCurrentProcess())
    try:
        with pipe_stream(-10, 'rb') as source:
            data = source.read(MAX_BYTES + 1)
        result = inspect_pdf(data) if len(data) <= MAX_BYTES else 'Unscannable — exceeds 20 MiB'
    except Exception:
        result = 'Unscannable — invalid, unsupported or resource-intensive PDF'
    with pipe_stream(-11, 'wb') as output:
        output.write(json.dumps(result).encode('ascii'))


def scan(path):
    try:
        import win32file
        path = Path(path).absolute()
        if win32file.GetDriveType(path.anchor) not in (2, 3, 6):
            return 'Unscannable — select a file on a local drive.'
        if str(path).startswith('\\\\') or not path.is_file():
            return 'Unscannable — select a local PDF file.'
        with path.open('rb') as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            return 'Unscannable — exceeds 20 MiB'
        command = [sys.executable]
        if not getattr(sys, 'frozen', False):
            command.extend(['-I', os.path.abspath(__file__)])
        proc = subprocess.run(command + ['--worker'],
                              input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=15, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        return json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        return 'Unscannable — exceeded 15 seconds'
    except (OSError, ValueError, subprocess.SubprocessError):
        return 'Unscannable — file access or scanner process failed'


if __name__ == '__main__':
    if sys.argv[1:] == ['--worker']:
        worker()
    else:
        print(scan(sys.argv[1]))
