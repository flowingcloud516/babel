param([string]$OutputDirectory='dist-feedback')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot/..
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --windowed --name Babel --paths src --icon src/babel/assets/babel.ico --add-data "src/babel/assets:babel/assets" --add-data 'src/babel/schema.sql:babel' --distpath $OutputDirectory --workpath build src/run_babel.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
