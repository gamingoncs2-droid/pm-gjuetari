import json,collections,vezhguesi as v
r=v.tonerandtoner()
g=v.globe()
out={'tt':len(r),'tt_shembuj':r[:8],'tt_kat':collections.Counter(x['kategoria'] for x in r),'globe':len(g),
 'globe_lloji':collections.Counter(v.lloji(x['emri'],x['kategoria']) for x in g)}
json.dump(out,open('sonda.json','w'),ensure_ascii=False,indent=1,default=str)
