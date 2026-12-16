import json,re,requests,os
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
os.makedirs('sonda',exist_ok=True)
def ruaj(n,u):
    try:
        r=requests.get(u,headers=UA,timeout=20);open(f'sonda/{n}.html','w').write(f'<!-- {r.status_code} {r.url} -->\n'+r.text[:400000])
    except Exception as e: open(f'sonda/{n}.html','w').write(str(e))
ruaj('tt_home','https://tonerandtoner.al/')
for p in ['sitemap.xml','robots.txt','api/products','products','shop','produkte','sq/produkte']:
    ruaj('tt_'+re.sub(r'\W','_',p),'https://tonerandtoner.al/'+p)
ruaj('globe_test','https://globe.al/api/products?includeOutOfStock=true&q=toner')
ruaj('globe_test2','https://globe.al/api/products?includeOutOfStock=true&q=toner&page=2')
