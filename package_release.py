from pathlib import Path
from importlib.metadata import distribution
import sys
import zipfile
import hashlib

base = Path('dist/windows')
exe = base / 'DocInspecter.exe'
archive = base / 'DocInspecter-0.2.0-Windows-x64.zip'
prefix = Path(sys.base_prefix)
licenses = [prefix/'LICENSE.txt',prefix/'tcl/tk8.6/license.terms']
for package, suffix in [('pypdf','/licenses/LICENSE'), ('pywin32','/licenses/win32/License.txt'),
                        ('pyinstaller','/licenses/COPYING.txt')]:
    dist = distribution(package)
    licenses.append(next(f.locate() for f in dist.files if str(f).endswith(suffix)))
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(exe,exe.name)
    z.write('demo.pdf')
    z.write('README.md','Read me.txt')
    for label, file in zip(['Python','Tcl-Tk','pypdf','pywin32','PyInstaller'],licenses):
        z.write(file, 'Notices/'+label+'.txt')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and z.read(exe.name) == exe.read_bytes()
(base/'SHA256SUMS.txt').write_text(''.join(
    hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in (exe,archive)), encoding='ascii')
