$ErrorActionPreference = "Stop"
$script = Join-Path $PSScriptRoot "hx.py"
python $script @args
exit $LASTEXITCODE
