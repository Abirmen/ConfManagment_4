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
    "tests/comments_numbers_strings.cfg",
    "tests/arrays_dicts_nested.cfg",
    "tests/constants_postfix.cfg"
)

Write-Host "=== 1. Конструкции языка: комментарии, числа, строки ==="
Write-Host "=== 2. Конструкции языка: массивы и словари ==="
Write-Host "=== 3. Конструкции языка: константы и постфикс ==="

$failed = 0
foreach ($cfg in $cases) {
    Write-Host "--- $cfg ---"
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
    if (-not [string]::IsNullOrWhiteSpace($stderrText)) {
        Write-Host "ОШИБКА: диагностика в stderr при успешном разборе"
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
    Write-Host "OK: корректный XML, корень config, верхних элементов: $count"
}

if ($failed -gt 0) {
    Write-Host "Провалено проверок: $failed"
    exit 1
}
Write-Host "Все конструкционные тесты пройдены."
exit 0
