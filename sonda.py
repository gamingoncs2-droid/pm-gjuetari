import json,re,requests,os
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
os.makedirs('sonda',exist_ok=True)
def ruaj(n,u):
    try: r=requests.get(u,headers=UA,timeout=25);t=f'<!-- {r.status_code} {r.url} {r.headers.get("content-type")} -->\n'+r.text[:300000]
    except Exception as e: t='ERR '+str(e)
    open(f'sonda/{n}.html','w').write(t)
for n,u in [('fol','https://foleja.al/'),('folq','https://foleja.al/search?q=laptop'),('folapi','https://foleja.al/api/search?q=laptop'),
 ('atom1','https://atom.al/wp-json/wc/store/products?per_page=2'),('atom2','https://atom.al/wp-json/wc/v3/products'),('atom3','https://atom.al/shop/'),
 ('atom4','https://atom.al/product-sitemap.xml'),('atom5','https://atom.al/wp-json/wp/v2/product?per_page=2'),
 ('op','https://officepro.al/'),('op2','https://officepro.al/api/products'),('op3','https://officepro.al/sitemap.xml')]: ruaj(n,u)
