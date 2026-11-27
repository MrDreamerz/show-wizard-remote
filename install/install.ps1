# Installs Show Wizard Remote on this computer so it can be reached remotely,
# even after a reboot and before anyone signs in.
#   1. installs the MSI that sits next to this script
#   2. sets the permanent remote password (asked here, never stored in a file)
#   3. stops the computer from going to sleep (asleep = unreachable)
#   4. shows this computer's ID
# Run it through "Install Show Wizard Remote.cmd", which asks for admin rights.

$ErrorActionPreference = 'Stop'
$app = 'ShowWizardRemote'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

function Say($text, $color = 'Gray') { Write-Host $text -ForegroundColor $color }

try {
    $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Run "Install Show Wizard Remote.cmd" instead, and answer Yes when Windows asks for permission.'
    }

    $msi = Get-ChildItem -Path $here -Filter "$app-*.msi" | Sort-Object Name | Select-Object -Last 1
    if (-not $msi) { throw "No $app-<version>-x64.msi next to this script in $here" }

    Say "`n== 1/4  Installing $($msi.Name)" Cyan
    Unblock-File -LiteralPath $msi.FullName
    $log = Join-Path $env:TEMP "$app-install.log"
    $p = Start-Process msiexec.exe -Wait -PassThru -ArgumentList @(
        '/i', "`"$($msi.FullName)`"", '/qn', '/norestart', '/l*v', "`"$log`"")
    if ($p.ExitCode -notin 0, 3010) { throw "The installer stopped with code $($p.ExitCode). Details: $log" }

    $exe = Join-Path $env:ProgramFiles "$app\$app.exe"
    if (-not (Test-Path $exe)) {
        $exe = Get-ChildItem $env:ProgramFiles -Filter "$app.exe" -Recurse -Depth 2 -ErrorAction SilentlyContinue |
            Select-Object -First 1 -ExpandProperty FullName
    }
    if (-not $exe) { throw "Installed, but $app.exe was not found under $env:ProgramFiles. Details: $log" }
    Say "Installed: $exe" Green

    Say "`n== 2/4  Remote password" Cyan
    Say 'Anyone with this computer''s ID and this password can control it. Use 12+ characters,'
    Say 'not a password used anywhere else. Keep it in your password manager.'
    while ($true) {
        $a = Read-Host 'New remote password' -AsSecureString
        $b = Read-Host 'Same password again' -AsSecureString
        $pa = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($a))
        $pb = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($b))
        if ($pa -ne $pb) { Say 'The two passwords differ. Try again.' Yellow; continue }
        if ($pa.Length -lt 12) { Say 'Too short: use at least 12 characters.' Yellow; continue }
        break
    }
    # The background service can take a few seconds to come up after install.
    $done = $false
    for ($i = 0; $i -lt 12 -and -not $done; $i++) {
        $out = (& $exe --password $pa | Out-String).Trim()
        if ($out -match 'Done') { $done = $true } else { Start-Sleep -Seconds 5 }
    }
    $pa = $null; $pb = $null
    if (-not $done) { throw "Could not set the password (last answer: '$out'). Open Show Wizard Remote > Settings > Security and set it there." }
    Say 'Password set.' Green

    Say "`n== 3/4  Keeping the computer awake" Cyan
    powercfg /change standby-timeout-ac 0 | Out-Null
    powercfg /change hibernate-timeout-ac 0 | Out-Null
    Say 'Sleep and hibernate turned off while plugged in (the screen can still turn off).' Green

    Say "`n== 4/4  This computer's ID" Cyan
    $id = ''
    for ($i = 0; $i -lt 12 -and -not $id; $i++) {
        $id = (& $exe --get-id | Out-String).Trim()
        if (-not $id) { Start-Sleep -Seconds 5 }
    }
    if ($id) {
        Say "ID: $id" Green
        Say 'Write it down: you connect with this ID and the password you just chose.'
    } else {
        Say 'The ID is not ready yet. Open Show Wizard Remote from the Start menu to see it.' Yellow
    }
    Say "`nAll set. Test it now from your own computer, then restart this one and test again." Cyan
}
catch {
    Say "`nSetup did not finish: $($_.Exception.Message)" Red
}
