from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
W=Path(__file__).parent
F=Path('C:/Windows/Fonts')
def font(n,b=False):return ImageFont.truetype(str(F/('timesbd.ttf' if b else 'times.ttf')),n)
def canvas(height):return Image.new('RGB',(1360,height),'white')
def card(d,box,title,sub=''):
    d.rounded_rectangle(box,14,fill='#edf3f5',outline='#335d70',width=3)
    x=(box[0]+box[2])/2;y=(box[1]+box[3])/2
    d.text((x,y-(14 if sub else 0)),title,font=font(35,True),fill='#183445',anchor='mm')
    if sub:d.text((x,y+28),sub,font=font(27),fill='#233e4c',anchor='mm')
def arrow(d,a,b):
    d.line([a,b],fill='#385666',width=4)
    theta=math.atan2(b[1]-a[1],b[0]-a[0])
    d.polygon([b,*[(b[0]-19*math.cos(theta+t),b[1]-19*math.sin(theta+t)) for t in (-0.47,0.47)]],fill='#385666')
im=canvas(530);d=ImageDraw.Draw(im)
card(d,(410,12,950,102),'Student describes a symptom')
card(d,(35,190,620,302),'Local reference search','Workspace filter and BM25 ranker')
card(d,(740,190,1325,302),'Desktop check proposal','A named check needs permission')
card(d,(35,386,620,500),'Matched passages','Source text and original reference')
card(d,(740,386,1325,500),'Observed system state','Reading from the approved check')
arrow(d,(586,103),(329,186));arrow(d,(775,103),(1030,186));arrow(d,(327,304),(327,382));arrow(d,(1032,304),(1032,382))
im.save(W/'architecture.png')
im=canvas(450);d=ImageDraw.Draw(im)
card(d,(430,10,930,86),'Propose one check')
card(d,(430,147,930,230),'Student decision')
card(d,(45,330,625,432),'Decline','Continue with the original report')
card(d,(735,330,1315,432),'Allow','Run the check and return its result')
arrow(d,(680,87),(680,143));arrow(d,(570,232),(343,327));arrow(d,(790,232),(1020,327))
im.save(W/'consent.png')
im=canvas(430);d=ImageDraw.Draw(im)
for i,(lab,n) in enumerate([('Rank 1',8),('Rank 2',3),('Rank 3',0),('Outside top 3',1)]):
 y=45+i*90;d.text((245,y+20),lab,anchor='rm',font=font(37),fill='#193441')
 d.line((285,y+57,1230,y+57),fill='#cad5d9',width=2)
 if n:d.rectangle((285,y,285+n*101,y+45),fill='#346276' if i!=3 else '#865136')
 d.text((302+n*101,y+22),str(n),font=font(36,True),anchor='lm',fill='#193441')
d.text((285,407),'Number of queries (12 total)',font=font(31),fill='#243b46',anchor='lm')
im.save(W/'ranks.png')
