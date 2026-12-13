# No workspace writes. Use an absolute executable path to avoid shell aliases.
$ErrorActionPreference = 'Stop'
foreach ($name in 'python.exe', 'python3.exe', 'py.exe') {
    $candidate = Get-Command -Name $name -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if (-not $candidate -or $candidate.Source -like '*\Microsoft\WindowsApps\*') { continue }
    $exe = $candidate.Source
    $prefix = @()
    if ($name -eq 'py.exe') { $prefix = @('-3') }
    $result = & $exe @prefix -I -B -X utf8 -c 'import sys,json;sys.exit(1) if sys.version_info < (3,10) else print(json.dumps([sys.executable,sys.version.split()[0]]))' 2>$null
    if ($LASTEXITCODE -eq 0) {
        $info = ConvertFrom-Json -InputObject $result
        @{status='ok'; executable=$info[0]; version=$info[1]} | ConvertTo-Json -Compress
        exit 0
    }
}
Write-Output '{"status":"error","code":"PYTHON_UNAVAILABLE","fix":"Install Python 3.10+ or expose it on PATH. Local extensions and reviews are unavailable."}'
exit 1
