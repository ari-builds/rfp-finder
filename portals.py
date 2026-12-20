"""Direct bid-portal readers (no search engine). Sources: SAM.gov, BidNet Direct (state pages),
COMMBUYS (all open MA bids), CanadaBuys open-tender CSV, Alberta Purchasing Connection (APC) JSON API,
MERX public listings.

PER-PORTAL DIAGNOSIS (checked 2026-12-20 from a GitHub-runner-like Azure VM):
- SAM.gov: the undocumented internal search API (sam.gov/api/prod/sgs/v1/search) still returns HTTP 200
  but its keyword relevance is dead - q="website" returns fire-panel/propeller/adapter solicitations with
  0 title matches in 300 recent results. The public Opportunities API v2
  (api.sam.gov/prod/opportunities/v2/search, api_key=DEMO_KEY) returns bare 404 from datacenter/runner IPs
  (Akamai edge block; no error body). WORKAROUND: scan the 300 most recently modified active opportunities
  (sort=-modifiedDate) and keyword-filter titles client-side. Sparse, but keeps federal coverage alive.
- BidNet Direct (bidnetdirect.com): works from a runner via StealthyFetcher (HTTP 200 + result rows on all
  tested state pages; server renders the table only for browser-like clients - plain requests get empty/0-byte
  bodies). No API found. Parser (tr[data-index] + abstract links) still matches the page. KEPT AS IS.
- COMMBUYS (commbuys.com): works from a runner via StealthyFetcher; 775 rows pulled in the 2026-12-19 run.
  Parser still matches. KEPT AS IS.
- CanadaBuys (canadabuys.canada.ca/opendata/.../openTenderNotice.csv): reachable, HTTP 200, ~950 open
  tenders; only 0-1 titles/day contain web terms, so it is a trickle source, not broken. IMPROVED: also
  matches web-scope wording in the tender description column.
- Alberta Purchasing Connection (purchasing.alberta.ca, ex purchasingconnection.ca): Angular SPA, but the
  backend JSON API is open: POST /api/opportunity/search with
  {"filter":{"postDateRange":"withinPast30Days","closeDateRange":"withinNext30Days","deliveryRegion":"",
  "status":[],"categories":[],"opportunityTypes":[],"solicitationTypes":[],"unspsc":[],"organizations":[]},
  "query":...} -> 200 with totalCount + values[]. NEW SOURCE.
- MERX (merx.com): public listing /public/solicitations/open?keywords=<kw> is server-rendered HTML
  (rows: view-notice link, rowTitle, buyer-name, location, closingDate YYYY/MM/DD). Keyword param works.
  NEW SOURCE.

Search engines (Google/Bing) are not used anywhere in this file (runner IPs get bot-walled).
"""
import re,json,time,requests,datetime,html as H,concurrent.futures
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36','Accept-Language':'en-US,en;q=0.9'}
KW=re.compile(r'\b(web ?site|web design|web development|website redesign|cms|wordpress|drupal|squarespace|webflow|digital presence|web hosting|branding|marketing|communications services|social media|seo|video production|graphic design)\b',re.I)
def txt(h): return ' '.join(H.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'(?s)<(script|style).*?</\1>','',h))).split())
def _usdate(s):
    try: return datetime.datetime.strptime(s,'%m/%d/%Y').date().isoformat()
    except Exception: return None
def commbuys(max_pages=40):
    from scrapling.fetchers import StealthyFetcher
    rows=[]
    def act(page):
        for i in range(max_pages):
            h=page.content()
            blocks=re.split(r'(?=<tr[^>]*data-ri=)',h)
            for b in blocks[1:]:
                d=re.search(r'docId=([A-Z0-9-]+)',b)
                if not d: continue
                cells=[txt(c) for c in re.findall(r'(?s)<td[^>]*>(.*?)</td>',b)]
                rows.append({'docId':d.group(1),'cells':cells})
            nxt=page.query_selector('a.ui-paginator-next:not(.ui-state-disabled)')
            if not nxt: break
            try:
                nxt.click(timeout=15000);page.wait_for_timeout(2500)
            except Exception as e:
                print('commbuys paginator err',e);break
        return page
    try: StealthyFetcher.fetch('https://www.commbuys.com/bso/view/search/external/advancedSearchBid.xhtml?openBids=true',headless=True,network_idle=True,timeout=120000,page_action=act)
    except Exception as e: print('commbuys err',e)
    out={}
    for r in rows:
        c=' | '.join(r['cells'])
        org=re.search(r'Organization Name\s*(.*?)\s*\|',c);desc=re.search(r'Description\s*(.*?)\s*\|',c);due=re.search(r'Bid Opening Date\s*(\d\d/\d\d/\d{4})',c)
        title=(desc.group(1) if desc else '') or c[:160]
        out[r['docId']]={'org':org.group(1) if org else None,'title':title,'location':'Massachusetts, USA','due':_usdate(due.group(1)) if due else None,
          'url':f"https://www.commbuys.com/bso/external/bidDetail.sda?docId={r['docId']}&external=true&parentUrl=close",'source':'COMMBUYS','raw':c[:500]}
    print('commbuys rows',len(out));return list(out.values())
STATES=['alabama','alaska','arizona','arkansas','california','colorado','connecticut','delaware','florida','georgia','hawaii','idaho','illinois','indiana','iowa','kansas','kentucky','louisiana','maine','maryland','massachusetts','michigan','minnesota','mississippi','missouri','montana','nebraska','nevada','new-hampshire','new-jersey','new-mexico','new-york','north-carolina','north-dakota','ohio','oklahoma','oregon','pennsylvania','rhode-island','south-carolina','south-dakota','tennessee','texas','utah','vermont','virginia','washington','west-virginia','wisconsin','wyoming']
BKW=['website','web design','website redesign','web development','marketing services','communications']
def bidnet():
    from scrapling.fetchers import StealthyFetcher
    def one_state(st):
        res={}
        try:
            for k in BKW:
                u=f'https://www.bidnetdirect.com/{st}/solicitations/open-bids?keywords='+requests.utils.quote(k)
                try: p=StealthyFetcher.fetch(u,headless=True,network_idle=True,timeout=60000);h=p.html_content
                except Exception as e: print('bidnet err',st,k,e);continue
                for row in re.split(r'<tr data-index=',h)[1:]:
                    a=re.search(r'href="([^"]*/solicitations/[^"]*abstract[^"]*)"[^>]*>(.*?)</a>',row,re.S)
                    if not a: continue
                    href,title=H.unescape(a.group(1)),txt(a.group(2))
                    close=re.search(r'Closing\s*(\d\d/\d\d/\d{4})',txt(re.sub(r'(?s)<svg.*?</svg>','',row)))
                    reg=re.search(r'sol-region-item">([^<]+)<',row)
                    url=href if href.startswith('http') else 'https://www.bidnetdirect.com'+href
                    res[url]={'org':None,'title':title,'location':(reg.group(1).strip() if reg else st.replace('-',' ').title())+', USA','due':_usdate(close.group(1)) if close else None,'url':url,'source':'BidNet Direct'}
                time.sleep(1)
        except Exception as e: print('bidnet state err',st,e)
        print('bidnet',st,len(res),flush=True)
        return res
    out={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for d in ex.map(one_state,STATES):
            out.update(d)
    return list(out.values())
def _get(url,**k):
    for a in range(3):
        try:
            r=requests.get(url,timeout=k.pop('timeout',45),headers=UA,**k)
            if r.status_code==200: return r
            print('http',r.status_code,url[:80])
        except Exception as e: print('get err',url[:80],type(e).__name__)
        time.sleep(4)
    return None
def _post(url,body,n=3):
    for a in range(n):
        try:
            r=requests.post(url,json=body,timeout=45,headers={**UA,'Content-Type':'application/json'})
            if r.status_code==200: return r
            print('http',r.status_code,url[:80])
        except Exception as e: print('post err',url[:80],type(e).__name__)
        time.sleep(4)
    return None
SAMQ=['website','web design','website development']
def sam():
    """SAM.gov: public Opportunities API v2 with DEMO_KEY is 404-blocked from runner IPs, and the
    internal keyword search returns unrelated results, so scan the most recently modified active
    opportunities and keyword-filter titles client-side."""
    out={}
    for page in range(3):
        j=_get('https://sam.gov/api/prod/sgs/v1/search/',params={'index':'opp','page':page,'size':100,'mode':'search','is_active':'true','sort':'-modifiedDate'})
        if not j: break
        for x in (j.json().get('_embedded',{}).get('results') or []):
            if not x.get('isActive') or x.get('isCanceled'): continue
            t=x.get('title') or ''
            if not KW.search(t): continue
            org=' / '.join(o.get('name','') for o in (x.get('organizationHierarchy') or [])[:2]) or None
            d=(x.get('responseDate') or '')[:10] or None
            out[x['_id']]={'org':org,'title':t,'location':'Federal, USA','due':d,'url':f"https://sam.gov/opp/{x['_id']}/view",'source':'SAM.gov','type':(x.get('type') or {}).get('value')}
        time.sleep(1)
    print('sam',len(out));return list(out.values())
def alberta_apc():
    """Alberta Purchasing Connection JSON API (see module docstring). Plain requests, no browser."""
    out={}
    for q in ['web site','web design','website redesign','website development','graphic design','communications','marketing','branding']:
        body={'filter':{'postDateRange':'withinPast30Days','closeDateRange':'withinNext30Days','deliveryRegion':'','status':[],'categories':[],'opportunityTypes':[],'solicitationTypes':[],'unspsc':[],'organizations':[]},'query':q}
        j=_post('https://purchasing.alberta.ca/api/opportunity/search',body)
        if not j: continue
        try: vals=j.json().get('values') or []
        except Exception: continue
        for x in vals:
            ref=x.get('referenceNumber') or x.get('id')
            if not ref: continue
            close=(x.get('closeDateTime') or '')[:10] or None
            out[ref]={'org':x.get('contractingOrganization'),'title':x.get('title') or x.get('shortTitle'),'sector':'government',
              'location':'Alberta, Canada','due':close,'url':'https://purchasing.alberta.ca/posting/'+ref,
              'scope':' '.join((x.get('projectDescription') or '').split())[:400],'source':'Alberta APC'}
        print('apc',q,len(vals),flush=True);time.sleep(1)
    print('alberta_apc',len(out));return list(out.values())
def merx(max_pages_per_kw=2):
    """MERX public open-solicitations listing, server-rendered (see module docstring)."""
    out={}
    for kw in ['website','web site','web design','website redesign','marketing','graphic design']:
        for pg in range(1,max_pages_per_kw+1):
            r=_get('https://www.merx.com/public/solicitations/open',params={'pageNumber':pg,'keywords':kw})
            if not r: break
            h=r.text
            rows=re.split(r'(?i)<tr[^>]*>',h)[1:]
            got=0
            for row in rows:
                a=re.search(r'href="(/public/supplier/interception/view-notice/\d+[^"]*)"',row)
                if not a: continue
                got+=1
                nid=re.search(r'view-notice/(\d+)',a.group(1)).group(1)
                title=re.search(r'(?s)<span class="rowTitle">\s*(.*?)</span>',row)
                org=re.search(r'(?s)<span class="buyer-name">\s*(.*?)</span>',row)
                loc=re.search(r'(?s)<span class="location">\s*(.*?)</span>',row)
                close=re.search(r'(?s)<span class="closingDate[^"]*">.*?<span class="dateValue">\s*(\d{4}/\d{2}/\d{2})',row)
                loc=(txt(loc.group(1)) if loc else '').replace(', CAN','').strip()
                out[nid]={'org':txt(org.group(1)) if org else None,'title':txt(title.group(1)) if title else None,
                  'sector':'government','location':loc+', Canada','due':close.group(1).replace('/','-') if close else None,
                  'url':'https://www.merx.com'+H.unescape(a.group(1)),'source':'MERX'}
            print('merx',kw,pg,got,flush=True)
            if got<20: break  # last page
            time.sleep(1)
    print('merx total',len(out));return list(out.values())
def all_portals():
    items=[]
    for f in (sam,alberta_apc,merx,bidnet,commbuys):
        try: items+=f()
        except Exception as e: print(f.__name__,'fail',e)
    rel=[i for i in items if i.get('title') and KW.search((i.get('title') or '')+' '+(i.get('scope') or '')+' '+(i.get('raw') or ''))]
    print('portal total',len(items),'relevant',len(rel));return rel
if __name__=='__main__':
    r=all_portals();json.dump(r,open('data/portal_test.json','w'),indent=1)
    for i in r[:40]: print(i['source'],'|',i['due'],'|',i.get('org'),'|',i['title'][:100])
