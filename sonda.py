import json,urllib.parse,vezhguesi as v
out={}
h=v.merr("https://www.tonerandtoner.al/index.php?route=product/search&search=&category_id=264&sub_category=true&limit=100&page=1")
open('sonda/tt_search.html','w').write(h or 'BOSH')
h=v.merr("https://www.tonerandtoner.al/index.php?route=product/category&path=264&limit=100")
open('sonda/tt_cat.html','w').write(h or 'BOSH')
h=v.merr("https://www.tonerandtoner.al/index.php?route=product/search&search=toner&limit=100")
open('sonda/tt_q.html','w').write(h or 'BOSH')
for q in ["toner","HP","Epson","103","ink","printer"]:
    l=v.merr(f"https://globe.al/api/products?includeOutOfStock=true&q={urllib.parse.quote(q)}",json_=True)
    out[q]=[len(l),[x['name'] for x in l[:3]]]
for q in ["toner"]:
    for extra in ["&page=2","&pageSize=200","&limit=200","&take=200","&size=200"]:
        l=v.merr(f"https://globe.al/api/products?includeOutOfStock=true&q={q}{extra}",json_=True)
        out[q+extra]=[len(l),[x['name'] for x in l[:2]]]
json.dump(out,open('sonda.json','w'),ensure_ascii=False,indent=1)
