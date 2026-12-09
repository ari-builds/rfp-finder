import json,re,sys,urllib.parse as up,concurrent.futures as cf
import os;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);sys.argv=['x'];import retry_patch;D=H+'/data'
import websearch as w
r=json.load(open(D+'/leads_with_emails.json'))
NONBIZ=re.compile(r'council|office of|chamber|lions club|school|church|parish|ministr|association|assn|society|foundation|consulate|embassy|city of|county|district|university|college|federation|alliance|league|club|nonprofit|community center|memorial park|housing|court\b|hospital|union\b',re.I)
GOVMAIL=re.compile(r'\.gov$|\.edu$|lacity|lionsclubs|newyorklife|statefarm|allstate|farmers\.com|kw\.com|remax|coldwell|century21|compass\.com',re.I)
def clean(e):
    e=up.unquote(e).strip(' .%').lower(); e=re.sub(r'^[^a-z0-9]+','',e)
    e=re.sub(r'^(?:\d+%?7c)+','',e); return e
seen=set(); keep=[]
for x in sorted(r,key=lambda x:-x['final_score']):
    if not x['emails'] or x['final_score']<30: continue
    if x['verdict']=='broken' and x['final_score']>=100: continue   # mostly deep-link 404/403 false positives
    if NONBIZ.search(x['name']): continue
    em=[clean(e) for e in x['emails']]; em=[e for e in dict.fromkeys(em) if re.fullmatch(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}',e) and not GOVMAIL.search(e.split('@')[1])]
    if not em: continue
    k=x['name'].lower()
    if k in seen: continue
    seen.add(k); x['emails']=em; keep.append(x)
def line(x):
    # only non-identifying data goes to NVIDIA: the site problems
    p=("Write ONE casual lowercase opening line for a cold email, like a quick text from a friend, under 25 words. "
       "It names the single most noticeable problem below in plain words and ends with 'so i rebuilt it here:' . "
       "Example: hey, your site's from 2012 and doesn't load right on phones, so i rebuilt it here: "
       "No em dashes, no hype words, no questions. Problems: "+'; '.join(x['issues'][:4]))
    import time
    for a in range(5):
      try: return w.ask(p,400).split('\n')[0].strip().strip('"')
      except Exception as e: time.sleep(30*(a+1))
    return ''
with cf.ThreadPoolExecutor(2) as ex:
    for x,l in zip(keep,ex.map(line,keep)): x['first_line']=l
json.dump(keep,open(D+'/pitch_list.json','w'),indent=1)
with open(D+'/pitch_list.csv','w') as f:
    import csv; c=csv.writer(f); c.writerow(['rank','score','name','list','city','email','site','problems','first_line'])
    for i,x in enumerate(keep,1): c.writerow([i,x['final_score'],x['name'],x['list'],x.get('city') or '',x['emails'][0],x['url'],'; '.join(x['issues'][:4]),x['first_line']])
print('DONE',len(keep))
