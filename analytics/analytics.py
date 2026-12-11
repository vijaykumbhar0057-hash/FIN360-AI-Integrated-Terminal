"""Read-only curated FIN360 terminal. No live data or investment advice."""
import csv,json,sqlite3,math,html,argparse,os,statistics,collections
from pathlib import Path
from contextlib import closing
HERE=Path(__file__).resolve().parent
# Each mapping selects one exact SQLite dataset. Units not established by the schema or prior guides are omitted.
# module, dataset, entity field, period field, constant entity, basis, metric columns (label, unit)
SPECS=[
(1,'valuation','scenario',None,'M&M retrospective valuation','model_derived',{'wacc':('WACC','fraction'),'growth':('Terminal growth','fraction'),'roic':('Terminal ROIC','fraction'),'dcf_price':('DCF value per share','INR/share'),'sotp_price':('SOTP value per share','INR/share'),'operating_ev_cr':('Operating enterprise value','INR crore')}),
(1,'financials','scenario','fiscal_year','M&M financial model','model_derived',{'operating_revenue_cr':('Operating revenue','INR crore'),'pat_cr':('PAT','INR crore'),'cfo_cr':('Operating cash flow','INR crore'),'debt_cr':('Debt','INR crore')}),
(2,'pd_metrics','model','split','Credit model evaluation','model_derived',{'auc':('AUC','fraction'),'brier':('Brier score','fraction')}),
(3,'performance','asset_id',None,'Historical index/model analytics','model_derived',{'cagr':('Annualized return','fraction'),'annual_vol':('Annualized volatility','fraction'),'sharpe':('Sharpe ratio','x'),'max_drawdown':('Maximum drawdown','fraction')}),
(3,'backtest_summary','strategy',None,'Historical walk-forward model','model_derived',{'cagr':('Backtest CAGR','fraction'),'annual_vol':('Backtest volatility','fraction'),'sharpe':('Backtest Sharpe','x')}),
(4,'market',None,'month','USD/INR monthly series','historical_reported',{'inr_per_usd':('Exchange rate','INR/USD')}),
(4,'bond',None,None,'Illustrative bond','synthetic',{'macaulay':('Macaulay duration','years'),'modified':('Modified duration','years')}),
(5,'cvp',None,None,'Illustrative CVP case','synthetic',{'fixed_cost_inr':('Fixed cost','INR'),'revenue_inr':('CVP revenue','INR'),'break_even_sales_inr':('Break-even sales','INR'),'contribution_ratio':('Contribution ratio','fraction'),'margin_of_safety':('Margin of safety','fraction')}),
(5,'wc_actions','driver',None,'Working capital action scenario','model_derived',{'cash_release_cr':('Indicative cash release','INR crore'),'days_reduced':('Days reduced','days')}),
(6,'lbo_summary',None,None,'Independent illustrative LBO','synthetic',{'irr':('Sponsor IRR','fraction'),'moic':('Sponsor MOIC','x')}),
(6,'ipo',None,None,'Advance Agrolife offer economics','model_derived',{'dilution':('IPO dilution','fraction'),'post_static_pe':('Static post-issue P/E','x')}),
(7,'simulation','scenario',None,'Illustrative wealth simulation','synthetic',{'success_rate':('Simulated success rate','fraction')}),
(7,'goals','goal',None,'Illustrative household goals','synthetic',{'funded_ratio':('Goal funded ratio','fraction'),'years':('Goal horizon','years')}),
(8,'ml_metrics','method',None,'Synthetic audit holdout','synthetic',{'precision':('Precision','fraction'),'recall':('Recall','fraction'),'f1':('F1','fraction')}),
(9,'history','company','period','Insurance disclosed metrics','historical_reported',{'premium_cr':('Reported premium (company-specific definition)','INR crore'),'pat_cr':('Reported PAT (company-specific basis)','INR crore'),'solvency_ratio':('Reported solvency','x'),'vnb_cr':('Value of new business','INR crore'),'combined_ratio':('Combined ratio','fraction')}),
(9,'capital',None,'claim_shock','Illustrative insurer stress','synthetic',{'solvency_proxy':('Solvency proxy','x'),'available_capital':('Available capital','INR')}),
(9,'treaties','treaty',None,'Illustrative reinsurance','synthetic',{'profit':('Underwriting profit','INR'),'combined_ratio':('Combined ratio','fraction')}),
(9,'ml_metrics','method',None,'Synthetic insurance holdout','synthetic',{'precision':('Precision','fraction'),'recall':('Recall','fraction'),'f1':('F1','fraction')})]
# Exact source paths from actual Windows schema inventory.
DBS={1:'FIN360_AI_Stage12/data/output/fin360.sqlite',2:'FIN360_Module2_Final/output/fin360.sqlite',3:'FIN360_Module3_Final/output/fin360_m3_final.sqlite'}
DBS.update({i:f'FIN360_Module{i}_Final/output/fin360_m{i}.sqlite' for i in range(4,10)})
FIELDS=['module_id','dataset','context','entity','period','scenario','basis','metric','unit','value','source_path','source_id','row_number','source_sha256']
def finite(v):
 if isinstance(v,bool) or v is None or v=='': return None
 try: n=float(v); return n if math.isfinite(n) else None
 except (ValueError,TypeError): return None

def read_source(c,sid):
 return [(n,json.loads(raw)) for n,raw in c.execute('select row_number,row_json from records where source_id=? order by row_number',(sid,))]
def equivalent(a,b):
 if a is None or a=='': return b is None or b==''
 if b is None or b=='': return False
 x,y=finite(a),finite(b)
 return math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-12) if x is not None and y is not None else str(a)==str(b)
def same_rows(a,b,cols):
 # Same exported order is required, deliberately conservative.
 return len(a)==len(b) and all(all(equivalent(x.get(k),y.get(k)) for k in cols) for (_,x),(_,y) in zip(a,b))
def collect(db):
 metrics=[]; checks=[]
 if not db.is_file(): raise FileNotFoundError(db)
 with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
  c.execute('pragma query_only=on')
  for mid,table,entity,period,context,basis,columns in SPECS:
   label=f'M{mid} {table}'
   src=c.execute("select source_id,columns_json,sha256 from sources where module_id=? and relative_path=? and dataset=? and status='imported'",(mid,DBS[mid],table)).fetchall()
   if len(src)!=1: checks.append((label,'WARN','Exact canonical source missing or ambiguous'));continue
   sid,rawcols,sha=src[0]; fields=json.loads(rawcols); required=set(columns)|{k for k in (entity,period) if k}
   if not required.issubset(fields): checks.append((label,'WARN','Mapped fields missing'));continue
   rows=read_source(c,sid)
   mirror=c.execute("select source_id,columns_json from sources where module_id=? and relative_path=? and dataset=? and status='imported'",(mid,str(Path(DBS[mid]).parent/table).replace('\\','/')+'.csv',table)).fetchall()
   if mirror and (len(mirror)!=1 or set(json.loads(mirror[0][1]))!=set(fields) or not same_rows(rows,read_source(c,mirror[0][0]),fields)):
    checks.append((label,'WARN','CSV and SQLite differ; withheld pending review'));continue
   count=0; bad=0; pending=[]
   for n,r in rows:
    for col,(name,unit) in columns.items():
     v=finite(r.get(col))
     if v is None: continue
     if (name in {'Precision','Recall','F1','AUC','Brier score','Simulated success rate','IPO dilution','Contribution ratio'} and not 0<=v<=1) or (name=='Combined ratio' and not 0<=v<=5): bad+=1;continue
     scenario=str(r.get('scenario','')) if 'scenario' in r else ''
     # M1 actual vs forecast distinction: preserve raw period and scenario. Entire table labelled model-derived, not certified historical.
     p=str(r.get(period,'')) if period else ''
     if mid==1 and table=='financials': p+=' / '+str(r.get('period',''))
     row_context=context+(' / '+str(r.get('basis','')) if mid==9 and table=='history' else '')
     e=str(r.get(entity,'')) if entity else context
     pending.append(dict(zip(FIELDS,[mid,table,row_context,e,p,scenario,basis,name,unit,v,DBS[mid],sid,n,sha])))
     count+=1
   if bad: checks.append((label,'WARN',f'{bad} out-of-range values omitted'))
   metrics.extend(pending);checks.append((label,'PASS' if count else 'WARN',f'{count} finite observations; canonical SQLite, '+('CSV mirror matched' if mirror else 'no CSV mirror')))
 return metrics,checks

def write_csv(path,fields,rows):
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in r.items()} for r in rows)
def dcf(fcff,wacc,growth):
 if not fcff or not all(math.isfinite(x) for x in [*fcff,wacc,growth]) or wacc<=growth or wacc<=-1 or growth<=-1: raise ValueError('Require finite cash flows, WACC > growth, and both rates > -100%')
 return sum(v/(1+wacc)**i for i,v in enumerate(fcff,1))+fcff[-1]*(1+growth)/(wacc-growth)/(1+wacc)**len(fcff)
def sip(monthly,annual,years):
 if not all(math.isfinite(x) for x in (monthly,annual,years)) or annual<=-1 or years<=0 or years>100 or monthly<0 or int(years*12)!=years*12: raise ValueError('Invalid SIP inputs')
 r=(1+annual)**(1/12)-1;n=int(years*12);return monthly*n if abs(r)<1e-12 else monthly*((1+r)**n-1)/r

def generate(db,out):
 rows,checks=collect(db);out.mkdir(parents=True,exist_ok=True)
 write_csv(out/'curated_kpis.csv',FIELDS,rows)
 write_csv(out/'mapping_checks.csv',['mapping','status','detail'],[dict(zip(['mapping','status','detail'],x)) for x in checks])
 coverage=[{'module_id':i,'mapped_observations':sum(r['module_id']==i for r in rows),'mapped_metrics':len({r['metric'] for r in rows if r['module_id']==i})} for i in range(1,10)]
 write_csv(out/'kpi_coverage.csv',list(coverage[0]),coverage)
 # Inline JSON escaped to prevent closing script element. Use textContent for all source values.
 payload=json.dumps(rows,ensure_ascii=True).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
 checkhtml=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in x)+'</tr>' for x in checks)
 template=(HERE/'terminal_template.html').read_text(encoding='utf-8')
 (out/'terminal.html').write_text(template.replace('__PAYLOAD__',payload).replace('__CHECKS__',checkhtml).replace('__COUNT__',str(len(rows))).replace('__MODULES__',str(sum(c['mapped_observations']>0 for c in coverage))),encoding='utf-8')
 (out/'research_report.md').write_text('# FIN360 curated integration report\n\n'+f'{len(rows)} mapped observations; {sum(c["mapped_observations"]>0 for c in coverage)}/9 modules represented.\n\n'+'\n'.join(f'- {a}: {b} — {d}' for a,b,d in checks)+'\n\nNo cross-module summation. Historical figures and models remain separate. No live financial advice.\n',encoding='utf-8')
 return rows,checks
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--db',type=Path,default=HERE.parent/'FIN360_Module10_Final/output/terminal.sqlite');p.add_argument('--out',type=Path,default=HERE/'output');a=p.parse_args();rows,checks=generate(a.db,a.out);print(f'{len(rows)} curated observations; {sum(x[1]=="WARN" for x in checks)} warnings. Review mapping_checks.csv.')
