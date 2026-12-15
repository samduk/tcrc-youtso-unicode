"""
convert_text.py — convert a piece of legacy TCRC text to Unicode, right
in the terminal. Useful for small snippets, testing, or scripting.

HOW TO USE
----------
    python convert_text.py "ºGô-zXôhü"
    ->  འགོ་བརྗོད།

Or pipe a whole text file through it:

    python convert_text.py < old_text.txt > unicode_text.txt
"""

import sys

if __package__:
    from .convert_docx import convert_text
else:
    from convert_docx import convert_text


if __name__ == "__main__":
    text_was_given_on_the_command_line = len(sys.argv) > 1

    if text_was_given_on_the_command_line:
        legacy_text = " ".join(sys.argv[1:])
        print(convert_text(legacy_text))
    else:
        legacy_text = sys.stdin.read()
        print(convert_text(legacy_text), end="")
