param(
    [Parameter(Mandatory=$true)]
    [string]$Port,

    [int]$Count = 1000,

    [int]$BatchSize = 50,

    [double]$BatchRest = 120.0
)

$ErrorActionPreference = "Continue"

Write-Host ""
Write-Host "======================================================================"
Write-Host " ESP32 SRAM-PUF ACQUISITION WATCHER"
Write-Host "======================================================================"
Write-Host " Port          : $Port"
Write-Host " Target count  : $Count"
Write-Host " Batch size    : $BatchSize"
Write-Host " Batch rest    : $BatchRest s"
Write-Host "======================================================================"
Write-Host ""

# ----------------------------------------------------------------------
# Use a UNIQUE temporary log file for each COM port.
# This allows COM3, COM4, COM5 and COM6 to run simultaneously.
# ----------------------------------------------------------------------

$logFile = Join-Path $env:TEMP "esp32_puf_acquisition_watch_$Port.log"

if (Test-Path $logFile) {
    Remove-Item $logFile -Force -ErrorAction SilentlyContinue
}

Write-Host "Log file       : $logFile"
Write-Host ""
Write-Host "Starting acquisition..."
Write-Host ""

# ----------------------------------------------------------------------
# Start acquisition and capture stdout/stderr.
# ----------------------------------------------------------------------

& python -m acquisition.acquire_deep_sleep `
    --port $Port `
    --count $Count `
    --batch-size $BatchSize `
    --batch-rest $BatchRest `
    2>&1 | Tee-Object -FilePath $logFile

$exitCode = $LASTEXITCODE

Write-Host ""
Write-Host "======================================================================"

# ======================================================================
# SUCCESS
# ======================================================================

if ($exitCode -eq 0) {

    [console]::beep(1000, 500)
    Start-Sleep -Milliseconds 150
    [console]::beep(1200, 500)

    Write-Host ""
    Write-Host "[SUCCESS] ESP32 PUF acquisition completed successfully."
    Write-Host "Port          : $Port"
    Write-Host "Target readings: $Count"
    Write-Host ""
    Write-Host "======================================================================"
}
else {

    # ==================================================================
    # FAILURE
    # ==================================================================

    # Loud three-tone failure alarm.
    [console]::beep(400, 700)
    Start-Sleep -Milliseconds 200
    [console]::beep(300, 700)
    Start-Sleep -Milliseconds 200
    [console]::beep(250, 1000)

    # --------------------------------------------------------------
    # Determine likely error type.
    # --------------------------------------------------------------

    $errorReason = "Acquisition process failed."

    if (Test-Path $logFile) {

        if (Select-String -Path $logFile -Pattern "CRC mismatch" -Quiet) {
            $errorReason = "CRC mismatch detected during SRAM readout."
        }
        elseif (Select-String -Path $logFile -Pattern "PermissionError" -Quiet) {
            $errorReason = "Permission error while saving acquisition data."
        }
        elseif (Select-String -Path $logFile -Pattern "Traceback" -Quiet) {
            $errorReason = "Python exception / traceback detected."
        }
        elseif (Select-String -Path $logFile -Pattern "\[FAIL\]" -Quiet) {
            $errorReason = "Acquisition reported [FAIL]."
        }
    }

    Write-Host ""
    Write-Host "[ERROR] ESP32 PUF acquisition stopped."
    Write-Host "Port      : $Port"
    Write-Host "Reason    : $errorReason"
    Write-Host "Exit code : $exitCode"
    Write-Host ""
    Write-Host "IMPORTANT:"
    Write-Host "  The acquisition was NOT automatically restarted."
    Write-Host "  Inspect the error above before restarting."
    Write-Host ""
    Write-Host "Log file:"
    Write-Host "  $logFile"
    Write-Host ""
    Write-Host "======================================================================"

    # --------------------------------------------------------------
    # Windows Toast Notification using BurntToast.
    # --------------------------------------------------------------

    if (Get-Module -ListAvailable -Name BurntToast) {

        Import-Module BurntToast

        New-BurntToastNotification `
            -Text "ESP32 SRAM-PUF ERROR - $Port",
                   "$errorReason Check the $Port terminal before restarting." `
            -Sound "Alarm2"
    }
    else {

        # ----------------------------------------------------------
        # Fallback Windows MessageBox.
        # ----------------------------------------------------------

        Add-Type -AssemblyName PresentationFramework

        [System.Windows.MessageBox]::Show(
            "ESP32 SRAM-PUF acquisition stopped.`n`n" +
            "Port: $Port`n" +
            "Reason: $errorReason`n`n" +
            "Check the $Port VS Code terminal before restarting.",
            "ESP32 PUF ACQUISITION ERROR - $Port",
            "OK",
            "Error"
        ) | Out-Null
    }

    exit $exitCode
}