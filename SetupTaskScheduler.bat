@echo off

REM --- Configuration ---
set "vbsFileName=StartCameraImport.vbs"
set "sourceVbsPath=\\aerofile\Files\USA\Engineering\10. Released Software\Systems Manufacturing Support\VBS Files\%vbsFileName%"
set "destinationVbsPath=%USERPROFILE%\%vbsFileName%"
set "taskName=CameraImportStartup"
set "pythonScriptPath=\\aerofile\Files\USA\Engineering\10. Released Software\Systems Manufacturing Support\Photo Transfer\CameraAutoImport.py"
set "localAppDataPath=%LOCALAPPDATA%\CameraImport"
set "condaPath=C:\ProgramData\Miniconda3"

REM --- Create Local App Directory ---
mkdir "%localAppDataPath%" 2>nul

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

REM --- Activate Conda Environment ---
call "%condaPath%\Scripts\activate.bat"
call conda activate production-2.0

if errorlevel 1 (
    echo Error: Failed to activate conda environment.
    pause
    exit /b 1
)

echo Conda environment activated.

REM --- Install Python Libraries ---
pip uninstall pystray
pip install pystray==0.19.4
pip install pywin32 pillow wmi

REM Wait a moment to ensure installations complete
timeout /t 3

if errorlevel 1 (
    echo Error: Failed to install Python libraries.
    pause
    exit /b 1
)

echo Python libraries installed successfully.

REM --- Create a more robust startup batch file ---
set "startupBatch=%localAppDataPath%\start_camera_import.bat"
(
    echo @echo off
    echo echo Starting Camera Import Script...
    echo REM Initialize Conda
    echo set "PATH=C:\ProgramData\Miniconda3\Scripts;C:\ProgramData\Miniconda3;%%PATH%%"
    echo echo Initializing conda environment...
    echo call "C:\ProgramData\Miniconda3\Scripts\activate.bat"
    echo call "C:\ProgramData\Miniconda3\Scripts\activate.bat" production-2.0
    
    echo REM Wait for network to be fully available
    echo echo Checking network paths...
    echo set eng_path=\\aerofile\Files\USA\Engineering
    echo set ord_path=\\aerofile\Files\USA\Order Information
    
    echo echo Testing Engineering path...
    echo if not exist "%%eng_path%%" ^(
    echo     echo ERROR: Cannot access Engineering path
    echo     echo Path: %%eng_path%%
    echo     dir "%%eng_path%%" 2^>^&1
    echo     pause
    echo     exit /b 1
    echo ^)
    echo echo Engineering path OK
    
    echo echo Testing Orders path...
    echo if not exist "%%ord_path%%" ^(
    echo     echo ERROR: Cannot access Orders path
    echo     echo Path: %%ord_path%%
    echo     dir "%%ord_path%%" 2^>^&1
    echo     pause
    echo     exit /b 1
    echo ^)
    echo echo Orders path OK
    
    echo echo Both network paths are accessible
    
    echo REM Clear any existing drive mappings
    echo echo Clearing existing drive mappings...
    echo net use O: /delete /y 2^>nul
    echo net use K: /delete /y 2^>nul
    echo timeout /t 2 ^>nul
    
    echo REM Map O: drive first
    echo echo Mapping O: drive...
    echo net use O: "%%ord_path%%" /persistent:yes
    echo if errorlevel 1 ^(
    echo     echo Failed to map O: drive
    echo     echo Checking current mappings:
    echo     net use
    echo     echo.
    echo     echo Checking path accessibility:
    echo     dir "%%ord_path%%"
    echo     pause
    echo     exit /b 1
    echo ^)
    echo echo O: drive mapped successfully
    
    echo REM Map K: drive
    echo echo Mapping K: drive...
    echo net use K: "%%eng_path%%" /persistent:yes
    echo if errorlevel 1 ^(
    echo     echo Failed to map K: drive
    echo     echo Checking current mappings:
    echo     net use
    echo     echo.
    echo     echo Checking path accessibility:
    echo     dir "%%eng_path%%"
    echo     pause
    echo     exit /b 1
    echo ^)
    echo echo K: drive mapped successfully
    
    echo REM Verify both drives are accessible
    echo echo Verifying drive access...
    echo dir "O:\" ^>nul
    echo if errorlevel 1 ^(
    echo     echo Error: O: drive not accessible
    echo     echo Current drive mappings:
    echo     net use
    echo     pause
    echo     exit /b 1
    echo ^)
    echo dir "K:\10. Released Software" ^>nul
    echo if errorlevel 1 ^(
    echo     echo Error: K: drive not accessible
    echo     echo Current drive mappings:
    echo     net use
    echo     pause
    echo     exit /b 1
    echo ^)
    
    echo REM Change to script directory
    echo echo Changing to script directory...
    echo cd /d "K:\10. Released Software\Systems Manufacturing Support\Photo Transfer"
    echo if errorlevel 1 ^(
    echo     echo Failed to change directory
    echo     pause
    echo     exit /b 1
    echo ^)
    
    echo echo Starting Python script...
    echo echo Camera monitoring is now active. This window will close in 5 seconds...
    echo timeout /t 5 ^>nul
    echo call "C:\ProgramData\Miniconda3\Scripts\activate.bat" production-2.0
    echo start /min /b "" "C:\ProgramData\Miniconda3\envs\production-2.0\pythonw.exe" "K:\10. Released Software\Systems Manufacturing Support\Photo Transfer\CameraAutoImport.py"
    echo exit
) > "%startupBatch%"

REM --- Delete existing task if it exists ---
schtasks /delete /tn "%taskName%" /f 2>nul

REM --- Create a more robust scheduled task ---
schtasks /create /tn "%taskName%" /tr "\"%startupBatch%\"" /sc onlogon /delay 0003:00 /rl highest /ru "%USERNAME%" /it

if errorlevel 1 (
    echo Error: Failed to create scheduled task.
    pause
    exit /b 1
)

echo Scheduled task "%taskName%" created successfully.

REM --- Also add to startup folder for redundancy ---
set "startupFolder=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "startupLink=%startupFolder%\CameraImport.bat"

echo @echo off > "%startupLink%"
echo start /min cmd /c "%startupBatch%" >> "%startupLink%"

echo Added startup file to: %startupLink%

REM --- Execute batch file immediately ---
start "" "%startupBatch%"

if errorlevel 1 (
    echo Error: Failed to execute startup batch file immediately.
    pause
    exit /b 1
)

echo Startup batch file executed.
echo Script Complete.
pause
exit /b 0