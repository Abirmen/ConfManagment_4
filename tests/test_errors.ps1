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
    "tests/err_undef_const.cfg",
    "tests/err_bad_name.cfg",
    "tests/err_bad_number.cfg",
    "tests/err_no_semicolon.cfg",
    "tests/err_unclosed_comment.cfg",
    "tests/err_array_syntax.cfg",
    "tests/err_dict_syntax.cfg",
    "tests/err_postfix_stack.cfg"
)

$failed = 0
foreach ($cfg in $cases) {
    Write-Host "--- Ожидается ошибка: $cfg ---"
    $errFile = [System.IO.Path]::GetTempFileName()
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $lines = @(Get-Content -Raw -Encoding UTF8 $cfg | & $python src/main.py 2> $errFile)
    $code = $LASTEXITCODE
    $ErrorActionPreference = $previous
    $stderrText = Get-Content -Raw -Encoding UTF8 $errFile
    Remove-Item $errFile -Force
    $text = $lines -join "`n"

    if ($code -eq 0) {
        Write-Host "ОШИБКА: ожидался ненулевой код возврата"
        $failed++
        continue
    }
    if ([string]::IsNullOrWhiteSpace($stderrText)) {
        Write-Host "ОШИБКА: пустая диагностика в stderr"
        $failed++
        continue
    }
    if (-not $stderrText.Contains("Строка")) {
        Write-Host "ОШИБКА: в диагностике нет номера строки"
        $failed++
        continue
    }
    if (-not [string]::IsNullOrWhiteSpace($text)) {
        Write-Host "ОШИБКА: при ошибке в stdout попал текст"
        $failed++
        continue
    }
    $headline = ($stderrText -split "`r?`n")[0].Trim()
    $headline = $headline -replace '^(python|python\.exe)\s*:\s*', ''
    Write-Host "OK: код $code, диагностика: $headline"
}

if ($failed -gt 0) {
    Write-Host "Провалено проверок: $failed"
    exit 1
}
Write-Host "Все тесты диагностики пройдены."
exit 0
