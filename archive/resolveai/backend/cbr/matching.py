"""Conservative lexical relevance and explicit environment compatibility checks."""
import re

STOP={'the','and','for','with','this','that','from','have','does','what','how','why','can','could','should','would','please','help','assignment','week','using','use','want','need','my','is','in','to','of','it','a','an','not','do','be','on','am','but','get','when','after','into','then','than','only','your','you','are','was','each','all'}

def terms(text):
    aliases={'jsondecodeerror':'json','quoted':'quote','quotes':'quote','filenotfounderror':'file'}
    words=[aliases.get(w,w) for w in re.findall(r'[a-z0-9_]{2,}',text.lower()) if w not in STOP]
    return {w[:-1] if w.endswith('s') and len(w)>4 else w for w in words}

def overlap(query, text):
    a,b=terms(query),terms(text)
    return len(a & b)/max(len(a),1)

def compatible(query, case, os_name=''):
    if os_name and case.operating_system and os_name.lower()!=case.operating_system.lower():
        return False
    pattern=r"no module named ['\"]([^'\"]+)['\"]"
    previous=re.search(pattern,case.problem+' '+case.error_code,re.I)
    current=re.search(pattern,query,re.I)
    if previous and ('modulenotfounderror' in query.lower() or 'no module named' in query.lower()):
        return bool(current and current.group(1)==previous.group(1))
    return True

