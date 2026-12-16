from io import BytesIO
from zipfile import ZipFile
from collections import Counter,defaultdict
import math,random,openpyxl
from pathlib import Path
import pandas as pd
from datetime import date,datetime

actions={'E':'Pull in','D':'Push out','X':'Cancel','PD':'Pending','QE':'Qty / expedite','':'No action','0':'No action','O':'No action'}
def clean(x):
    return '' if x is None else str(x).strip()
def number(v):
    n=float(v)
    if not math.isfinite(n):raise ValueError('Invalid quantity or value')
    return n
def key(po,item,mat):
    k=(clean(po),clean(item).lstrip('0') or ('0' if clean(item) else ''),clean(mat))
    if not all(k):raise ValueError('A weekly or receipt row lacks PO, item or material.')
    return k
def limited(z,cap):
    if sum(i.file_size for i in z.infolist())>cap or len(z.infolist())>2000:raise ValueError('Archive too large. Use smaller exports.')
def load(files):
    inputs={}
    def put(name,content):
        n=Path(name).name.lower()
        if not n.endswith('.xlsx') or n.startswith('~'):return
        kind=next((k for k,v in [('delete','delete'),('gr','gr '),('ref','cancellation'),('a','wk01'),('b','wk02')] if v in n.replace('_',' ')),None)
        if kind:
            if kind in inputs:raise ValueError('Multiple files for '+kind)
            inputs[kind]=content
    for name,content in files:
        if name.lower().endswith('.zip'):
            with ZipFile(BytesIO(content)) as z:
                limited(z,60000000)
                for m in z.infolist():
                    if m.filename.lower().endswith('.xlsx'):put(m.filename,z.read(m))
        else:put(name,content)
    if not {'a','b','delete','gr'}<=inputs.keys():raise ValueError('Include WK01, WK02, Delete and GR workbooks. See file names in the guide.')
    def read(k,sheet=None):
        buf=BytesIO(inputs[k])
        with ZipFile(buf) as z:limited(z,125000000)
        book=openpyxl.load_workbook(buf,read_only=True,data_only=True)
        s=book[sheet] if sheet in book.sheetnames else book.worksheets[0]
        if (s.max_row or 0)>100001 or (s.max_column or 0)>1000:raise ValueError('Export too large')
        it=s.iter_rows(values_only=True,max_col=46)
        h=[clean(c) for c in next(it)]
        out=[dict(zip(h,r)) for r in it if any(clean(v) for v in r)]
        names=book.sheetnames;book.close()
        return out,names
    gr=defaultdict(float);deletes={};mapped={};refs=defaultdict(list)
    for r in read('gr','Raw Data')[0]:
        gr[key(r['Purchase order'],r['Item'],r['Material'])]+=number(r['Quantity'])
    raw,names=read('delete','Raw Data')
    for r in raw:
        if clean(r['Deletion Indicator'])=='L' and clean(r['Purchasing Document']):
            deletes[key(r['Purchasing Document'],r['Item'],r['Material'])]=number(r['Order Quantity'])
    if 'Step 1' in names:
        for r in read('delete','Step 1')[0]:
            if clean(r['Deletion Indicator'])=='L' and clean(r['Purchasing Document']):
                k=key(r['Purchasing Document'],r['Item'],r['Material'])
                for u in raw:
                    if all(u[h]==r[h] for h in ['Material','Item','Supplier/Supplying Plant','Deletion Indicator']):
                        mapped[k]=(number(u['Order Quantity']),clean(u['Supplier/Supplying Plant']),clean(u['Purchasing Document']) or 'Missing')
    if 'ref' in inputs:
        for r in read('ref','PO WK01 & WK02')[0]:
            refs[clean(r['Week']),clean(r['Material Number']),clean(r['PO Item']),clean(r['Vendor Name']),number(r['Open PO Qty'])].append(r)
    weeks=[]
    for wk,slot in [('WK01','a'),('WK02','b')]:
        rows={}
        for r in read(slot)[0]:
            k=key(r['PO Number'],r['PO Item'],r['Material Number'])
            if k in rows:raise ValueError('Repeated full key '+str(k)+'. Check schedule lines before combining.')
            if clean(r['UOM'])!='EA':raise ValueError('Mixed units. Convert quantities to EA first.')
            code=clean(r['Action Code']).split(')')[0].strip('( ')
            dt=r['Reschedule Date (DD.MM.YYYY)']
            dt=dt.strftime('%Y-%m-%d') if isinstance(dt,date) else clean(dt)
            vendor=clean(r['Vendor Name']);qty=number(r['Open PO Qty'])
            if not vendor:raise ValueError('Missing vendor')
            x=refs[wk,k[2],clean(r['PO Item']),vendor,qty]
            ref=x[0] if len(x)==1 else {}
            rows[k]=dict(PO=k[0],Item=k[1],Material=k[2],Vendor=vendor,Qty=qty,USD=number(r['Ext.Open PO value(USD)']),Action=actions.get(code,code or 'Unknown'),LT=clean(r['Cancel Lead Time']),Date=dt,Currency=clean(r['PO Currency']),ReportPO=clean(ref.get('PO Number')),ReportCCY=clean(ref.get('PO Currency')))
        if not rows:raise ValueError('One of the weekly files has no orders.')
        weeks.append(rows)
    return compare(*weeks,gr,deletes,mapped,'ref' in inputs)
def compare(a,b,gr,deletes,mapped,ref=False):
    counts=[Counter(k[:2] for k in w) for w in (a,b)]
    mats=defaultdict(set)
    for k in a.keys()|b.keys():mats[k[:2]].add(k[2])
    result=[]
    for k in sorted(a.keys()|b.keys()):
        old,new=a.get(k),b.get(k)
        x=new or old;flags=[];receipt=gr.get(k,0);original=''
        if any(c[k[:2]]>1 for c in counts):flags.append('Repeated pair')
        elif len(mats[k[:2]])>1:flags.append('Material swap')
        if ref and not x['ReportPO']:flags.append('Reference missing or ambiguous')
        if x['ReportPO'] and x['PO']!=x['ReportPO']:flags.append('PO mismatch')
        if x['ReportCCY'] and x['Currency']!=x['ReportCCY']:flags.append('Currency mismatch')
        if new and x["LT"]=="999" and x['Action']=='Cancel':flags.append('NCNR check')
        if not x['Date'] or x['Date']=='99/99/9999':flags.append('No valid reschedule')
        if new and old:
            status='Changed' if any(new[t]!=old[t] for t in ['Qty','USD','Date','Action','Vendor','Currency','LT']) else 'Unchanged'
            if receipt and old['Qty']-new['Qty']==receipt:status='Partial receipt' if new['Qty']>0 else 'GR matched'
            if receipt and old['Qty']-new['Qty']!=receipt:flags.append('Check GR quantity')
        elif new:status='Added'
        else:
            if receipt and (k in deletes or k in mapped):status='Review'
            elif receipt and receipt==old['Qty']:status='GR matched'
            elif k in deletes:status='Deleted';original=k[0]
            elif k in mapped and mapped[k][:2]==(old['Qty'],old['Vendor']):
                status='Likely deleted';original=mapped[k][2];flags.append('Verify mapping')
            else:status='Review'
        if new and (k in deletes or k in mapped):flags.append('Deletion still open')
        if status=='Review':flags.append('Unresolved exit')
        z=dict(x,Status=status,GR=receipt,DeletePO=original,Review=', '.join(flags),Active=bool(new))
        for i,r in enumerate([old,new],1):
            for attr in ['Qty','USD','Action','Date','Vendor']:
                z[attr+str(i)]=r[attr] if r else (0 if attr in ('Qty','USD') else '')
        z['Delta']=z['Qty2']-z['Qty1']
        result.append(z)
    return pd.DataFrame(result)
def demo():
    rng=random.Random(33);a={};b={};g={};d={}
    for i in range(176):
        k=('71%08d'%i,'10','DEMO-%04d'%i)
        qty=rng.randint(5,130)*10
        row=dict(PO=k[0],Item=k[1],Material=k[2],Vendor='Supplier %02d'%(1+i%18),Qty=qty,USD=round(qty*rng.uniform(.6,9),2),Action=rng.choices(list(actions.values())[:6],[45,24,13,9,7,2])[0],LT=str(rng.choice([28,56,999])),Date='2027-01-%02d'%(1+i%28),Currency='USD',ReportPO='',ReportCCY='')
        if i<150:a[k]=row
        if i<129 or i>=150:b[k]=row.copy()
        elif i<139:g[k]=qty
        else:d[k]=qty
    return compare(a,b,g,d,{})
