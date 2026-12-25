# 초안(local_sources/tools/work/<영상 ID>/claims.py)의 인용을 받아 둔 원문과 대조한다: python src/qcheck.py <영상 ID>
import re,sys,html,os,json
sys.stdout.reconfigure(encoding='utf-8')
HERE=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'local_sources','tools'); WP=os.path.join(HERE,'..','web_pages'); vid=sys.argv[1]
N=lambda s: re.sub(r'[^\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]','',s)
A=[]
def an(name,i,a,b,tr,book,loc,u=None,q=None):
    if q: A.append((name,i,q))
g={'A':an,'T':lambda *x:None,'C':{},'DROP':lambda *x:None}
class D(dict):
    def __missing__(s,k): return ('',[],'',[])
g['C']=D()
exec(compile(open(f'{HERE}/work/{vid}/claims.py',encoding='utf-8').read(),'c','exec'),g)
bad=0;nop=[]
for name,i,q in A:
    p=f'{WP}/{i}.html'
    if not os.path.exists(p): nop.append(name); continue
    t=N(html.unescape(re.sub(r'<[^>]+>','',open(p,encoding='utf-8').read())))
    for part in q.split('…'):
        if N(part) and N(part) not in t: bad+=1; print('불일치',name,i,part[:80])
print('검사',len(A),'불일치',bad,'페이지 없음',nop)
