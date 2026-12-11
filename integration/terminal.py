"""Local deterministic research assistant and scenario tool; not an LLM."""
import argparse,sqlite3,json,math
from contextlib import closing
from pathlib import Path
from pipeline import HERE,numeric

def query(db,term):
    if not db.is_file(): raise FileNotFoundError('Run START_FIN360_M10.bat first')
    term=term.strip()
    if not term: raise ValueError('Enter a company, metric or dataset keyword')
    pattern='%'+term.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
    with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
        c.row_factory=sqlite3.Row
        metrics=[dict(r) for r in c.execute("SELECT m.*,s.relative_path,s.dataset FROM metrics m JOIN sources s USING(source_id) WHERE (m.metric||' '||m.entity||' '||m.period) LIKE ? ESCAPE '\\' ORDER BY m.module_id,m.metric,m.entity,m.period LIMIT 100",(pattern,))]
        sources=[dict(r) for r in c.execute("SELECT module_id,relative_path,dataset,row_count,status FROM sources WHERE (relative_path||' '||dataset) LIKE ? ESCAPE '\\' ORDER BY module_id LIMIT 100",(pattern,))]
    return {'query':term,'mapped_observations':metrics,'matching_datasets':sources,'note':'Exact keyword search of local metadata and explicitly mapped observations. No generated facts. Empty matches do not mean zero financial value.'}

def shock(base,pct):
    base=numeric(base); pct=numeric(pct)
    if pct < -100: raise ValueError('Percentage change below -100% not supported for this simple multiplier')
    new=base*(1+pct/100)
    if not math.isfinite(new): raise ValueError('Scenario overflow')
    return {'base':base,'percentage_change':pct,'scenario_value':new,'absolute_change':new-base,'note':'Illustrative single-variable sensitivity, same units as base; not a forecast or full financial model.'}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',type=Path,default=HERE/'output'/'terminal.sqlite'); sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('ask'); a.add_argument('keyword'); b=sub.add_parser('shock'); b.add_argument('base',type=float); b.add_argument('percent',type=float)
    args=p.parse_args(); print(json.dumps(query(args.db,args.keyword) if args.action=='ask' else shock(args.base,args.percent),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
