param()
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot/..
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --clean --windowed --name Babel --paths src --add-data 'src/babel/schema.sql:babel' --distpath dist --workpath build src/run_babel.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
