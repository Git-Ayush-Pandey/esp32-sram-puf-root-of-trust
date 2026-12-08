<#
.SYNOPSIS
    Captures ESP32 serial output to a timestamped log file. Run in an
    elevated (Administrator) PowerShell window.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\capture_serial.ps1 -Port COM3 -DurationSeconds 20 -ResetFirst
#>

param(
    [string]$Port = "COM3",
    [int]$BaudRate = 115200,
    [int]$DurationSeconds = 15,
    [switch]$ResetFirst
)

$logDir = Join-Path $PSScriptRoot "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logFile = Join-Path $logDir "capture_$timestamp.txt"

Write-Host "========================================"
Write-Host "ESP32 SERIAL CAPTURE"
Write-Host "========================================"
Write-Host "Port           : $Port"
Write-Host "Baud           : $BaudRate"
Write-Host "Duration       : $DurationSeconds s"
Write-Host "Reset on start : $($ResetFirst.IsPresent)"
Write-Host "Log file       : $logFile"
Write-Host "----------------------------------------"

$sp = New-Object System.IO.Ports.SerialPort $Port, $BaudRate, ([System.IO.Ports.Parity]::None), 8, ([System.IO.Ports.StopBits]::One)
$sp.ReadTimeout = 500
$sp.NewLine = "`n"

try {
    $sp.Open()
} catch {
    Write-Host "FAILED to open $Port : $($_.Exception.Message)"
    exit 1
}

if ($ResetFirst) {
    # Toggle DTR/RTS the same way esptool/Arduino IDE does to trigger EN/RESET
    $sp.DtrEnable = $false
    $sp.RtsEnable = $true
    Start-Sleep -Milliseconds 150
    $sp.RtsEnable = $false
    Start-Sleep -Milliseconds 150
}

$writer = New-Object System.IO.StreamWriter($logFile, $false)
$sw = New-Object System.Diagnostics.Stopwatch
$sw.Start()

while ($sw.Elapsed.TotalSeconds -lt $DurationSeconds) {
    try {
        $line = $sp.ReadLine()
        Write-Host $line
        $writer.WriteLine($line)
    } catch [System.TimeoutException] {
        continue
    } catch {
        # ignore transient read errors (e.g. brief disconnect during a board reset)
        continue
    }
}

$writer.Flush()
$writer.Close()
$sp.Close()

Write-Host "----------------------------------------"
Write-Host "Capture complete: $logFile"