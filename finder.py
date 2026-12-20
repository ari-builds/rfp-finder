"""NetClicks RFP Finder: free version of Bigger Budget Projects.
import retry_patch
Sources: US state/town/nonprofit portals + CanadaBuys open tender CSV + Bing (via Scrapling) over procurement portals, bid boards and org sites.
NVIDIA reads each page and extracts website RFPs. Output: data/rfps.json"""
import os,re,json,csv,io,datetime,hashlib,subprocess,tempfile,urllib.parse,requests,time
from scrapling.fetchers import Fetcher, StealthyFetcher
NV=os.environ['NVIDIA_API_KEY']
# DIAG 2026-12-19: minimaxai/minimax-m3.1-flash backend hangs -> read timeout every call (3x240s wasted, no fit scores).
# qwen/qwen4-35b-a3b answers in ~7s with clean JSON (tested 2026-12-20). Override with NV_MODEL env var.
MODELS=[os.environ.get('NV_MODEL') or 'qwen/qwen4-35b-a3b','z-ai/glm-5.3-flash','nvidia/nemotron-3.5-lightning-30b-a3b']
TODAY=datetime.date.today()
WEB=re.compile(r'\b(web ?site|web design|web development|website redesign|cms|wordpress|drupal|squarespace|webflow|digital presence|site web)\b',re.I)
def nv(prompt,maxtok=3000):
    for mdl in MODELS:
        for a in range(2):
            try:
                r=requests.post('https://integrate.api.nvidia.com/v1/chat/completions',headers={'Authorization':'Bearer '+NV},json={'model':mdl,'messages':[{'role':'user','content':prompt}],'temperature':0.1,'max_tokens':maxtok},timeout=120)
                r.raise_for_status();c=r.json()['choices'][0]['message']['content'] or ''
                return re.sub(r'(?s)<think>.*?</think>','',c).strip()
            except Exception as e: print('nv err',mdl,a,e);time.sleep(3)
    return ''
def jparse(t):
    m=re.search(r'(?s)\[.*\]',t)
    if not m: return []
    try: return json.loads(m.group(0))
    except Exception:
        try:
            import json_repair
        except ImportError:
            import subprocess,sys;subprocess.run([sys.executable,'-m','pip','install','-q','json_repair']);import json_repair
        try: r=json_repair.loads(m.group(0));return r if isinstance(r,list) else []
        except Exception: return []
def bing(q,n=8):
    try: p=StealthyFetcher.fetch('https://www.bing.com/search?setlang=en&cc=US&count=20&q='+urllib.parse.quote(q),headless=True,network_idle=True,timeout=60000)
    except Exception as e: print('bing err',e);return []
    out=[]
    for a in p.css('li.b_algo h2 a'):
        h=a.attrib.get('href','');m=re.search(r'[?&]u=a1([^&]+)',h)
        if m:
            b=m.group(1);b+='='*(-len(b)%4)
            try:
                import base64;h=base64.urlsafe_b64decode(b).decode()
            except Exception: pass
        if h.startswith('http') and 'bing.com' not in h and h not in out: out.append(h)
    return out[:n]
def page_text(u,limit=9000):
    try:
        if u.lower().split('?')[0].endswith('.pdf'):
            r=requests.get(u,timeout=40,headers={'User-Agent':'Mozilla/5.0'})
            with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
                f.write(r.content);f.flush()
                t=subprocess.run(['pdftotext','-l','6',f.name,'-'],capture_output=True,text=True,timeout=60).stdout
        else:
            p=Fetcher.get(u,timeout=30,stealthy_headers=True)
            t=p.get_all_text(ignore_tags=('script','style','nav','footer'))
            if len(t.strip())<400:
                p=StealthyFetcher.fetch(u,headless=True,network_idle=True,timeout=60000);t=p.get_all_text(ignore_tags=('script','style','nav','footer'))
        return ' '.join(t.split())[:limit]
    except Exception as e: return ''
EXTRACT='''You read procurement pages for a small web design studio (NetClicks by Ari, US-based, builds WordPress/Squarespace/custom sites).
Find every OPEN request for proposals / quotes / qualifications whose main scope is a website (redesign, new build, CMS migration, accessibility remediation, hosting/maintenance) in the text below. Ignore construction, software systems, IT hardware, and anything already awarded or closed.
Return ONLY a JSON array (or []). Each item:
{"org":"buyer name","title":"project title","sector":"government|nonprofit|education|healthcare|association|other","location":"city, state/province, country","budget":"as published, or null","budget_est":"your conservative estimate like $20K-$40K if none published, mark with EST","due":"YYYY-MM-DD or null","scope":"one sentence","platform":"CMS named or null","requirements":"key restrictions (local only, insurance, certifications, years of experience)","contact":"name/email if published","url":"best link to the RFP"}
Use only facts in the text. Today is %s.
SOURCE URL: %s
TEXT:
%s'''
QUERIES_US=['site:commbuys.com website', 'Massachusetts town "website redesign" request for proposals 2026', 'New Hampshire town website redesign RFP 2026', 'site:.gov "website redesign" "request for proposals" 2026', 'site:.gov "website design" RFP proposals due 2027', 'site:.org "website redesign" "request for proposals" 2026', 'site:.edu "website redesign" RFP 2026', 'site:govspend.com website redesign', 'site:rfpmart.com website design USA', 'site:publicpurchase.com website redesign', 'site:ionwave.net website redesign', 'site:periscopeholdings.com website', '"chamber of commerce" "website RFP" 2026 United States', 'nonprofit "website RFP" due January 2027', '"housing authority" website redesign RFP 2026', '"parks and recreation" website redesign RFP 2026', '"economic development" website redesign RFP 2026', '"water district" OR "utility district" website redesign RFP 2026', 'Connecticut OR Rhode Island OR Maine town website redesign RFP 2026', 'New York OR New Jersey OR Pennsylvania website redesign RFP 2026']
QUERIES_BASE=['"request for proposals" "website redesign" 2026','"RFP" "website redesign" proposals due January 2027','"request for proposals" website development nonprofit 2026','"request for qualifications" website redesign city 2026','town "website redesign" RFP 2026 proposals due','county website redesign request for proposals 2026','school district website redesign RFP 2026','"website redesign" RFP chamber of commerce 2026','association website redesign RFP 2026','"request for proposals" "website" foundation 2026 deadline','site:bidnetdirect.com website redesign','site:bonfirehub.com website redesign','site:procurement.opengov.com website redesign','site:demandstar.com website redesign','"RFP" website redesign Canada 2026','"request for proposals" "Squarespace" OR "WordPress" website 2026','tourism website redesign RFP 2026','library website redesign RFP 2026','transit website redesign RFP 2026','museum website redesign request for proposals 2026']
QUERIES=[]  # search engine returned junk; portals.py reads bid portals directly
def canadabuys():
    out=[]
    try:
        r=requests.get('https://canadabuys.canada.ca/opendata/pub/openTenderNotice-ouvertAvisAppelOffres.csv',timeout=120)
        # DIAG 2026-12-20: CSV reachable (HTTP 200, ~950 open tenders) but only 0-1 titles/day carry web
        # terms, so also catch website-scope wording in the tender description column.
        CBDESC=re.compile(r'(website|web site).{0,120}(redesign|design|development|refresh|rebuild|migration|upgrade|remediation|hosting)|(redesign|development|refresh|rebuild|migration|upgrade|remediation|hosting).{0,120}(website|web site)|new (web ?site)|(cms|drupal|wordpress).{0,60}web ?site',re.I)
        for x in csv.DictReader(io.StringIO(r.content.decode('utf-8-sig','ignore'))):
            t=x.get('title-titre-eng','')
            if not (WEB.search(t) or CBDESC.search((x.get('tenderDescription-descriptionAppelOffres-eng') or '')[:900])):continue
            d=(x.get('tenderClosingDate-appelOffresDateCloture') or '')[:10]
            out.append({'org':x.get('contractingEntityName-nomEntitContractante-eng'),'title':t,'sector':'government','location':(x.get('contractingEntityAddressCity-entiteContractanteAdresseVille-eng') or '')+', '+(x.get('contractingEntityAddressProvince-entiteContractanteAdresseProvince-eng') or '')+', Canada','budget':None,'budget_est':None,'due':d or None,'scope':(x.get('tenderDescription-descriptionAppelOffres-eng') or '')[:300],'platform':None,'requirements':x.get('tradeAgreements-accordsCommerciaux-eng'),'contact':x.get('contactInfoEmail-informationsContactCourriel'),'url':x.get('noticeURL-URLavis-eng') or 'https://canadabuys.canada.ca','source':'CanadaBuys'})
    except Exception as e: print('canadabuys err',e)
    return out
def main():
    os.makedirs('data',exist_ok=True)
    old={}
    if os.path.exists('data/rfps.json'):
        for r in json.load(open('data/rfps.json'))['rfps']: old[r['id']]=r
    seen_urls=set(json.load(open('data/seen.json'))) if os.path.exists('data/seen.json') else set()
    import portals
    found=portals.all_portals();print('portals',len(found))
    found+=canadabuys();print('with canadabuys',len(found))
    for q in QUERIES:
        urls=bing(q);print(q,len(urls),flush=True)
        for u in urls:
            if u in seen_urls:continue
            seen_urls.add(u);t=page_text(u)
            if len(t)<300 or not WEB.search(t):continue
            for it in jparse(nv(EXTRACT%(TODAY,u,t))):
                if isinstance(it,dict) and it.get('title'): it.setdefault('url',u);it['source']=urllib.parse.urlparse(u).netloc;found.append(it)
    for it in found:
        it['id']=hashlib.md5(((it.get('org') or '')+'|'+(it.get('title') or '')).lower().encode()).hexdigest()[:12]
        if it['id'] not in old: it['added']=str(TODAY)
        else: it['added']=old[it['id']].get('added',str(TODAY))
        old[it['id']]={**old.get(it['id'],{}),**it}
    keep=[r for r in old.values() if not r.get('due') or r['due']>=str(TODAY)]
    # fit scoring by NVIDIA in batches
    need=[r for r in keep if 'fit' not in r]
    for i in range(0,len(need),12):
        b=need[i:i+12]
        res=jparse(nv('Score each website RFP for NetClicks by Ari: a 1-2 person US web studio (Massachusetts), strong on small-business and contractor sites, no government past performance yet, no special insurance on file. Favour: budgets $5K-$60K, nonprofits/associations/small towns, WordPress/Squarespace, US or Canada open to remote. Penalise: local-vendor-only outside MA/NH, required certifications/large insurance, enterprise scale, non-website scope. Return ONLY a JSON array of {"id":..,"fit":0-100,"why":"one short plain sentence"}.\n'+json.dumps([{k:r.get(k) for k in ('id','org','title','sector','location','budget','budget_est','scope','platform','requirements')} for r in b])))
        for s in res:
            if isinstance(s,dict) and s.get('id') in old: old[s['id']]['fit']=s.get('fit');old[s['id']]['why']=s.get('why')
    keep=sorted([r for r in old.values() if not r.get('due') or r['due']>=str(TODAY)],key=lambda r:(-(r.get('fit') or 0),r.get('due') or '9'))
    json.dump({'updated':datetime.datetime.utcnow().isoformat(timespec='minutes')+'Z','count':len(keep),'rfps':keep},open('data/rfps.json','w'),indent=1)
    json.dump(sorted(seen_urls)[-4000:],open('data/seen.json','w'))
    print('DONE',len(keep))
    try:
        def git(*a): return subprocess.run(['git',*a],capture_output=True,text=True)
        git('config','user.name','jarvis-bot')
        git('config','user.email','netclicksbyari@gmail.com')
        git('add','data/rfps.json','data/seen.json')
        git('commit','-m','RFP refresh')
        for attempt in range(1,7):
            git('pull','--rebase','-X','theirs')
            pushed=git('push')
            if pushed.returncode==0: break
            if attempt<6: time.sleep(10*attempt)
    except Exception as e: print('git commit/push err',e)
if __name__=='__main__':
    try: main()
    finally:
        import subprocess,sys,os
        subprocess.run([sys.executable,'-m','pip','install','-q','pynacl','dnspython'])
        os.environ['OV_LIMIT']='4200'
        subprocess.run([sys.executable,'-u','ov/runner.py','all'])
