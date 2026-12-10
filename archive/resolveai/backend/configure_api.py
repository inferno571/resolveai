"""Interactive local setup. The credential is never echoed or put in Git."""
from getpass import getpass
from pathlib import Path
import os

def configure():
    path=Path(__file__).resolve().parent/'.env'
    key=getpass('New OpenRouter API key (hidden input): ').strip()
    if not key.startswith('sk-or-') or any(c.isspace() for c in key):
        raise SystemExit('That does not look like an OpenRouter key. Nothing was saved.')
    lines=path.read_text().splitlines() if path.exists() else []
    lines=[line for line in lines if not line.startswith(('OPENROUTER_API_KEY=','LLM_PROVIDER='))]
    lines+=['LLM_PROVIDER=openrouter','OPENROUTER_API_KEY='+key]
    flags=os.O_WRONLY|os.O_CREAT|os.O_TRUNC
    fd=os.open(path,flags,0o600)
    with os.fdopen(fd,'w') as f:
        f.write('\n'.join(lines)+'\n')
    os.chmod(path,0o600)
    print('Saved locally. In TA desk > Demo readiness, choose Test live generation.')

if __name__=='__main__':
    configure()
