"""Orthographic finalist comparisons drawn from the archived parameters."""
from html import escape
from search import *
from models import motion_input,vessel_spec

def svg(sets,kind):
    lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 1010" width="1240" height="1010" role="img">',
           '<title>Fifteen shortlisted designs, same scale within each row</title>',
           '<rect width="1240" height="1010" fill="#f3f5f6"/>',
           '<g font-family="DejaVu Sans, Arial, sans-serif">']
    add=lines.append
    def text(x,y,label,size=16,color='#162c44',weight=400,anchor='middle'):
        add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(str(label))}</text>')
    text(32,44,'E3   /   '+('Five fixed priorities' if kind=='delivery' else 'Five options for mixed priorities'),28,weight=700,anchor='start')
    text(1206,43,'SEED 3101     /     DIMENSIONS IN MM',14,'#49647a',600,'end')
    for j,task in enumerate(TASKS):
        row=sets[task]; y=78+302*j
        color=['#156b89','#126b5c','#9c5028'][j]
        text(32,y+12,['01     Linkages at the starting pose','02     Arm cross-sections','03     Vessel sections'][j],20,color,700,'start')
        text(1206,y+12,['Measured travel between endpoints','Deflection under the vertical load','Height including the base'][j],15,'#415468',400,'end')
        for i,q in enumerate(row['params']):
            x=146+237*i
            add(f'<rect x="{x-113}" y="{y+30}" width="226" height="248" rx="9" fill="#fff" stroke="#d9e0e6"/>')
            priority=PREFER[task][i].capitalize() if kind=='delivery' else ('Balanced' if not i else 'Option '+str(i+1))
            text(x,y+57,priority,16,color,700)
            ident=row['picks'][i]
            cost=row['costs'][i]
            if task=='motion':
                spec,(d,a,b,c,e)=motion_input(q)
                w=spec[4]; pts=[(0.,0.),(d,0.),(a,b),(c,e)]
                add(f'<g transform="translate({x-84},{y+190}) scale(2.08,-2.08)">')
                add(f'<path d="M0 0H{d}" fill="none" stroke="#8ba0b1" stroke-dasharray="2 2"/>')
                for m,((p,r),fill) in enumerate(zip([(0,2),(2,3),(1,3)],['#efad45','#237e9b','#384969'])):
                    dx,dy=pts[r][0]-pts[p][0],pts[r][1]-pts[p][1]
                    add(f'<g transform="translate({pts[p][0]} {pts[p][1]}) rotate({math.degrees(math.atan2(dy,dx))})"><rect x="{-w/2}" y="{-w/2}" width="{math.hypot(dx,dy)+w}" height="{w}" fill="{fill}" stroke="#17334b" stroke-width=".34"/></g>')
                for u,v in pts:add(f'<circle cx="{u}" cy="{v}" r="2.5" fill="#fff" stroke="#17334b" stroke-width=".45"/>')
                add('</g>')
                label=f'{-cost[3]:.2f} mm travel'
            elif task=='arm':
                k=q[0];w,h,t=np.array(q[1:])/5
                add(f'<g transform="translate({x},{y+142}) scale(6.32)">')
                def rect(cx,cy,b,d,fill=color):
                    add(f'<rect x="{cx-b/2}" y="{cy-d/2}" width="{b}" height="{d}" fill="{fill}"/>')
                if k==1:
                    rect(0,0,t,h)
                    for sign in (-1,1):rect(0,sign*(h-t)/2,w,t)
                elif k==4:rect(0,0,2*t,h);rect(0,0,w,2*t)
                else:
                    rect(0,0,w,h)
                    if k==2:rect(0,0,w-2*t,h-2*t,'white')
                    if k==3:
                        for sign in (-1,1):rect(sign*(w-t)/4,0,(w-3*t)/2,h-2*t,'white')
                add('</g>')
                label=f'{TYPES[k]}  ·  {cost[1]:.3f} mm'
            else:
                r,h,t=vessel_spec(q,False)
                z=np.linspace(2.4,h+2.4,5)
                right=list(zip(r+t,z));left=list(zip(-r-t,z))
                inside=list(zip(r,z))+list(zip(-r[::-1],z[::-1]))
                def polygon(pts,fill):
                    add('<polygon fill="'+fill+'" points="'+' '.join(f'{u:.4f},{v:.4f}' for u,v in pts)+'"/>')
                add(f'<g transform="translate({x},{y+216}) scale(1.58,-1.58)">')
                polygon([(-r[0]-t,0),(r[0]+t,0)]+right+left[::-1],color)
                polygon(inside,'#e1f1f3')
                add('</g>')
                label=f'{h+2.4:.1f} mm tall'
            text(x,y+241,label,16,weight=600)
            text(x,y+263,f'ID {ident}   /   {cost[0]/1000:.2f} cm³ solid',13,'#53677c')
    text(32,998,'Same scale within each row. Material volumes describe the CAD solids before slicing.',14,'#53677c',400,'start')
    add('</g></svg>')
    return '\n'.join(lines)+'\n'
