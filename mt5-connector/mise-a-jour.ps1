# Met à jour le connecteur TradeLog depuis GitHub (gratuit). Hors ligne : la version locale est conservée.
$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot
try {
  Invoke-WebRequest -UseBasicParsing -TimeoutSec 15 -Uri 'https://raw.githubusercontent.com/mohamedtpsb16-debug/TradeLog/main/mt5-connector/connector.py' -OutFile 'connector.new.py'
  $content = Get-Content -Raw -Encoding UTF8 'connector.new.py'
  if ($content.Length -gt 2000 -and $content.Contains('TradeLog local MT5 bridge')) {
    Move-Item -Force 'connector.new.py' 'connector.py'
    Write-Host 'Connecteur a jour.'
  } else {
    Remove-Item -Force 'connector.new.py'
    Write-Host 'Mise a jour ignoree (fichier inattendu).'
  }
} catch {
  if (Test-Path 'connector.new.py') { Remove-Item -Force 'connector.new.py' }
  Write-Host 'Pas de mise a jour (hors ligne) : version locale utilisee.'
}
