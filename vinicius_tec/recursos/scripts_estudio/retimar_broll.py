import json,sys,importlib.util
# Uso: python retimar_broll.py vinicius_tec/<projeto>  (ajusta inicio/fim das cenas pelos gatilhos "quando"; backup em timeline_antes_retimar.json)
# Regras: entra <=0,6 s antes do 1o gatilho; ultimo elemento >=3 s; buraco <1 s emendado; i01, Pexels e 3D fixos.
import re,unicodedata
p=sys.argv[1]
import shutil; shutil.copy(p+'/timeline.json', p+'/timeline_antes_retimar.json')
t=json.load(open(p+'/timeline.json',encoding='utf-8'))
segs=json.load(open(p+'/broll_revisao/v3/palavras.json',encoding='utf-8'))
W=[w for s in segs for w in s['palavras']]
def n(s): return re.sub(r'[^a-z0-9 ]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode())
def quandos(o,acc):
    if isinstance(o,dict):
        for k,v in o.items():
            if k=='quando' and isinstance(v,str): acc.append(v)
            else: quandos(v,acc)
    elif isinstance(o,list):
        for x in o: quandos(x,acc)
    return acc
def achar(q,a,b):
    qs=n(q).split()
    for i,w in enumerate(W):
        if w['t']<a-0.5 or w['t']>b+0.5: continue
        if all(i+j<len(W) and n(W[i+j]['w'])==qs[j] for j in range(len(qs))): return w['t']
LEAD,HOLD,HOLDMAX,GAP=0.6,3.0,4.5,1.0
B=sorted(t['broll'],key=lambda b:b['inicio'])
fixo=lambda b: b['id']=='i01' or b.get('origem','').startswith('video') or str(b.get('clipe','')).endswith('_3d.mp4') or b.get('cena',{}).get('modelo') in (None,'video')
info=[]
for b in B:
    a=b['inicio'];e=a+b['duracao']
    ts=[x for x in (achar(q,a,e) for q in quandos(b.get('cena',{}),[])) if x is not None]
    info.append((min(ts),max(ts)) if ts and not fixo(b) else None)
log=[]
# 1) inicio: no maximo LEAD antes do 1o gatilho
for b,inf in zip(B,info):
    a=b['inicio'];e=a+b['duracao']
    if inf:
        na=max(a, inf[0]-LEAD) if inf[0]-a>LEAD+0.6 else a
        ne=max(e, inf[1]+HOLD)
        ne=min(ne, max(e, inf[1]+HOLDMAX))
        b['_a'],b['_e']=na,ne
    else: b['_a'],b['_e']=a,e
# 2) resolver sobreposicao: a seguinte manda no inicio; encurta a anterior sem baixar de ult+2.0
for k in range(len(B)-1):
    c,d=B[k],B[k+1]
    if c['_e']>d['_a']:
        lim=(info[k][1]+2.0) if info[k] else c['_e']
        if lim<=d['_a']: c['_e']=d['_a']
        else:
            c['_e']=lim
            d['_a']=lim if not fixo(d) else d['_a']
            if c['_e']>d['_a']: c['_e']=d['_a']
# 3) fechar buracos < GAP
for k in range(len(B)-1):
    c,d=B[k],B[k+1]
    if 0<d['_a']-c['_e']<GAP:
        if fixo(c): d['_a']=c['_e']
        else: c['_e']=d['_a']
for b in B:
    na,ne=round(b.pop('_a'),2),round(b.pop('_e'),2)
    if abs(na-b['inicio'])>0.05 or abs(ne-(b['inicio']+b['duracao']))>0.05:
        log.append(f"{b['id']}: {b['inicio']:.2f}-{b['inicio']+b['duracao']:.2f} -> {na:.2f}-{ne:.2f}")
    b['inicio'],b['duracao']=na,round(ne-na,2)
t['broll']=B
json.dump(t,open(p+'/timeline.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('\n'.join(log)); print(len(log),'cenas alteradas')
