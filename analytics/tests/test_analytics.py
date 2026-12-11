import unittest,tempfile,sqlite3,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import analytics as a
class Tests(unittest.TestCase):
 def test_equivalence(self): self.assertTrue(a.equivalent('1.00000000000001',1));self.assertFalse(a.equivalent('x','y'))
 def test_null(self): self.assertTrue(a.equivalent('',None));self.assertFalse(a.equivalent('',0));self.assertIsNone(a.finite('nan'))
 def test_dcf(self): self.assertAlmostEqual(a.dcf([100],.1,0),1000)
 def test_invalid_dcf(self):
  with self.assertRaises(ValueError): a.dcf([100],.05,.05)
 def test_sip(self): self.assertEqual(a.sip(5000,0,10),600000)
 def test_sip_invalid(self):
  with self.assertRaises(ValueError): a.sip(5000,-1,10)
 def test_integration(self):
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/'terminal.sqlite';c=sqlite3.connect(db);c.executescript('create table sources(source_id,module_id,relative_path,dataset,status,columns_json,sha256);create table records(source_id,row_number,row_json);')
   cols=['method','precision','recall','f1'];r={'method':'Rule','precision':1,'recall':1,'f1':1};path=a.DBS[8]
   for sid,p in [(1,path),(2,path.rsplit('/',1)[0]+'/ml_metrics.csv')]:
    c.execute('insert into sources values(?,?,?,?,?,?,?)',(sid,8,p,'ml_metrics','imported',json.dumps(cols),'test'));c.execute('insert into records values(?,?,?)',(sid,1,json.dumps(r)))
   c.commit();before=db.read_bytes();rows,checks=a.generate(db,Path(td)/'out');self.assertEqual(len(rows),3);self.assertEqual({r['source_id'] for r in rows},{1});self.assertEqual(before,db.read_bytes());self.assertIn('3', (Path(td)/'out/terminal.html').read_text());self.assertTrue(any(x[1]=='WARN' for x in checks));c.execute('update records set row_json=? where source_id=2',(json.dumps(dict(r,f1=.5)),));c.commit();self.assertEqual(a.collect(db)[0],[]);c.close()
if __name__=='__main__':unittest.main()
