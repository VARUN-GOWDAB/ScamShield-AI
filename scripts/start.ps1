# Start and supervise the local ScamShield API and Streamlit workstation.
param(
    [ValidateRange(1, 65535)][int]$ApiPort = 8000,
    [ValidateRange(1, 65535)][int]$FrontendPort = 8501,
    [ValidateRange(1, 120)][int]$StartupTimeoutSeconds = 30
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$ApiUrl = "http://127.0.0.1:$ApiPort"
$FrontendUrl = "http://127.0.0.1:$FrontendPort"

function Test-PortOpen([int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        return ($client.ConnectAsync("127.0.0.1", $Port).Wait(500) -and $client.Connected)
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

function Wait-ForStartup($Process, [string]$Url, [string]$Name, [string]$LogPath) {
    $ProgressPreference = "SilentlyContinue"
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    $components = ""
    while ($timer.Elapsed.TotalSeconds -lt $StartupTimeoutSeconds) {
        if ($Process.HasExited) {
            throw "$Name exited during startup. See $LogPath."
        }
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -eq 200 -and -not $Process.HasExited) {
                return
            }
        } catch {
            if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 503) {
                $components = " The API responded but was not ready."
                try {
                    $issues = ($_.ErrorDetails.Message | ConvertFrom-Json -ErrorAction Stop).issues
                    $names = $issues.PSObject.Properties.Name
                    if ($names) {
                        $components += " Check: $($names -join ', ')."
                    }
                } catch {
                    # The readiness response may not be available in older PowerShell.
                }
            }
        }
        Start-Sleep -Milliseconds 250
    }
    throw "$Name did not become ready within $StartupTimeoutSeconds seconds.$components See $LogPath."
}

function Start-LocalService([string]$PidFile, [string]$LogPath, [string[]]$Arguments) {
    # The virtualenv launcher may delegate to a separate Python interpreter on Windows.
    $entrypoint = "import os, runpy, sys; from pathlib import Path; Path(sys.argv[1]).write_text(str(os.getpid()), encoding='ascii'); module = sys.argv[2]; sys.argv = sys.argv[2:]; runpy.run_module(module, run_name='__main__', alter_sys=True)"
    $options = @("-c", ('"{0}"' -f $entrypoint), ('"{0}"' -f $PidFile)) + $Arguments
    Start-Process -FilePath $Python -ArgumentList $options -WorkingDirectory $Root `
        -WindowStyle Hidden -PassThru -RedirectStandardError "$LogPath.err.log" `
        -RedirectStandardOutput "$LogPath.out.log"
}

function Stop-LocalService($Launcher, [string]$PidFile) {
    if ($null -eq $Launcher -or $Launcher.HasExited) {
        return
    }
    if (Test-Path -LiteralPath $PidFile -PathType Leaf) {
        $workerId = 0
        if ([int]::TryParse((Get-Content -LiteralPath $PidFile -Raw), [ref]$workerId) -and $workerId -gt 0) {
            $worker = Get-Process -Id $workerId -ErrorAction SilentlyContinue
            if ($worker -and $worker.ProcessName -eq "python" -and $worker.StartTime -ge $Launcher.StartTime) {
                Stop-Process -InputObject $worker -ErrorAction SilentlyContinue
            }
        }
    }
    if (-not $Launcher.HasExited) {
        Stop-Process -InputObject $Launcher -ErrorAction SilentlyContinue
    }
}

if ($ApiPort -eq $FrontendPort) {
    throw "Choose different ports for the API and workstation."
}
foreach ($port in $ApiPort, $FrontendPort) {
    if (Test-PortOpen $port) {
        throw "Port $port is already in use. Choose another port or close the process you own."
    }
}
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "Project virtual environment missing. From the project root, run py -3 -m venv .venv, then install requirements.txt."
}

$api = $null
$frontend = $null
$apiPidFile = ""
$frontendPidFile = ""
$oldApiUrl = $env:SCAMSHIELD_API_URL
Push-Location -LiteralPath $Root
try {
    & $Python -c "import fastapi, uvicorn, streamlit, requests, openai, dotenv, pydantic, reportlab"
    if ($LASTEXITCODE -ne 0) {
        throw "Required packages could not be imported. Run .venv\Scripts\python.exe -m pip install -r requirements.txt."
    }

    $logDirectory = Join-Path ([System.IO.Path]::GetTempPath()) ("scamshield-start-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $logDirectory | Out-Null
    $apiPidFile = Join-Path $logDirectory "api.pid"
    $frontendPidFile = Join-Path $logDirectory "frontend.pid"
    $apiLog = Join-Path $logDirectory "api"
    $frontendLog = Join-Path $logDirectory "frontend"

    $api = Start-LocalService $apiPidFile $apiLog @(
        "uvicorn", "backend.app.main:app",
        "--host", "127.0.0.1", "--port", $ApiPort, "--no-access-log"
    )
    Wait-ForStartup $api "$ApiUrl/health/ready" "API" "$apiLog.err.log"

    $env:SCAMSHIELD_API_URL = $ApiUrl
    $frontend = Start-LocalService $frontendPidFile $frontendLog @(
        "streamlit", "run", "frontend/app.py",
        "--server.address", "127.0.0.1", "--server.port", $FrontendPort,
        "--server.headless", "true"
    )
    Wait-ForStartup $frontend "$FrontendUrl/_stcore/health" "Workstation" "$frontendLog.err.log"
    if ($api.HasExited) {
        throw "API exited while starting the workstation. See $apiLog.err.log."
    }

    Write-Host "API docs: $ApiUrl/docs (PID $($api.Id))"
    Write-Host "Workstation: $FrontendUrl (PID $($frontend.Id))"
    Write-Host "Logs: $logDirectory"
    Write-Host "Press Ctrl+C to stop both processes."
    while (-not $api.HasExited -and -not $frontend.HasExited) {
        Start-Sleep -Milliseconds 500
    }
    throw "An application process exited. See $logDirectory."
} finally {
    Stop-LocalService $frontend $frontendPidFile
    Stop-LocalService $api $apiPidFile
    $env:SCAMSHIELD_API_URL = $oldApiUrl
    Pop-Location
}
