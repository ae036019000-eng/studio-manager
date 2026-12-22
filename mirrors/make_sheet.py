"""דף מדידה A4 עם סימוני ArUco. כל המידות במ"מ, ראשית בפינה השמאלית העליונה."""
import cv2, json, math
D=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50); S=24
xs=[9,51,93,135,177]
POS=[(x,9) for x in xs]+[(9,42),(177,42),(9,231),(177,231)]+[(x,264) for x in xs]
if __name__=='__main__':
    s=''
    for i,(x,y) in enumerate(POS):
        m=cv2.aruco.generateImageMarker(D,i,6); u=S/6
        s+=f'<rect x="{x}" y="{y}" width="{S}" height="{S}"/>'
        for r in range(6):
            for c in range(6):
                if m[r,c]: s+=f'<rect x="{x+c*u-.01}" y="{y+r*u-.01}" width="{u+.02}" height="{u+.02}" fill="#fff"/>'
    R=180/math.sqrt(3)
    hx=' '.join(f'{105+R*math.cos(math.radians(30+60*k)):.2f},{148.5+R*math.sin(math.radians(30+60*k)):.2f}' for k in range(6))
    s+=f'<polygon points="{hx}" fill="none" stroke="#ccc" stroke-width=".3" stroke-dasharray="2 2"/>'
    s+='<g stroke="#000" stroke-width=".3"><path d="M30 175H180M30 171v8M180 171v8M60 62V222"/><path d="M56 62h8M56 222h8"/></g>'.replace('M60 62V222','M60 80V220').replace('M56 62h8M56 222h8','M56 80h8M56 220h8')
    def t(x,y,z,k,e=''): return f'<text x="{x}" y="{y}" font-size="{z}" text-anchor="middle" direction="rtl" {e}>{k}</text>'
    s+=t(120,169,5,'הקו הזה חייב להיות 15 ס"מ')+t(0,0,5,'הקו הזה חייב להיות 14 ס"מ','transform="translate(55 128) rotate(-90)"')
    s+=t(120,105,7,'להניח כאן את המראה')+t(120,115,5,'הגב למעלה, הצד המבריק על הדף')+t(120,124,5,'שפיץ אחד לכיוון החץ')
    s+='<path d="M120 97V80M114 87l6-7 6 7" fill="none" stroke="#000" stroke-width="1"/>'
    open('sheet.html','w').write(f'<!DOCTYPE html><meta charset="utf-8"><style>@page{{size:210mm 297mm;margin:0}}body{{margin:0}}svg{{display:block;width:210mm;height:296.9mm}}text{{font-family:Arial,sans-serif}}</style><svg viewBox="0 0 210 296.9">{s}</svg>')
    json.dump(dict(size=S,pos=POS),open('sheet.json','w'))
