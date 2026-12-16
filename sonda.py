import json,re,requests,concurrent.futures as cf
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
D="""kapedani.al kapedani.com kapedani.com.al kapedanibateri.al bateri.al bateri-kapedani.al kapedani-shop.al ricoh.al www.ricoh.al shop.ricoh.al sinteza.al sinteza.com.al sinteza.com sintezacomputers.al sinteza-al.com
bateri-laptopi.al bateritelaptop.al baterilaptop.al laptopbateri.al""".split()
def prov(d):
    o={'d':d}
    for pre in ['https://','http://']:
        try: r=requests.get(pre+d,headers=UA,timeout=20); break
        except Exception as e: o['err']=str(e)[:60]; r=None
    if r is None: return o
    h=r.text.lower(); base='/'.join(r.url.split('/')[:3]); o.update(st=r.status_code,url=r.url,tit=(re.search(r'<title[^>]*>(.*?)</title>',r.text,re.S|re.I) or [0,''])[1].strip()[:80],cf='just a moment' in h)
    try:
        j=requests.get(base+'/wp-json/wc/store/v1/products?per_page=1',headers=UA,timeout=20)
        if j.status_code==200 and j.text.strip().startswith('['): o['woo']=j.headers.get('X-WP-Total')
    except: pass
    try:
        j=requests.get(base+'/products.json?limit=1',headers=UA,timeout=20)
        if j.status_code==200 and '"products"' in j.text[:50]: o['shopify']=1
    except: pass
    o['opencart']='route=product' in h; o['presta']='prestashop' in h; o['gen']=re.findall(r'<meta name="generator" content="([^"]+)"',r.text)[:2]
    return o
with cf.ThreadPoolExecutor(12) as ex: res=list(ex.map(prov,D))
json.dump(res,open('sonda.json','w'),ensure_ascii=False,indent=0)
