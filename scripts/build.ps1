param([string]$OutputDirectory='dist-feedback', [switch]$SingleFile)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot/..
$appName = 'Babel'
$bundleMode = '--onedir'
if ($SingleFile) {
    $version = & .venv/Scripts/python.exe -c "import tomllib; print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])"
    if ($LASTEXITCODE -ne 0 -or $version -notmatch '^[0-9]+[.][0-9]+[.][0-9]+$') { throw 'Invalid version' }
    $appName = "Babel-v$version-windows-x64"
    $bundleMode = '--onefile'
}
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --windowed $bundleMode --name $appName --paths src --icon src/babel/assets/babel.ico --add-data "src/babel/assets:babel/assets" --add-data 'src/babel/schema.sql:babel' --distpath $OutputDirectory --workpath build src/run_babel.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
