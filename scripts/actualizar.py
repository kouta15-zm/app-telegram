#!/usr/bin/env python3
"""Actualiza videos.json con los videos nuevos de jw.org (español).
Lo corre GitHub Actions una vez al día. Pocas consultas: 3 listas + 1 transcripción por video nuevo."""
import json,re,os,sys,time,collections,urllib.request,datetime
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VJ=os.path.join(RAIZ,'videos.json')
API='https://b.jw-cdn.org/apis/mediator/v1/categories/S/{}?detailed=1&clientType=www'
LISTAS=['LatestVideos','VODPgmEvtMorningWorship','VODPgmEvtGilead']
def get(url,txt=False):
  r=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (app-telegram actualizador)'})
  b=urllib.request.urlopen(r,timeout=60).read()
  time.sleep(1)
  return b.decode('utf-8') if txt else json.loads(b)
d=json.load(open(VJ,encoding='utf-8'))
CAT=json.load(open(os.path.join(RAIZ,'scripts','categorias.json'),encoding='utf-8'))
libros=[b['nombre'] for b in d['libros']];caps={b['nombre']:b['capitulos'] for b in d['libros']}
alias={n:n for n in libros};alias.update({'Apocalipsis':'Revelación','Hechos de los Apóstoles':'Hechos','Cantar de los Cantares':'El Cantar de los Cantares','Salmo':'Salmos'})
names=sorted(alias,key=len,reverse=True);B='('+'|'.join(re.escape(n) for n in names)+')'
VS=r'(\d{1,3}(?:\s?(?:[-,–]|a|al|y)\s?\d{1,3})*)'
pA=re.compile(r'(?<![\wáéíóú])'+B+r'\s+(\d{1,3}):\s?'+VS)
pB=re.compile(r'(?<![\wáéíóú])'+B+r',?\s+(?:capítulo\s+)?(\d{1,3}),?\s+versículos?\s+'+VS,re.I)
pC=re.compile(r'(?<![\wáéíóú])'+B+r',?\s+capítulo\s+(\d{1,3})',re.I)
pS=re.compile(r'(?<![\wáéíóú])(Salmos?)\s+(\d{1,3})(?![\d:])')
pV=re.compile(r'\b[Vv]ersículos?\s+'+VS)
def norm(v): v=re.sub(r'\s*(?:a|al|–)\s*','-',v);v=re.sub(r'\s*y\s*',', ',v);v=re.sub(r'\s*,\s*',', ',v);return v.replace(' -','-').strip(' ,')
def cues(path):
  txt=open(path,encoding='utf-8').read();out=[]
  for blk in re.split(r'\n\s*\n',txt):
    m=re.search(r'((?:\d+:)?\d+:\d+\.\d+)\s*-->',blk)
    if not m: continue
    p=[float(x) for x in m.group(1).split(':')];s=sum(x*60**i for i,x in enumerate(reversed(p)))
    t=' '.join(l.strip() for l in blk.split('\n') if '-->' not in l and l.strip() and not l.strip().isdigit())
    out.append((s,t))
  return out
def prep(t):
  for w,n in (('[Pp]rimera','1'),('[Ss]egunda','2'),('[Tt]ercera','3'),('[Pp]rimero','1'),('[Ss]egundo','2')): t=re.sub(r'\b'+w+r' (?:carta )?(?:a|de) (?:los |las )?(?=[A-ZÁÉÍÓÚ])',n+' ',t)
  return t
def refs(path,main):
  cs=cues(path);full='';starts=[]
  for s,t in cs: starts.append((len(full),s));full+=t+' '
  # prep keeps length? no -> do per-cue prep before concat
  full='';starts=[]
  for s,t in cs: t=prep(t);starts.append((len(full),s));full+=t+' '
  def tm(pos):
    r=0
    for o,s in starts:
      if o<=pos: r=s
      else: break
    return r
  found=[];spans=[]
  def add(lib,c,v,pos,end):
    lib=alias[lib]
    if not(1<=c<=caps[lib]): return
    if any(a<=pos<b for a,b in spans): return
    spans.append((pos,end));found.append([pos,lib,c,norm(v) if v else ''])
  for p in (pA,pB,pC,pS):
    for m in p.finditer(full): add(m.group(1),int(m.group(2)),m.group(3) if p in(pA,pB) else '',m.start(),m.end())
  found.sort()
  # versículo N solos -> contexto del último libro/cap citado (hasta 90 s antes)
  for m in pV.finditer(full):
    if any(a<=m.start()<b for a,b in spans): continue
    prev=[f for f in found if f[0]<m.start() and tm(m.start())-tm(f[0])<=90]
    if prev: f=prev[-1];found.append([m.start(),f[1],f[2],norm(m.group(1))]);found.sort();spans.append((m.start(),m.end()))
  found.sort();out=[];seen=set()
  for pos,lib,c,v in found:
    k=(lib,c,v)
    if k in seen or (lib,c,v)==main: continue
    if not v and any(x[0]==lib and x[1]==c for x in seen): continue
    seen.add(k);out.append({'libro':lib,'capitulo':c,'versiculos':v,'inicio':max(0,int(tm(pos))-15)})
  # quitar capítulo solo si luego aparece con versículo
  out=[r for r in out if r['versiculos'] or not any(o['libro']==r['libro'] and o['capitulo']==r['capitulo'] and o['versiculos'] for o in out)]
  def vset(v):
    r=set()
    for p in v.split(','):
      p=p.strip()
      if '-' in p:
        a,b=p.split('-')[:2]
        if a.isdigit() and b.isdigit(): r|=set(range(int(a),int(b)+1))
      elif p.isdigit(): r.add(int(p))
    return r
  fin=[]
  for r in out:
    vs=vset(r['versiculos'])
    if vs and any(o['libro']==r['libro'] and o['capitulo']==r['capitulo'] and vs<=vset(o['versiculos']) and r['inicio']-o['inicio']<=150 for o in fin): continue
    fin.append(r)
  return fin
def cues(texto):
  out=[]
  for blk in re.split(r'\n\s*\n',texto):
    m=re.search(r'((?:\d+:)?\d+:\d+\.\d+)\s*-->',blk)
    if not m: continue
    p=[float(x) for x in m.group(1).split(':')];s=sum(x*60**i for i,x in enumerate(reversed(p)))
    t=' '.join(l.strip() for l in blk.split('\n') if '-->' not in l and l.strip() and not l.strip().isdigit())
    out.append((s,t))
  return out
ABR={'Gén':'Génesis','Éx':'Éxodo','Lev':'Levítico','Núm':'Números','Deut':'Deuteronomio','Jos':'Josué','Juec':'Jueces','Rut':'Rut','1 Sam':'1 Samuel','2 Sam':'2 Samuel','1 Rey':'1 Reyes','2 Rey':'2 Reyes','1 Crón':'1 Crónicas','2 Crón':'2 Crónicas','Esd':'Esdras','Neh':'Nehemías','Est':'Ester','Job':'Job','Sal':'Salmos','Prov':'Proverbios','Ecl':'Eclesiastés','Cant':'El Cantar de los Cantares','Is':'Isaías','Jer':'Jeremías','Lam':'Lamentaciones','Ezeq':'Ezequiel','Dan':'Daniel','Os':'Oseas','Joel':'Joel','Amós':'Amós','Abd':'Abdías','Jon':'Jonás','Miq':'Miqueas','Nah':'Nahúm','Hab':'Habacuc','Sof':'Sofonías','Ageo':'Ageo','Zac':'Zacarías','Mal':'Malaquías','Mat':'Mateo','Mar':'Marcos','Luc':'Lucas','Juan':'Juan','Hech':'Hechos','Rom':'Romanos','1 Cor':'1 Corintios','2 Cor':'2 Corintios','Gál':'Gálatas','Efes':'Efesios','Filip':'Filipenses','Col':'Colosenses','1 Tes':'1 Tesalonicenses','2 Tes':'2 Tesalonicenses','1 Tim':'1 Timoteo','2 Tim':'2 Timoteo','Tito':'Tito','Filem':'Filemón','Heb':'Hebreos','Sant':'Santiago','1 Ped':'1 Pedro','2 Ped':'2 Pedro','1 Juan':'1 Juan','2 Juan':'2 Juan','3 Juan':'3 Juan','Jud':'Judas','Apoc':'Revelación'}
pT=re.compile(r'\(('+'|'.join(re.escape(a) for a in sorted(ABR,key=len,reverse=True))+')\\.?\\s+(\\d{1,3}):([\\d,\\s\\-–]+)\\)\\s*$')
fn=lambda u:u.rsplit('/',1)[-1].lower()
def fecha(s):
  m=re.search(r'\d{4}-\d{2}-\d{2}',s or '');return m.group(0) if m else ''
def mini(m):
  im=m.get('images',{})
  for t,sz in (('wss','sm'),('lss','sm'),('wss','lg'),('lss','lg'),('lsr','sm'),('lsr','md'),('lsr','lg'),('lsr','xl'),('sqr','sm'),('sqr','lg'),('pnr','lg')):
    if im.get(t,{}).get(sz): return im[t][sz]
  return ''
def pick(m):
  fs=[f for f in m.get('files',[]) if not f.get('subtitled') and f.get('progressiveDownloadURL','').endswith('.mp4')]
  if not fs: return None
  a=[x for x in fs if x.get('label')=='720p']
  return a[0] if a else max(fs,key=lambda x:x.get('frameHeight',0))
def vtt(m):
  for f in m.get('files',[]):
    if f.get('subtitles'): return f['subtitles']['url']
  return ''
idx={fn(v['enlace']):v for v in d['videos'] if v.get('enlace')}
hoy=datetime.date.today().isoformat()
nuevos=[]
for lista in LISTAS:
  try: media=get(API.format(lista))['category'].get('media',[])
  except Exception as e: print('no se pudo leer',lista,e);continue
  for m in media:
    pc=m.get('primaryCategory','')
    if pc not in CAT or CAT[pc] is None or m['title'].startswith('JW Broadcasting'): continue
    f=pick(m)
    if not f: continue
    k=fn(f['progressiveDownloadURL'])
    cat,tema=CAT[pc]
    if k in idx:
      v=idx[k]
      if cat not in v.setdefault('categorias',[]): v['categorias'].append(cat)
      v.setdefault('publicado',fecha(m.get('firstPublished')))
      continue
    t=m['title'].strip();orador='';libro,cap,vers='',0,''
    mt=pT.search(t)
    if mt:
      libro,cap,vers=ABR[mt.group(1)],int(mt.group(2)),norm(mt.group(3).strip());t=t[:mt.start()].strip()
    g=re.search(r'\s*\(graduación de la clase (\d+) de la Escuela de Galaad\)\s*$',t)
    if g: t=t[:g.start()].strip()
    if pc in('VODPgmEvtMorningWorship','VODPgmEvtGilead','StudioTalks') and ':' in t:
      a,b=t.split(':',1)
      if len(a.split())<=4: orador,t=a.strip(),b.strip()
    if g: t+=f' (clase {g.group(1)} de Galaad)'
    v={'libro':libro,'capitulo':cap,'versiculos':vers,'orador':orador,'titulo':t,'enlace':f['progressiveDownloadURL'],
       'miniatura':mini(m),'clave':m.get('naturalKey',''),'subtitulos':vtt(m),'categorias':[cat],'temas':[tema] if tema else [],
       'referencias':[],'publicado':fecha(m.get('firstPublished')),'agregado':hoy}
    if v['subtitulos']:
      try:
        rs=refs(get(v['subtitulos'],True),(libro,cap,vers) if libro else None)
        if not libro:
          conv=[r for r in rs if r['versiculos']]
          if conv:
            cnt=collections.Counter((r['libro'],r['capitulo']) for r in conv)
            best=max(conv,key=lambda r:(cnt[(r['libro'],r['capitulo'])],-rs.index(r)))
            v['libro'],v['capitulo'],v['versiculos']=best['libro'],best['capitulo'],best['versiculos']
            rs=[r for r in rs if r is not best]
        v['referencias']=rs
      except Exception as e: print('sin citas',v['titulo'],e)
    idx[k]=v;d['videos'].append(v);nuevos.append(v)
    print('nuevo:',cat,'|',v['titulo'],'|',len(v['referencias']),'citas')
if nuevos or True:
  s=json.dumps(d,ensure_ascii=False,indent=0)
  if s!=open(VJ,encoding='utf-8').read():
    open(VJ,'w',encoding='utf-8').write(s);print('videos.json actualizado:',len(nuevos),'nuevos')
  else: print('sin cambios')
