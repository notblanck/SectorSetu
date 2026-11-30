"""Tests for source text encodings found in the CSV export."""

import unittest

from scrape import decode_source_text


class SourceTextTest(unittest.TestCase):
    def test_utf8_byte_literal(self):
        source = "कृषि\nCafé"
        self.assertEqual(decode_source_text(repr(source.encode("utf-8"))), source)

    def test_windows_1252_byte_literal(self):
        source = "Details\n• Funding"
        self.assertEqual(decode_source_text(repr(source.encode("cp1252"))), source)

    def test_plain_text_keeps_spaces_and_newlines(self):
        source = " Original text.\n "
        self.assertEqual(decode_source_text(source), source)


if __name__ == "__main__":
    unittest.main()
