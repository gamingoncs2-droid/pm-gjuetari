import json,re,requests,concurrent.futures as cf
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
D="""ccc.al atom.al kapidani.com kapidani.al crc.al genispc.al itarena.al computerpro.al redtechcomputers.al futuratech.al albpazar.al istore.al albagame.al
overclockcomputers.com workstationtirana.com itfm.al instant.al netshopmaren.al ccs.al fredicomputers.al andromeda.al shop.pcstore.al shpresa.al store.albcanon.com
eurooffice.al germancomputers.al crs.al gotech.al american-pc.com printer.al officepro.al pazaro.al www.pazaro.al koprraci.al mobilezone.al foleja.al shop.infosoftoffice.al
albcomputers.al alb-computers.com techno.al megastore.al elektronik.al mediaplus.al plus.al ocean.al computer.al""".split()
def prov(d):
    o={'d':d}
    for pre in ['https://','https://www.','http://']:
        try: r=requests.get(pre+d,headers=UA,timeout=20); break
        except Exception as e: o['err']=str(e)[:60]; r=None
    if r is None: return o
    h=r.text.lower(); base='/'.join(r.url.split('/')[:3]); o.update(st=r.status_code,url=r.url,tit=(re.search(r'<title[^>]*>(.*?)</title>',r.text,re.S|re.I) or [0,''])[1].strip()[:70],cf='just a moment' in h or 'attention required' in h)
    try:
        j=requests.get(base+'/wp-json/wc/store/v1/products?per_page=1',headers=UA,timeout=20)
        if j.status_code==200 and j.text.strip().startswith('['): o['woo']=j.headers.get('X-WP-Total')
    except: pass
    try:
        j=requests.get(base+'/products.json?limit=250',headers=UA,timeout=20)
        if j.status_code==200 and '"products"' in j.text[:50]: o['shopify']=len(j.json()['products'])
    except: pass
    o['opencart']='route=product' in h; o['presta']='prestashop' in h; o['nop']='nopcommerce' in h or 'data-productid' in h
    return o
with cf.ThreadPoolExecutor(20) as ex: res=list(ex.map(prov,D))
json.dump(res,open('sonda.json','w'),ensure_ascii=False,indent=0)
