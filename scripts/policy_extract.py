"""Local PDF text worker. Run only through policy_index.py with a verified input file."""

import json
import sys
from importlib.metadata import version


def main():
    import pypdfium2 as pdf

    if version("pypdfium2") != sys.argv[2]:
        raise ValueError("Unexpected PDFium binding version")
    pages = []
    with pdf.PdfDocument(sys.argv[1]) as document:
        for number in range(len(document)):
            page = document[number]
            try:
                text = page.get_textpage()
                try:
                    pages.append(text.get_text_bounded())
                finally:
                    text.close()
            finally:
                page.close()
    json.dump(pages, sys.stdout, ensure_ascii=True)


if __name__ == "__main__":
    main()
