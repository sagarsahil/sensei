# Start Sensei on Windows (PowerShell). Requires Python 3 on PATH.
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
  Write-Error "Python 3 is required. Install from https://www.python.org/downloads/ and retry."
}
& $py.Source sensei.py @args
