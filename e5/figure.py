"""One self-contained, data-driven SVG for GitHub. Numerical tables accompany it."""
from html import escape
from math import ceil

def draw(dest,names,hosts,times,stats):
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="678" viewBox="0 0 1040 678" role="img" aria-labelledby="tit desc">',
           '<title id="tit">E5 paired time and deflection error</title>',
           '<desc id="desc">The bars compare six implementations against their own E4 medians. The bottom row compares model errors with the original level 4 simulation. Shorter is better.</desc>',
           '<rect width="1040" height="678" fill="#f8fafc" rx="14"/>',
           '<g font-family="system-ui,Arial,sans-serif" fill="#0c2538">']
    def text(x,y,value,size=16,weight=450,color='#0c2538',anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')
    def bar(x,y,w,height,color):
        parts.append(f'<rect x="{x}" y="{y}" width="{w:.3f}" height="{height}" rx="2" fill="{color}"/>')
    old,new='#9caebf','#00786d'
    text(32,43,'E5   /   Time and accuracy',27,700)
    for x,label,col in [(816,'E4',old),(912,'E5',new)]:
        bar(x,27,24,12,col)
        text(x+34,39,label,16,650)
    text(32,75,'Median milliseconds to return 15 verified STEP models. Shorter bars are better.',17,450,'#465b6c')
    limit=ceil(max(max(r['E4_ms'],r['E5_ms']) for r in times.values())/500)*500
    for host,x in zip(hosts,[210,626]):
        text(x,118,hosts[host],18,700)
        for frac in [0,.5,1.]:
            left=x+300*frac
            bar(left,136,1,297,'#d7e1eb')
            text(left,454,f'{int(frac*limit):,}',13,500,'#465b6c','middle')
        for index,(k,label) in enumerate(names.items()):
            y=143+index*49
            if x==210:text(32,y+19,label,17,600)
            r=times[host,k]
            for j,(key,col) in enumerate([('E4_ms',old),('E5_ms',new)]):
                width=300*r[key]/limit
                bar(x,y+j*15,width,11,col)
                text(x+width+6,y+j*15+10,f'{r[key]:,.0f}',13,600)
    bar(32,478,976,1,'#cbd8e2')
    text(32,516,'Deflection error on 15 new arm geometries',21,700)
    text(32,545,'Absolute percentage error against the 3D simulation, 30 load cases at the original mesh resolution.',16,400,'#465b6c')
    ceiling=ceil(max(stats['worst']))
    for pos,key,caption in [(32,'mean','Mean error'),(548,'worst','Worst error')]:
        text(pos,602,caption,16,600)
        for j,col in enumerate([old,new]):
            val=stats[key][j]
            x,y=pos+130,570+j*29
            width=val*255/ceiling
            bar(x,y,width,19,col)
            text(x+width+8,y+15,f'{val:.2f}%',15,650)
    text(32,654,'Six paired rounds per implementation and operating system. The reference simulation is timed separately.',14,450,'#465b6c')
    parts.append('</g></svg>')
    (dest/'comparison.svg').write_text('\n'.join(parts)+'\n',encoding='utf8')
