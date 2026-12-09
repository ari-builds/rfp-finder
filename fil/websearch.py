"""Free web research: Scrapling searches + fetches pages, NVIDIA model reads them. No Base44 credits.
usage: python3 websearch.py "search query" "what to extract" [n_pages]"""
import sys,os,json,re,urllib.parse,requests
from scrapling.fetchers import Fetcher, StealthyFetcher
MODEL=os.environ.get('NV_MODEL','nvidia/nemotron-3.5-super-vl-120b-a12b')
def _bing_url(h):
    import base64
    m=re.search(r'[?&]u=a1([^&]+)',h)
    if not m: return h
    b=m.group(1); b+='='*(-len(b)%4)
    try: return base64.urlsafe_b64decode(b).decode()
    except Exception: return h
def brave(q,n=8):
    p=StealthyFetcher.fetch('https://search.brave.com/search?q='+urllib.parse.quote(q),headless=True,timeout=45000)
    out=[]
    for a in p.css('#results a'):
        u=a.attrib.get('href','')
        if u.startswith('http') and 'brave.com' not in u and u not in out: out.append(u)
    return out[:n]
def ddg(q,n=8):
    r=requests.post('https://html.duckduckgo.com/html/',data={'q':q},headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'},timeout=25)
    out=[]
    for m in re.findall(r'uddg=([^&"]+)',r.text):
        u=urllib.parse.unquote(m)
        if u.startswith('http') and 'duckduckgo' not in u and u not in out: out.append(u)
    return out[:n]
def search(q,n=8):
    for f in (ddg,brave,bing):
        try:
            r=f(q,n)
            if r: print('via',f.__name__,flush=True);return r
        except Exception: pass
    return []
def bing(q,n=8):
    p=StealthyFetcher.fetch('https://www.bing.com/search?setlang=en&cc=US&q='+urllib.parse.quote(q),headless=True,network_idle=True,timeout=60000)
    out=[]
    for a in p.css('li.b_algo h2 a'):
        u=_bing_url(a.attrib.get('href',''))
        if u.startswith('http') and 'bing.com' not in u and u not in out: out.append(u)
    return out[:n]
def fetch(u,limit=6000):
    try:
        p=Fetcher.get(u,timeout=25,stealthy_headers=True)
        t=' '.join(p.get_all_text(ignore_tags=('script','style')).split())
    except Exception as e: t=''
    return t[:limit]
def ask(prompt,maxtok=1500):
    r=requests.post('https://integrate.api.nvidia.com/v1/chat/completions',headers={'Authorization':'Bearer '+os.environ['NVIDIA_API_KEY']},
      json={'model':MODEL,'messages':[{'role':'user','content':prompt}],'temperature':0.1,'max_tokens':maxtok,'chat_template_kwargs':{'enable_thinking':False}},timeout=180)
    r.raise_for_status();c=r.json()['choices'][0]['message']['content'] or '';return re.sub(r'(?s)<think>.*?</think>','',c).strip()
def research(q,task,n=6):
    urls=search(q,n);docs=[]
    for u in urls:
        t=fetch(u)
        if len(t)>200: docs.append(f'SOURCE {u}\n{t}')
    if not docs: return {'query':q,'urls':urls,'answer':'no pages fetched'}
    a=ask(f"{task}\nUse ONLY the sources below. Every fact must cite its SOURCE url. If nothing fits, say NONE. Do not invent.\n\n"+'\n\n'.join(docs)[:28000])
    return {'query':q,'urls':urls,'answer':a}
if __name__=='__main__':
    print(json.dumps(research(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 6),indent=1))
