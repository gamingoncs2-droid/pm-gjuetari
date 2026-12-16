import json,re,requests,os
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
os.makedirs('sonda',exist_ok=True)
def ruaj(n,u):
    try: r=requests.get(u,headers=UA,timeout=25);t=f'<!-- {r.status_code} {r.url} {r.headers.get("content-type")} -->\n'+r.text[:300000]
    except Exception as e: t='ERR '+str(e)
    open(f'sonda/{n}.html','w').write(t)
for n,u in [('folp','https://www.foleja.al/Teknologji/Printere-Skenere/'),('folk','https://www.foleja.al/Teknologji/Kompjuter-Laptop-Tablet/')]: ruaj(n,u)
