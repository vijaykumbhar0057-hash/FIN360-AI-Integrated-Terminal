import unittest,tempfile,sqlite3,csv,json,hashlib,sys
from pathlib import Path
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pipeline import build,discover,module_id,rows_csv,spreadsheet_safe,known_metrics,candidates
from terminal import query,shock

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.out=self.root/'central'; self.mod=self.root/'FIN360_Module9_Final'; (self.mod/'output').mkdir(parents=True)
        self.csv=self.mod/'output'/'financial.csv'; self.csv.write_text('company,period,premium_cr,pat_cr,combined_ratio,solvency_ratio,basis\nICICI Lombard,FY25,26833,2508,1.028,2.69,1/n basis\nICICI Lombard,FY26,28712,2772,1.034,2.67,1/n basis\nLIC,FY25,488148,48151,,2.11,Standalone\nLIC,FY26,535984,57419,,2.35,Standalone\n',encoding='utf-8')
        self.config={'test_output':True}
    def tearDown(self): self.tmp.cleanup()
    def runbuild(self): return build(self.root,self.out,self.config)
    def read(self,sql):
        with closing(sqlite3.connect(self.runbuild())) as c: return c.execute(sql).fetchall()
    def test_identify(self): self.assertEqual(module_id('FIN360_Module09_Final'),9); self.assertIsNone(module_id('FIN360_Module10_Final'))
    def test_alias(self): self.assertEqual(module_id('FIN360_AI_financial_valuation'),1)
    def test_nine_slots(self): self.assertEqual(self.read('SELECT COUNT(*) FROM modules'),[(9,)])
    def test_import(self): self.assertEqual(self.read('SELECT COUNT(*) FROM records'),[(4,)])
    def test_no_source_change(self):
        old=self.csv.read_bytes(); self.runbuild(); self.assertEqual(self.csv.read_bytes(),old)
    def test_missing(self): self.assertEqual(self.read("SELECT COUNT(*) FROM modules WHERE status='missing'"),[(8,)])
    def test_ambiguous(self):
        (self.root/'FIN360_Module9_Alternate').mkdir(); self.assertEqual(self.read("SELECT status FROM modules WHERE module_id=9"),[('ambiguous',)])
    def test_override(self):
        (self.root/'FIN360_Module9_Alternate').mkdir(); self.config['module_paths']={'9':self.mod.name}; self.assertEqual(self.read('SELECT COUNT(*) FROM records'),[(4,)])
    def test_bad_override(self):
        self.config['module_paths']={'9':'..'}; self.assertRaises(ValueError,self.runbuild)
    def test_sensitive(self):
        (self.mod/'output'/'risky.csv').write_text('email,value\na@example.invalid,2\n'); self.assertEqual(self.read("SELECT COUNT(*) FROM sources WHERE status='skipped'"),[(1,)])
    def test_raw_skipped(self):
        (self.mod/'data').mkdir(); (self.mod/'data'/'private.csv').write_text('id,value\n1,2\n'); self.assertEqual(self.read('SELECT COUNT(*) FROM records'),[(4,)])
    def test_invalid_csv(self):
        (self.mod/'output'/'bad.csv').write_text('a,b\n1\n'); self.assertEqual(self.read("SELECT COUNT(*) FROM sources WHERE status='skipped'"),[(1,)])
    def test_sqlite(self):
        db=self.mod/'output'/'other.sqlite';
        with closing(sqlite3.connect(db)) as c: c.execute('CREATE TABLE example(x REAL)'); c.execute('INSERT INTO example VALUES(3)'); c.commit()
        old=db.read_bytes(); self.assertEqual(self.read('SELECT COUNT(*) FROM records'),[(5,)]); self.assertEqual(db.read_bytes(),old)
    def test_sidecar(self):
        db=self.mod/'output'/'other.sqlite'; db.write_bytes(b'bad'); Path(str(db)+'-wal').write_bytes(b'busy'); self.assertEqual(self.read("SELECT COUNT(*) FROM sources WHERE status='skipped'"),[(1,)])
    def test_automatic_historical_mapping(self): self.assertEqual(self.read('SELECT COUNT(*) FROM metrics'),[(14,)])
    def test_ratio_fraction(self): self.assertEqual(self.read("SELECT value FROM metrics WHERE metric='Combined ratio' ORDER BY period"),[(1.028,),(1.034,)])
    def test_manual_mapping(self):
        self.config['metric_map']=[dict(module_id=9,relative_path=self.csv.relative_to(self.root).as_posix(),dataset='financial',value_column='premium_cr',metric='Test mapping',unit='INR crore',basis='historical_reported',entity_column='company',period_column='period')]; self.assertEqual(self.read("SELECT COUNT(*) FROM metrics WHERE metric='Test mapping'"),[(4,)])
    def test_mapping_warning(self):
        self.config['metric_map']=[{'metric':'incomplete'}]; self.assertGreaterEqual(self.read("SELECT COUNT(*) FROM checks WHERE status='WARN'")[0][0],1)
    def test_query(self): self.assertEqual(len(query(self.runbuild(),'LIC')['mapped_observations']),6)
    def test_query_no_hallucination(self): self.assertEqual(query(self.runbuild(),'zzzzzzz')['mapped_observations'],[])
    def test_shock(self): self.assertAlmostEqual(shock(100,-25)['scenario_value'],75)
    def test_invalid_shock(self): self.assertRaises(ValueError,shock,100,-101); self.assertRaises(ValueError,shock,float('nan'),10)
    def test_formula_protection(self): self.assertEqual(spreadsheet_safe('=1+1'),"'=1+1")
    def test_outputs(self): self.runbuild(); self.assertTrue((self.out/'dashboard.html').is_file()); self.assertTrue((self.out/'coverage.csv').is_file())
    def test_empty(self): self.csv.unlink(); self.assertEqual(self.read("SELECT status FROM checks WHERE check_name='data availability'"),[('WARN',)])
    def test_rebuild(self): self.runbuild(); self.assertEqual(self.read('SELECT COUNT(*) FROM records'),[(4,)])
    def test_stage12_exact_output(self):
        f=self.root/'FIN360_AI_Stage12'; g=f/'data'/'output'; g.mkdir(parents=True); (g/'actual.csv').write_text('metric,value\nx,1\n'); (f/'data'/'private.csv').write_text('secret,value\nx,1\n'); (g/'fin360.sqlite').touch()
        self.assertEqual({x.name for x in candidates(f)},{'actual.csv','fin360.sqlite'})
    def test_stage12_not_generic(self):
        f=self.mod/'data'/'output'; f.mkdir(parents=True); (f/'private.csv').write_text('x\n1\n'); self.assertNotIn('private.csv',[p.name for p in candidates(self.mod)])
    def test_all_final_folders(self):
        paths={str(i):'FIN360_AI_Stage12' if i==1 else f'FIN360_Module{i}_Final' for i in range(1,10)}
        for i,n in paths.items():
            f=self.root/n/('data/output' if i=='1' else 'output'); f.mkdir(parents=True,exist_ok=True); (f/'small.csv').write_text('x\n1\n'); (self.root/f'FIN360_PowerBI_Module{i}').mkdir()
        self.config['module_paths']=paths
        self.assertEqual(self.read("SELECT COUNT(DISTINCT module_id) FROM sources WHERE status='imported'"),[(9,)])
    def test_coverage_warn(self):
        self.assertEqual(self.read("SELECT status FROM checks WHERE check_name='Module 1 data coverage'"),[('WARN',)])
    def test_schema_inventory(self):
        self.runbuild(); self.assertTrue((self.out/'schema_inventory.csv').is_file())
    def test_manifest_hash(self): self.assertEqual(self.read('SELECT sha256 FROM sources'),[(hashlib.sha256(self.csv.read_bytes()).hexdigest(),)])

if __name__=='__main__': unittest.main()
