& "$PSScriptRoot\..\.venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir "$PSScriptRoot\..\backend" --host 127.0.0.1 --port 8000 --reload
