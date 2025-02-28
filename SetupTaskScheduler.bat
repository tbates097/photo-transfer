@echo off

REM --- Configuration ---
set "vbsFileName=StartCameraImport.vbs"
set "sourceVbsPath=\\aerofile\Files\USA\Engineering\10. Released Software\Systems Manufacturing Support\VBS Files\%vbsFileName%"
set "destinationVbsPath=%USERPROFILE%\%vbsFileName%"
set "taskName=CameraImportStartup"

REM --- Check if Source VBS file exists ---
if not exist "%sourceVbsPath%" (
    echo Error: Source VBS file not found at "%sourceVbsPath%"
    pause
    exit /b 1
)

REM --- Copy VBS file to User Profile ---
copy "%sourceVbsPath%" "%destinationVbsPath%"

if errorlevel 1 (
    echo Error: Failed to copy VBS file to "%destinationVbsPath%"
    pause
    exit /b 1
)

echo VBS file copied to "%destinationVbsPath%"

REM --- Install Python Libraries ---
pip install pystray pillow

if errorlevel 1 (
    echo Error: Failed to install Python libraries.
    pause
    exit /b 1
)

echo Python libraries installed successfully.

REM --- Schedule Task ---
schtasks /create /tn "%taskName%" /tr "wscript \"%destinationVbsPath%\"" /sc onstart /ru SYSTEM

if errorlevel 1 (
    echo Error: Failed to create scheduled task.
    pause
    exit /b 1
)

echo Scheduled task "%taskName%" created successfully.

REM --- Execute VBS file immediately ---
wscript "%destinationVbsPath%"

if errorlevel 1 (
    echo Error: Failed to execute VBS file immediately.
    pause
    exit /b 1
)

echo VBS file executed.
echo Script Complete.
pause
exit /b 0