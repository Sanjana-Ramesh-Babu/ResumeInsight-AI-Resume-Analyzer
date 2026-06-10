# ResumeInsight launcher — uses venvapp (Python 3.9)
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Streamlit = Join-Path $ProjectRoot "venvapp\Scripts\streamlit.exe"
$AppDir = Join-Path $ProjectRoot "App"

if (-not (Test-Path $Streamlit)) {
    Write-Error "Streamlit not found. Set up venvapp first — see README.md"
    exit 1
}

Set-Location $AppDir
& $Streamlit run App.py
