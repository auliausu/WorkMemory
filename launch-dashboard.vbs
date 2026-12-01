Option Explicit

Dim shell, fso, projectDir, pythonw, url, request, ready, attempt, waitStep
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
projectDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonw = projectDir & "\.venv\Scripts\pythonw.exe"
url = "http://127.0.0.1:8765/"

If Not fso.FileExists(pythonw) Then
  MsgBox "WorkMemory belum terpasang. Jalankan install.bat di folder proyek terlebih dahulu.", vbExclamation, "WorkMemory AI"
  WScript.Quit 1
End If

ready = False
For attempt = 1 To 2
  Set request = CreateObject("WinHttp.WinHttpRequest.5.1")
  On Error Resume Next
  request.SetTimeouts 500, 500, 700, 700
  request.Open "GET", url & "api/health", False
  request.Send
  ready = (Err.Number = 0 And request.Status = 200)
  Err.Clear
  On Error GoTo 0
  If ready Then Exit For

  If attempt = 1 Then
    shell.CurrentDirectory = projectDir
    shell.Run Chr(34) & pythonw & Chr(34) & " -m workmemory.run", 0, False
  End If
  For waitStep = 1 To 30
    WScript.Sleep 500
    Set request = CreateObject("WinHttp.WinHttpRequest.5.1")
    On Error Resume Next
    request.SetTimeouts 500, 500, 700, 700
    request.Open "GET", url & "api/health", False
    request.Send
    ready = (Err.Number = 0 And request.Status = 200)
    Err.Clear
    On Error GoTo 0
    If ready Then Exit For
  Next
  If ready Then Exit For
Next

If ready Then
  shell.Run url, 1, False
Else
  MsgBox "WorkMemory tidak berhasil dijalankan. Coba jalankan start.bat dari folder proyek.", vbExclamation, "WorkMemory AI"
  WScript.Quit 1
End If
