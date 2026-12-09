"""Direct bid-portal readers (no search engine). COMMBUYS (all open MA bids), BidNet Direct (state pages by keyword), SAM.gov (federal)."""
import re,json,time,requests,datetime,html as H,concurrent.futures
from scrapling.fetchers import StealthyFetcher
KW=re.compile(r'\b(web ?site|web design|web development|website redesign|cms|wordpress|drupal|squarespace|webflow|digital presence|web hosting|branding|marketing|communications services|social media|seo|video production|graphic design)\b',re.I)
def txt(h): return ' '.join(H.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'(?s)<(script|style).*?</\1>','',h))).split())
def _usdate(s):
    try: return datetime.datetime.strptime(s,'%m/%d/%Y').date().isoformat()
    except Exception: return None
def commbuys(max_pages=40):
    rows=[]
    def act(page):
        for i in range(max_pages):
            h=page.content()
            for m in re.finditer(r'bidDetail\.sda\?docId=([A-Z0-9-]+)',h): pass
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
SAMQ=['website redesign','website development','web design services','website hosting maintenance','marketing communications services','video production']
def sam():
    out={}
    for q in SAMQ:
        try:
            r=requests.get('https://sam.gov/api/prod/sgs/v1/search/',params={'index':'opp','q':q,'page':0,'size':50,'mode':'search','is_active':'true','sort':'-modifiedDate'},timeout=60,headers={'User-Agent':'Mozilla/5.0'}).json()
        except Exception as e: print('sam err',e);continue
        for x in r.get('_embedded',{}).get('results',[]):
            if not x.get('isActive') or x.get('isCanceled'): continue
            org=' / '.join(o.get('name','') for o in (x.get('organizationHierarchy') or [])[:2]) or None
            d=(x.get('responseDate') or '')[:10] or None
            desc=' '.join(txt(dd.get('content','')) for dd in x.get('descriptions') or [])[:400]
            out[x['_id']]={'org':org,'title':x.get('title'),'location':'Federal, USA','due':d,'url':f"https://sam.gov/opp/{x['_id']}/view",'source':'SAM.gov','scope':desc,'type':(x.get('type') or {}).get('value')}
    print('sam',len(out));return list(out.values())
def all_portals():
    items=[]
    for f in (sam,bidnet,commbuys):
        try: items+=f()
        except Exception as e: print(f.__name__,'fail',e)
    rel=[i for i in items if KW.search((i.get('title') or '')+' '+(i.get('scope') or '')+' '+(i.get('raw') or ''))]
    print('portal total',len(items),'relevant',len(rel));return rel
if __name__=='__main__':
    r=all_portals();json.dump(r,open('data/portal_test.json','w'),indent=1)
    for i in r[:40]: print(i['source'],'|',i['due'],'|',i.get('org'),'|',i['title'][:100])
