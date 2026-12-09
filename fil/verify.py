# Dispatcher: each run of the "Filipino lead check" workflow now runs one overnight task (see ov/runner.py)
import os,sys,subprocess
subprocess.run([sys.executable,'-m','pip','install','-q','pynacl','dnspython','json_repair'])
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('OV_LIMIT','6300')
sys.exit(subprocess.run([sys.executable,'-u',H+'/ov/runner.py']).returncode)
