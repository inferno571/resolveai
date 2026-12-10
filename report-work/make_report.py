from copy import deepcopy
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Cm,Pt,RGBColor
from PIL import Image
import re,json
W=Path(__file__).resolve().parent
source=Path.home()/'Downloads'/'minor project 2 report.docx'
out=W/'ResolveAI_Major_Project_Report.docx'
doc=Document(source)
cover_xml=[deepcopy(p._p) for p in doc.paragraphs[:4]]
body=doc._element.body
# Retain the supplied Word package, its styles, cover identity and original logo.
for child in list(body):
    if child.tag!=qn('w:sectPr'): body.remove(child)
for node in list(body.sectPr):body.sectPr.remove(node)
rel_logo=cover_xml[3].xpath('.//a:blip')[0].get(qn('r:embed'))
for key,r in list(doc.part.rels.items()):
    if (r.reltype.endswith('/image') and key!=rel_logo) or any(r.reltype.endswith('/'+name) for name in ('header','footer','comments','footnotes','endnotes','hyperlink','customXml')):
        doc.part.drop_rel(key)
def font(st,size,bold=False):
    st.font.name='Times New Roman';st.font.size=Pt(size);st.font.bold=bold;st.font.italic=False;st.font.color.rgb=RGBColor(0,0,0)
    fonts=st._element.get_or_add_rPr().rFonts
    for a in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
        if qn('w:'+a) in fonts.attrib:del fonts.attrib[qn('w:'+a)]
    for a in ('ascii','hAnsi','cs','eastAsia'):fonts.set(qn('w:'+a),'Times New Roman')
def basefmt(st,size,bold=False):
    font(st,size,bold);pf=st.paragraph_format;pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.space_before=Pt(0);pf.space_after=Pt(6);pf.line_spacing=1.5
    pf.left_indent=pf.right_indent=pf.first_line_indent=Pt(0);pf.page_break_before=False;pf.keep_with_next=False;pf.keep_together=False
for sty,sz,bld in [('Normal',12,False),('Title',16,True),('Heading 1',16,True),('Heading 2',14,True),('Heading 3',14,True),('Caption',12,False),('Footer',12,False)]:
    basefmt(doc.styles[sty],sz,bld)
for st in ('Heading 1','Heading 2','Heading 3'):
    pf=doc.styles[st].paragraph_format;pf.alignment=WD_ALIGN_PARAGRAPH.LEFT;pf.keep_with_next=True;pf.space_before=Pt(4);pf.space_after=Pt(6)
def applysec(sec,fmt,start,hide=False):
    sec.page_height=Cm(29.7);sec.page_width=Cm(21);sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Cm(2)
    sec.footer_distance=Cm(.9);sec.header_distance=Cm(.8);sec.different_first_page_header_footer=hide
    for node in sec._sectPr.findall(qn('w:pgNumType')):sec._sectPr.remove(node)
    x=OxmlElement('w:pgNumType');x.set(qn('w:fmt'),fmt);x.set(qn('w:start'),str(start));sec._sectPr.append(x)
    sec.footer.is_linked_to_previous=False
    p=sec.footer.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(0)
    fld(p,'PAGE','1' if fmt=='decimal' else 'i')
def fld(p,code,value):
    f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),code);r=OxmlElement('w:r');t=OxmlElement('w:t');t.text=value;r.append(t);f.append(r);p._p.append(f)
def bookmark(p,name,idx):
    a=OxmlElement('w:bookmarkStart');a.set(qn('w:id'),str(idx));a.set(qn('w:name'),name);b=OxmlElement('w:bookmarkEnd');b.set(qn('w:id'),str(idx));p._p.append(a);p._p.append(b)
def parse(s):
    pages=[]
    for chunk in s.split('\n===\n'):
        blocks=[];lines=[x.strip() for x in chunk.splitlines() if x.strip()];i=0
        while i<len(lines):
            l=lines[i];i+=1
            if l.startswith('@'):
                rows=[]
                while i<len(lines) and ' | ' in lines[i]:
                    rows.append(lines[i].split(' | '));i+=1
                blocks.append(('table',l[1:],rows))
            elif l.startswith('!'):
                name,cap,width=l[1:].split('|');blocks.append(('img',name,cap,float(width)))
            elif l.startswith('#'):
                level=len(l)-len(l.lstrip('#'));blocks.append(('h'+str(level),l[level:].strip()))
            elif l.startswith('='):blocks.append(('eq',l[1:]))
            else:blocks.append(('p',l))
        pages.append(blocks)
    return pages
main=parse((W/'chapters.txt').read_text(encoding='utf8').strip()+'\n===\n'+(W/'end.txt').read_text(encoding='utf8').strip())
title='ResolveAI: Evidence-Guided Troubleshooting for Computer Laboratories'
names=[('Saksham Sooden','9923103127'),('Isha Shukla','9923103128'),('Sanyam Jindal','9923103123')]
front=[
[('h1','Certificate'),('p','This is to certify that the Major Project entitled “'+title+'” is submitted by Saksham Sooden (9923103127), Isha Shukla (9923103128) and Sanyam Jindal (9923103123) towards partial fulfilment of the requirements of the B.Tech. programme in Computer Science and Engineering at Jaypee Institute of Information Technology, Noida, in Semester VII of the academic year 2026–2027.'),('p','The project was undertaken under the supervision of Prof. Krishna Asawa, Professor, Department of Computer Science and Engineering and Information Technology.'),('gap',32),('p','Supervisor’s signature: __________________________'),('p','Prof. Krishna Asawa, Professor'),('gap',18),('p','Head of Department’s signature: __________________________'),('p','Department of Computer Science and Engineering and Information Technology'),('gap',12),('p','Date: ____________________                         Place: Noida')],
[('h1','Declaration of Originality'),('p','We declare that this report presents the Major Project submitted by our team for Semester VII. We acknowledge the published literature, documentation, software libraries and external model services used in the work. We take responsibility for checking the description of our contributions, the reported results and the references before signing.'),('p','The benchmark outcomes in this report refer to the project’s fixed test set. The software verification results refer to the implementation described in Chapter 4. The official institutional similarity record is to accompany the signed submission.'),('gap',26),*[('p',n+'  ('+e+')     Signature: ____________________') for n,e in names],('gap',15),('p','Date: ____________________                         Place: Noida')],
[('h1','Acknowledgement'),('p','We thank Prof. Krishna Asawa, Professor, for supervising this Major Project. The central question throughout the work was how to give a student a diagnostic step that can be checked against both a reference and an observation from the affected computer.'),('p','We acknowledge the Department of Computer Science and Engineering and Information Technology at Jaypee Institute of Information Technology, Noida, for the academic setting in which this project was undertaken. We also acknowledge the maintainers of the documentation and open-source software used to build the reference catalogue, interface, backend and verification tools.'),('gap',22),*[('p',n+'  ('+e+')') for n,e in names]],
[('h1','Abstract'),('p','A student who sees a failed import or a silent audio device often has enough information to describe the symptom, but too little to determine its cause. ResolveAI guides the student from that first report to an observation that can distinguish plausible explanations. It combines a searchable collection of lab references with optional language-model assistance and a Windows desktop interface that asks permission before running a defined local check.'),('p','The system indexes 203 passages from 30 references using a BM25 lexical ranker. A selected lab workspace restricts retrieval to the relevant collection. Supported general errors use curated guides, while an optional text model can interpret a report with retrieved passages. For machine-specific questions, the interface displays a proposed check and returns the measured output after approval. Live Troubleshooter also supports user-initiated voice and screen sharing.'),('p','On twelve fixed documentation lookups, the target section ranked first eight times and appeared within the first three results eleven times. The remaining query confused the base interpreter prefix with related environment and installation prefixes. All 60 backend regression tests passed. These findings support the implementation and identify a lexical retrieval limitation. They do not quantify classroom repair rates or learning gains. Offline access and explicit approval make the prototype suitable for a supervised lab evaluation.'),('p','Keywords: retrieval-augmented generation, BM25, computer laboratories, diagnostic evidence, human approval.')]]
def rom(n):
    s=''
    for k,v in [(10,'x'),(9,'ix'),(5,'v'),(4,'iv'),(1,'i')]:
        while n>=k:s+=v;n-=k
    return s
# Word section numbering starts at i on the certificate, with the cover unnumbered.
chapentries=[];figs=[];tables=[];targets={};k=0
for n,blocks in enumerate(main,1):
    for j,b in enumerate(blocks):
        if b[0] in ['h1','h2'] and '(continued)' not in b[1]:
            k+=1;key='loc'+str(k);targets[n,j]=(key,k)
            chapentries.append((b[1],str(n),key,0 if b[0]=='h1' else 1))
        if b[0] in ['img','table']:
            k+=1;key='loc'+str(k);targets[n,j]=(key,k)
            (figs if b[0]=='img' else tables).append((b[2] if b[0]=='img' else b[1],str(n),key,0))
pre=[('Certificate','i'),('Declaration of Originality','ii'),('Acknowledgement','iii'),('Abstract','iv'),('List of Figures','vii'),('List of Tables','viii'),('List of Abbreviations','ix')]
toc1=[('toc',a,b,'pre'+str(i),0) for i,(a,b) in enumerate(pre)]
alltoc=toc1+[('toc',*a) for a in chapentries];split=next(i for i,v in enumerate(alltoc) if v[1].startswith('Chapter 4.'))
front.extend([[('h1','Table of Contents'),*alltoc[:split]],[('h1','Table of Contents (continued)'),*alltoc[split:]],[('h1','List of Figures'),*[('toc',*x) for x in figs]],[('h1','List of Tables'),*[('toc',*x) for x in tables]],[('h1','List of Abbreviations'),('table','',[['Abbreviation','Meaning'],['AI','Artificial intelligence'],['API','Application programming interface'],['BM25','Best Matching 25'],['CSE','Computer Science and Engineering'],['DNS','Domain Name System'],['HOD','Head of Department'],['IDE','Integrated development environment'],['JSON','JavaScript Object Notation'],['LLM','Large language model'],['PO / PSO','Programme outcome / programme-specific outcome'],['RAG','Retrieval-augmented generation'],['UI','User interface'],['URL','Uniform resource locator']])]])
def para(value,style=None):
    p=doc.add_paragraph(value,style)
    return p
def centred(value,size=12,bold=False):
    p=para('');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;r=p.add_run(value);font(r,size,bold);return p
def tab(rows, fractions=None):
    cols=len(rows[0]);table=doc.add_table(rows=0,cols=cols);table.style='Table Grid';table.autofit=False;table.alignment=WD_TABLE_ALIGNMENT.CENTER
    fractions=fractions or ({2:[.32,.68],3:[.255,.285,.46]}.get(cols,[1/cols]*cols))
    for ix,frac in enumerate(fractions):table.columns[ix].width=Cm(17*frac)
    borders=OxmlElement('w:tblBorders')
    for name in ('top','left','bottom','right','insideH','insideV'):
        el=OxmlElement('w:'+name);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'999999');borders.append(el)
    table._tbl.tblPr.append(borders)
    for i,row in enumerate(rows):
        cells=table.add_row().cells
        for j,v in enumerate(row):
            cell=cells[j];cell.width=Cm(17*fractions[j]);p=cell.paragraphs[0];p.style='Normal';p.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(2);p.paragraph_format.line_spacing=1.5;r=p.add_run(v);font(r,12,i==0)
            if i==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E9ECEE');cell._tc.get_or_add_tcPr().append(shade)
        pr=table.rows[-1]._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if i==0:pr.append(OxmlElement('w:tblHeader'))
    return table
def cover():
    for x in cover_xml:body.insert_element_before(x,'w:sectPr')
    for p in doc.paragraphs[:3]:
        for r in p.runs:font(r,r.font.size.pt if r.font.size else 14,r.bold)
    centred('MAJOR PROJECT REPORT',16,True);centred(title,16,True);centred('TEAM MEMBERS',12,True)
    tab([['Name','Enrolment No.'],*names],[.56,.44])
    centred('Supervised by Prof. Krishna Asawa, Professor',14,True)
    for s in ['Course Name: Major Project Part I','Course Code: 15B19CI791','Programme: B.Tech. in Computer Science and Engineering','Fourth Year, Semester VII','Academic Year 2026–2027']:centred(s)
def content(b):
    kind=b[0]
    if kind in ('h1','h2','h3'):return para(b[1],'Heading '+kind[-1])
    if kind=='gap':
        p=para('');p.paragraph_format.line_spacing=Pt(b[1]);p.paragraph_format.space_after=Pt(0);return p
    if kind=='p':return para(b[1])
    if kind=='eq':return centred(b[1])
    if kind=='toc':
        _,s,n,ref,level=b;p=para('');pf=p.paragraph_format;pf.left_indent=Cm(.45*level);pf.space_after=Pt(2);pf.tab_stops.add_tab_stop(Cm(16.85),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS);p.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.add_run(s+'\\t'.replace('\\t','\t'));fld(p,'PAGEREF '+ref+' \\h',n);return p
    if kind=='img':
        p=para('');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True;p.add_run().add_picture(str(W/b[1]),width=Cm(b[3]));return centred(b[2],12)
    if kind=='table':
        p=None
        if b[1]:
            p=para(b[1],'Caption');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
        tab(b[2]);return p
applysec(doc.sections[0],'lowerRoman',1,True);cover()
sec=doc.add_section(WD_SECTION.NEW_PAGE);applysec(sec,'lowerRoman',1)
for idx,blocks in enumerate(front,1):
    for j,b in enumerate(blocks):
        p=content(b)
        if j==0:
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            if idx in (1,2,3,4,7,8,9):bookmark(p,'pre'+str(idx-1 if idx<5 else idx-3),100+idx)
        if j==0 and idx>1:p.paragraph_format.page_break_before=True
sec=doc.add_section(WD_SECTION.NEW_PAGE);applysec(sec,'decimal',1)
for n,blocks in enumerate(main,1):
    for j,b in enumerate(blocks):
        p=content(b)
        if j==0 and n>1:p.paragraph_format.page_break_before=True
        if (n,j) in targets:bookmark(p,*targets[n,j])
doc.core_properties.title=title;doc.core_properties.author=', '.join(n for n,_ in names);doc.core_properties.last_modified_by='ResolveAI project team';doc.core_properties.subject='Semester VII Major Project';doc.core_properties.comments=''
doc.save(out)
(W/'layout.json').write_text(json.dumps({'front':front,'main':main,'title':title,'names':names},ensure_ascii=False),encoding='utf8')
print('Word report:',out,'front matter',len(front),'body pages',len(main))
