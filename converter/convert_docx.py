"""Convert legacy TCRC Word runs to Unicode in a new sibling document.

Use --batch with a directory to skip previously converted documents.
"""

import argparse
import html
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path


def load_conversion_table():
    # PyInstaller extracts bundled data to _MEIPASS.
    folder = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    data = (folder / "tcrc_to_unicode_map.json").read_text(encoding="utf-8")
    return {int(code): text for code, text in json.loads(data).items()}


CONVERSION_TABLE = load_conversion_table()
LEGACY_FONT_NAMES = ["TCRC Bod-Yig", "TCRC Youtsoweb", "TCRC Youtso"]
REPLACEMENT_FONT = "TCRC Youtso Unicode"


def convert_text(legacy_text):
    # One legacy glyph can expand to several code points. Normalize the
    # complete run so combining marks can reorder across glyph boundaries.
    return unicodedata.normalize("NFC", legacy_text.translate(CONVERSION_TABLE))


# Keep the original XML outside converted runs, including Word extensions.
RUN_PATTERN = re.compile(r"(<w:r\b[^>]*>.*?</w:r>)", re.DOTALL)

# This pattern finds the text inside a run: <w:t ...>text</w:t>.
# It captures three parts: the opening tag, the text, the closing tag.
TEXT_PATTERN = re.compile(r"(<w:t(?:\s[^>]*)?>)(.*?)(</w:t>)", re.DOTALL)

STORY_PART_PATTERN = re.compile(
    r"word/(?:"
    r"document|"
    r"header\d+|"
    r"footer\d+|"
    r"footnotes|"
    r"endnotes|"
    r"comments(?:Extended|Extensible)?"
    r")\.xml$",
    re.IGNORECASE,
)


def run_uses_legacy_font(run_xml):
    """Does this run contain legacy TCRC text that needs converting?"""

    # Case 1: the run uses one of the old TCRC font names.
    for font_name in LEGACY_FONT_NAMES:
        # Include the quotes so "TCRC Youtso" does not also match inside
        # the newer font name "TCRC Youtso Unicode".
        if ('"' + font_name + '"') in run_xml:
            return True

    # Case 2: the run uses the NEW Unicode font, but still contains any
    # non-ASCII character from the legacy mapping. Checking the complete
    # table catches partially converted files whose only leftover is a
    # rarer Windows-1252 character such as ¼, ƒ, „, ‰, ˆ, —, or Ÿ.
    if REPLACEMENT_FONT in run_xml:
        for text_match in TEXT_PATTERN.finditer(run_xml):
            plain_text = html.unescape(text_match.group(2))
            for character in plain_text:
                character_code = ord(character)
                if character_code >= 0x80 and character_code in CONVERSION_TABLE:
                    return True

    return False


def convert_text_inside_run(match):
    """Called for every <w:t>text</w:t> found inside a legacy run."""
    opening_tag = match.group(1)
    text = match.group(2)
    closing_tag = match.group(3)

    # XML stores some characters in a special way (& becomes &amp; etc.).
    # Decode that first, convert, then encode again.
    plain_text = html.unescape(text)
    unicode_text = convert_text(plain_text)
    safe_text = html.escape(unicode_text, quote=False)

    return opening_tag + safe_text + closing_tag


def convert_story_xml(story_xml):
    """Convert runs and font names in one Word text-bearing XML part."""
    pieces = re.split(RUN_PATTERN, story_xml)

    converted_pieces = []
    for piece in pieces:
        is_a_run = piece.startswith("<w:r")
        if is_a_run and run_uses_legacy_font(piece):
            converted_piece = TEXT_PATTERN.sub(convert_text_inside_run, piece)
            converted_pieces.append(converted_piece)
        else:
            converted_pieces.append(piece)

    converted_xml = "".join(converted_pieces)
    for font_name in LEGACY_FONT_NAMES:
        old_attribute = '"' + font_name + '"'
        new_attribute = '"' + REPLACEMENT_FONT + '"'
        converted_xml = converted_xml.replace(old_attribute, new_attribute)
    return converted_xml


def convert_docx(source_path):
    """Convert one .docx file. Returns the path of the new file."""
    new_name = source_path.stem + " (Unicode)" + source_path.suffix
    target_path = source_path.with_name(new_name)

    with zipfile.ZipFile(source_path) as source_zip:

        # --- write the new .docx ------------------------------------------
        # Copy every file from the original zip. Convert every Word story,
        # including headers, footers, notes, comments, and text boxes (text
        # boxes live inside document/header/footer XML).
        with zipfile.ZipFile(target_path, "x", zipfile.ZIP_DEFLATED) as target_zip:
            for file_name in source_zip.namelist():

                if STORY_PART_PATTERN.fullmatch(file_name):
                    story_xml = source_zip.read(file_name).decode("utf-8")
                    target_zip.writestr(file_name, convert_story_xml(story_xml))

                elif file_name == "word/styles.xml":
                    styles_xml = source_zip.read(file_name).decode("utf-8")
                    for font_name in LEGACY_FONT_NAMES:
                        old_attribute = '"' + font_name + '"'
                        new_attribute = '"' + REPLACEMENT_FONT + '"'
                        styles_xml = styles_xml.replace(old_attribute, new_attribute)
                    target_zip.writestr(file_name, styles_xml)

                else:
                    original_content = source_zip.read(file_name)
                    target_zip.writestr(file_name, original_content)

    return target_path


def main():
    parser = argparse.ArgumentParser(
        description="Convert legacy TCRC .docx files to Unicode.")
    parser.add_argument("path",
                        help="a .docx file, or a folder if you use --batch")
    parser.add_argument("--batch", action="store_true",
                        help="convert every .docx file in the folder")
    arguments = parser.parse_args()

    path = Path(arguments.path)

    # Build the list of files to convert.
    files_to_convert = []
    if arguments.batch:
        for file in sorted(path.glob("*.docx")):
            already_converted = "(Unicode)" in file.name
            if not already_converted:
                files_to_convert.append(file)
    else:
        files_to_convert.append(path)

    if len(files_to_convert) == 0:
        sys.exit("No .docx files found.")

    failures = 0
    for file in files_to_convert:
        try:
            result = convert_docx(file)
            print("  converted: " + file.name + "  ->  " + result.name)
        except Exception as error:
            failures += 1
            print(f"Failed to convert {file.name}: {error}", file=sys.stderr)

    if failures:
        sys.exit(f"{failures} of {len(files_to_convert)} conversions failed.")


if __name__ == "__main__":
    main()
