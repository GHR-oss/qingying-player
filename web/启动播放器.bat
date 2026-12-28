@echo off
setlocal
set "HTML=%~dp0index.html"
if not exist "%HTML%" (
  echo [ERROR] index.html not found in this folder.
  pause
  exit /b 1
)
set "URL=file:///%HTML:\=/%"

set "APP="
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" set "APP=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not defined APP if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" set "APP=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if not defined APP if exist "%LocalAppData%\Microsoft\Edge\Application\msedge.exe" set "APP=%LocalAppData%\Microsoft\Edge\Application\msedge.exe"
if not defined APP if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "APP=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined APP if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "APP=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"

if defined APP (
  start "" "%APP%" --app="%URL%" --window-size=1120,760
  exit /b
)

start "" "%HTML%"
exit /b
