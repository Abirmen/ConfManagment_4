$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
$env:PYTHONIOENCODING = "utf-8"

Set-Location (Split-Path -Parent $PSScriptRoot)

$python = "python"
if (Test-Path ".\.venv\Scripts\python.exe") {
    $python = ".\.venv\Scripts\python.exe"
}

$cases = @(
    "tests/game_config.cfg",
    "tests/sensor_network.cfg",
    "tests/web_service.cfg"
)

$titles = @(
    "Пример 1: конфигурация игрового уровня",
    "Пример 2: сеть промышленных датчиков",
    "Пример 3: конфигурация веб-сервиса"
)

$failed = 0
for ($i = 0; $i -lt $cases.Count; $i++) {
    $cfg = $cases[$i]
    Write-Host "=== $($titles[$i]) ($cfg) ==="
    $errFile = [System.IO.Path]::GetTempFileName()
    $lines = @(Get-Content -Raw -Encoding UTF8 $cfg | & $python src/main.py 2> $errFile)
    $code = $LASTEXITCODE
    $stderrText = Get-Content -Raw -Encoding UTF8 $errFile
    Remove-Item $errFile -Force
    $text = $lines -join "`n"

    if ($code -ne 0) {
        Write-Host "ОШИБКА: код возврата $code, ожидался 0"
        Write-Host $stderrText
        $failed++
        continue
    }
    try {
        $document = [xml]$text
    } catch {
        Write-Host "ОШИБКА: результат не является корректным XML"
        $failed++
        continue
    }
    if ($document.DocumentElement.Name -ne "config") {
        Write-Host "ОШИБКА: корневой элемент не config"
        $failed++
        continue
    }
    $count = $document.DocumentElement.ChildNodes.Count
    if ($count -lt 1) {
        Write-Host "ОШИБКА: пустой корневой элемент"
        $failed++
        continue
    }
    Write-Host "OK: корректный XML, верхних элементов: $count"
}

if ($failed -gt 0) {
    Write-Host "Провалено проверок: $failed"
    exit 1
}
Write-Host "Все предметные примеры транслированы успешно."
exit 0
