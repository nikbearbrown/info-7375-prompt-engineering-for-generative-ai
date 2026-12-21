$name = 'com.proxa.connector'
foreach ($r in 'HKCU:\Software\Google\Chrome\NativeMessagingHosts','HKCU:\Software\Microsoft\Edge\NativeMessagingHosts','HKCU:\Software\Chromium\NativeMessagingHosts','HKCU:\Software\BraveSoftware\Brave-Browser\NativeMessagingHosts') {
  Remove-Item -Path (Join-Path $r $name) -Force -ErrorAction SilentlyContinue
}
Write-Host 'Proxa Connector removed.'
