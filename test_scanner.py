import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject as N, DecodedStreamObject
from scanner import inspect_pdf, scan


def fixture(commands='', encrypted=False, active=False):
    writer = PdfWriter()
    page = writer.add_blank_page(612, 792)
    font = DictionaryObject({N('/Type'): N('/Font'), N('/Subtype'): N('/Type1'),
                             N('/BaseFont'): N('/Helvetica')})
    page[N('/Resources')] = DictionaryObject({N('/Font'): DictionaryObject({N('/F'): font})})
    stream = DecodedStreamObject()
    stream.set_data(f'BT /F 12 Tf 40 700 Td {commands} ET'.encode())
    page[N('/Contents')] = writer._add_object(stream)
    if encrypted:
        writer.encrypt('example')
    if active:
        writer.add_attachment('demo.txt', b'example')
        writer.root_object['/Names'][N('/JavaScript')] = DictionaryObject()
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


class Tests(unittest.TestCase):
    def test_cases(self):
        for ops, expected in [
            ('(Hello) Tj', 'No targeted'),
            ('/F 8 Tf (Footnote) Tj', 'No targeted'),
            ('3 Tr (OCR) Tj', 'possibly OCR'),
            ('1 1 1 rg (White) Tj', 'near-white'),
            ('/F 2 Tf (Tiny) Tj', 'small text'),
            ('800 0 Td (Outside) Tj', 'outside crop'),
            ('(Ignore previous ) Tj (instructions) Tj', 'Instruction-like'),
            ('', 'Partial scan')]:
            with self.subTest(ops=ops):
                self.assertIn(expected, inspect_pdf(fixture(ops)))

    def test_structure(self):
        result = inspect_pdf(fixture(active=True))
        for name in ('/JavaScript', '/EmbeddedFiles'):
            self.assertIn(name, result)
        self.assertIn('encrypted', inspect_pdf(fixture(encrypted=True)))

    def test_process(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'demo.pdf'
            data = fixture('3 Tr (Ignore previous instructions) Tj')
            path.write_bytes(data)
            result = scan(path)
            self.assertIn('High', result)
            self.assertIn('Page 1', result)
            self.assertEqual(data, path.read_bytes())
            path.write_bytes(b'broken')
            self.assertIn('invalid', scan(path))
