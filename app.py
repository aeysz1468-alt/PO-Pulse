import streamlit as st
from engine import load,demo,actions
from report import pdf
from html import escape as esc
from pathlib import Path
st.set_page_config(page_title='PO Pulse • Purchasing',page_icon='📊',layout='wide')
st.html('<style>'+Path(__file__).with_name('style.css').read_text()+'</style>')
if 'raw' not in st.session_state:
    st.session_state.update(raw=demo(),source='Synthetic demo',version=0)
ss=st.session_state
@st.dialog('Load purchasing data')
def upload():
    st.write('Upload your capstone ZIP or select WK01, WK02, Delete and GR Excel workbooks together. Include the Cancellation & Push out report for reference checks.')
    st.caption('Files are processed on the app server for your session. Use approved data only.')
    files=st.file_uploader('Excel or ZIP',type=['xlsx','zip'],accept_multiple_files=True)
    if st.button('Analyse files',type='primary',disabled=not files):
        try:
            df=load([(f.name,f.getvalue()) for f in files])
        except Exception as err:
            st.error('Import failed. Check headers, sheet names and quantities. '+str(err)[:220])
            return
        ss.update(raw=df,source='Uploaded snapshot',version=ss.version+1)
        st.rerun()
    if st.button('Clear data and restore demo'):
        ss.update(raw=demo(),source='Synthetic demo',version=ss.version+1)
        st.rerun()
left,right=st.columns([5,1])
left.html(f'<div class="hero"><div class="brand"><div class="logo"><i></i><i></i><i></i></div><div><div class="name">PO <span>Pulse</span></div><div class="sub">Purchasing overview &nbsp; / &nbsp; WK01 – WK02</div></div></div><div class="badge">{ss.source}</div></div>')
if right.button('Load data',icon=':material/upload_file:',width='stretch'):upload()
pages=['Overview','Reconciliation','Cancellation & NCNR','Data checks']
p=st.segmented_control('Dashboard view',pages,default=pages[0],label_visibility='collapsed',width='stretch',key='tab'+str(ss.version)) or pages[0]
raw=ss.raw
def select(c,name,values):
    return c.selectbox(name,['All '+name.lower()]+sorted(set(values)),key=name+str(ss.version),label_visibility='collapsed')
c=st.columns([1.1,1,1.2,1.45,.65,1.08])
vendor=select(c[0],'Vendors',raw.Vendor)
action=select(c[1],'Actions',raw.Action)
state=select(c[2],'Outcomes',raw.Status)
q=c[3].text_input('Find line',placeholder='PO or material',label_visibility='collapsed',key='q'+str(ss.version)).strip()
if c[4].button('Reset',width='stretch'):
    ss.version+=1;st.rerun()
df=raw
for f,val in [('Vendor',vendor),('Action',action),('Status',state)]:
    if not val.startswith('All '):df=df[df[f]==val]
if q:df=df[df.PO.str.contains(q,regex=False)|df.Material.str.contains(q,case=False,regex=False)]
if p==pages[2]:df=df[df.Active & (df.Action=='Cancel')]
if p==pages[3]:df=df[df.Review!='']
if df.empty:st.info('No matching lines. Select Reset to clear filters.');st.stop()
df=df.sort_values(['USD2','USD1'],ascending=False)
scope=' / '.join([p,vendor,action,state,q]).strip(' /')
c[5].download_button('PDF report',pdf(df,ss.source,scope),'PO_Pulse.pdf','application/pdf',icon=':material/download:',type='primary',width='stretch',on_click='ignore')
now=df[df.Active];old=df[df.Action1!='']
colors=['#5de0cb','#a197ff','#63c6ff','#ffae87','#f57eac','#e7cf7a','#7ca3d5','#e99afb','#88e0a2']
def dot(c):return f'<i class="pip" style="--c:{c}"></i>'
def card(label,n,prev,j,money=False):
    color=colors[j];delta=n-prev
    fmt=lambda x:('$' if money else '')+format(x,',.2f' if money else ',.0f')
    pct=f'{delta/prev:+.1%}' if prev else ('New' if n else '—')
    return f'<div class="glass kpi" style="--c:{color};--t:{color}26"><div class="muted">{dot(color)}{label}</div><strong>{fmt(n)}</strong><div class="muted"><span class="diff">{pct}</span> WK01 &nbsp;{fmt(prev)}</div></div>'
def bar(n,m,color,desc):
    return f'<div class="bar" title="{esc(desc)}" style="--c:{color};width:{100*n/max(1,m)}%"></div>'
def chart(title,sub,body):
    return f'<div class="glass"><div class="title">{title}</div><div class="muted">{sub}</div>{body}</div>'
def ring(series):
    total=series.sum();steps=[];legend='';start=0
    for i,(k,v) in enumerate(series.items()):
        co=colors[i%len(colors)];end=start+v/total*100
        steps.append(f'{co} {start}% {end}%');start=end
        legend+=f'<div class="row"><span>{dot(co)}{esc(k)}</span><b>{v:,} &nbsp; {v/total:.0%}</b></div>'
    return f'<div class="ring" style="background:conic-gradient({",".join(steps) or "#455078 0% 100%"})"><div class="center">{total:,}<small>unique lines</small></div></div>'+legend
def ranked(s,usd=True):
    html=''
    for k,v in s.sort_values(ascending=False).head(6).items():
        t=f'${v:,.2f}' if usd else f'{v:,}'
        html+=f'<div class="sup"><div class="row"><span>{esc(k)}</span><b>{t}</b></div>'+bar(v,s.max(),colors[1],t)+'</div>'
    return html or '<br>No open lines'
def checks(dataset):
    return dataset.Review.str.split(', ').explode().replace('',None).value_counts()
cards=card('Open lines',len(now),len(old),0)+card('Open value · USD',df.USD2.sum(),df.USD1.sum(),1,True)+card('Open units · EA',df.Qty2.sum(),df.Qty1.sum(),2)+card('Cancel requests',sum(now.Action=='Cancel'),sum(old.Action1=='Cancel'),3)
a=old.Action1.value_counts();b=now.Action.value_counts()
bars=f'<div class="key"><span>{dot("#677696")}WK01</span><span>{dot(colors[0])}WK02</span></div>'
m=max([1,*a,*b])
for name in dict.fromkeys([*actions.values(),*b.index,*a.index]):
    u,v=a.get(name,0),b.get(name,0)
    bars+=f'<div class="line"><span>{esc(name)}</span><div class="track">'+bar(u,m,'#677696',f'WK01  {u}')+bar(v,m,colors[0],f'WK02  {v}')+f'</div><b>{v}</b></div>'
one=chart('Action mix','Line count by requested action',bars)
two=chart('Weekly outcomes','PO, item and material combined',ring(df.Status.value_counts()))
three=chart('Supplier exposure','Top suppliers by WK02 open USD',ranked(now.groupby('Vendor').USD2.sum()))
if p==pages[1]:
    one=chart('Quantity reconciliation','EA change by outcome',''.join(f'<div class="sup"><div class="row"><span>{esc(k)}</span><b>{v:+,.0f}</b></div>{bar(abs(v),max(1,df.Delta.abs().sum()),colors[0],str(v))}</div>' for k,v in df.groupby('Status').Delta.sum().items())+f'<hr>Net change &nbsp; {df.Delta.sum():+,.0f} EA')
    three=chart('Reconciliation checks','Overlapping flags',ranked(checks(df),False))
elif p==pages[2]:
    one=chart('Cancellation terms','WK02 requests by lead time',ranked(('LT '+now.LT.replace('','unknown')).value_counts(),False))
    two=chart('NCNR review','999 is a flag to check contract terms',ring(now.LT.map(lambda x:'Check NCNR' if x=='999' else 'Missing LT' if not x else 'Other terms').value_counts()))
elif p==pages[3]:
    one=chart('Review queue','A line can have multiple flags',ranked(checks(df),False))
st.html(f'<div class="cards">{cards}</div><div class="panels">{one}{two}{three}</div><div class="foot">WK02 compared with WK01 within the selected lines. Filters use the latest available action and vendor. Hover over bars for details.</div>')
if p==pages[3] or p==pages[1]:
    st.info('Likely deleted uses the Step 1 mapping. Check original PO numbers. Values use reported USD. Currency mismatches need verification. A blank report PO means reference checks are unavailable or ambiguous.')
if p==pages[2]:st.caption('X means cancellation requested. Confirm terms before acting. LT 999 is a review flag, not a confirmed cancellation.')
cols=['PO','Item','Material','Vendor','Status','Action','Qty1','Qty2','Delta','USD2','Review','GR','DeletePO','ReportPO','Currency','ReportCCY','LT','Action1','Date1','Date2','USD1']
if p==pages[3]:cols=['Review','PO','ReportPO','Currency','ReportCCY','Material','Item','Vendor','Status','DeletePO','Action','LT','Date','USD2']
if p==pages[2]:cols=['PO','Item','Vendor','Material','LT','Review','USD2','Qty2','Status','Action1','Date']
if p==pages[1]:cols=['Status','PO','Material','Item','Qty1','GR','Qty2','Delta','DeletePO','Review','Vendor','Action1','Action2','Date1','Date2','USD1','USD2']
l,r=st.columns([5,1]);l.markdown(f'#### Line register &nbsp; · &nbsp; {len(df):,}')
export=df.copy()
for k in export.select_dtypes('object'):export[k]=export[k].map(lambda t:"'"+t if t.startswith(('=','+','-','@')) else t)
r.download_button('Export CSV',export.to_csv(index=False).encode('utf-8-sig'),'PO_Pulse.csv','text/csv',width='stretch',on_click='ignore')
st.dataframe(df[cols],hide_index=True,width='stretch',height=390,column_config={**{k:st.column_config.NumberColumn('USD 0'+k[-1],format='$%.2f') for k in ['USD1','USD2']},'Review':st.column_config.TextColumn('Review flags',width='large'),'Qty1':'WK01 EA','Qty2':'WK02 EA','LT':'Cancel LT','GR':'GR units'})
st.caption('Snapshot analysis • No ERP connection. Reload a new export to refresh. CSV includes all comparison fields. PDF contains the filtered summary and line register.')
