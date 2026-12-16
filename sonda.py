import json,re,requests,os
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
os.makedirs('sonda',exist_ok=True)
def ruaj(n,u):
    try: r=requests.get(u,headers=UA,timeout=25);t=f'<!-- {r.status_code} {r.url} -->\n'+r.text[:600000]
    except Exception as e: t='ERR '+str(e)
    open(f'sonda/{n}.html','w').write(t)
ruaj('g50','https://gjirafa50.al/search?q=toner&pagenumber=1')
ruaj('g50cat','https://gjirafa50.al/printer-ngjyra')
ruaj('officepro','https://officepro.al/')
ruaj('planet','https://www.planetcomputers.al/')
ruaj('digi','https://digialbania.com/products.json?limit=250&page=1')
ruaj('printeral','https://printer.al/wp-json/wc/store/v1/products?per_page=100')
ruaj('pazaro','https://www.pazaro.al/')
ruaj('kopr','https://koprraci.al/')
ruaj('euronics','https://www.euronics.al/')
