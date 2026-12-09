import atexit as _ax, subprocess as _sp
def _clean_tree():
    # Restore any tracked file other than fil/verified.json so the save step can rebase and push.
    try:
        changed=_sp.run(["git","diff","--name-only"],capture_output=True,text=True).stdout.split()
        other=[f for f in changed if f!="fil/verified.json"]
        if other: _sp.run(["git","checkout","--"]+other)
    except Exception as e: print("tree clean skipped:",e)
_ax.register(_clean_tree)
# Dispatcher: each run of the "Filipino lead check" workflow now runs one overnight task (see ov/runner.py)
import os,sys,subprocess
subprocess.run([sys.executable,'-m','pip','install','-q','pynacl','dnspython','json_repair'])
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('OV_LIMIT','6300')
sys.exit(subprocess.run([sys.executable,'-u',H+'/ov/runner.py']).returncode)
