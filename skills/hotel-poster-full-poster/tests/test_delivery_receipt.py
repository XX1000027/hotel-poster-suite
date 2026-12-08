import sys,json,hashlib,tempfile,unittest,struct,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from poster_delivery_receipt import delivery_errors,png_dimensions
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
def png(w=790,h=2):return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+b'\xff\xff\xff'*w)*h))+chunk(b'IEND',b'')
class DeliveryReceipt(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name);self.im=self.p/'out.png';self.im.write_bytes(png());self.html=self.p/'index.html';self.html.write_text('<main class="poster">test</main>');self.asset=self.p/'font.bin';self.asset.write_bytes(b'font')
  self.proof={'version':1,'status':'captured','selector':'.poster','html':{'path':str(self.html),'sha256':sha(self.html)},'png':{'path':str(self.im),'sha256':sha(self.im)},'capture':{'width':790,'height':2},'resources':[{'path':str(x),'sha256':sha(x)} for x in [self.html,self.asset]]}
  self.report={'version':2,'mode':'export-only','deliveryStatus':'ready','capture':{'status':'passed'},'html':self.proof['html'].copy(),'png':dict(self.proof['png'],width=790,height=2),'diagnostics':{'status':'failed','blocksExport':False}}
  self.save()
 def tearDown(self):self.tmp.cleanup()
 def save(self):
  Path(str(self.im)+'.delivery.json').write_text(json.dumps(self.report));Path(str(self.im)+'.provenance.json').write_text(json.dumps(self.proof))
 def test_failed_diagnostics_do_not_override_valid_capture(self):self.assertEqual(delivery_errors(self.im,self.html),[])
 def test_missing_plan_does_not_block_valid_capture(self):self.assertEqual(delivery_errors(self.im),[])
 def test_changed_html_blocks(self):self.html.write_text('changed');self.assertTrue(delivery_errors(self.im))
 def test_changed_resource_blocks(self):self.asset.write_bytes(b'new');self.assertTrue(delivery_errors(self.im))
 def test_missing_receipt_blocks(self):Path(str(self.im)+'.delivery.json').unlink();self.assertTrue(delivery_errors(self.im))
 def test_capture_failed_blocks(self):self.report['deliveryStatus']='capture-failed';self.save();self.assertTrue(delivery_errors(self.im))
 def test_wrong_html_binding_blocks(self):self.assertTrue(delivery_errors(self.im,self.p/'other.html'))
 def test_wrong_dimensions_blocks(self):self.report['png']['width']=800;self.save();self.assertTrue(delivery_errors(self.im))
 def test_corrupt_png_blocks_even_with_updated_hashes(self):
  self.im.write_bytes(png()[:-5]);self.report['png']['sha256']=self.proof['png']['sha256']=sha(self.im);self.save();self.assertTrue(delivery_errors(self.im))
 def test_bad_pixel_stream_blocks(self):
  im=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',790,2,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'bad'))+chunk(b'IEND',b'')
  with self.assertRaises(ValueError):png_dimensions(im)
 def test_changed_png_blocks(self):self.im.write_bytes(png(h=3));self.assertTrue(delivery_errors(self.im))
if __name__=='__main__':unittest.main()
