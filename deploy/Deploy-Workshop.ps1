#requires -Version 5.1
# Preview by default. Only -Deploy may submit a build.
[CmdletBinding()]
param(
    [ValidatePattern('^[a-z][a-z0-9-]{4,28}[a-z0-9]$')][string]$ProjectId,
    [ValidatePattern('^[a-z]+-[a-z]+[0-9]+$')][string]$Region = 'europe-west1',
    [ValidateRange(1,2147483647)][int]$SecretVersion = 1,
    [switch]$Deploy,
    [switch]$WithBankUI
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root 'src\bank_assistant'
$service = 'adk-bank-demo'
$files = @(
    '__init__.py', 'agent.py', 'callbacks.py', 'confirmation.py', 'memory.py',
    'plugins.py', 'schemas.py', 'services.py', 'tools.py', 'requirements.txt'
)
foreach ($name in $files) {
    $item = Get-Item -LiteralPath (Join-Path $source $name)
    if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Expected a regular file: $name"
    }
}
Write-Host "Source: bank_assistant ($($files.Count) files)"
Write-Host ($files -join ', ')
if ($WithBankUI) {
    $uiFiles = @('Dockerfile','server.py','web/index.html','web/style.css','web/app.js','web/card.svg')
    foreach ($file in $uiFiles) {
        $item = Get-Item -LiteralPath (Join-Path $PSScriptRoot $file)
        if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Expected a regular file: $file"
        }
    }
    Write-Host "Bank UI + ADK API: $($uiFiles -join ', ')"
} else { Write-Host 'ADK API only' }
Write-Host "Cloud Run: $service | $Region | IAM required | min=0 max=1"
Write-Host "Secret Manager: adk-bank-gemini version $SecretVersion"
if (-not $Deploy) {
    Write-Host 'PREVIEW ONLY. Nothing uploaded.'
    return
}
if (-not $ProjectId) { throw 'Specify an approved workshop ProjectId.' }

$beforePath = $env:PATH
$localSdk = Join-Path $root '.venv-tools\google-cloud-sdk\bin'
$adk = Join-Path $root '.venv\Scripts\adk.exe'
if (-not (Test-Path -LiteralPath $adk)) { $adk = (Get-Command adk.exe).Source }
$temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$name = 'adk-bank-' + [guid]::NewGuid().ToString('N')
$work = Join-Path $temp $name
$created = $false
try {
    if (Test-Path -LiteralPath (Join-Path $localSdk 'gcloud.cmd')) {
        $env:PATH = "$localSdk;$beforePath"
    }
    $gc = (Get-Command gcloud.cmd -CommandType Application).Source
    $account = "adk-bank-api@$ProjectId.iam.gserviceaccount.com"
    $builder = "projects/$ProjectId/serviceAccounts/adk-bank-build@$ProjectId.iam.gserviceaccount.com"
    $state = & $gc secrets versions describe $SecretVersion --secret=adk-bank-gemini --project=$ProjectId '--format=value(state)' --quiet
    if ($LASTEXITCODE -ne 0 -or $state -ne 'ENABLED') { throw 'Expected an enabled secret version.' }
    $found = @(& $gc run services list --region=$Region --project=$ProjectId '--format=value(metadata.name)' --quiet)
    if ($LASTEXITCODE -ne 0) { throw 'Cannot list Cloud Run services.' }
    if ($service -in $found) {
        $label = & $gc run services describe $service --region=$Region --project=$ProjectId '--format=value(metadata.labels.workshop)' --quiet
        if ($LASTEXITCODE -ne 0 -or $label -ne 'adk-bank') { throw 'Refusing to update a different service.' }
    }

    # ADK packages only this fresh directory. Never copy .env, .adk or eval data.
    $null = New-Item -ItemType Directory -Path $work
    $created = $true
    $agent = Join-Path $work 'bank_assistant'
    if ($WithBankUI) {
        $agent = Join-Path $work 'src\bank_assistant'
        $null = New-Item -ItemType Directory -Path (Join-Path $work 'deploy\web') -Force
        foreach ($file in $uiFiles) {
            $dest = if ($file -eq 'Dockerfile') { $work } else { Join-Path $work 'deploy' }
            Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination (Join-Path $dest $file)
        }
    }
    $null = New-Item -ItemType Directory -Path $agent -Force
    foreach ($file in $files) { Copy-Item -LiteralPath (Join-Path $source $file) -Destination $agent }
    $pin = @(Get-Content (Join-Path $root 'requirements-dev.txt') | Where-Object { $_ -match '^google-genai==[0-9.]+$' })
    if ($pin.Count -ne 1) { throw 'Expected one google-genai version pin.' }
    Add-Content -LiteralPath (Join-Path $agent 'requirements.txt') -Encoding Ascii -Value ([Environment]::NewLine + $pin[0])

    $cloudFlags = @(
        '--no-allow-unauthenticated', '--invoker-iam-check',
        "--build-service-account=$builder",
        "--service-account=$account", "--set-secrets=GOOGLE_API_KEY=adk-bank-gemini:$SecretVersion",
        '--labels=workshop=adk-bank', '--min=0', '--max=1', '--cpu-throttling',
        '--memory=1Gi', '--quiet'
    )
    if ($WithBankUI) {
        # The same private service, built from our FastAPI entry point instead of ADK's default.
        $arguments = @('run','deploy',$service,"--source=$work","--project=$ProjectId","--region=$Region",
            '--port=8080','--update-env-vars=GOOGLE_GENAI_USE_ENTERPRISE=0,GOOGLE_GENAI_USE_VERTEXAI=FALSE')
        & $gc @arguments @cloudFlags
    } else {
        $arguments = @(
            'deploy', 'cloud_run', "--project=$ProjectId", "--region=$Region",
            "--service_name=$service", '--python_version=3.12', '--adk_version=2.17.1',
            '--env=GOOGLE_GENAI_USE_ENTERPRISE=0', '--env=GOOGLE_GENAI_USE_VERTEXAI=FALSE',
            '--no_use_local_storage', ('--temp_folder=' + (Join-Path $work 'build')),
            $agent, '--'
        )
        & $adk @arguments @cloudFlags
    }
    if ($LASTEXITCODE -ne 0) { throw 'ADK deployment failed. Check Cloud Build logs.' }
    & (Join-Path $PSScriptRoot 'Test-BankApi.ps1') -ProjectId $ProjectId -Region $Region -SessionOnly -CheckUI:$WithBankUI
} finally {
    $env:PATH = $beforePath
    if ($created -and (Test-Path -LiteralPath $work)) {
        $actual = (Resolve-Path -LiteralPath $work).Path
        if ($actual -eq (Join-Path $temp $name) -and
            -not ((Get-Item -LiteralPath $actual).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            Remove-Item -LiteralPath $actual -Force -Recurse
        }
    }
}
