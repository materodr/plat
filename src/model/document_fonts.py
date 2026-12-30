"""The fonts of the documents (LLFR-00819, LLFR-00820).

This module has no user interface code (COR-00009).
"""

import dataclasses
import functools
import os

import matplotlib
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFError, TTFont

# The fonts of matplotlib have the letters of most languages.
OWN_FILE_DICT = {"PlatSans": "DejaVuSans.ttf",
                 "PlatSans-Bold": "DejaVuSans-Bold.ttf"}
# Cambria and Calibri, the fonts of the texts and of the titles in Word.
WORD_FILE_DICT = {"PlatText": "cambria.ttc", "PlatText-Bold": "cambriab.ttf",
                  "PlatTitle": "calibri.ttf",
                  "PlatTitle-Bold": "calibrib.ttf"}
FONT_FOLDER_TUPLE = (
    "/Applications/Microsoft Word.app/Contents/Resources/DFonts",
    "/Library/Fonts", "/Library/Fonts/Microsoft", "~/Library/Fonts",
    "$WINDIR/Fonts", "$LOCALAPPDATA/Microsoft/Windows/Fonts")


@dataclasses.dataclass(frozen=True)
class DocumentFonts:
    """The names that reportlab has for the fonts of a document.

    Inputs:
        text_str, bold_str: the fonts of the texts.
        title_str, title_bold_str: the fonts of the titles.
    """

    text_str: str
    bold_str: str
    title_str: str
    title_bold_str: str


OWN_FONTS = DocumentFonts(*OWN_FILE_DICT, *OWN_FILE_DICT)
WORD_FONTS = DocumentFonts(*WORD_FILE_DICT)


def find_word_fonts() -> dict:
    """Find the fonts of Word in the computer (LLFR-00819).

    Inputs: none.
    Outputs: the path of each file of WORD_FILE_DICT that is there, by its
        name.
    """
    path_dict = {}
    for folder_str in FONT_FOLDER_TUPLE:
        folder_str = os.path.expanduser(os.path.expandvars(folder_str))
        try:
            name_list = os.listdir(folder_str)
        except OSError:
            continue
        # The names have other uppercase letters in each system.
        for name_str in name_list:
            path_dict.setdefault(name_str.lower(),
                                 os.path.join(folder_str, name_str))
    return {font_str: path_dict[file_str]
            for font_str, file_str in WORD_FILE_DICT.items()
            if file_str in path_dict}


@functools.lru_cache(maxsize=None)
def register_fonts() -> bool:
    """Give reportlab the fonts of the documents (LLFR-00819).

    Inputs: none.
    Outputs: True when the computer has the fonts of Word.
    """
    for name_str, file_str in OWN_FILE_DICT.items():
        pdfmetrics.registerFont(TTFont(name_str, os.path.join(
            matplotlib.get_data_path(), "fonts", "ttf", file_str)))
    path_dict = find_word_fonts()
    try:
        for name_str, path_str in path_dict.items():
            pdfmetrics.registerFont(TTFont(name_str, path_str))
    except (OSError, TTFError):
        return False
    return len(path_dict) == len(WORD_FILE_DICT)


def document_fonts(text_str: str) -> DocumentFonts:
    """Choose the fonts of a document (LLFR-00819, LLFR-00820).

    Inputs:
        text_str: all its texts.
    Outputs: the fonts of Word, or DejaVu Sans when they aren't there or
        lack a character of the texts.
    """
    if not register_fonts():
        return OWN_FONTS
    code_set = {ord(letter_str) for letter_str in text_str
                if letter_str.isprintable()}
    return WORD_FONTS if all(
        code_set <= pdfmetrics.getFont(name_str).face.charToGlyph.keys()
        for name_str in WORD_FILE_DICT) else OWN_FONTS
