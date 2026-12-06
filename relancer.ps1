$B = "C:\Users\hp\medmind-ai\medmind-ai"
Set-Location $B
New-Item -ItemType Directory -Force "$B\logs" | Out-Null

# 1. Backend : le relance s'il ne répond pas
$ok = $false
try { $ok = (Invoke-WebRequest "http://localhost:8000/api/health" -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200 } catch {}
if (-not $ok) {
  Write-Host "Backend arrete : relance..."
  Start-Process powershell -ArgumentList "-NoExit","-Command","cd '$B'; python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000"
  Start-Sleep -Seconds 15
} else { Write-Host "Backend OK" }

# 2. Tunnel : le relance et recupere la nouvelle adresse
Get-Process cloudflared -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$cf = "C:\Program Files (x86)\cloudflared\cloudflared.exe"
Remove-Item "$B\logs\t.err.log","$B\logs\t.out.log" -ErrorAction SilentlyContinue
Start-Process $cf -ArgumentList "tunnel","--url","http://localhost:8000" -RedirectStandardError "$B\logs\t.err.log" -RedirectStandardOutput "$B\logs\t.out.log" -WindowStyle Minimized
$url = $null
for ($i=0; $i -lt 20 -and -not $url; $i++) {
  Start-Sleep 2
  $m = [regex]::Match((Get-Content "$B\logs\t.err.log" -Raw -ErrorAction SilentlyContinue), 'https://[a-z0-9-]+\.trycloudflare\.com')
  if ($m.Success) { $url = $m.Value }
}
if (-not $url) { Write-Host "Pas d'adresse trouvee, relance le script."; exit }
Write-Host "Nouvelle adresse : $url"

# 3. Met a jour vercel.json et envoie sur GitHub
$f = "$B\frontend\vercel.json"
$c = [IO.File]::ReadAllText($f)
$n = [regex]::Replace($c, 'https://[a-z0-9-]+\.trycloudflare\.com', $url)
[IO.File]::WriteAllText($f, $n, (New-Object Text.UTF8Encoding($false)))
git add frontend/vercel.json
git commit -m "Nouveau tunnel"
git push
Write-Host "Attends 1 a 2 minutes que Vercel redeploie, puis teste le site."

