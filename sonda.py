import json,re,requests,concurrent.futures as cf
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept-Language':'sq,en'}
D="""gjirafa50.al pazaro.al andromeda.al koprraci.al netshopmaren.al dyqani.adriaelectronics.com printer.al ccs.al albamedia.al euronics.al
neptun.al shop.neptun.al officesolution.al universal.al infosoftgroup.com.al gjergji-kompjuter.com aztech.al startech24.al blingu.al digialbania.com
teknoshop.al tecnoshop.al technoshop.al kompjuteri.al pcworld.al pchouse.al pcland.al compshop.al smartpoint.al smarttech.al eshop.al tregu.al megatek.al
megatech.al techstore.al techland.al itstore.al itshop.al digitalshop.al elektronika.al alboffice.al office.al officeline.al officepro.al zyra.al kancelari.al
toner.al tonera.al inkjet.al printshop.al printerat.al ofisi.al kliko.al elite.al albatech.al albtech.al computerland.al technomax.al pcplus.al pc.al
laptop.al kompjuter.al kompjutera.al teknomarket.al smartshop.al emall.al datatech.al infotech.al infoshop.al softech.al netshop.al electronics.al mediatech.al
technostore.al 4tech.al planetcomputers.al planet.al computershop.al computershopalbania.al shpresa-al.com ofisiim.al zyrat.al letra.al kancelaria.al
librari.al shkolla.al adrion.al adrionltd.com ikub.al  shop.albtelecom.al one.al vodafone.al tirana-bank.al foleja.al gjirafa50.com albstore.al
albastore.al alba.al eurotech.al euroteknologji.al mediamarket.al elektroworld.al tekno.al teknoland.al teknopark.al datacomp.al pcstore.al shop.pcstore.al
germancomputers.al american-pc.com crs.al gotech.al globe.al eurooffice.al store.albcanon.com albcanon.com tonerandtoner.al shopping.al bli.al blej.al
shitje.al online.al dyqan.al dyqani.al mobileland.al mobile.al celulari.al fonix.al nikon.al epson.al canon.al hp.al brother.al xerox.al kyocera.al ricoh.al
officedepot.al stationery.al paper.al papirus.al libraria.al shtepiaelibrit.al kopjo.al kopje.al fotokopje.al print.al printing.al digitalprint.al
deltacomputers.al delta.al alfa.al alpha.al omega.al sigma.al beta.al nova.al zeta.al epsilon.al tauruscomputers.al proteus.al atlas.al titan.al
fastcomputers.al fastech.al speed.al mega.al maxi.al max.al prime.al topshop.al top.al best.al bestbuy.al ebay.al""".split()
D=list(dict.fromkeys(D))
def prov(d):
    o={'d':d}
    try:
        r=requests.get('https://'+d,headers=UA,timeout=15)
    except Exception as e:
        try: r=requests.get('http://'+d,headers=UA,timeout=15)
        except Exception as e2: o['err']=str(e2)[:50]; return o
    h=r.text[:500000].lower(); o.update(st=r.status_code,url=r.url,
      tit=(re.search(r'<title[^>]*>(.*?)</title>',r.text[:200000],re.S|re.I) or [0,''])[1].strip()[:90],
      prn=h.count('printer'),ton=h.count('toner')+h.count('boj'),
      woo='woocommerce' in h, shopify='cdn.shopify' in h, opencart='route=product' in h or 'catalog/view' in h,
      presta='prestashop' in h, magento='mage/' in h or 'magento' in h, nop='nopcommerce' in h, cf='just a moment' in h)
    base=r.url.split('/')[0]+'//'+r.url.split('/')[2]
    if o['woo'] or 'wp-json' in h:
        for q in ['printer','toner']:
            try:
                j=requests.get(base+f'/wp-json/wc/store/v1/products?per_page=1&search={q}',headers=UA,timeout=15)
                o['woo_'+q]=(j.status_code,j.headers.get('X-WP-Total'))
            except Exception as e: o['woo_'+q]=str(e)[:40]
    if o['shopify']:
        try: o['shop_n']=len(requests.get(base+'/products.json?limit=250',headers=UA,timeout=15).json()['products'])
        except Exception as e: o['shop_n']=str(e)[:40]
    return o
with cf.ThreadPoolExecutor(24) as ex: res=list(ex.map(prov,D))
json.dump([r for r in res if r.get('st')],open('sonda.json','w'),ensure_ascii=False,indent=0)
