from pathlib import Path
from io import BytesIO
from xml.sax.saxutils import escape
import re
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table as WordTable
from docx.text.paragraph import Paragraph as WordPara
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT,TA_CENTER,TA_JUSTIFY
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from PIL import Image
w=Path(__file__).parent
doc=Document(w/'ResolveAI_Major_Project_Report.docx')
for name,file in [('TNR','times.ttf'),('TNRB','timesbd.ttf')]:
    pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+file))
width,height=A4;m=2*cm;usable=width-2*m
c=Canvas(str(w/'ResolveAI_Major_Project_Report.pdf'),pagesize=A4)
c.setTitle(doc.core_properties.title);c.setAuthor(doc.core_properties.author)
page=0;y=height-m;bottoms=[]
def roman(n):
    result=''
    for i,s in [(10,'x'),(9,'ix'),(5,'v'),(4,'iv'),(1,'i')]:
        while n>=i:result+=s;n-=i
    return result
def end():
    global page,y
    bottoms.append((page+1,round(y-m,1)))
    if page:
        c.setFont('TNR',12);c.drawCentredString(width/2,.95*cm,roman(page) if page<10 else str(page-9))
    c.showPage();page+=1;y=height-m
def para(s,size=12,font='TNR',align=TA_JUSTIFY,lead=None):
    st=ParagraphStyle('s',fontName=font,fontSize=size,leading=lead or size*1.65,alignment=align,splitLongWords=True)
    return Paragraph(escape(s),st)
for el in doc.element.body:
 if el.tag==qn('w:p'):
    p=WordPara(el,doc)
    if p.paragraph_format.page_break_before:end()
    if el.xpath('./w:pPr/w:sectPr'):end();continue
    s=p.text.strip()
    if el.xpath('.//a:blip'):
        ref=el.xpath('.//a:blip')[0].get(qn('r:embed'));ext=el.xpath('.//wp:extent')[0]
        iw=int(ext.get('cx'))/12700;ih=int(ext.get('cy'))/12700
        c.drawImage(ImageReader(BytesIO(doc.part.related_parts[ref].blob)),(width-iw)/2,y-ih,iw,ih,mask='auto');y-=ih+8;continue
    fields=el.xpath('./w:fldSimple')
    if fields:
        num=''.join(fields[0].xpath('.//w:t/text()'));txt=''.join(el.xpath('./w:r/w:t/text()'));ind=p.paragraph_format.left_indent
        x=m+(ind.pt if ind else 0);font='TNR';size=12;c.setFont(font,size)
        sWidth=pdfmetrics.stringWidth(txt,font,size);right=width-m
        if x+sWidth>right-35:
            line=para(txt,12,align=TA_LEFT);_,lh=line.wrap(right-x-32,700);line.drawOn(c,x,y-lh);base=y-lh+4;y-=lh+1
        else:
            base=y-13;c.drawString(x,base,txt);xx=x+sWidth+5;length=right-xx-20
            if length>3:c.setStrokeColor(colors.grey);c.setDash(1,2);c.line(xx,base-1,xx+length,base-1);c.setStrokeColor(colors.black);c.setDash()
            y-=21
        c.drawRightString(right,base,num);continue
    if not s:
        if p.paragraph_format.line_spacing and hasattr(p.paragraph_format.line_spacing,'pt'):y-=p.paragraph_format.line_spacing.pt
        continue
    sty=p.style.name;heading=sty.startswith('Heading');size=(16 if sty=='Heading 1' else 14) if heading else 12
    if p.runs and p.runs[0].font.size:size=p.runs[0].font.size.pt
    bold=heading or bool(p.runs and p.runs[0].bold)
    align=TA_CENTER if p.alignment==1 or sty=='Caption' else TA_LEFT if heading else TA_JUSTIFY
    before=p.paragraph_format.space_before;after=p.paragraph_format.space_after
    y-=before.pt if before else (4 if heading else 0)
    obj=para(s,size,'TNRB' if bold else 'TNR',align)
    _,h=obj.wrap(usable,800);obj.drawOn(c,m,y-h);y-=h+(after.pt if after else 6)
 elif el.tag==qn('w:tbl'):
    t=WordTable(el,doc);col=[v.width.pt for v in t.columns];rows=[]
    for i,r in enumerate(t.rows):
        rows.append([para(cell.text,12,'TNRB' if i==0 else 'TNR',TA_LEFT,19.8) for cell in r.cells])
    table=Table(rows,colWidths=col);table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),3),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#999999')),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e9ecee'))]));_,h=table.wrap(usable,900);table.drawOn(c,m,y-h);y-=h+4
end();c.save()
print('Pages and remaining content-box points:',bottoms)
