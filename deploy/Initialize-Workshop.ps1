#requires -Version 5.1
# Creates no key, secret version, build or running service.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^[a-z][a-z0-9-]{4,28}[a-z0-9]$')][string]$ProjectId,
    [switch]$Apply
)
$ErrorActionPreference = 'Stop'
$cli = Join-Path $PSScriptRoot '..\.venv-tools\google-cloud-sdk\bin\gcloud.cmd'
if (-not (Test-Path -LiteralPath $cli)) { $cli = (Get-Command gcloud.cmd -CommandType Application).Source }
$services = @('run.googleapis.com', 'cloudbuild.googleapis.com', 'artifactregistry.googleapis.com',
    'iam.googleapis.com', 'secretmanager.googleapis.com')
$secret = 'adk-bank-gemini'
$accounts = @('adk-bank-build','adk-bank-api')
$domain = "$ProjectId.iam.gserviceaccount.com"
Write-Host "Project: $ProjectId | APIs: $($services -join ', ')"
Write-Host "adk-bank-build: Cloud Run Builder | adk-bank-api: Secret Accessor on $secret only"
if (-not $Apply) { Write-Host 'PREVIEW ONLY. No cloud requests.'; return }

function Invoke-WorkshopCloud {
    param([string[]]$Arguments)
    & $cli @Arguments "--project=$ProjectId" --quiet
    if ($LASTEXITCODE -ne 0) { throw "gcloud failed: $($Arguments -join ' ')" }
}

$project = Invoke-WorkshopCloud @('projects','describe',$ProjectId,'--format=json') | ConvertFrom-Json
if ($project.projectId -cne $ProjectId -or $project.lifecycleState -ne 'ACTIVE') {
    throw 'Expected an active project with the specified ID.'
}
Write-Host '[1/4] Enabling APIs'
Invoke-WorkshopCloud (@('services','enable') + $services)

Write-Host '[2/4] Creating separate build and runtime identities'
$existing = @(Invoke-WorkshopCloud @('iam','service-accounts','list','--format=value(email)'))
foreach ($name in $accounts) {
    if ("$name@$domain" -notin $existing) {
        Invoke-WorkshopCloud @('iam','service-accounts','create',$name,"--display-name=$name")
    }
}
Write-Host '[3/4] Preparing the secret container without reading any key'
$names = @(Invoke-WorkshopCloud @('secrets','list','--format=value(name)'))
if ($secret -notin ($names -replace '^.*/','')) {
    Invoke-WorkshopCloud @('secrets','create',$secret,'--replication-policy=automatic','--labels=workshop=adk-bank')
} else {
    $label = Invoke-WorkshopCloud @('secrets','describe',$secret,'--format=value(labels.workshop)')
    if ($label -ne 'adk-bank') { throw 'Existing secret does not belong to this workshop.' }
}
Write-Host '[4/4] Granting permissions'
# IAM may take a few seconds to recognize newly created identities.
foreach ($binding in @(
    @{ Command = @('projects','add-iam-policy-binding',$ProjectId,"--member=serviceAccount:adk-bank-build@$domain",'--role=roles/run.builder','--condition=None') }
    @{ Command = @('secrets','add-iam-policy-binding',$secret,"--member=serviceAccount:adk-bank-api@$domain",'--role=roles/secretmanager.secretAccessor') }
)) {
    for ($attempt = 1; $attempt -le 4; $attempt++) {
        try { Invoke-WorkshopCloud $binding.Command | Out-Null; break }
        catch { if ($attempt -eq 4) { throw }; Start-Sleep -Seconds (5 * $attempt) }
    }
}
Write-Host "READY - $ProjectId. Check $secret version 1 in Secret Manager." -ForegroundColor Green
