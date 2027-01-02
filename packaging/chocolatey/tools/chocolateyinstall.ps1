$ErrorActionPreference = 'Stop'
$tools = Split-Path -Parent $MyInvocation.MyCommand.Definition

Install-ChocolateyZipPackage -PackageName 'chess-trainer' `
    -Url64bit 'https://github.com/glime32/chess-trainer/releases/download/v1.1.0/chess-trainer-1.1.0-windows-x86_64.zip' `
    -Checksum64 '@WIN_SHA256@' -ChecksumType64 'sha256' `
    -UnzipLocation $tools

Install-ChocolateyShortcut -ShortcutFilePath "$env:ProgramData\Microsoft\Windows\Start Menu\Programs\Chess Trainer.lnk" `
    -TargetPath "$tools\chess-trainer.exe"

# keeps Chocolatey from putting the bundled programs on the PATH
Get-ChildItem "$tools\runtime", "$tools\stockfish" -Filter *.exe -Recurse |
    ForEach-Object { Set-Content -Path "$($_.FullName).ignore" -Value '' }
