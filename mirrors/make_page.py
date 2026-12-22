import json
d=json.load(open('sim_draw.json')); r=json.load(open('sim_results.json'))
w={k:v for k,v in d['walls'].items() if not k.startswith('grid')}
st={}
for x in r:
    if x['glue'] and x['m']!='grid':
        s=st.setdefault(f"{x['m']}|{x['S']}|{x['g']}",[0,0,0,0]); s[0]+=x['vis']/12; s[1]+=x['worst']/12; s[2]+=x['lt']/12; s[3]+=(x['ov']>0)
T='''<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>סימולציית מראות – שלב 1</title><style>
body{margin:0;background:#f4f2ee;color:#222;font:16px/1.5 system-ui,Arial,sans-serif}
header{padding:16px}h1{font-size:20px;margin:0 0 4px}p{margin:4px 0}
.c{position:sticky;top:0;background:#fff;padding:10px 16px;border-bottom:1px solid #ccc;z-index:2}
.r{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0}.r b{width:58px;font-size:14px;line-height:1.2}
button{min-height:42px;min-width:42px;padding:0 7px;border:1px solid #999;border-radius:8px;background:#fff;font:inherit;color:#222}
button[aria-pressed=true]{background:#234;color:#fff}
section{margin:16px}h2{font-size:17px;margin:0}.s{overflow:auto;direction:ltr;border:1px solid #ccc;background:#efece6}
svg{display:block}small{color:#555}#cal{padding:0 16px}#card{height:40px;background:#234;border-radius:4px}input{width:100%}
</style></head><body><header><h1>סימולציה: איך הקיר ייראה</h1><p>מראות מלאכותיות, לא המראות שלך. כולל טעות הדבקה ידנית משוערת.</p></header>
<div class="c"><div class="r" id="S"><b>סטייה (מ"מ)</b></div><div class="r" id="g"><b>מרווח (מ"מ)</b></div><div class="r" id="v"><b>תצוגה</b></div></div>
<div id="cal" hidden><p>הנח כרטיס אשראי על המסך וכוונן עד שהפס שווה לצד הקצר שלו (5.4 ס"מ). אחר כך החזק את המסך 40 ס"מ מהעיניים: זה הגודל שרואים מ-2 מטר.</p>
<div dir="ltr"><div id="card"></div><input aria-label="כיול" id="k" type="range" min="3" max="6.6" step="0.05" value="6.2"></div></div><main id="m"></main>
<script>const D=__D__,ST=__ST__,s={S:4,g:4,v:'wall'},M={random:'הנחה אקראית (מיושרת ביד)',rotate:'סיבוב בלבד',full:'סיבוב + בחירת מיקום'};
const opt={S:[1,2,4,7].map(x=>[x,'±'+x]),g:[2,3,4,5,6].map(x=>[x,x]),v:[['wall','קיר ימין שלם'],['real','גודל אמיתי מ-2 מטר']]};
for(const a in opt)for(const[x,t]of opt[a]){const b=document.createElement('button');b.textContent=t;b.onclick=()=>{s[a]=x;go()};b.dataset.k=a+x;document.getElementById(a).append(b)}
k.oninput=()=>go();
function wall(m,S,g){return D[m+'|'+S+'|'+g].slice(0,63).map(p=>'<polygon points="'+p.map(q=>q[0]+','+(-q[1])).join(' ')+'"/>').join('')}
function svg(m,S,g,vb,w){return `<svg viewBox="${vb}" style="width:${w}" fill="#8a6237" role="img" aria-label="${M[m]}">${wall(m,S,g)}</svg>`}
function go(){document.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',['S','g','v'].some(a=>b.dataset.k==a+s[a])));
const real=s.v=='real',px=+k.value;cal.hidden=!real;card.style.width=54*px+'px';
document.getElementById('m').innerHTML=Object.keys(M).map(m=>{const t=ST[m+'|'+s.S+'|'+s.g];return `<section><h2>${M[m]}</h2><small>תפרים שסוטים מעל 1.5 מ"מ: ${Math.round(100*t[0])}% · הגרוע: ${t[1].toFixed(1)} מ"מ · צרים מ-1.5 מ"מ: ${Math.round(100*t[2])}%${t[3]?' · <b>יש מראות שנוגעות או עולות זו על זו ב-'+t[3]+' מ-12 הרצות</b>':''}</small><div class="s">${svg(m,s.S,s.g,real?'0 -1300 1400 950':'0 -2160 1400 2290',real?1400*px*.2+'px':'min(100%,520px)')}</div></section>`}).join('')}
go()</script></body></html>'''
open('stage1.html','w').write(T.replace('__D__',json.dumps(w,separators=(',',':'))).replace('__ST__',json.dumps(st)))
