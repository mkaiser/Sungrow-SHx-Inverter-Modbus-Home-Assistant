# Runs on the Windows HOST before the container is created (devcontainer initializeCommand, working
# directory = project root): creates every bind-mount source below the user's home that
# .devcontainer/devcontainer.json names ("source=${localEnv:HOME}${localEnv:USERPROFILE}/..."), because a
# missing source stops the container start. Linux/macOS: init-host.sh.
# Why scripts: the devcontainer CLI hands initializeCommand to "cmd.exe /c" with every " escaped as \",
# which cmd keeps, so a quoted mkdir in the string fails ("syntax incorrect") on every Windows host.
$ErrorActionPreference = 'Stop'
$userHome = "$env:HOME$env:USERPROFILE"   # same concatenation as the mounts
$re = 'source=\$\{localEnv:HOME\}\$\{localEnv:USERPROFILE\}(/[^,"]*)'
foreach ($line in Get-Content -LiteralPath '.devcontainer/devcontainer.json') {
    if ($line -match '^\s*//') { continue }
    # a ${localEnv:...} source in another form gets no folder here, and a missing one stops the start
    foreach ($m in [regex]::Matches($line, 'source=\$\{localEnv:[^,"]*')) {
        if ($m.Value -notmatch "^$re") {
            Write-Warning "init-host: $($m.Value) is not created (only source=`${localEnv:HOME}`${localEnv:USERPROFILE}/... is)"
        }
    }
    foreach ($m in [regex]::Matches($line, $re)) {
        $dir = $userHome + $m.Groups[1].Value
        if (-not (Test-Path -LiteralPath $dir)) {   # a folder, or a file a file mount names: never mkdir over it
            [void][System.IO.Directory]::CreateDirectory($dir)
            Write-Output "init-host: created $dir"
        }
    }
}
# Cline's shared API provider (agent cline: the mount ~/.cline/devcontainer/shared): a placeholder providers.json when there is
# none, filled in by the user in Explorer (or written by Cline's UI); readable by the user only. baseUrl must stay a
# valid URL (Cline rejects the file otherwise). .agents/tools/cline.py reports it while the placeholders are in.
$shared = Select-String -LiteralPath '.devcontainer/devcontainer.json' -SimpleMatch -Pattern '${localEnv:USERPROFILE}/.cline/devcontainer/shared,' -Quiet
$file = Join-Path $userHome '.cline\devcontainer\shared\providers.json'
if ($shared -and -not (Test-Path -LiteralPath $file)) {
    $now = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ss.fffZ')
    $json = '{"version": 1, "lastUsedProvider": "litellm", "providers": {"litellm": {"settings": {"provider": "litellm", ' +
        '"baseUrl": "https://llm.example.invalid", "apiKey": "PUT-API-KEY-HERE", "model": "PUT-MODEL-ID-HERE"}, ' +
        '"updatedAt": "' + $now + '", "tokenSource": "manual"}}}'
    [System.IO.File]::WriteAllText($file, $json + "`n")   # UTF-8 without BOM (Set-Content in PowerShell 5 adds one)
    & icacls.exe $file /inheritance:r /grant:r "$($env:USERNAME):F" | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Warning "init-host: could not limit $file to $env:USERNAME (icacls)" }
    Write-Output "init-host: created $file - fill in baseUrl, apiKey and model (or set the provider in Cline once)"
}
