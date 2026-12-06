$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$python = Join-Path $root '.venv\Scripts\python.exe'
$demoDb = Join-Path $root 'data\demo_memorymesh.db'
if (-not (Test-Path $demoDb)) { & $python scripts\seed_demo.py }
$env:DATABASE_URL = 'sqlite:///' + ($demoDb -replace '\\','/')
$env:LOCAL_REVIEW_TOKEN = 'memorymesh-local-demo-review'
Start-Process -FilePath $python -WorkingDirectory $root -ArgumentList '-m','uvicorn','app.main:app','--app-dir','backend','--host','127.0.0.1','--port','8000'
Start-Process -FilePath 'npm.cmd' -WorkingDirectory (Join-Path $root 'frontend') -ArgumentList 'run','dev','--','--host','127.0.0.1','--port','5173'
Write-Host 'MemoryMesh backend: http://127.0.0.1:8000/docs'
Write-Host 'MemoryMesh frontend: http://localhost:5173'
Write-Host 'Local review token: configured in this process only (memorymesh-local-demo-review)'
