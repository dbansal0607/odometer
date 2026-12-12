param(
    [ValidatePattern('^[a-z0-9][a-z0-9-]{0,35}$')][string]$Run = 'showcase',
    [ValidateRange(1024,65535)][int]$WebPort = 13000,
    [ValidateRange(1024,65535)][int]$ApiPort = 18080
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    python scripts/showcase_env.py --run $Run --web-port $WebPort --api-port $ApiPort
    if ($LASTEXITCODE) { throw 'Environment setup failed' }
    $file = (Resolve-Path ".env.$Run").Path
    $compose = @('compose','-p',"odo-$Run",'--env-file',$file,'-f','docker-compose.yml','-f','deploy/showcase.yml')
    function Run-Compose([string[]]$Arguments) {
        & docker @compose @Arguments
        if ($LASTEXITCODE) { throw 'Compose operation failed' }
    }
    Run-Compose @('up','-d','--no-build','--wait')
    $tunnel = & docker @compose ps -q tunnel
    $origin = ''
    for ($i=0; $i -lt 30 -and !$origin; $i++) {
        $log = (& docker logs $tunnel 2>&1 | Out-String)
        $hits = [regex]::Matches($log,'https://[a-z0-9-]+\.trycloudflare\.com')
        if ($hits.Count) { $origin=$hits[$hits.Count-1].Value } else { Start-Sleep -Seconds 1 }
    }
    if (!$origin) { throw 'A public hostname was not assigned. Inspect the tunnel logs.' }
    $rows = [IO.File]::ReadAllLines($file)
    $prior = $rows | Where-Object { $_ -match '^PUBLIC_ORIGIN=' }
    if ($prior -and $prior -ne "PUBLIC_ORIGIN=$origin" -and ($rows -match '^STRIPE_WEBHOOK_SECRET=.+')) {
        throw 'The tunnel hostname changed. Update the existing sandbox webhook destination URL in Workbench before changing PUBLIC_ORIGIN and SHOWCASE_HOST.'
    }
    $rows = @($rows | Where-Object { $_ -notmatch '^(SHOWCASE_HOST|PUBLIC_ORIGIN)=' })
    [IO.File]::WriteAllLines($file, [string[]]($rows + "PUBLIC_ORIGIN=$origin" + ("SHOWCASE_HOST="+([uri]$origin).Host)))
    $hook = (Resolve-Path scripts/configure_webhook.py).Path
    Run-Compose @('run','--rm','--no-deps','-v',"${file}:/config/odo.env",'-v',"${hook}:/tmp/hook.py:ro",'api','python','/tmp/hook.py',"$origin/api/webhooks/stripe")
    Run-Compose @('up','-d','--no-build','--wait','api','web','edge')
    $catalog = (Resolve-Path scripts/provision_catalog.py).Path
    Run-Compose @('run','--rm','--no-deps','-v',"${catalog}:/tmp/catalog.py:ro",'api','python','/tmp/catalog.py')
    $response = Invoke-RestMethod "$origin/api/dashboard" -TimeoutSec 30
    if (!$response.period_id) { throw 'Public verification failed' }
    Write-Output "Public application $origin · period $($response.period_id)"
} finally { Pop-Location }
