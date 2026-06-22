Quick run helpers

PowerShell (preferred):
- Open PowerShell, navigate to the folder containing `ACCOUNT MANAGER.py` and run:

  ```powershell
  ./run_mita.ps1
  ```

- If PowerShell blocks the script, enable temporary execution for this session first:

  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
  ./run_mita.ps1
  ```

Windows CMD fallback:

  ```cmd
  run_mita.bat
  ```

What these do:
- `run_mita.ps1` tries to find and activate your venv at
  `%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.14.5-windows-x86_64-none` or a local `venv`/`env`, then runs the app.
- `run_mita.bat` attempts the same via direct python.exe lookup and falls back to system `python`.
