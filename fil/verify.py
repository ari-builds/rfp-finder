import csv,json,sys,os,re,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(__file__));import websearch as W
D=os.path.dirname(__file__)
r=[x for x in csv.DictReader(open(D+'/PICK_LIST.csv')) if x['mail_ok']=='yes' and x['problem'].startswith('No website')]
OUT=D+'/verified.json';done=json.load(open(OUT)) if os.path.exists(OUT) else {}
TASK='''Business: "{n}" ({t}), address {a}. Using ONLY the sources: 1) its OWN official website URL (not Yelp/Facebook/DoorDash/Grubhub), or NONE; 2) still open? 3) phone, hours, owner name, what they sell (top items/services), Facebook/Instagram links, rating and review count, 1-2 verbatim review quotes. Reply ONLY JSON with keys own_website, open, phone, hours, owner, offerings, social, rating, quotes, sources. If a source is about a different business, ignore it.'''
def city(a):
    m=re.search(r'([A-Z][a-z]+(?: [A-Z][a-z]+)*) \d{5}',a);return m.group(1) if m else ''
def go(x):
    q=f"{x['name']} {city(x['address'])} {x['region']} Filipino"
    try: return x['name'],W.research(q,TASK.format(n=x['name'],t=x['type'],a=x['address']),4)
    except Exception as e: return x['name'],{'error':str(e)}
todo=[x for x in r if x['name'] not in done]
with cf.ThreadPoolExecutor(6) as ex:
    for n,res in ex.map(go,todo):
        res['row']=[x for x in r if x['name']==n][0];done[n]=res
        json.dump(done,open(OUT,'w'),indent=1);print(len(done),n,flush=True)
