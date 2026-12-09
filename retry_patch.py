import requests,time
_p=requests.post
def post(*a,**k):
    for i in range(6):
        r=_p(*a,**k)
        if r.status_code<500 and r.status_code!=429: return r
        time.sleep(10*(i+1))
    return r
requests.post=post
