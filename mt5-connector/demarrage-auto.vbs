' Lance le connecteur TradeLog en arrière-plan, sans fenêtre (utilisé au démarrage de Windows).
Set fso = CreateObject("Scripting.FileSystemObject")
dossier = fso.GetParentFolderName(WScript.ScriptFullName)
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = dossier
sh.Run "powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File """ & dossier & "\mise-a-jour.ps1""", 0, True
sh.Run "pyw """ & dossier & "\connector.py"" --no-browser", 0, False
