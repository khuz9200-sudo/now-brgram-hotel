#SingleInstance Force
SetTitleMatchMode, 2
SetControlDelay, -1
SetWinDelay, 0
SetKeyDelay, -1

; Auto-press OK in SecureScan window
SetTimer, AutoOk, 200
return

AutoOk:
    ; Match SecureScan window title
    IfWinExist, SecureScan
    {
        WinActivate
        ; Try common button class names first
        ControlClick, Button2, SecureScan, , , NA
        ControlClick, Button1, SecureScan, , , NA
        ; Fallback: send Enter to accept default OK
        ControlSend, , {Enter}, SecureScan
    }
return
