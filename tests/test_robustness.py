import ast
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "skills/ai-writing-detector"
sys.path.insert(0, str(ROOT / 'scripts'))
import scan_ai_patterns as scanner
import update_dictionaries as updater

class Tests(unittest.TestCase):
 def test_docx_headers(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.docx'
   with zipfile.ZipFile(p,'w') as z:
    z.writestr('word/document.xml','<w:document xmlns:w="urn:w"><w:p><w:t>Main text</w:t></w:p></w:document>')
    z.writestr('word/header1.xml','<w:hdr xmlns:w="urn:w"><w:p><w:t>Header content</w:t></w:p></w:hdr>')
    z.writestr('word/comments.xml','<w:comments xmlns:w="urn:w"><w:p><w:t>Comment text</w:t></w:p></w:comments>')
   text,_,notes=scanner.load_docx(p)
   self.assertIn('Header content',text)
   self.assertIn('Comment text',text)
   self.assertTrue(any('omitted' in n for n in notes))
 def test_phrase_matches_only_contiguous_words(self):
  d=scanner.ExternalDictionaries(loaded=True,slop_score_bigrams={('quiet','storm')})
  for t in ['quiet and the storm','quiet. The storm']:
   self.assertFalse(scanner.analyze_external_dicts(t,'prose',d,5)[1])
  self.assertTrue(scanner.analyze_external_dicts('quiet storm','prose',d,5)[1])
 def test_pdf_page_locations_and_missing_occurrence(self):
  locations=scanner.extracted_locations('first page\fsecond page has framework',['framework (1)','missing'],True)
  self.assertEqual(len(locations),1)
  self.assertEqual(locations[0]['pdf_page'],2)
 def test_non_english_ocr_argument(self):
  from types import SimpleNamespace
  with patch.object(scanner.shutil,'which',return_value='/fake/tesseract'), patch.object(scanner.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='test',stderr='')) as run:
   scanner.ocr_image(Path('page.png'),'eng+urd')
   self.assertIn('eng+urd',run.call_args.args[0])
 def test_non_ascii_warning(self):
  import subprocess
  proc=subprocess.run([sys.executable,str(ROOT/'scripts/scan_ai_patterns.py'),'--no-external-dicts','--json','--text','یہ ایک نمونہ ہے'],text=True,capture_output=True)
  self.assertEqual(proc.returncode,0)
  self.assertTrue(any('English-oriented' in n for n in json.loads(proc.stdout)['notes']))
 def test_ocr_page_limit_validation(self):
  import subprocess
  cmd=[sys.executable,str(ROOT/'scripts/scan_ai_patterns.py'),'--text','text','--max-ocr-pages']
  for invalid in ('0','201'):
   result=subprocess.run(cmd+[invalid],text=True,capture_output=True)
   self.assertNotEqual(result.returncode,0)
   self.assertIn('between 1 and 200',result.stderr)
 def test_comments_and_strings_not_try_blocks(self):
  _,hits=scanner.analyze_code('# try:\n# try:\n# try:\nx="try:"\n',5)
  self.assertFalse(any('try/catch' in x.label for x in hits))
  src='try:\n pass\nexcept: pass\n'*3
  _,hits=scanner.analyze_code(src,5)
  self.assertTrue(any('try/catch' in x.label and x.count == 3 for x in hits))
 def test_missing_dictionary_is_not_silent(self):
  with tempfile.TemporaryDirectory() as d:
   x=scanner.load_external_dictionaries(Path(d))
   self.assertTrue(any('Missing dictionaries' in n for n in x.notes))
 def test_archive_size_limit(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.docx'
   with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('word/document.xml','x'*(scanner.MAX_MEMBER_BYTES+1))
   with self.assertRaises(ValueError): scanner.load_docx(p)
 def test_update_failure_preserves_old_data(self):
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/'resources';path.mkdir();(path/'original').write_text('unchanged')
   with patch.object(updater.urllib.request,'urlopen',side_effect=OSError('network failed')):
    with self.assertRaises(OSError): updater.download_all(path)
   self.assertEqual((path/'original').read_text(),'unchanged')
 def test_update_stages_complete_valid_set(self):
  from io import BytesIO
  class Response(BytesIO):
   def __enter__(self): return self
   def __exit__(self, *args): self.close()
  files={url:(ROOT/'resources'/name).read_bytes() for name,url in updater.SOURCES}
  with tempfile.TemporaryDirectory() as d:
   target=Path(d)/'resources';target.mkdir();(target/'keep.txt').write_text('keep')
   (target/'discourse.json').write_bytes((ROOT/'resources'/'discourse.json').read_bytes())
   with patch.object(updater.urllib.request,'urlopen',side_effect=lambda req,timeout:Response(files[req.full_url])):
    updater.download_all(target)
   self.assertEqual((target/'keep.txt').read_text(),'keep')
   self.assertTrue(scanner.load_external_dictionaries(target).loaded)
 def test_invalid_docx_does_not_produce_partial_success(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'bad.docx'
   with zipfile.ZipFile(p,'w') as z:
    z.writestr('word/document.xml','<bad')
   with self.assertRaises(ValueError): scanner.load_docx(p)
 def test_mixed_pdf_ocr_with_real_tools(self):
  import shutil
  if any(not shutil.which(x) for x in ('pdftotext','pdftoppm','tesseract')):
   self.skipTest('Poppler or Tesseract not installed')
  try:
   from PIL import Image, ImageDraw, ImageFont
   from reportlab.pdfgen import canvas
   from reportlab.lib.utils import ImageReader
  except ImportError:
   self.skipTest('Pillow or reportlab not installed')
  font=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
  if not font.exists(): self.skipTest('test font not installed')
  with tempfile.TemporaryDirectory() as d:
   img=Image.new('RGB',(1000,150),'white')
   ImageDraw.Draw(img).text((20,30),'Second page contains image words',fill='black',font=ImageFont.truetype(str(font),40))
   pdf=Path(d)/'mixed.pdf'
   c=canvas.Canvas(str(pdf));c.drawString(50,700,'First searchable page');c.showPage()
   c.drawImage(ImageReader(img),30,600,width=550,height=85);c.save()
   text,_,notes=scanner.load_pdf(pdf)
   self.assertIn('First searchable page',text)
   self.assertIn('Second page',text)
   self.assertTrue(any('OCR was attempted' in n for n in notes))
 def test_input_character_limit(self):
  import subprocess
  proc=subprocess.run([sys.executable,str(ROOT/'scripts/scan_ai_patterns.py'),'--no-external-dicts','-'],
                      input='x'*(scanner.MAX_TEXT_CHARS+1),text=True,capture_output=True)
  self.assertEqual(proc.returncode,1)
  self.assertIn('limit',proc.stderr)

if __name__=='__main__': unittest.main()
