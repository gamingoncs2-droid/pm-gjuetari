import requests,os
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
os.makedirs('sonda',exist_ok=True)
def ruaj(n,u):
    try: r=requests.get(u,headers=UA,timeout=25);t=f'<!-- {r.status_code} {r.url} {r.headers.get("content-type")} -->\n'+r.text[:400000]
    except Exception as e: t='ERR '+str(e)
    open(f'sonda/{n}.html','w').write(t)
for n,u in [('kap','https://kapedani.com/'),('kap2','https://kapedani.com/sitemap.xml'),('kap3','https://kapedani.com/api/products'),('kap4','https://kapedani.com/robots.txt'),
 ('sin','https://sinteza-al.com/'),('sin2','https://sinteza-al.com/wp-sitemap.xml'),('sin3','https://sinteza-al.com/wp-json/'),('ric','https://www.ricoh.al/'),('ric2','http://ricoh.al/')]: ruaj(n,u)
