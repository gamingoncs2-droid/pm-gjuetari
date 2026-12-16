import json,re,requests,concurrent.futures as cf
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
emra=['tonerandtoner','toner-and-toner','tonerdhetoner','tonertaxi','toner-taxi','europrint','europrint','euro-print','albatoner','alba-toner','eurooffice','tonerat','toneral','bojra','printershop','tonershop','tonerstore','inkshop']
dom=[f'{e}{t}' for e in emra for t in ['.al','.com','.com.al','.shop']]
def prov(d):
    out={'d':d}
    for pref in ['https://','https://www.']:
        try:
            r=requests.get(pref+d,headers=UA,timeout=12,allow_redirects=True)
            h=r.text[:300000]
            out.update(url=r.url,st=r.status_code,titull=(re.search(r'<title[^>]*>(.*?)</title>',h,re.S|re.I) or [None,''])[1].strip()[:120],
              woo='woocommerce' in h.lower() or 'wp-json' in h,shopify='cdn.shopify' in h,presta='prestashop' in h.lower(),
              cf='cf-chl' in h or 'Just a moment' in h, toner=len(re.findall(r'toner|bojë|boje|cartridge|kartu',h,re.I)))
            if out['woo']:
                try:
                    j=requests.get(r.url.rstrip('/')+'/wp-json/wc/store/v1/products?per_page=1',headers=UA,timeout=12)
                    out['woo_api']=j.status_code; out['woo_total']=j.headers.get('X-WP-Total')
                except Exception as e: out['woo_api']=str(e)[:60]
            return out
        except Exception as e: out['err']=str(e)[:80]
    return out
with cf.ThreadPoolExecutor(16) as ex: res=list(ex.map(prov,dom))
ok=[r for r in res if r.get('st')]
json.dump(ok,open('sonda.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(ok,ensure_ascii=False,indent=1))
