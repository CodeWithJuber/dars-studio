"""Single source for exact diagrams on paper and screens. The plot language has no script or image inputs."""
from html import escape
from math import isfinite
ink='#192954';red='#B73521';blue='#126962';cream='#fff0ce';white='#ffffff'
def scene(b):
    t=b.get('kind');sh=[]
    def rect(x,y,w,h,c,edge=ink):sh.append(('rect',x,y,w,h,c,edge))
    def line(x,y,x2,y2,c=ink,th=2):sh.append(('line',x,y,x2,y2,c,th))
    def txt(x,y,s,c=ink,z=20):sh.append(('text',x,y,str(s),c,z))
    if t in ('unequal','shares','changed','bars'):
        rows={
            'unequal':[['I',[9,3]],['II',[6,6]]],
            'shares':[['1/3',[4,4,4]],['1/4',[3,3,3,3]]],
            'changed':[['1/3',[2,2,2]],['1/4',[3,3,3,3]]],
        }.get(t,b.get('rows'))
        if not isinstance(rows,list) or not 1<=len(rows)<=5:raise ValueError('bars need 1 to 5 rows')
        for row in rows:
            if not isinstance(row,(list,tuple)) or len(row)!=2:raise ValueError('each bar row is a label and its segments')
            label,parts=row
            if not isinstance(label,str) or len(label)>5 or not isinstance(parts,list) or not 1<=len(parts)<=9 or not all(type(n) in (int,float) and isfinite(n) and n>0 for n in parts):raise ValueError('invalid bar data')
        largest=max(sum(r[1]) for r in rows)
        for k,(lab,parts) in enumerate(rows):
            x=86; y=16+k*66
            txt(40,y+28,lab,ink,20)
            for i,n in enumerate(parts):
                w=360*n/largest
                val=f'{n:g}'
                if w<max(30,13*len(val)+10):raise ValueError('bar label too wide, use shorter values or fewer segments')
                rect(x,y,w,40,red if not i else cream)
                txt(x+w/2,y+28,val,white if not i else ink,21);x+=w
            line(86,y+47,86+360*parts[0]/largest,y+47,red,3)
        height=66*len(rows)+12
    elif t=='line':
        height=120;line(30,58,450,58,ink,2.6)
        for n in range(13):line(30+35*n,50,30+35*n,66)
        txt(30,93,0);txt(450,93,1)
        line(135,60,135,80,red);line(170,56,170,33,blue)
        sh.append(('circle',135,58,7,red));rect(163,51,14,14,blue,blue)
        txt(135,105,'1/4',red,22);txt(170,26,'1/3',blue,22)
    elif t=='equiv':
        height=146
        for n,y in [(4,44),(12,102)]:
            line(30,y,450,y)
            for i in range(n+1):line(30+i*420/n,y-8,30+i*420/n,y+8)
            line(30,y,135,y,red,5)
            sh.append(('circle',135,y,6,red));txt(15,y+7,0);txt(465,y+7,1)
        for y in range(52,95,9):line(135,y,135,y+5,red,2)
        txt(135,24,'1/4',red,22);txt(135,137,'3/12',red,22)
    else:raise ValueError('unknown diagram')
    return (480,height,sh)
def svg(b):
    w,h,sh=scene(b)
    if not isinstance(b.get('alt'),str) or not b['alt'].strip():raise ValueError('figure needs alt text')
    alt=escape(b['alt']);s=f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{alt}" viewBox="0 0 {w} {h}" width="{w}" height="{h}" direction="ltr"><title>{alt}</title>'
    for kind,x,y,*a in sh:
        if kind=='line':s+=f'<line x1="{x}" y1="{y}" x2="{a[0]}" y2="{a[1]}" stroke="{a[2]}" stroke-width="{a[3]}"/>'
        elif kind=='text':s+=f'<text x="{x}" y="{y}" fill="{a[1]}" text-anchor="middle" font-size="{a[2]}" font-family="sans-serif" font-weight="bold">{escape(a[0])}</text>'
        elif kind=='rect':s+=f'<rect x="{x}" y="{y}" width="{a[0]:g}" height="{a[1]}" fill="{a[2]}" stroke="{a[3]}" stroke-width="1.5"/>'
        elif kind=='circle':s+=f'<circle cx="{x}" cy="{y}" r="{a[0]}" fill="{a[1]}"/>'
    return s+'</svg>'
