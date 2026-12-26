$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m PyInstaller --workpath build/gui --distpath dist/windows --specpath build --noconfirm --onefile --windowed --noupx --icon "$PSScriptRoot\doc.ico" --name DocInspecter --exclude-module IPython --exclude-module scipy --exclude-module setuptools --exclude-module PIL --exclude-module cryptography --exclude-module Crypto --exclude-module Cryptodome --exclude-module numpy --exclude-module matplotlib --exclude-module pandas --exclude-module pytest --log-level WARN app.py
if ($LASTEXITCODE) { throw 'Build failed' }
