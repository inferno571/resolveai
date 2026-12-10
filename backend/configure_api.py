"""Interactive local setup. The credential is never echoed or put in Git."""
from getpass import getpass
from pathlib import Path
import os

def configure():
    path=Path(__file__).resolve().parent/'.env'
    choice=input('Configure (1) Google Gemini or (2) OpenRouter: ').strip()
    names={'1':'GEMINI_API_KEY','2':'OPENROUTER_API_KEY'}
    if choice not in names:
        raise SystemExit('Choose 1 or 2. Nothing was saved.')
    field=names[choice]
    key=getpass('New API key (hidden input): ').strip()
    if not key or any(c.isspace() for c in key) or (choice=='2' and not key.startswith('sk-or-')):
        raise SystemExit('Invalid API key format. Nothing was saved.')
    lines=path.read_text().splitlines() if path.exists() else []
    lines=[line for line in lines if not line.startswith(field+'=')]
    lines.append(field+'='+key)
    flags=os.O_WRONLY|os.O_CREAT|os.O_TRUNC
    fd=os.open(path,flags,0o600)
    with os.fdopen(fd,'w') as f:
        f.write('\n'.join(lines)+'\n')
    os.chmod(path,0o600)
    print('Saved locally. Restart ResolveAI to enable AI diagnosis on Diagnose.')

if __name__=='__main__':
    configure()
