# Technical reference

This guide covers the 1.4.5 Windows package and identifies changes in the
1.4.6 candidate. See [Operations](operations.md) for deployment and recovery.

## Runtime architecture

The [NSIS installer](../installer/installer.nsi) packages the 64-bit
AutoHotkey v2 runtime under two executable names. Each shortcut passes its
matching script as an argument. The keyboard and converter run independently
in the signed-in user's session. Python is used for development and standalone
conversion. The installed converter runs Windows PowerShell.

```mermaid
flowchart TD
    K[Keyboard script] --> U[Unicode input]
    K --> F[Office font selection]
    E[Excel events] --> K
    G[Converter window] --> P[PowerShell controller]
    P -->|DOC, PPT, XLS| O[Desktop Office Save As]
    O --> T[Temporary Open XML document]
    T --> X[Format-specific engine]
    P -->|DOCX, PPTX, XLSX| X
    M[Character mapping] --> X
    X --> C[Staged copy]
    C --> R[Unicode sibling file]
    P -->|Status file| G
```

The [Adobe scripts](../adobe/) run inside their host applications. They
do not pass PSD, AI or INDD files to the Office controller.

## Keyboard and Excel

The [keyboard script](../keyboard/TCRC-Tibetan-Unicode-Keyboard.ahk)
registers two global shortcuts. Ctrl+Alt+T clears composition state and
toggles Tibetan mode. Enabling it applies the Unicode font in supported
Office contexts. Disabling it disconnects Excel event handlers. Ctrl+Alt+N
prepares selected Excel cells for numeric entry.

The [font](../fonts/README.md) draws ASCII digits as narrow Tibetan numerals.
Excel can calculate with the underlying numbers. Changing the font can change
the appearance of those digits without changing the value. Tibetan Unicode
digit characters pasted as text are a separate case.

Excel selection, change and calculation events drive font updates. Deferred
checks also run after relevant input. Formula cells can occupy disjoint
areas, so the script formats each area separately. When changing this logic,
test rapid digit entry, inactive sheets, disabled Excel events and navigation
after switching Tibetan mode off. Formatting can mark a workbook as modified.

## Document conversion contract

1. The [window](../converter/TCRC-Document-Converter.ahk) receives a file
   from the picker, drag and drop, or Explorer. It asks before replacing
   an existing copy and waits for the controller to exit.
2. The [controller](../converter/convert-document.ps1) validates the
   extension and rejects a basename ending in ` (Unicode)`. Binary inputs
   require their matching desktop Office application. Office opens the
   source read-only and saves a temporary modern document under the user's
   temporary directory. The 1.4.6 candidate requests macro disabling during
   this operation. Use trusted documents for conversion.
3. Each engine copies its input to a staging path beside the source and
   updates ZIP entries there. The controller publishes the finished copy as
   `<basename> (Unicode).<modern extension>` and attempts temporary file
   cleanup in a finally block.
4. On success the controller writes the output path to standard output and
   exits with code 0. The optional `-StatusFile` receives UTF-8 text with
   `OK` or `ERROR` on line one and the path or diagnostic on subsequent
   lines. The UI reads and deletes its status file. It treats a nonzero exit
   or missing success status as a failure.

**Version difference** — The 1.4.5 controller can replace a prior result
when called directly. In 1.4.6 the controller requires `-ReplaceExisting`
for replacement. The UI supplies it after confirmation. Direct engine calls
bypass controller staging and cleanup. Use the controller for automation.

## Conversion rules

The engines use the [mapping table](../converter/tcrc_to_unicode_map.json).
Decimal character codes map to one or more Unicode characters. The converter
retains unmapped characters and normalizes converted text to NFC. Font evidence
and character patterns help distinguish legacy text from Latin prose.
Mixed-language documents still require visual review.

| Engine | Parts and handling |
| --- | --- |
| [Word](../converter/convert-docx.ps1) | Matches Word runs and text elements in the document body, numbered headers and footers, notes and comments. Updates legacy font names in styles. Runs relying solely on inherited styles need review. |
| [PowerPoint](../converter/convert-pptx.ps1) | Processes DrawingML in slides, layouts, masters, notes slides and notes masters. Checks run fonts, inherited formatting and legacy text patterns. |
| [Excel](../converter/convert-xlsx.ps1) | Examines worksheet styles, inline text, rich runs and shared strings. Clones a shared string when legacy and other cells reference the same entry, then redirects legacy references. Numeric-looking text and numeric cells have different handling. |

Conversion does not perform OCR. A successful exit confirms that a copy was
produced. Check text, layout and formulas in the destination application.

## Development and verification

Follow [Building](building.md) for dependencies and packaging. From the
repository root, with Python, FontTools and PowerShell on PATH, run

```bash
python3 -m unittest discover -s tests -v
```

- [Converter tests](../tests/test_converter.py) exercise Word fixtures,
  controller behavior, font metrics and keyboard source checks.
- [Office tests](../tests/test_office_converters.py) cover slide inheritance,
  inline text and mixed shared strings. PowerShell comparisons can be skipped
  when no PowerShell executable is available. Check the test summary.
- [Packaging tests](../tests/test_packaging.py) check installer declarations,
  release metadata and the Windows harness. [CI](../.github/workflows/ci.yml)
  builds the artifacts and validates script syntax.
- [Windows acceptance](../windows-test/README.txt) requires a desktop session
  with Office. Static checks cannot verify focus, shortcuts or COM events.

For a mapping change, add a small fixture with known Tibetan output and a
Latin control. Compare the Python and PowerShell results and check the
[Adobe scripts](../adobe/) for embedded mappings. For font changes, review
[font provenance](../fonts/README.md) and verify glyph shaping and numeric
column widths in Office.
