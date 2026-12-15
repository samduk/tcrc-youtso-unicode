# Windows operations guide

Use this guide to deploy, verify and recover TCRC Youtso Unicode on Windows
11 x64. It covers 1.4.5 and notes differences in the 1.4.6 candidate.
See the [user guide](user-guide.md) for everyday tasks and the
[technical reference](technical.md) for implementation details.

## Before installation

1. Record the installed version and retain its original installer for rollback.
   Save open documents, close Office and finish any active conversions.
   Setup stops the product's keyboard and converter processes.
2. Obtain the approved installer and its SHA-256 manifest from the
   [project releases](https://github.com/samduk/tcrc-youtso-unicode/releases).
   Use an administrator account for setup. Plan a pilot on a test workstation
   before deploying to other users.
3. Confirm Windows PowerShell is available. DOCX, PPTX and XLSX conversion
   works directly on files. DOC, PPT and XLS require desktop Word, PowerPoint
   and Excel respectively. The **source folder** must allow new files.
   Users need space for the converted copy and temporary files.
4. Back up documents and any unrelated files saved inside the installation
   directory. The 1.4.5 uninstaller removes that directory recursively.

### Verify the installer

Run in 64-bit PowerShell from the download folder. Stop if verification
fails. Compare the digest with the approved release record.

```powershell
$setup = Get-Item -LiteralPath '.\TCRC-Youtso-Unicode-Setup.exe'
$rows = @(Get-Content -LiteralPath '.\SHA256SUMS.txt' |
    Where-Object { $_ -match '^[0-9a-f]{64}\s+\*?TCRC-Youtso-Unicode-Setup\.exe$' })
if ($rows.Count -ne 1) { throw 'Missing or ambiguous installer checksum' }
$actual = (Get-FileHash -LiteralPath $setup.FullName -Algorithm SHA256).Hash
if ($actual -ne ($rows[0] -split '\s+')[0]) { throw 'Installer checksum mismatch' }
$setup.VersionInfo | Select-Object ProductVersion, FileVersion
Get-AuthenticodeSignature -FilePath $setup.FullName | Select-Object Status, SignerCertificate
```

A matching digest alone cannot establish the publisher's identity. Follow
your organization's signing policy. The 1.4.6 test candidate is unsigned.

## Install or upgrade

For interactive setup, run the verified executable and approve elevation.
For silent deployment, use the same elevated PowerShell session after the
verification step. The NSIS silent argument is uppercase.

```powershell
$process = Start-Process -FilePath $setup.FullName -ArgumentList '/S' -Wait -PassThru
if ($process.ExitCode -ne 0) { throw "Setup failed with code $($process.ExitCode)" }
```

Silent installation skips immediate keyboard launch. Sign out and back in
or start **Tibetan Keyboard** from the Start menu. For an upgrade, run the
new installer over the existing installation and verify the resulting
version. Retest after sign-in before expanding the rollout.

### Check installation state

Run these read-only checks in 64-bit PowerShell. Compare the displayed
version with the intended deployment. Each file check should return True.

```powershell
$key = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\TCRCTibetanUnicode'
$app = Get-ItemProperty -LiteralPath $key -ErrorAction Stop
$app | Select-Object DisplayVersion, InstallLocation
$root = $app.InstallLocation
foreach ($file in @('TCRC-Tibetan-Keyboard.exe', 'TCRC-Document-Converter.exe',
    'convert-document.ps1', 'tcrc_to_unicode_map.json', 'uninstall.exe')) {
    [pscustomobject]@{ File = $file; Present = Test-Path -LiteralPath (Join-Path $root $file) }
}
Test-Path -LiteralPath "$env:WINDIR\Fonts\TCRC-Youtso-Unicode-fixed.ttf"
Get-ItemPropertyValue -Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run' -Name TCRCTibetanKeyboard
```

### Verify as a standard user

| Check | Expected result |
| --- | --- |
| Open Word and press Ctrl+Alt+T twice | The tray icon turns green and then dark. With typing enabled, Tibetan input uses TCRC Youtso Unicode. |
| Prepare A1 and A2 with Ctrl+Alt+N in Excel. Enter 125 and 75, then use AutoSum. | The result is numeric 200. Ordinary digits in the formula bar are expected. |
| Convert a disposable legacy document from the desktop shortcut | A sibling Unicode copy opens with readable text. Verify source contents and compare headings, tables and numbers. |
| Right-click a supported document and select **Show more options** | The conversion command opens the visible converter. |
| Sign out and sign in | The keyboard returns to the notification area. |

For release qualification use the [Windows test package](../windows-test/README.txt)
in a disposable environment. The harness opens Office and generates input.
Keep other work closed. Record the installer hash, Windows and Office versions,
failed step and observed result.

## Diagnose a failed conversion

Work on a trusted copy in an empty writable local folder. Preserve existing
Unicode output first. In 1.4.5 direct controller calls can overwrite that
output. In 1.4.6 omit `-ReplaceExisting` unless replacement is intended.
After the installation checks above, change the example path and run

```powershell
$source = Get-Item -LiteralPath 'C:\TCRC-Test\sample.docx' -ErrorAction Stop
$status = Join-Path $env:TEMP ("TCRC-" + [guid]::NewGuid() + ".txt")
$controller = Join-Path $root 'convert-document.ps1'
$before = (Get-FileHash -LiteralPath $source.FullName).Hash
& powershell.exe -NoProfile -NonInteractive -File $controller -Path $source.FullName -StatusFile $status
$code = $LASTEXITCODE
if (Test-Path -LiteralPath $status) { Get-Content -LiteralPath $status -Encoding UTF8 }
if ((Get-FileHash -LiteralPath $source.FullName).Hash -ne $before) { throw 'Source changed' }
if ($code -ne 0) { throw "Conversion failed with code $code" }
```

Expect `OK` and the destination path. Capture any error text before deleting
the diagnostic status file. If local policy blocks the script, consult the
workstation administrator. Avoid sharing personal file paths or original
documents in public issues.

| Symptom | Action |
| --- | --- |
| Keyboard missing after setup | Start it from the Start menu. Check the startup value above and sign in again. |
| Boxes or wrong font | Verify the font file, restart the Office application and select TCRC Youtso Unicode. Check the same text in Word. |
| Excel values do not add | Check `=ISNUMBER(A1)`. Prepare a blank cell and re-enter the value. Changing the font alone cannot convert stored text into a number. |
| Binary document fails | Confirm the matching desktop Office application opens the trusted file. Save a modern copy and test that separately. |
| Copy cannot be created | Close the destination in Office, verify free space and folder access, and retry in an empty local folder. |
| Output opens with incorrect text | Keep the source. Identify the original font and affected paragraph, slide or cell. Reproduce with a small non-confidential sample. |

## Rollback and removal

1. Pause deployment if files change unexpectedly or the pilot fails.
   Preserve the source, result and redacted diagnostics. Do not repeatedly
   convert an already converted file.
2. Save work, close Office and back up unrelated files in the installation
   folder. In **Settings → Apps → Installed apps**, uninstall **TCRC Youtso
   Unicode**. The 1.4.6 candidate limits removal to known product files.
3. Restart if prompted. Check that the product shortcuts, startup entry and
   uninstall registration are gone. Verify any unrelated files separately.
4. To roll back, reinstall the previous approved package, then repeat the
   standard-user checks. Reinstalling the software does not revert documents.
   Restore documents from backups if required.

For unresolved failures, file a [project issue](https://github.com/samduk/tcrc-youtso-unicode/issues)
with the product version, Windows build, Office version, file type, steps,
expected result and sanitized error. Include a synthetic sample when possible.
