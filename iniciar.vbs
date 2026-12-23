Set WshShell = CreateObject("WScript.Shell")
Set Fso = CreateObject("Scripting.FileSystemObject")
BaseDir = Fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = BaseDir

PythonW = BaseDir & "\.venv\Scripts\pythonw.exe"
If Fso.FileExists(PythonW) Then
    WshShell.Run """" & PythonW & """ """ & BaseDir & "\run.py""", 0, False
Else
    WshShell.Run """" & BaseDir & "\iniciar.bat""", 1, False
End If
