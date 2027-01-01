"""Plan view of the five retained STEP layouts, in mm at a common scale."""
import json,sys,math
from pathlib import Path
src=Path(sys.argv[1])
data=json.loads((src/'E1-ubuntu-24.04/selection.json').read_text())['designs']
svg=['''<svg xmlns="http://www.w3.org/2000/svg" width="1250" height="355" viewBox="0 0 1250 355" role="img">
<title>Five selected linkages at 30 degrees on the same scale</title>
<rect width="1250" height="355" fill="#101e2c"/>
<g font-family="system-ui, sans-serif" fill="#f3f6f7">
<text x="28" y="36" font-size="21" font-weight="650">E1   /   Five retained layouts</text>
<text x="1220" y="36" font-size="15" fill="#bed0dd" text-anchor="end">30° input angle     ·     shared scale     ·     mm</text>''']
for j,design in enumerate(data):
    d,a,b,c,w,t=design['parameters']
    vol,dy,strain,gap,stroke=design['measures']
    x,y=a*math.cos(math.pi/6),a/2
    r=math.hypot(d-x,y)
    alpha=math.atan2(-y,d-x)+math.acos((b*b+r*r-c*c)/(2*b*r))
    tx,ty=x+b*math.cos(alpha),y+b*math.sin(alpha)
    p=[(0,0),(d,0),(x,y),(tx,ty)]
    mid=125+j*250
    scale=2.14
    svg.append(f'<g transform="translate({mid},0)"><text y="73" text-anchor="middle" font-size="17" font-weight="600">#{design["id"]}</text>')
    svg.append(f'<g transform="translate({-scale*max(tx,d)/2:.4f},223) scale({scale},-{scale})">')
    svg.append(f'<path d="M0 0 H{d}" stroke="#abbaCA" stroke-width="0.7" stroke-dasharray="2 2"/>')
    for i,k,color in [(0,2,'#ee9455'),(2,3,'#40b8b2'),(1,3,'#98aee7')]:
        u,v=p[i]
        h,z=p[k]
        length=math.hypot(h-u,z-v)
        ang=math.degrees(math.atan2(z-v,h-u))
        svg.append(f'<g transform="translate({u},{v}) rotate({ang})"><rect x="{-w/2}" y="{-w/2}" width="{length+w}" height="{w}" fill="{color}" stroke="#102231" stroke-width=".45"/></g>')
    for u,v in p: svg.append(f'<circle cx="{u}" cy="{v}" r="2.5" fill="#101e2c" stroke="#f6fffe" stroke-width=".45"/>')
    svg.append('</g>')
    for ypos,label,value in [(267,'Travel',f'{stroke:.2f} mm'),(295,'Deflection',f'{dy:.3f} mm'),(323,'Blank',f'{vol/1000:.2f} cm³')]:
        svg.append(f'<text x="-94" y="{ypos}" font-size="15" fill="#b9cedd">{label}</text><text x="94" y="{ypos}" text-anchor="end" font-size="15">{value}</text>')
    svg.append('</g>')
svg.append('</g></svg>')
print(chr(10).join(svg))
