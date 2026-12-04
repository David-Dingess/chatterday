# Signing the shared Browser in to things, by hand ("Shared Browser sign-in.bat" runs this).
#
# The shared Browser is the real Google Chrome on a profile of its own (data\browser-chrome). Google will not sign
# anybody in from the Browser inside the app: it refuses any browser that software is driving, and a browser that
# takes everybody's clicks and keys from afar is exactly that. So signing in is done here instead: this opens that
# same profile as an ordinary Chrome window on this PC, with nothing driving it. Sign in to whatever the group should
# be signed in to, close the window, and the shared Browser starts next time already signed in.
#
# The shared Browser must not be running meanwhile (two Chromes cannot share a profile): switch it off first, with
# the stop button in the Browser's own bar in the app, and back on afterwards.

param([switch]$Check)        # -Check: say what would be opened, and open nothing
$root = Split-Path $PSScriptRoot -Parent
$data = if ($env:CHATTERDAY_DATA) { $env:CHATTERDAY_DATA } else { Join-Path $root 'data' }
$folder = Join-Path $data 'browser-chrome'
$chrome = @($env:CHATTERDAY_BROWSER_CHROME, "$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") |
  Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $chrome) { Write-Host 'Google Chrome is not installed on this PC, so the shared Browser is not using it.' -ForegroundColor Yellow; exit 1 }

$running = Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -like "*$folder*" }
if ($running) {
  Write-Host 'The shared Browser is running right now.' -ForegroundColor Yellow
  Write-Host 'Switch it off first: in the app, open the Browser and press the stop button in its bar. Then run this again.'
  exit 1
}

if ($Check) { Write-Host "Would open: $chrome"; Write-Host "On the profile: $folder"; exit 0 }
Write-Host 'Opening the shared Browser''s own Chrome. Sign in to what the group should be signed in to, then close the window.'
Write-Host ''
Write-Host '  - Use an account made for the group, not your own: everybody who opens the Browser is signed in as it.' -ForegroundColor Cyan
Write-Host '  - If Chrome offers to turn on sync, or to save a password, say no.' -ForegroundColor Cyan
Write-Host '  - Nobody should open the Browser in the app until this window is closed.' -ForegroundColor Cyan
Write-Host ''
New-Item -ItemType Directory -Force $folder | Out-Null
# (its usual place is far off the screen, where the shared Browser keeps it: so it is told where to open)
Start-Process -FilePath $chrome -Wait -ArgumentList @("--user-data-dir=`"$folder`"", '--no-first-run', '--no-default-browser-check', '--disable-sync', '--window-position=120,80', '--window-size=1400,900', 'https://accounts.google.com/')
Write-Host 'Closed. Switch the Browser back on in the app (open it, then "Switch it on"): it starts signed in.' -ForegroundColor Green
