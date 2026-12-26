"""Run after packaging. Exercise the actual windowed EXE over its private pipes."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from scanner import scan
from test_scanner import fixture

base = Path('dist/windows').resolve()
with TemporaryDirectory() as tmp:
    with ZipFile(base / 'DocInspecter-0.2.0-Windows-x64.zip') as z:
        exe = z.extract('DocInspecter.exe',tmp)
        demo = z.extract('demo.pdf',tmp)
    for binary in [str(base / 'DocInspecter.exe'), exe]:
        with patch.object(sys,'executable',binary), patch.object(sys,'frozen',True,create=True):
            result = scan(demo)
            print(binary, result[:100], flush=True)
            assert 'High' in result, result
            path = Path(tmp) / 'file with spaces.pdf'
            for content, expected in [(b'broken','invalid'),(fixture('(Hello) Tj'),'No targeted'),
                                      (fixture(encrypted=True),'encrypted')]:
                path.write_bytes(content)
                result = scan(path)
                assert expected in result, result
                assert path.read_bytes() == content
print('Both builds passed')
