#requires -Version 5.1
[CmdletBinding(DefaultParameterSetName='Local')]
param(
    [Parameter(ParameterSetName='Local')][ValidateRange(1024,65535)][int]$Port = 8090,
    [Parameter(Mandatory,ParameterSetName='Cloud')][ValidatePattern('^[a-z][a-z0-9-]{4,28}[a-z0-9]$')][string]$ProjectId,
    [Parameter(ParameterSetName='Cloud')][ValidatePattern('^[a-z]+-[a-z]+[0-9]+$')][string]$Region = 'europe-west1',
    [switch]$SessionOnly,
    [switch]$CheckUI
)
$ErrorActionPreference = 'Stop'
$base = "http://127.0.0.1:$Port"
$headers = @{}
if ($PSCmdlet.ParameterSetName -eq 'Cloud') {
    $cli = Join-Path $PSScriptRoot '..\.venv-tools\google-cloud-sdk\bin\gcloud.cmd'
    if (-not (Test-Path -LiteralPath $cli)) { $cli = 'gcloud.cmd' }
    $base = & $cli run services describe adk-bank-demo --project=$ProjectId --region=$Region '--format=value(status.url)'
    if ($LASTEXITCODE -ne 0 -or $base -cnotmatch '^https://[a-z0-9.-]+\.run\.app$') {
        throw 'Cloud Run URL could not be verified.'
    }
    # The same session endpoint must reject anonymous requests.
    try {
        Invoke-RestMethod "$base/apps/bank_assistant/users/user/sessions" -MaximumRedirection 0 -TimeoutSec 30 | Out-Null
        throw 'Anonymous access was accepted. Check Cloud Run IAM.'
    } catch {
        if ([int]$_.Exception.Response.StatusCode -notin @(401,403)) { throw }
    }
    $token = & $cli auth print-identity-token
    if ($LASTEXITCODE -ne 0 -or -not $token) { throw 'Sign in to gcloud first.' }
    $headers.Authorization = "Bearer $token"
    Write-Host 'Anonymous access rejected.'
}

if ($CheckUI) {
    $html = Invoke-RestMethod "$base/" -Headers $headers -MaximumRedirection 0 -TimeoutSec 90
    if ($html -notmatch '/web/app.js') { throw 'Bank UI was not served.' }
    Write-Host 'PASS - bank UI'
}

# 1. Let ADK assign the session ID.
$options = @{
    Method = 'Post'
    Headers = $headers
    ContentType = 'application/json; charset=utf-8'
    MaximumRedirection = 0
    TimeoutSec = 90
}
$session = Invoke-RestMethod "$base/apps/bank_assistant/users/user/sessions" @options -Body '{}'
if (-not $session.id) { throw 'No session ID returned.' }
Write-Host "Session: $($session.id)"
if ($SessionOnly) {
    Write-Host 'PASS - session (no Gemini request)' -ForegroundColor Green
    return
}

# 2. Use the ID for the user turn. The response contains the ADK events.
$request = @{
    appName = 'bank_assistant'
    userId = 'user'
    sessionId = $session.id
    newMessage = @{role = 'user'; parts = @(@{text = 'Hesabımda ne kadar para var?'})}
} | ConvertTo-Json -Depth 6
$events = Invoke-RestMethod "$base/run" @options -Body ([Text.Encoding]::UTF8.GetBytes($request))
$calls = @()
$results = @()
$answer = ''
foreach ($entry in $events) {
    foreach ($part in $entry.content.parts) {
        if ($part.functionCall) {
            $calls += $part.functionCall
            Write-Host "Tool request: $($part.functionCall.name)"
        }
        if ($part.functionResponse) {
            $results += $part.functionResponse
            Write-Host "Tool result: $($part.functionResponse.response.status)"
        }
        if ($part.text -and -not $part.thought) { $answer += $part.text }
    }
}
Write-Host "Answer: $answer"
if ($calls.Count -ne 1 -or $calls[0].name -ne 'get_balance' -or
    $results.Count -ne 1 -or $results[0].name -ne 'get_balance' -or
    $results[0].id -ne $calls[0].id -or $results[0].response.status -ne 'ok' -or
    $results[0].response.amount -ne '840.00' -or $results[0].response.currency -ne 'TRY' -or
    $answer.Trim() -cne '840,00 TL') {
    throw 'Unexpected tool call, synthetic balance or response format.'
}
Write-Host 'PASS - balance' -ForegroundColor Green
