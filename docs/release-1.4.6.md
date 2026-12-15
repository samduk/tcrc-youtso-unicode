# TCRC Youtso Unicode 1.4.6 release review

The local build is an unsigned candidate for Windows 11 x64 testing. Version
1.4.5 is the upgrade baseline. Keep the public release pending until the
checks below have been recorded.

## Evidence from the Linux build

- All 29 tests passed with Python 3.14 and PowerShell 7.4.13. They cover
  conversion fixtures, existing output, read-only input, failed conversion,
  font metrics and packaging. Source checks for keyboard behavior do not
  exercise actual keystrokes.
- NSIS 3.11 built the installer with the pinned AutoHotkey 2.0.19 archive.
  Both version strings read 1.4.6. Both SHA-256 manifests and the ZIP
  integrity check passed.
- The Python text conversion function produced matching output for the
  entire mapping and a mixed 108,000-character sample. The best of three
  ten-call runs averaged 6.0 ms per call against 16.7 ms in 1.4.5.
  This measures Python text translation only. Windows uses PowerShell.

## Windows acceptance

Record Windows and Office builds, installer hash, tester and results for each run.

- [ ] Run the Windows CI job including AutoHotkey validation.
- [ ] Extract the test ZIP locally on a disposable Windows 11 x64 machine.
      Follow README.txt, including manual typing and Excel checks. Repeat
      after installing 1.4.5 and upgrading in place. Check shortcuts and
      keyboard startup after signing out and back in.
- [ ] Test DOC, PPT and XLS with desktop Office. Leave an unrelated
      presentation open during PPT conversion and verify it stays open.
      Check that Office settings are restored on failure.
- [ ] Open converted DOCX, PPTX and XLSX files. Compare Tibetan text,
      mixed-language runs, slide notes, formulas and source file hashes.
      Try a read-only source, a locked destination, replacement declined
      and replacement accepted. Check that failure preserves previous output.
- [ ] Check the Adobe scripts against copies of representative documents.
- [ ] Add an unrelated file to the install folder. Uninstall and reboot.
      Verify that the file survives and product files, shortcuts, font,
      startup entry and context menus are removed.

## Distribution

- [ ] Record permission for distribution of the modified TCRC font and
      review the distribution terms for the bundled AutoHotkey runtime,
      including corresponding source. The project LICENSE excludes the font.
- [ ] Sign and timestamp the final installer with the publisher's certificate.
      Replace both copies of the installer, regenerate the inner checksum,
      rebuild the test ZIP, then regenerate the outer checksums. Recheck the
      signature and run acceptance against the exact files to be published.
- [ ] Tag the approved commit v1.4.6 and publish the installer, release notes
      and checksums. Retain the previous installer for rollback.
