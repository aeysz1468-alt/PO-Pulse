from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4,landscape
from datetime import datetime,timezone
def pdf(df,source,scope):
    out=BytesIO();W,H=landscape(A4);c=Canvas(out,pagesize=(W,H));c.setTitle('PO Pulse - Weekly procurement report')
    ink='#142442';muted='#52617A';teal='#097B74';blue='#5161DB'
    def box(x,y,w,h,color,r=0):
        c.setFillColor(HexColor(color));c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=0)
    def txt(x,y,t,size=10,color=ink,b=False,right=False,limit=0):
        font='Helvetica-Bold' if b else 'Helvetica'
        c.setFont(font,size);c.setFillColor(HexColor(color));t=str(t)
        if limit and c.stringWidth(t,font,size)>limit:
            while t and c.stringWidth(t+'...',font,size)>limit:t=t[:-1]
            t+='...'
        (c.drawRightString if right else c.drawString)(x,H-y,t)
    def page(label):
        box(0,0,W,77,ink);box(0,0,7,77,'#42DCC6')
        txt(32,29,'PO PULSE     /     '+source.upper(),10,'#78E7DD',True)
        txt(32,58,label,21,'#ffffff',True);txt(W-32,29,'WK01    /    WK02',10,'#FFFFFF',True,True)
        txt(32,98,scope,10,muted,limit=773)
        txt(32,579,'Generated '+datetime.now(timezone.utc).strftime('%d %b %Y   %H:%M UTC')+'     /     Reported USD amounts. Verify conflicts before purchasing decisions.',9,muted)
        txt(W-32,579,str(c.getPageNumber()),10,ink,True,True)
    page('Weekly purchasing summary')
    now=df[df.Active]
    for j,(name,v,u) in enumerate([('Open lines',len(now),len(df[df.Action1!=''])),('Open units',df.Qty2.sum(),df.Qty1.sum()),('Open USD',df.USD2.sum(),df.USD1.sum()),('Cancel requests',sum(now.Action=='Cancel'),sum(df.Action1=='Cancel'))]):
        x=32+j*197;box(x,116,185,85,'#EEF2FA',10)
        f=',.2f' if j==2 else ',.0f'
        txt(x+13,136,name,10,muted,True);txt(x+13,165,format(v,f),18,ink,True);txt(x+13,188,'WK01   '+format(u,f),10,blue)
    for j,(label,series) in enumerate([('WK02 actions',now.Action.value_counts()),('Weekly outcomes',df.Status.value_counts())]):
        x=32+j*395;txt(x,237,label,14,ink,True)
        for i,(k,n) in enumerate(series.items()):
            y=264+i*22;txt(x,y,k,10,ink,limit=120);box(x+124,y-8,189,8,'#EEF2FA',4);box(x+124,y-8,max(3,189*n/series.max()),8,blue if not j else teal,2);txt(x+351,y,n,10,ink,True,True)
    box(32,464,777,85,'#EDF6F7',9)
    txt(48,487,'Checks for the purchasing team',12,teal,True)
    for j,ls in enumerate([['PO mismatch','Currency mismatch','Verify mapping'],['NCNR check','Unresolved exit','Repeated pair']]):
        txt(48,510+j*20,'       '.join(k+'   '+str(df.Review.str.contains(k).sum()) for k in ls),10)
    c.showPage()
    cols=[(32,'PO / item',88),(123,'Material',92),(218,'Vendor',85),(306,'Outcome',80),(389,'Action',71),(501,'WK01',0),(553,'WK02',0),(622,'USD 02',0),(633,'Checks',176)]
    for start in range(0,len(df),21):
        page('Line register')
        box(32,112,777,23,'#DFE7F6')
        for x,k,m in cols:txt(x,127,k,9,ink,True,not m)
        for i,r in enumerate(df.iloc[start:start+21].itertuples()):
            y=150+i*19
            if i%2:box(32,y-13,777,19,'#F3F6FC')
            for (x,_,m),v in zip(cols,[r.PO+'/'+r.Item,r.Material,r.Vendor,r.Status,r.Action,f'{r.Qty1:,.0f}',f'{r.Qty2:,.0f}',f'{r.USD2:,.2f}',r.Review or '-']):
                txt(x,y,v,8,ink,False,not m,m)
        c.showPage()
    c.save();return out.getvalue()
