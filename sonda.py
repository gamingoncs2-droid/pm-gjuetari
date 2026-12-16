import requests,os,json,re
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en','X-Requested-With':'XMLHttpRequest'}
os.makedirs('sonda',exist_ok=True)
def ruaj(n,u):
    try: r=requests.get(u,headers=UA,timeout=25);t=f'<!-- {r.status_code} {r.url} -->\n'+r.text[:500000]
    except Exception as e: t='ERR '+str(e)
    open(f'sonda/{n}.html','w').write(t)
ruaj('ttl','https://www.tonerandtoner.al/index.php?route=common/header/ajaxLiveSearch&filter_name=toner')
ruaj('ttl2','https://www.tonerandtoner.al/index.php?route=common/header/ajaxLiveSearch&filter_name=a&limit=500')
ruaj('ttp','https://www.tonerandtoner.al/index.php?route=product/product&product_id=14695')
ruaj('planet','https://www.planetcomputers.al/')
ruaj('planetc','https://www.planetcomputers.al/laptop.html?p=1&product_list_limit=36')
