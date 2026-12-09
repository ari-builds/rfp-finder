"""Overnight NetClicks runner. Data is encrypted with a key derived from the NVIDIA secret, so this public repo never shows lead data."""
import os,sys,io,tarfile,hashlib,subprocess,threading,time,glob
from nacl.secret import SecretBox
H=os.path.dirname(os.path.abspath(__file__));D=H+'/data';E=H+'/enc';os.makedirs(D,exist_ok=True)
BOX=SecretBox(hashlib.sha256(os.environ['NVIDIA_API_KEY'].encode()).digest())
TASKS={'fil_verify':(['fil_verify.py'],['verified.json']),
 'fil_osm':(['fil_osm.py'],['filipino_osm_all.json']),
 'emails_pitch':(['emails.py','pitch.py'],['leads_with_emails.json','pitch_list.json','pitch_list.csv']),
 'sponsors':(['sponsors.py'],['sponsors_found.json','sponsor_businesses.json']),
 'permits':(['permits.py'],['permits.json','permits_log.txt'])}
def unpack(name):
    p=f'{E}/{name}.bin'
    if os.path.exists(p): tarfile.open(fileobj=io.BytesIO(BOX.decrypt(open(p,'rb').read()))).extractall(D)
def pack(name,files):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode='w:gz') as t:
        for f in files:
            if os.path.exists(f'{D}/{f}'): t.add(f'{D}/{f}',arcname=f)
    open(f'{E}/{name}.bin','wb').write(BOX.encrypt(b.getvalue()))
lock=threading.Lock()
def push(msg):
    with lock:
        sh=lambda c: subprocess.run(c,shell=True,cwd=H+'/..')
        sh('git config user.name jarvis-bot; git config user.email netclicksbyari@gmail.com; git add ov/enc')
        if sh(f'git commit -qm "{msg}"').returncode: return
        for i in range(6):
            if sh('git pull -q --rebase -X theirs && git push -q').returncode==0: return
            time.sleep(7*(i+1))
def run(task,limit):
    scripts,outs=TASKS[task]; unpack('inputs'); unpack('out_'+task)
    if os.path.exists(f'{D}/DONE_{task}'): print('already done',task); return
    stop=threading.Event()
    def saver():
        while not stop.wait(600): pack('out_'+task,outs); push(f'overnight {task}: progress')
    threading.Thread(target=saver,daemon=True).start()
    t0=time.time();ok=True
    for s in scripts:
        left=limit-(time.time()-t0)
        try: ok=subprocess.run([sys.executable,'-u',s],cwd=H,timeout=max(60,left)).returncode==0 and ok
        except subprocess.TimeoutExpired: ok=False; print('timeout',task); break
    if ok: open(f'{D}/DONE_{task}','w').write('1'); outs=outs+[f'DONE_{task}']
    stop.set(); pack('out_'+task,outs); push(f'overnight {task}: {"done" if ok else "partial"}')
if __name__=='__main__':
    names=list(TASKS)
    Q=H+'/queue.txt'
    if os.path.exists(Q) and (len(sys.argv)==1 or sys.argv[1]=='all'):  # run only the queued tasks, in parallel
        names=[n for n in open(Q).read().split() if n in TASKS]
        ps=[subprocess.Popen([sys.executable,'-u',__file__,n]) for n in names]; [p.wait() for p in ps]
    elif len(sys.argv)>1 and sys.argv[1]=='all':  # resume everything still unfinished, in parallel
        ps=[subprocess.Popen([sys.executable,'-u',__file__,n]) for n in names]; [p.wait() for p in ps]
    else:
        task=sys.argv[1] if len(sys.argv)>1 else names[int(os.environ.get('GITHUB_RUN_NUMBER','0'))%len(names)]
        print('TASK',task,flush=True); run(task,float(os.environ.get('OV_LIMIT','6000')))
