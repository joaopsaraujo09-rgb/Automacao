Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
projectDir = fso.GetParentFolderName(WScript.ScriptFullName)
command = "powershell -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & projectDir & "\scripts\run_windows.ps1"""
shell.Run command, 0, False
