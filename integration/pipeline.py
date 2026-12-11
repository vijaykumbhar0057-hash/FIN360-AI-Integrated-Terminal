"""Read-only FIN360 module integration. Python 3.10+ standard library."""
from pathlib import Path
import argparse, csv, sqlite3, json, re, hashlib, html, datetime, math, os, tempfile, sys
from contextlib import closing

HERE=Path(__file__).resolve().parent
TITLES={1:'Financial valuation',2:'Credit risk and lending',3:'Asset management',4:'Treasury and forex',5:'Financial planning and analysis',6:'Investment banking',7:'Wealth management and financial planning',8:'Accounting, audit and fraud analytics',9:'Insurance and actuarial analytics'}
ALIASES={1:('financial_valuation','financial-valuation'),2:('credit_risk','credit-risk'),3:('asset_management','asset-management'),4:('treasury_forex','treasury-forex'),6:('investment_banking','investment-banking'),8:('accounting_audit','accounting-audit'),9:('insurance_actuarial','insurance-actuarial')}
SKIP={'legacy','tests','test','docs','screenshots','powerbi','github_portfolio','backups','.git','.venv','venv','__pycache__','node_modules','data','inputs','raw','source','sources'}
OUTPUT_DIRS={'output','outputs','results','exports','powerbi_data','powerbi_ready','bi_data','datasets','dashboard_data'}
MAX_BYTES=32*1024*1024; MAX_ROWS=10000; MAX_TOTAL=100000; MAX_TABLES=200; MAX_COLS=100; MAX_CELL=4096
SENSITIVE=re.compile(r'password|passwd|secret|token|api[_ -]?key|email|phone|address|aadhaar|aadhar|passport|policyholder|customer[_ -]?(name|id)|account[_ -]?(number|no)|pan[_ -]?(number|no)|bank[_ -]?account',re.I)
IDENT=re.compile(r'^[A-Za-z_][A-Za-z0-9_ ]{0,99}$')

def stamp(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def qident(s): return '"'+s.replace('"','""')+'"'
def hashfile(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
def within(p,root):
    try: p.resolve().relative_to(root.resolve()); return True
    except (ValueError,OSError): return False
def safe_path(p,root):
    if not within(p,root): return False
    try:
        for item in [p,*p.parents]:
            if item == root: break
            if item.is_symlink() or (hasattr(item,'is_junction') and item.is_junction()): return False
        return True
    except OSError: return False

def module_id(name):
    s=name.lower(); m=re.search(r'(?:module[ _-]*|(?:^|[_-])m)(0?[1-9])(?!\d)',s)
    if m: return int(m.group(1))
    hits=[i for i,a in ALIASES.items() if any(x in s for x in a)]
    return hits[0] if len(hits)==1 else None

def discover(root, overrides=None):
    result={i:[] for i in TITLES}; overrides=overrides or {}
    for p in sorted(root.iterdir(),key=lambda p:p.name.lower()):
        if not p.is_dir() or not safe_path(p,root) or p.name.lower() in SKIP or 'backup' in p.name.lower(): continue
        i=module_id(p.name)
        if i: result[i].append(p)
    for key,value in overrides.items():
        i=int(key)
        if i not in result: raise ValueError('Unknown module '+key)
        p=(root/value).resolve()
        if p==root.resolve() or not p.is_dir() or not safe_path(root/value,root) or p==HERE or within(HERE,p): raise ValueError('Unsafe module override: '+value)
        result[i]=[p]
    return result

def candidates(folder):
    # Exact known Stage 12 layout: only its generated data/output subtree.
    # All other input/data directories remain excluded.
    if folder.name.lower()=='fin360_ai_stage12':
        generated=folder/'data'/'output'
        if generated.is_dir() and safe_path(generated,folder):
            yield from candidates(generated)
            # CSVs directly in the generated folder (not eligible at a generic root).
            for f in sorted(generated.glob('*.csv')):
                if f.is_file() and safe_path(f,folder) and not SENSITIVE.search(f.name): yield f
    for base,dirs,files in os.walk(folder,followlinks=False):
        p=Path(base); depth=len(p.relative_to(folder).parts)
        dirs[:]=[d for d in sorted(dirs) if d.lower() not in SKIP and not d.startswith('.') and 'backup' not in d.lower() and depth<4 and safe_path(p/d,folder)]
        for name in sorted(files):
            f=p/name; ext=f.suffix.lower()
            if ext not in {'.csv','.sqlite','.sqlite3','.db'} or not safe_path(f,folder): continue
            if SENSITIVE.search(name): continue
            # Never ingest original input directories. Root SQLite outputs or generated output directories only.
            if depth==0 and ext in {'.sqlite','.sqlite3','.db'} or any(part.lower() in OUTPUT_DIRS for part in p.relative_to(folder).parts): yield f

def value_text(v):
    if isinstance(v,bytes): return '[binary omitted]'
    if v is None: return None
    if isinstance(v,float) and not math.isfinite(v): return str(v)
    if isinstance(v,str) and len(v)>MAX_CELL: raise ValueError('cell length cap exceeded')
    return v

def rows_csv(p):
    with p.open('r',encoding='utf-8-sig',newline='') as f:
        reader=csv.reader(f); cols=next(reader,[])
        if not cols or len(cols)>MAX_COLS or len(set(cols))!=len(cols) or any(not c or len(c)>200 for c in cols): raise ValueError('invalid CSV headers')
        if any(SENSITIVE.search(c) for c in cols): raise ValueError('potential sensitive column; skipped entire dataset')
        rows=[]
        for row in reader:
            if len(row)!=len(cols): raise ValueError('inconsistent CSV field count')
            if len(rows)>=MAX_ROWS: raise ValueError('row cap exceeded; not partially imported')
            rows.append([value_text(v) for v in row])
        return cols,rows

def tables_sqlite(p):
    # Immutable is only safe for quiescent snapshots; refuse databases with active journal sidecars.
    for suffix in ('-wal','-journal','-shm'):
        if Path(str(p)+suffix).exists(): raise ValueError('SQLite sidecar present; close source module before retry')
    with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as c:
        c.execute('PRAGMA query_only=ON'); c.execute('PRAGMA trusted_schema=OFF')
        names=c.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
        if len(names)>MAX_TABLES: raise ValueError('table cap exceeded')
        for name,ddl in names:
            if not ddl or 'VIRTUAL TABLE' in ddl.upper() or SENSITIVE.search(name): continue
            try:
                cols=[x[1] for x in c.execute('PRAGMA table_info('+qident(name)+')')]
                if not cols or len(cols)>MAX_COLS or len(set(cols))!=len(cols): raise ValueError('invalid table schema')
                if any(SENSITIVE.search(col) for col in cols): raise ValueError('potential sensitive column; skipped entire dataset')
                data=c.execute('SELECT '+','.join(qident(x) for x in cols)+' FROM '+qident(name)+' LIMIT ?', (MAX_ROWS+1,)).fetchall()
                if len(data)>MAX_ROWS: raise ValueError('row cap exceeded; not partially imported')
                yield name,cols,[[value_text(v) for v in r] for r in data],None
            except (sqlite3.Error,ValueError) as e: yield name,[],[],str(e)

SCHEMA='''CREATE TABLE modules(module_id INTEGER PRIMARY KEY,title TEXT,status TEXT,folder TEXT,detail TEXT);
CREATE TABLE sources(source_id INTEGER PRIMARY KEY,module_id INTEGER,relative_path TEXT,dataset TEXT,sha256 TEXT,imported_at TEXT,status TEXT,detail TEXT,row_count INTEGER,columns_json TEXT,FOREIGN KEY(module_id) REFERENCES modules(module_id));
CREATE TABLE records(source_id INTEGER,row_number INTEGER,row_json TEXT,PRIMARY KEY(source_id,row_number),FOREIGN KEY(source_id) REFERENCES sources(source_id));
CREATE TABLE metrics(metric_id INTEGER PRIMARY KEY,module_id INTEGER,source_id INTEGER,row_number INTEGER,metric TEXT,entity TEXT,period TEXT,unit TEXT,basis TEXT,value REAL,FOREIGN KEY(source_id,row_number) REFERENCES records(source_id,row_number));
CREATE TABLE checks(check_name TEXT,status TEXT,detail TEXT);
CREATE UNIQUE INDEX metric_unique ON metrics(source_id,row_number,metric,entity,period,unit,basis); CREATE INDEX records_source ON records(source_id); CREATE INDEX metrics_name ON metrics(metric);'''

def numeric(x):
    if isinstance(x,bool) or x is None: raise ValueError('not numeric')
    v=float(x)
    if not math.isfinite(v): raise ValueError('non-finite')
    return v

def metric_map(c,mapping):
    """Explicit semantics only; no inferred units, periods or financial aggregates."""
    for m in mapping:
        try:
            required=['module_id','relative_path','dataset','value_column','metric','unit','basis']
            if not all(k in m for k in required): raise ValueError('mapping missing required field')
            if m['basis'] not in ('historical_reported','synthetic','model_derived','unknown'): raise ValueError('invalid basis')
            if not str(m['unit']).strip() or not str(m['metric']).strip(): raise ValueError('empty unit or metric')
            src=c.execute('SELECT source_id,columns_json FROM sources WHERE module_id=? AND relative_path=? AND dataset=? AND status=?',(m['module_id'],m['relative_path'],m['dataset'],'imported')).fetchone()
            if not src: raise ValueError('source missing or skipped')
            sid,cols=src; cols=json.loads(cols)
            fields=[m['value_column']]+[m[k] for k in ('entity_column','period_column') if m.get(k)]+list(m.get('filters',{}))
            if any(k not in cols for k in fields): raise ValueError('mapped column missing')
            count=0; pending=[]
            for n,raw in c.execute('SELECT row_number,row_json FROM records WHERE source_id=? ORDER BY row_number',(sid,)):
                row=json.loads(raw)
                if any(str(row[k])!=str(v) for k,v in m.get('filters',{}).items()): continue
                try: v=numeric(row[m['value_column']])
                except (ValueError,TypeError): continue
                entity=str(row[m['entity_column']]) if m.get('entity_column') else str(m.get('entity','Unspecified'))
                period=str(row[m['period_column']]) if m.get('period_column') else str(m.get('period','Unspecified'))
                pending.append((m['module_id'],sid,n,m['metric'],entity,period,m['unit'],m['basis'],v)); count+=1
            if not count: raise ValueError('no finite matching numeric rows')
            c.executemany('INSERT OR IGNORE INTO metrics(module_id,source_id,row_number,metric,entity,period,unit,basis,value) VALUES(?,?,?,?,?,?,?,?,?)',pending)
            c.execute('INSERT INTO checks VALUES(?,?,?)',('mapping '+m['metric'],'PASS',str(count)+' numeric rows; user-declared semantics'))
        except (ValueError,KeyError,TypeError,sqlite3.Error) as e: c.execute('INSERT INTO checks VALUES(?,?,?)',('metric mapping','WARN',str(e)))

def known_metrics(c):
    """Recognize only the exact Module 9 public disclosure schema in the exported report.
    Prefer SQLite to CSV only when they are identical across the full dataset. Otherwise leave unmapped.
    """
    required={'company','period','premium_cr','pat_cr','combined_ratio','solvency_ratio','basis'}
    candidates=[]
    for sid,path,name,cols in c.execute("SELECT source_id,relative_path,dataset,columns_json FROM sources WHERE module_id=9 AND status='imported'"):
        if not required.issubset(set(json.loads(cols))): continue
        rows=[json.loads(r[0]) for r in c.execute('SELECT row_json FROM records WHERE source_id=? ORDER BY row_number',(sid,))]
        if not rows or any(r.get('company') not in ('ICICI Lombard','LIC') or r.get('period') not in ('FY25','FY26') or not r.get('basis') for r in rows): continue
        keys=[(r['company'],r['period']) for r in rows]
        if len(keys)!=4 or len(set(keys))!=4: continue
        # Check basis text as well as values; no acceptance of unrelated synthetic case.
        if any(('1/n' not in r['basis'].lower() if r['company']=='ICICI Lombard' else 'standalone' not in r['basis'].lower()) for r in rows): continue
        def norm(v):
            if v is None or v=='': return None
            try: return numeric(v)
            except (ValueError,TypeError): return str(v)
        signature=sorted([tuple(norm(r[k]) for k in sorted(required)) for r in rows], key=lambda t: repr(t))
        candidates.append((path,name,signature))
    if not candidates: return []
    if any(x[2]!=candidates[0][2] for x in candidates):
        c.execute('INSERT INTO checks VALUES(?,?,?)',('M9 historical mapping','WARN','Conflicting candidate datasets; map after review')); return []
    path,name,_=sorted(candidates,key=lambda x:(Path(x[0]).suffix.lower()=='.csv',x[0],x[1]))[0]
    result=[]
    for company,metrics in [('ICICI Lombard',[('premium_cr','Gross direct premium income','INR crore'),('pat_cr','PAT (1/n basis)','INR crore'),('combined_ratio','Combined ratio','fraction'),('solvency_ratio','Solvency ratio','x')]),('LIC',[('premium_cr','Total premium income','INR crore'),('pat_cr','Standalone PAT','INR crore'),('solvency_ratio','Solvency ratio','x')])]:
        for col,label,unit in metrics:
            # Ratio scale is unknown from a raw column alone: only recognize known plausible decimal range.
            if col=='combined_ratio':
                rows=[json.loads(r[0]) for r in c.execute('SELECT row_json FROM records JOIN sources USING(source_id) WHERE relative_path=? AND dataset=?',(path,name))]
                try:
                    if any(not 0<numeric(r[col])<5 for r in rows if r['company']==company): continue
                except (ValueError,TypeError): continue
            result.append(dict(module_id=9,relative_path=path,dataset=name,value_column=col,metric=label,unit=unit,basis='historical_reported',entity_column='company',period_column='period',filters={'company':company}))
    return result

def build(root,out,config):
    root=root.resolve(); out=out.resolve()
    if not root.is_dir(): raise ValueError('FIN360 root missing')
    if out==root or not within(out,HERE) and not config.get('test_output'): raise ValueError('output must be within Module 10 directory')
    out.mkdir(parents=True,exist_ok=True); tmp=out/'terminal.build.sqlite'; target=out/'terminal.sqlite'
    if tmp.exists(): tmp.unlink()
    found=discover(root,config.get('module_paths')); total=0
    try:
        with closing(sqlite3.connect(tmp)) as c:
            c.execute('PRAGMA foreign_keys=ON'); c.executescript(SCHEMA)
            for i,folders in found.items():
                title=TITLES[i]; detail=''; folder=''; status='missing'
                if len(folders)>1: status='ambiguous'; detail=' | '.join(p.name for p in folders)
                if len(folders)==1:
                    f=folders[0]; folder=f.relative_to(root).as_posix(); status='discovered'; detail='Local folder identified; not a validation of original module'
                    for readme in [f/'README.md',f/'README.txt']:
                        if readme.is_file() and safe_path(readme,f):
                            try:
                                with readme.open(encoding='utf-8-sig') as fd: first=fd.readline(400).strip().lstrip('# ').strip()
                                if first: title=first
                            except (OSError,UnicodeError): pass
                            break
                c.execute('INSERT INTO modules VALUES(?,?,?,?,?)',(i,title,status,folder,detail))
                if status!='discovered': continue
                for p in candidates(folders[0]):
                    rel=p.relative_to(root).as_posix(); sha=''; local=[]
                    try:
                        if p.stat().st_size>MAX_BYTES: raise ValueError('file size cap exceeded')
                        sha=hashfile(p)
                        if p.suffix.lower()=='.csv':
                            cols,rows=rows_csv(p); local=[(p.stem,cols,rows,None)]
                        else:
                            # Bound memory even for databases containing many tables.
                            remaining=MAX_TOTAL-total
                            for item in tables_sqlite(p):
                                name,cols,rows,err=item
                                if not err and len(rows)>remaining: item=(name,cols,[],'global row cap exceeded')
                                elif not err: remaining-=len(rows)
                                local.append(item)
                        if hashfile(p)!=sha or any(Path(str(p)+s).exists() for s in ('-wal','-journal','-shm')): raise ValueError('source changed during import; retry when closed')
                        if not local: raise ValueError('no eligible datasets')
                    except (OSError,ValueError,sqlite3.Error,UnicodeError,csv.Error) as e: local=[(p.stem,[],[],str(e))]
                    for name,cols,rows,err in local:
                        if not err and total+len(rows)>MAX_TOTAL: err='global row cap exceeded'
                        if err: rows=[]
                        cur=c.execute('INSERT INTO sources(module_id,relative_path,dataset,sha256,imported_at,status,detail,row_count,columns_json) VALUES(?,?,?,?,?,?,?,?,?)',(i,rel,name,sha,stamp(),'skipped' if err else 'imported',err or '',len(rows),json.dumps(cols)))
                        sid=cur.lastrowid
                        c.executemany('INSERT INTO records VALUES(?,?,?)',[(sid,j,json.dumps(dict(zip(cols,row)),ensure_ascii=False,allow_nan=False)) for j,row in enumerate(rows,1)]); total+=len(rows)
            metric_map(c,known_metrics(c)+config.get('metric_map',[]))
            for mid in TITLES:
                n,skipped=c.execute("SELECT COALESCE(SUM(CASE WHEN status='imported' THEN row_count ELSE 0 END),0), COALESCE(SUM(CASE WHEN status='skipped' THEN 1 ELSE 0 END),0) FROM sources WHERE module_id=?",(mid,)).fetchone()
                c.execute('INSERT INTO checks VALUES(?,?,?)',(f'Module {mid} data coverage','PASS' if n>0 else 'WARN',f'{n} imported rows; {skipped} skipped datasets; not financial validation'))
                if skipped: c.execute('INSERT INTO checks VALUES(?,?,?)',(f'Module {mid} skipped datasets','WARN',f'{skipped} datasets skipped; review sources.csv'))
            for name,ok,detail in [('foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall(),'No dangling source records'),('row reconciliation',c.execute('SELECT COALESCE(SUM(row_count),0) FROM sources').fetchone()[0]==c.execute('SELECT COUNT(*) FROM records').fetchone()[0],'Manifest rows equal imported records'),('module coverage',c.execute('SELECT COUNT(*) FROM modules').fetchone()[0]==9,'Nine expected module slots; see individual data coverage checks'),('data availability',total>0,'Zero imported rows is a warning, not a financial success')]:
                c.execute('INSERT INTO checks VALUES(?,?,?)',(name,'PASS' if ok else ('WARN' if name=='data availability' else 'FAIL'),detail))
            if c.execute("SELECT COUNT(*) FROM checks WHERE status='FAIL'").fetchone()[0]: raise RuntimeError('Integration validation failed')
            c.commit()
        os.replace(tmp,target)
    finally:
        if tmp.exists(): tmp.unlink()
    export(target,out)
    return target

REPORTS={'modules':'SELECT * FROM modules ORDER BY module_id','sources':'SELECT * FROM sources ORDER BY module_id,relative_path,dataset','metrics':'SELECT * FROM metrics ORDER BY module_id,metric,entity,period','schema_inventory':"SELECT module_id,relative_path,dataset,status,detail,row_count,columns_json FROM sources ORDER BY module_id,relative_path,dataset",'checks':'SELECT * FROM checks','coverage':"SELECT m.module_id,m.title,m.status,COUNT(s.source_id) AS datasets,COALESCE(SUM(CASE WHEN s.status='imported' THEN 1 ELSE 0 END),0) AS imported_datasets,COALESCE(SUM(s.row_count),0) AS imported_rows FROM modules m LEFT JOIN sources s ON m.module_id=s.module_id GROUP BY m.module_id ORDER BY m.module_id"}
def spreadsheet_safe(v):
    return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@','\t','\r')) else v

def export(db,out):
    results={}
    with closing(sqlite3.connect(db)) as c:
        for name,query in REPORTS.items():
            cursor=c.execute(query); headers=[x[0] for x in cursor.description]; rows=cursor.fetchall(); results[name]=(headers,rows)
            with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f); w.writerow(headers); w.writerows([[spreadsheet_safe(v) for v in r] for r in rows])
    esc=lambda v:html.escape('' if v is None else str(v))
    sections=[]
    for name,(headers,rows) in results.items():
        body=''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in r)+'</tr>' for r in rows[:500]); note=f'<p>Showing {min(500,len(rows))} of {len(rows)} rows. Full CSV is local.</p>'
        sections.append('<section><h2>'+name.title()+'</h2>'+note+'<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+body+'</tbody></table></div></section>')
    (out/'dashboard.html').write_text('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>FIN360 Terminal</title><style>body{font:15px system-ui;background:#edf2f7;color:#17324d;margin:0}header{background:#132c44;color:white;padding:28px}main{max-width:1500px;margin:auto;padding:24px}section{background:white;border-radius:12px;padding:20px;margin-bottom:20px}.scroll{overflow:auto;max-height:480px}table{border-collapse:collapse;width:100%}th,td{padding:10px;text-align:left;border-bottom:1px solid #dbe4ec;white-space:nowrap}th{position:sticky;top:0;background:#e3ecf4}input{padding:12px;width:min(90%,400px)}a{color:#205c82}</style><header><h1>FIN360 AI | Module 10</h1><p>Local financial intelligence · provenance-first integration</p></header><main><p>Module coverage is not financial validation. Historical, synthetic and model-derived values must remain separate. No automatic aggregation across incompatible units or periods.</p><input id="q" placeholder="Filter visible table rows" oninput="for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())"><p>'''+ ' · '.join(f'<a href="{n}.csv">{n.title()} CSV</a>' for n in REPORTS)+ '</p>'+''.join(sections)+'</main></html>',encoding='utf-8')
    (out/'report.md').write_text('# FIN360 Integration Report\n\nGenerated '+stamp()+'\n\n'+ '\n'.join(f'- Module {r[0]}: {r[2]}, {r[4]} imported datasets, {r[5]} rows' for r in results['coverage'][1])+'\n\nMapped KPI observations: '+str(len(results['metrics'][1]))+'\n\nNo investment recommendation, no cross-unit aggregation, no certification. Review source manifests and warnings.\n',encoding='utf-8')

def main():
    a=argparse.ArgumentParser(); a.add_argument('--root',type=Path,default=HERE.parent); a.add_argument('--out',type=Path,default=HERE/'output'); a.add_argument('--config',type=Path,default=HERE/'config.json'); args=a.parse_args()
    cfg=json.loads(args.config.read_text(encoding='utf-8')) if args.config.exists() else {}
    if 'test_output' in cfg: raise ValueError('test-only flag not permitted in CLI')
    db=build(args.root,args.out,cfg); print('Integration snapshot:',db); print('Review output/dashboard.html and coverage.csv. Missing/ambiguous modules are not silently treated as zero.')
if __name__=='__main__': main()
