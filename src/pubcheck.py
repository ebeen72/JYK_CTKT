# 공공기관 자료의 문장이 그 주소에 실제로 있는지 접속해 확인한다(저장소 루트에서): python src/pubcheck.py <결과파일> [번호…]
import sys,re,html,urllib.request,time,os
sys.stdout.reconfigure(encoding='utf-8'); want=set(sys.argv[2:]); D='local_sources/pub/'; os.makedirs(D,exist_ok=True)
nm=lambda s:re.sub(r'\W+','',s)
for l in open(sys.argv[1],encoding='utf-8'):
    p=l.rstrip('\n').split('|')
    if len(p)<6 or (want and p[0] not in want): continue
    qs=[re.sub(r'\([^()]*[가-힣][^()]*\)','',q) for q in p[1].split(' / ')]; us=re.findall(r'https?://[^\s;]+',p[-1]); T=''
    for i,u in enumerate(us):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; source-check)'}),timeout=12).read()
            open(f'{D}{p[0]}_{i}.html','wb').write(b)
            try: t=b.decode('utf-8')
            except Exception: t=b.decode('gb18030','ignore')
            T+=nm(html.unescape(re.sub(r'<[^>]+>','',t)))
        except Exception as e: print(p[0],'접속 실패',str(e)[:60])
        time.sleep(1)
    print(p[0],[nm(q) in T for q in qs],len(T))
