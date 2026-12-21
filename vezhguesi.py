# -*- coding: utf-8 -*-
"""
P&M Servis – Vëzhguesi i dyqaneve
Lexon printerat dhe tonerat te dyqanet shqiptare, ruan çmimin dhe gjendjen,
gjen çdo ndryshim (çmim, model i ri, model i hequr, stok) dhe:
  • dërgon një mesazh në Telegram me ndryshimet
  • rifreskon faqen docs/index.html (GitHub Pages) me të gjithë produktet dhe historikun
"""
import json, os, re, sys, time, html, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timezone, timedelta

DIR = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(DIR, "docs")
F_PROD = os.path.join(DOCS, "produktet.json")
F_HIST = os.path.join(DOCS, "ndryshimet.json")
TIRANE = timezone(timedelta(hours=1))
# Identifikohemi si ç'jemi. Shtirja si Chrome pa asnjë shenjë tjetër shfletuesi
# është pikërisht ajo që mbrojtjet e njohin si robot: prova e 20 dhjetorit nxori
# 7 adresa ku emri i ndershëm kalon dhe i shtiruri jo (Pazaro, Andromeda, CCS
# Office), dhe asnjë ku ndodh e kundërta. Pazaro na e mbyllte lidhjen fare.
UA = {"User-Agent": "KRAHASO.AL/1.0 (krahasues çmimesh; +https://krahaso.al)",
      "Accept": "text/html,application/xhtml+xml,application/xml,application/json;q=0.9,*/*;q=0.8",
      "Accept-Language": "sq-AL,sq;q=0.9,en;q=0.8"}

PRINTER_RX = re.compile(r"printer|printera|multifunksion(al)? (laser|inkjet|ngjyra|bardh|a4|a3)|mfp|ecotank|laserjet|deskjet|officejet|smart tank|i-sensys|pixma|"
                        r"workcentre|phaser|versalink|fotokopjuese|makin[eë] fotokop|plotter\b|skaner|scanner|"
                        r"\b(dcp|mfc|hl)-?[a-z]?\d", re.I)
JO_PRINTER = re.compile(r"^\s*(etiket|rulon|let[eë]r|kab[eë]ll|kabllo|cable|router|switch|ups\b|mbajt[eë]se|stand|"
                        r"ngjit[eë]s|zarf)|(barcode|barkod)(?!.*printer)|lexues|rulon per|rulon p[eë]r|etiketa (termike|rulon)", re.I)
# "shishe", "bottle" dhe "shirit" vetëm me kontekst boje — ndryshe kapin birrat dhe shtupat
TONER_RX = re.compile(r"toner|shirit (printeri|ngjyre|boje)|ngjyr[eë] printeri|boj[eë]|bojra|\bink\b|cartridge|kartu[cç]|drum|daulle|ribbon|ribon|"
                      r"shishe (boje|ngjyre|ink)|(boje|ink) bottle|"
                      r"\b(tn|dr|bt|btd|gi|pgi|cli|pg|cl|cf|ce|w\d{4}|106r|006r|101r|113r)-?\w*\d|kartrixh|karikator boj|ngjyr[eë] (hp|canon|epson|brother|p[eë]r inkjet)|\b\d{2,3}xl\b", re.I)
MARKAT = ["HP", "Canon", "Epson", "Brother", "Xerox", "Kyocera", "Ricoh", "Pantum", "Samsung", "Lexmark", "Konica",
          "Toshiba", "Sharp", "OKI", "Zebra", "Bixolon", "Rongta", "Xprinter", "Godex", "TSC", "Olivetti", "Develop", "Dymo"]


class _Ridrejtim(urllib.request.HTTPRedirectHandler):
    """urllib-i nuk i ndjek 307/308 vetë; disa faqe (p.sh. megatek.al) i përdorin."""
    def http_error_308(self, req, fp, code, msg, headers):
        return self.http_error_302(req, fp, 301, msg, headers)
    http_error_307 = http_error_308

_HAPES = urllib.request.build_opener(_Ridrejtim)


def merr(url, timeout=60, json_=False):
    for prova in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with _HAPES.open(req, timeout=timeout) as r:
                b = r.read()
                return json.loads(b) if json_ else b.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            # 403 këtu zakonisht do të thotë "po lexon shumë shpejt", jo "ndalohet".
            # Presim gjatë dhe provojmë prapë — me të njëjtin identitet, pa u shtirur.
            if e.code in (403, 429, 502, 503, 504) and prova < 2:
                time.sleep((25 if e.code == 403 else 10) * (prova + 1)); continue
            raise
        except urllib.error.URLError:
            if prova < 2:
                time.sleep(10); continue
            raise


# Për dyqanet që i lexojmë me kërkim (Globe, GjirafaMall): mbajmë vetëm ato që janë vërtet printera/tonera
I_FUSHES = re.compile(r"printer|printera|fotokopj|ecotank|laserjet|deskjet|officejet|pixma|i-sensys|workcentre|phaser|"
                      r"versalink|toner|kartu[cç]|kartush|boj[eë]r?a? (printeri|p[eë]r printer|epson|hp|canon|brother)|"
                      r"\b(epson|hp|canon|brother|xerox|kyocera|ricoh|pantum|samsung|lexmark)\b.*\b(boj|ink|shishe|drum|ribbon)|"
                      r"ngjyr[eë] printeri|skaner (dokument|canon|epson|brother|hp|fujitsu|avision|plustek)|(canon|epson|brother|hp|fujitsu|avision|plustek).{0,20}skaner", re.I)

LLOJET = [  # radha ka rëndësi: e para që përputhet fiton
 ("Kabllo & Adaptorë", r"\b(kab[eë]ll|kabllo|cable|kabel)\b|hdmi|\bvga\b|displayport|\bdvi\b|adapt[oe]r|konvertues|converter|\bhub\b|docking|dock station|zgjatues|priz[eë]|fish[eë]|sdoppiatore|splitter|patch cord|rj45|\botg\b"),
 ("Çanta & Mbrojtëse", r"\bxham\b|\bkapak|mbrojt[eë]s|camshield|lens protection|protection pro|\bglass\b|\btpu\b|silikon|pitaka|(?<!pc )(?<!gaming )\bcase\b(?!.{0,40}(tower|atx|midi|itx|fan))|lens protector|camera lens|protector|k[eë]ll[eë]f|mb[eë]shtjell[eë]s|kas[eë].{0,40}(iphone|samsung|galaxy|xiaomi|redmi|pixel)|(armor|pitaka|benks|spigen|otterbox|uag\b).{0,40}(iphone|samsung|galaxy)|tempered glass|xham mbrojt|screen protector|\bgrip\b.{0,20}(iphone|phone)|magsafe (case|wallet)|\b[cç]ant[eëa]|backpack|\bbag\b|sleeve|kuti mbrojt|mbrojt[eë]se (ekrani|laptopi|telefoni)|screen protector|\bcase\b (for|p[eë]r) (laptop|iphone|samsung|tablet)|cover\b"),
 ("Bateri laptopi", r"bateri.{0,25}(laptop|notebook|hp|dell|lenovo|asus|acer|toshiba|apple|macbook)|(laptop|notebook).{0,20}(bateri|battery)|battery (for|per|për) "),
 ("Karikues laptopi", r"usb-?c\s*\d{2,3}\s*w\b|\b\d{2,3}\s*w\s*/?\s*(usb-?c|adapter)|karikues.{0,25}(laptop|notebook|hp|dell|lenovo|asus|acer|macbook|usb-?c \d+w)|(laptop|notebook).{0,20}(karikues|charger|adapter)|ac adapter"),
 ("Tastierë & Maus", r"\bmaus\b|\bmouse\b|tastier|keyboard|mousepad|maus ?pad"),
 ("Kufje & Audio", r"kufje|headset|headphone|earbud|earphone|airpods|altoparlant|speaker|bokse|mikrofon|microphone|soundbar"),
 ("Kamera web & Gaming", r"ueb kamer|rally bar|conference cam|webcam|kamer[eë] web|web ?cam|gamepad|joystick|controller|timon gaming|graphic tablet"),
 ("UPS & Rrymë", r"\bups\b|stabilizator|power ?bank|bateri|battery|karikues|charger|ushqyes|power adapter|psu\b|power supply|furnizues|zgjatues rrym"),
 ("POS & Barkod", r"barkod|barcode|\bpos\b|arkë fiskale|ark[eë] fiskale|fiskal|printer termik|thermal printer|receipt printer|etiketues|label printer|lexues kodi|cash drawer|sirtar parash"),
 ("Projektor", r"projektor|projector|ekran projeksioni|projection screen"),
 ("Aksesorë laptopi", r"\b(cooling pad|ftoh[eë]s|cooler|stand laptopi|laptop stand|mbajt[eë]se laptop|"
                      r"k[eë]mb[eë] laptopi|dock|docking|port replicator|caddy|sticker|ngjit[eë]se|skin laptopi|"
                      r"pastrues ekrani|mbrojt[eë]s ekrani laptop|tastier[eë] silikoni|mbules[eë] tastiere)\b"),
 ("Laptop", r"laptop|notebook|macbook|thinkpad|elitebook|probook|zbook|ideapad|yoga\b|vivobook|zenbook|expertbook|latitude|inspiron|vostro|xps\b|pavilion|envy\b|spectre|omen\b|victus|chromebook|aspire|swift\b|nitro\b|predator|legion|\brog\b|\btuf\b|surface pro|galaxy book|thinkbook|matebook|modern 1[45]|katana|\bgf63\b"),
 ("Kompjuter", r"desktop|kompjuter|computer|\bpc\b|all[ -]?in[ -]?one|\baio\b|mini ?pc|workstation|optiplex|thinkcentre|prodesk|elitedesk|imac|mac mini|\bnuc\b|tower|server"),
 ("Kartë grafike", r"kart[eë] grafike|karte grafike|graphics card|geforce (rtx|gtx)|\brtx ?\d{4}\b|radeon rx|\bgtx ?\d{3,4}\b"),
 ("Monitor", r"monitor|display\b|ekran (pc|kompjuteri)"),
 ("SSD / M.2", r"\bssd\b|nvme|\bm\.?2\b|solid state"),
 ("RAM", r"\bram\b|ddr[2345]|sodimm|so-dimm|\bdimm\b|memorie (ram|kompjuteri|laptopi)"),
 ("Hard Disk (HDD)", r"\bhdd\b|hard ?dis[kq]|disk i jasht|external drive|portable drive|wd (blue|purple|red|elements)|seagate|barracuda|toshiba canvio"),
 ("Komponentë PC", r"procesor|processor|\bcpu\b|ryzen|core i[3579]|intel core|karte grafike|kart[eë] grafike|graphics card|\bgpu\b|\brtx\b|\bgtx\b|radeon|motherboard|pllak[eë] am[eë]|mainboard|kas[eë]|\bcase\b|cooler|ftoh[eë]s|ventilator|fan\b|pasta termike|thermal paste|wifi card|karte rrjeti|sound card|optical drive"),
 ("USB & Karta memorie", r"\busb\b.*\d+ ?gb|flash ?drive|pendrive|karte? memorie|memory card|micro ?sd|\bsd card|\bsdxc\b|\bsdhc\b"),
 ("Rrjet", r"router|\bswitch\b|access point|range extender|repeater|\bmesh\b|modem|wi-?fi|\blan\b|ubiquiti|mikrotik|tp-link|tenda|d-link|netgear|cisco|fortinet|\bonu\b|\bsfp\b|antena"),
 ("Kamera sigurie", r"smart camera|sistem[e]? sigurie|access control|kontroll aksesi|bravë smart|brav[eë] (smart|magnetike)|citofon|kamer[eë] sigurie|security camera|\bcctv\b|\bnvr\b|\bdvr\b|ip camera|hikvision|dahua|ezviz|imou|tapo c|videocitofon|alarm"),
 ("Detergjentë & Pastrues", r"detergjent|zbut[eë]s rrobash|pastrues (lavatri|en[eë]lar)|heq[eë]s gur[eë]zash|"
                            r"tableta (en[eë]lar|lavastovilj)|kripë en[eë]lar|shkelqyes en[eë]lar"),
 ("Telefon & Tablet", r"telefon|smartphone|iphone|galaxy [asmz]\d|redmi|poco\b|xiaomi \d|pixel \d|tablet|\bipad\b|smartwatch|or[eë] inteligjente|\bwatch\b"),
 ("TV & Audio", r"televizor|\btv\b|soundbar|home cinema|smart tv|radio"),
 ("Gaming", r"ps5|ps4|playstation|xbox|nintendo|switch oled|gaming chair|karrige gaming|steam deck"),
 ("Software", r"windows 1[01]|office (365|20\d\d|home|pro)|antivirus|licen[cs]|kaspersky|eset|bitdefender|norton"),
 ("Foto & Video", r"fotokamera|foto kamera|kamera aksioni|action cam|gopro|insta360|\bdji\b|gimbal|stabilizues|dash ?cam|kamera makine|mirrorless|\bdslr\b|objektiv|lens\b|tripod|selfie stick"),
 ("Mbajtëse & Stenda", r"thar[eë]se rrobash (metalike|palosshme|druri|plastike)|mbajt[eë]se (lavatri|thar[eë]se|rrobash)|"
                      r"stend[eë] rrobash|tharese rrobash metalike|rack rrobash|varëse rrobash|varese rrobash|"
                      r"\d{2,3}x\d{2,3}x\d{2,3}\s*cm"),
 ("Lavatriçe & Tharëse", r"lavatri[cç]|washing machine|lavastovilj|en[eë]lar[eë]s|enelar|dishwasher|"
                        r"thar[eë]se rrobash|tharese rrobash|lavasciuga|lav(?:a)?sciuga|wash ?&? ?dry|lar[eë]se rrobash|tumble dry"),
 ("Duhan & Cigare", r"\b(marlboro|winston|\bl&m\b|camel|rothmans|chesterfield|davidoff|karelia|"
                     r"cigare|duhan|puro\b|çakmak|cakmak|letra duhani|filtra duhani)\b"),
 ("Enë & Kuzhinë", r"\b(tenxhere|tigan|pjat[aë]|\btas\b|tasa|xhezve|kup[aë]|gota|got[eë]|lug[eë]|pirun|thik[eë] kuzhine|"
                   r"grir[eë]se|dërrasë prerje|derrase prerje|kullese|tav[eë]|sheshore|çajnik|cajnik|kapak tenxhere|"
                   r"set pjatash|set gotash|qese (ushqimi|frigoriferi|mbeturinash|plehrash)|film ushqimor|"
                   r"letër furre|leter furre|kallep|form[eë] torte|qiri|qirinj|shkrepse)\b"),
 ("Kujdes personal", r"\b(boj[eë] flok|palette|\bh&s\b|head ?& ?shoulders|elmex|sensodyne|oral-?b|listerine|"
                     r"aquafresh|nivea men|gillette|wilkinson|brisk|makiazh|maskara|buzëkuq|buzekuq|manikyr|"
                     r"lim[eë] thonjsh|krem dielli|vaj trupi|losion|aftershave|balsam flok|maske floku)\b"),
 ("Pije joalkoolike", r"\b(uj[eë] (natyral|mineral|gazuar|pa gaz)|coca[- ]?cola|fanta|sprite|pepsi|schweppes|"
                      r"l[eë]ng|lengje|nectar|ice tea|red bull|monster|energjik|limonat|gazoz|shurup|sok\b)"),
 ("Pije alkoolike", r"\b(birr\w*|\bvere\b|ver[eë] (e kuqe|e bardh|roze)|raki|konjak|uiski|whisky|vodk|xhin\b|"
                    r"\bgin\b|\brum\b|liker|tekila|tequila|prosecco|shampanj|aperol|campari|heineken|"
                    r"korça|peroni|tuborg|stella artois|jack daniel|absolut)"),
 ("Kafe & Çaj", r"\b(kafe|caff[eèé]|espresso|nescafe|lavazza|\billy\b|kapsul|[cç]aj\b|[cç]aji|\btea\b|"
                r"kamomil|bimor|jacobs|tchibo|segafredo|julius meinl|dilmah|ahmad tea|lipton|twinings)"),
 ("Bakalli", r"\b(makarona|spageti|penne|fusilli|barilla|\boriz\b|risoto|miell|sheqer|\bkrip[eë]|vaj (ulliri|"
             r"luledielli|misri|ushqimor|soje)|uthull|sal[cç][eë]|koncentrat domate|fasule|thjerr[eë]z|qiqra|"
             r"bulgur|niseshte|maja buke|sod[eë] buke|er[eë]za|piper i zi|kanell|mjalt|re[cç]el|majonez|ketchup|"
             r"bizele|ullinj|ullinj t[eë] zinj|musli|drith[eë]ra|cornflakes|corn flakes|nudolini|"
             r"ke[cç]ap|mustard|tahini|kub|supe\b|kripa\b|bukë misri)"),
 ("Bulmet & Vezë", r"\b(qum[eë]sht|djath|ka[cç]kavall|gjalp|\bkos\b|jogurt|yogurt|sal[cç][eë] kosi|ajk[eë]|"
                   r"vez[eë]|mozzarella|parmixhan|parmigiano|ricotta|\bfeta\b|mascarpone|gouda|cheddar|"
                   r"gorgonzola|margarin)"),
 ("Mish & Peshk", r"\b(mish|vi[cç]i|derri|pule|pul[eë]|gjeldeti|gjel deti|qengj|kofsh|gjoks pule|fileto|biftek|"
                  r"qofte|suxhuk|sallam|prosh[uy]t|pancet|berxoll|peshk|koran|levrek|ko[cç]e|\bton\b|salmon|"
                  r"sardel|merluc|karkalec|midhje|kallamar|oktapod|krap|parizer|hamburger|kotolet|wurstel|"
                  r"virshle|speck|bacon|mortadel)"),
 ("Bukë & Furrë", r"\b(buk[eë]|simite|kroasan|kruasan|brum[eë]|petull|byrek|lakror|\bpite|tost|krisur|grisin|"
                  r"bagete|susam|bombolon|donut|krem[eë]s furre)"),
 ("Ëmbëlsira & Snacks", r"\b([cç]okollat|chocolate|karamel|akullore|wafer|vafer|napolitan|patatin|chips|krisp|"
                        r"popcorn|kokoshk|kikirik|snack|biskot|tort[eë]|xhel|marmelat|bonbon|lindt|milka|kinder|oreo|"
                        r"molto|nutella|fondente|loliop|lollipop|sheqerk|pringles|lays|chio|tadim|bake rolls|"
                        r"grisini|tuc\b|bueno|duplo|ferrero|raffaello|toblerone|haribo|mentos|tic tac)"),
 ("Të ngrira", r"\b(t[eë] ngrira|ngrir[eë]|frozen|pica e ngrir|patate t[eë] ngrira)"),
 ("Fruta & Perime", r"\b(moll[eë]|dardh|banane|portokall|mandarin|limon|rrush|pjesh[kq]|kajsi|kumbull|qershi|"
                    r"luleshtrydhe|shalqi|pjep[eë]r|spec|domate|kastrave|qep[eë]|hudh[eë]r|patate|karrot|lak[eë]r|"
                    r"spinaq|sallat|brokoli|kungull|pat[eë]llxhan|majdanoz|rrep[eë]|panxhar|avokado|ananas|kivi|"
                    r"mango|sheg[eë]|\bfiq|arra\b|lajthi|bajame|hurma|fruta t[eë] thata|fruta thata|perime)"),
 ("Higjenë & Pastrim", r"\b(shampo|sapun|xhel dushi|past[eë] dh[eë]mb|furç[eë] dh[eë]mb|deodorant|borotalco|"
                       r"krem (trupi|duarsh|fytyre)|balsam|pecet|facolet|let[eë]r (higjenike|kuzhine)|"
                       r"higjenike|peshqir letre|pelen|absorbues|tampon|detergjent|zbardhues|zhavel|"
                       r"dezinfektues|pastrim|pastrues|sfungjer|qese (plehrash|frigoriferi)|ariel|persil|"
                       r"\bdash\b|fairy|ajax|domestos|colgate|nivea|dove|gillette|libresse|zewa|garnier|"
                       r"brilant|aromatizues|freskues ajri|dixan|perwoll|swirl|vanish|calgon|finish|somat|"
                       r"\bomo\b|bonux|duru|palmolive|protex|sanytol|chante clair|general)"),
 ("Bebe", r"\b(pelen|bebe|baby|formul[eë] qum[eë]shti|biberon|qum[eë]sht pluhur|\bhipp\b|mellin|pampers|chicco|"
          r"ushqim bebesh|qull)"),
 ("Kafshë shtëpiake", r"\b(ushqim (qeni|maceje|per qen|per mace)|whiskas|felix|pedigree|royal canin|purina|"
                      r"r[eë]r[eë] maceje|akuarium)"),
 ("Elektroshtëpiake", r"lavatri|lavastovilj|frigorifer|ngrir[eë]s|furr[eë]|furr[eë] mikroval|mikrovale \d|fshes[eë]|aspirator|vacuum|hekur|thar[eë]se|kondicioner|klim[eë]|ngroh[eë]s|bojler|boiler|blender|tostier|frit[eë]z|ekspres kafe|kafe ?b[eë]r[eë]s|pianur|aspirim|dyson|airwrap|thek[eë]se buke|toaster|mikser|robot kuzhine|zierese|kazan|ventilator dhome|purifikues|lagështues|shtrydh[eë]se"),
 ("Kancelari & Letër", r"portofol shkolle|çant[eë] shkolle|postit|rapidograf|let[eë]r|paper\b|zarf|dosje|fletore|stilolaps|laps\b|gom[eë]|ngjit[eë]s|zymb|kapëse|kapese|marker|laminator|shredder|grir[eë]se letre|makin[eë] llogaritëse|calculator|etiket|rulon"),
]
LLOJET = [(n, re.compile(r, re.I)) for n, r in LLOJET]
CANTA = dict(LLOJET)["Çanta & Mbrojtëse"]

# Për tregjet e mëdha (Globe, Gjirafa, Blingu) mbajmë gjithçka teknologji, jo rroba/ushqime etj.
IT_RX = re.compile(I_FUSHES.pattern + r"|laptop|notebook|kompjuter|computer|\bpc\b|monitor|\bssd\b|nvme|\bhdd\b|hard ?disk|\bram\b|ddr[345]|"
    r"\busb\b|hdmi|\bvga\b|displayport|kab[eë]ll|kabllo|cable|adapt|kufje|headset|headphone|\bmaus\b|mouse|tastier|keyboard|projektor|projector|"
    r"router|\bswitch\b|access point|\bups\b|webcam|mikrofon|altoparlant|speaker|tablet|procesor|karte grafike|\brtx\b|ryzen|intel|"
    r"flash|memorie|power ?bank|karikues|\bhub\b|wi-?fi|modem|kamer|playstation|ps5|xbox|nintendo|televizor|\btv\b|soundbar|smartwatch|telefon|iphone|samsung galaxy|"
    r"lavatri[cç]|washing machine|lavastovilj|en[eë]lar[eë]s|dishwasher|thar[eë]se rrobash|tharese rrobash|lavasciuga|lar[eë]se rrobash", re.I)

# Lavatriçe, tharëse rrobash dhe enëlarëse — grupi i "lavanterisë" te dyqanet.
# Për të shtuar frigoriferë, furra etj., shto fjalët këtu (kategoria "Elektroshtëpiake" i njeh tashmë).
RX_LAV_JO = re.compile(r"mbajt[eë]se|stend[eë]|rack|var[eë]se|metalike|palosshme|\d{2,3}x\d{2,3}x\d{2,3}\s*cm|"
                       r"thar[eë]se flok|hair ?dry|filtr|tub[oë]?|zorr[eë]|detergjent|pastrues", re.I)
RX_LAVATRICE_PO = re.compile(r"lavatri[cç]|washing machine|lav(ues|arose)|lavastovilj|en[eë]lar[eë]s|dishwasher|"
                          r"thar[eë]se rrobash|tharese rrobash|tumble dry|dryer\b|lavasciuga|wash ?&? ?dry|"
                          r"larëse rrobash|larese rrobash", re.I)


class RX_LAVATRICE:
    """Lavatriçe/tharëse/enëlarëse të vërteta — pa mbajtëse, stenda, filtra apo detergjent."""
    @staticmethod
    def search(emri):
        e = emri or ""
        return RX_LAVATRICE_PO.search(e) if not RX_LAV_JO.search(e) else None


GRUPI_USHQIME = {"Fruta & Perime", "Mish & Peshk", "Bulmet & Vezë", "Bukë & Furrë", "Ëmbëlsira & Snacks",
                 "Pije joalkoolike", "Pije alkoolike", "Kafe & Çaj", "Bakalli", "Të ngrira",
                 "Higjenë & Pastrim", "Bebe", "Kafshë shtëpiake", "Detergjentë & Pastrues"}

def grupi(lloji_i_produktit):
    """Ushqimet shkojnë në skedar tjetër, që faqja e teknologjisë të mbetet e shpejtë."""
    return "ushqime" if lloji_i_produktit in GRUPI_USHQIME else "teknologji"


EUR_LEK = 91

# marka e vetë dyqanit në fillim të emrit s'tregon asgjë për llojin — hiqet para klasifikimit
RX_MARKA_E_DYQANIT = re.compile(r"^\s*(despar|spar|eco ?market|big ?market|conad|selex|"
                                r"first ?price|clever|k[- ]?classic)\b[\s\-:]*", re.I)

RX_AKSESOR_LAPTOPI = re.compile(
    r"cooling pad|coolpad|ftoh[eë]s (per |p[eë]r )?(laptop|notebook)|cooler (per |p[eë]r )?laptop|"
    r"(stand|mbajt[eë]se|k[eë]mb[eë]|tavolin[eë]) (per |p[eë]r )?(laptop|notebook|tablet)|laptop stand|"
    r"dock(ing)? station|port replicator|hdd caddy|caddy \d|sticker (per |p[eë]r )?laptop|skin (per |p[eë]r )?laptop|"
    r"ngjit[eë]se (per |p[eë]r )?laptop|pastrues ekrani|mbules[eë] tastier|mbrojt[eë]s ekrani (per |p[eë]r )?laptop", re.I)


def lloji(emri, kat=""):
    emri = RX_MARKA_E_DYQANIT.sub("", emri or "") or (emri or "")
    t = f"{emri} {kat}"
    if re.search(r"\b(case|kas[eë])\b", emri, re.I) and re.search(r"tower|\batx\b|\bitx\b|midi|mid-tower|gaming case|pc case", emri, re.I):
        return "Komponentë PC"
    if CANTA.search(emri) and not re.match(r"\s*(laptop|notebook|kompjuter|telefon|tablet)\b", emri, re.I):
        return "Çanta & Mbrojtëse"
    # aksesorët e laptopit kontrollohen mbi emrin e plotë: "HAVIT Laptop Cooling Pad" s'është laptop
    if RX_AKSESOR_LAPTOPI.search(emri):
        return "Aksesorë laptopi"
    if re.search(r"\b3d\b|filament|resin", emri, re.I):
        return "Printer 3D & Filament"
    if re.search(r"fytyr|l[eë]kur|kozmetik|\bface\b", emri, re.I):
        return "Tjetër"
    # jashtë tonerave: pijet, boja e flokëve, boja e murit — ndonëse kanë fjalët "shishe" ose "bojë"
    if re.search(r"\b(birr\w*|\bvere\b|shampanj|qum[eë]sht|uj[eë]|l[eë]ng|coca|pepsi|fanta|heineken|poretti|moretti|"
                 r"becks|stela|tuborg|peroni|corona)\b", emri, re.I) \
       or re.search(r"boj[eë]?\s*(flok|palette|per flok|muri|fasade|akrilik|vaj)", emri, re.I) \
       or re.search(r"\b(palette|garnier|l'?oreal|schwarzkopf|wella)\b", emri, re.I):
        jo = True
    else:
        jo = JO_PRINTER.search(emri) and not re.search(r"printer", emri, re.I)
    if not jo:
        if re.search(r"boj|toner|\bink\b|kartu|ribbon|ribon|drum|konsumab", kat, re.I) and not re.match(r"\s*(printer|multifunks)", emri, re.I) \
           and not re.search(r"laptop|monitor|kompjuter|kabll|cable", emri, re.I):
            return "Toner/Bojë"
        if TONER_RX.search(emri) and not re.search(r"^\s*printer", emri, re.I) and not re.search(r"laptop|notebook|monitor|kabll|cable|kufje|telefon", emri, re.I):
            return "Toner/Bojë"
        if re.search(r"skaner|scanner", emri, re.I) and not re.search(r"printer|multifunks|barcode|barkod", emri, re.I):
            return "Skaner"
        if PRINTER_RX.search(emri) and not re.search(r"laptop|notebook|kabll|cable", emri, re.I):
            return "Printer"
    if re.match(r"\s*(thek[eë]se|furr[eë]|mikroval|lavatri|lavastovilj|en[eë]lar|frigorifer|ngrir[eë]s|fshes[eë]|"
                r"aspirator|mikser|blender|frit[eë]z|tostier|ekspres|kondicioner|bojler|hekur hekuros)\b", emri, re.I):
        return "Lavatriçe & Tharëse" if RX_LAVATRICE.search(emri) else "Elektroshtëpiake"
    koka = " ".join(re.sub(r"^\W+", "", emri).split()[:3])  # fjalët e para tregojnë zakonisht çfarë është
    for teksti in (koka, emri, kat):
        for n, rx in LLOJET:
            if rx.search(teksti): return n
    if not jo and TONER_RX.search(t):
        return "Toner/Bojë"
    return "Tjetër"


def marka(emri):
    for m in MARKAT:
        if re.search(rf"\b{re.escape(m)}\b", emri, re.I):
            return m
    return ""


def modeli(emri):
    """Kodi i modelit, për të krahasuar të njëjtin produkt në dyqane të ndryshme."""
    e = re.sub(r"[_/,()]", " ", emri.upper().replace("–", "-"))
    kandidate = re.findall(r"\b([A-Z]{1,5}-?[A-Z]?\d{2,5}[A-Z0-9]{0,5})\b", e)
    if not kandidate:
        kandidate = re.findall(r"\b(\d{4}[A-Z]{0,3})\b", e)
    kandidate = [k for k in kandidate if not re.fullmatch(r"(A[34]|USB\d*|LAN|\d+PPM|PPM\d+|DDR\d|WIFI\d?)", k)]
    return kandidate[0].replace("-", "") if kandidate else ""


# ------------------------------------------------------------------ dyqanet WooCommerce
WOO = [
    ("PC Store", "https://shop.pcstore.al"),
    ("Shpresa", "https://shpresa.al"),
    ("A&A Albcanon", "https://store.albcanon.com"),
    ("Euro Office", "https://eurooffice.al"),
    ("German Computers", "https://www.germancomputers.al"),
    ("R&R Tech (CRS)", "https://crs.al"),
    ("GoTech", "https://gotech.al"),
    ("American Computers", "https://american-pc.com"),
    ("CCC Copier Computer Center", "https://www.ccc.al"),
    ("Kapidani", "https://kapidani.com"),
    ("Computer Pro", "https://computerpro.al"),
    ("Futura Tech", "https://futuratech.al"),
    ("Genis Computers", "https://genispc.al"),
    ("iStore", "https://istore.al"),
    ("NetShop Maren", "https://netshopmaren.al"),
    ("CCS", "https://ccs.al"),
    ("Pazaro", "https://pazaro.al"),
    ("Hapesira Computers", "https://hapesira-computers.com"),
    ("CCS Office", "https://ccsoffice.al"),
]
KAT_RX = re.compile(r"print|multif|skan|scan|fotokop|plotter|laser|inkjet|toner|boj|kartu|drum|receipt|label|thermal|termik", re.I)
KAT_JO = re.compile(r"letr|leter|paper|kancel|zarf|kabllo|cable|3d|filament|camera|kamera", re.I)


def _foto(*kandidate):
    """Adresa e parë e vlefshme e fotos. Dyqanet e japin fotonë bashkë me çmimin;
    e ruajmë lidhjen, jo vetë figurën — faqja e ngarkon drejt nga dyqani."""
    for k in kandidate:
        if isinstance(k, dict):
            k = k.get("src") or k.get("url") or k.get("thumbnail") or ""
        if isinstance(k, list) and k:
            return _foto(*k)
        k = str(k or "").strip()
        if k.startswith("//"):
            k = "https:" + k
        if k.startswith("http") and not k.lower().endswith((".svg", ".gif")):
            return k[:400]
    return ""


def _rruga_woo(baza):
    """Disa dyqane kanë /wc/store/v1/products, të tjerët adresën e vjetër /wc/store/products."""
    for rr in ("/wp-json/wc/store/v1", "/wp-json/wc/store"):
        try:
            d = merr(f"{baza}{rr}/products?per_page=1", json_=True)
            if isinstance(d, list): return rr
        except Exception: continue
    raise RuntimeError("s'u gjet API e WooCommerce (as /wc/store/v1 as /wc/store)")


def woo(emri_dyqanit, baza):
    RR = _rruga_woo(baza)
    kat = []
    for p in range(1, 8):
        try:
            c = merr(f"{baza}{RR}/products/categories?per_page=100&page={p}", json_=True)
        except Exception:
            break   # kategoritë janë vetëm për emrat; pa to vazhdojmë
        if not c: break
        kat += c
    # Faqet e thella (page=20 e tutje) shumë dyqane i refuzojnë, dhe leximi
    # ndalonte aty pa na e thënë. Prandaj kalohet kategori më kategori: çdo
    # kategori ka pak faqe, dhe bashkë mbulojnë gjithë katalogun.
    emrat_kat = {c["id"]: html.unescape(c["name"]) for c in kat}
    # Vetëm kategoritë e mëdha: me të gjitha, kërkesat shumëfishohen dhe dyqani
    # fillon të përgjigjet me 403. Të mëdhatë e mbulojnë pothuaj gjithë katalogun.
    me_shume = sorted((c for c in kat if (c.get("count") or 0) > 2),
                      key=lambda c: -(c.get("count") or 0))[:120]
    gjithsej_i_deklaruar = gjithsej_woo(baza, RR)
    ids = [""] + [c["id"] for c in me_shume]
    dalja, pare = [], set()
    for grup in ids:
        pjesa = f"&category={grup}" if grup != "" else ""
        para = len(pare)
        for p in range(1, 120):
            try:
                prod = merr(f"{baza}{RR}/products?per_page=100&page={p}{pjesa}", json_=True)
            except urllib.error.HTTPError as e:
                if e.code == 400 or (e.code >= 500 and dalja): break
                if e.code >= 500:  # provo me faqe më të vogla
                    try: prod = merr(f"{baza}{RR}/products?per_page=50&page={2*p-1}{pjesa}", json_=True)
                    except Exception: raise e
                else: raise
            if not prod: break
            for x in prod:
                if x["id"] in pare: continue
                pare.add(x["id"])
                pr = x.get("prices") or {}
                mu = 10 ** int(pr.get("currency_minor_unit") or 0)
                cm = int(pr.get("price") or 0) / mu
                cr = int(pr.get("regular_price") or 0) / mu
                k = " / ".join(emrat_kat.get(c["id"], c.get("name", "")) for c in x.get("categories", []))
                emri = html.unescape(re.sub(r"<[^>]+>", "", x["name"])).strip()
                sa = (x.get("low_stock_remaining") if x.get("low_stock_remaining") is not None else None)
                dalja.append(dict(dyqani=emri_dyqanit, id=f"{emri_dyqanit}:{x['id']}", emri=emri, kategoria=k,
                                  cmimi=round(cm), cmimi_rregullt=round(cr) if cr and cr != cm else None,
                                  monedha=pr.get("currency_code") or "ALL", stok=bool(x.get("is_in_stock")),
                                  sasia=sa, kodi=x.get("sku") or "", link=x.get("permalink") or "",
                                  foto=_foto(x.get("images"))))
            if len(prod) < 100: break
            time.sleep(1.2)
        # Kalimi i parë ("") shpesh i jep të gjitha. Ndalemi VETËM nëse dyqani e
        # thotë vetë totalin dhe e kemi arritur. Pa këtë kusht, dyqanet që s'e
        # thonë totalin ndaleshin aty dhe kategoritë s'lexoheshin kurrë.
        # ndalemi sapo e kemi katalogun që deklaron vetë dyqani — pa pritur
        # kategoritë e mbetura, që s'kanë ç'të shtojnë
        if gjithsej_i_deklaruar and len(pare) >= gjithsej_i_deklaruar:
            break
        if grup != "" and len(pare) == para:
            continue
    return dalja


def gjithsej_woo(baza, RR):
    """Sa produkte thotë vetë dyqani se ka (koka X-WP-Total). 0 nëse s'e thotë."""
    try:
        k = urllib.request.Request(f"{baza}{RR}/products?per_page=1",
                                   headers=UA)
        with urllib.request.urlopen(k, timeout=30) as p:
            t = p.headers.get("X-WP-Total")
            return int(t) if t and t.isdigit() else 0
    except Exception:
        return 0


# ------------------------------------------------------------------ Neptun
def neptun_kategorite():
    """Gjen vetë faqet e kategorive te menuja e Neptun-it.

    Faqja i mban kategoritë si adresa që mbarojnë me .nspx. Duke i lexuar nga
    menuja, katalogu ndiqet vetë kur Neptun-i shton kategori të reja — ndryshe
    nga shtatë adresat që ishin shkruar me dorë.
    """
    gjetur = []
    for rrenja in ("https://www.neptun.al/", "https://www.neptun.al/sitemap.xml",
                   "https://www.neptun.al/Kategorite.nspx"):
        try:
            h = merr(rrenja)
        except Exception as e:
            print("  Neptun menuja", rrenja, e)
            continue
        for u in re.findall(r'(?:href="|<loc>\s*)(?:https?://(?:www\.)?neptun\.al)?/?([\w\-%./]+\.nspx)', h, re.I):
            u = u.lstrip("/")
            if u.lower() in ("default.nspx", "login.nspx", "register.nspx", "cart.nspx",
                             "kontakt.nspx", "search.nspx") or u in gjetur:
                continue
            gjetur.append(u)
    # adresat e njohura mbeten si bazë, edhe po s'u hap menuja
    for u in ("Printer1.nspx", "printer-multifunksional.nspx", "printer.nspx",
              "Lavatrice.nspx", "Lavastovilje.nspx", "Tharese_Rrobash.nspx",
              "Larese_Tharese.nspx"):
        if u not in gjetur:
            gjetur.append(u)
    print(f"  Neptun: {len(gjetur)} faqe kategorish")
    return gjetur[:60]


def neptun():
    dalja = []
    for faqja in neptun_kategorite():
        h = None
        for u in (f"https://www.neptun.al/{faqja}", f"https://neptun.al/{faqja}", f"https://www.neptun.al/{faqja.lower()}"):
            try:
                h = merr(u).replace("&quot;", '"'); break
            except Exception as e:
                print("  Neptun", u, e)
        if not h:
            if dalja: continue          # kjo kategori s'u hap, por të tjerat po
            raise RuntimeError("Neptun nuk u hap")
        pos = [m.start() for m in re.finditer(r'\{"Id":(\d+),"Title":"', h)]
        for n, p in enumerate(pos):
            s = h[p:pos[n + 1] if n + 1 < len(pos) else p + 8000]
            g = lambda k: (re.search(rf'"{k}":("([^"]*)"|[\d.]+|true|false)', s) or [None, None, None])
            def v(k):
                m = g(k)
                return (m[2] if m[2] is not None else m[1]) if m[1] else ""
            kat = re.search(r'"Category":\{"Id":\d+,"Name":"([^"]*)"[^}]*?"Url":"([^"]*)"', s)
            urls = re.findall(r'"Url":"([^"]*)"', s)
            purl = next((u for u in urls if kat is None or u != kat.group(2)), "")
            pid = re.match(r'\{"Id":(\d+)', s).group(1)
            regular, actual = float(v("RegularPrice") or 0), float(v("ActualPrice") or 0)
            dalja.append(dict(dyqani="Neptun", id=f"Neptun:{pid}", emri=html.unescape(v("Title")).strip(),
                              kategoria=kat.group(1) if kat else "", cmimi=round(actual or regular),
                              cmimi_rregullt=round(regular) if regular and actual and regular != actual else None,
                              monedha="ALL", stok=v("AvailableOnline") == "true", sasia=None, kodi=v("ProductCode"),
                              link=f"https://www.neptun.al/categories/{kat.group(2) if kat else 'printer'}/{purl}" if purl else ""))
        time.sleep(1.2)
    unik = {}
    for d in dalja:
        unik.setdefault(d["id"], d)
    return list(unik.values())


# ------------------------------------------------------------------ Office Solution (PrestaShop)
def officesolution():
    dalja, baza = [], "https://officesolution.al/sq/11-bojëra-dhe-tonera-për-printera-dhe-fotokopje"
    baza = urllib.parse.quote(baza, safe=":/")
    pare = set()
    for p in range(1, 30):
        h = merr(f"{baza}?page={p}&resultsPerPage=96")
        blloqe = re.split(r'<article[^>]+product-miniature', h)[1:]
        if not blloqe: break
        te_reja = 0
        for b in blloqe:
            idm = re.search(r'data-id-product="(\d+)"', b)
            tm = re.search(r'product-title[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
            pm = re.search(r'class="price"[^>]*>(.*?)<', b, re.S)
            if not (idm and tm and pm): continue
            if idm.group(1) in pare: continue
            pare.add(idm.group(1)); te_reja += 1
            emri = html.unescape(re.sub(r"<[^>]+>", "", tm.group(2))).strip()
            if not (TONER_RX.search(emri) or PRINTER_RX.search(emri)): continue
            cm = int(re.sub(r"[^\d]", "", pm.group(1)) or 0)
            rr = re.search(r'regular-price[^>]*>(.*?)<', b, re.S)
            cr = int(re.sub(r"[^\d]", "", rr.group(1)) or 0) if rr else None
            pa_stok = bool(re.search(r"out-of-stock|jashtë stok|Nuk ka", b, re.I))
            dalja.append(dict(dyqani="Office Solution", id=f"OfficeSolution:{idm.group(1)}", emri=emri,
                              kategoria="Bojëra dhe tonera", cmimi=cm, cmimi_rregullt=cr if cr and cr != cm else None,
                              monedha="ALL", stok=not pa_stok, sasia=None, kodi="", link=tm.group(1)))
        if te_reja == 0: break
        time.sleep(1)
    return dalja



# ------------------------------------------------------------------ Globe (API e vetë faqes)
def globe():
    dalja, pare = [], set()
    tani = datetime.now(timezone.utc).isoformat()

    def shto(x):
        if x["id"] in pare:
            return
        pare.add(x["id"])
        cm = float(x.get("price") or 0)
        akt = cm
        if x.get("salePrice") and 0 < float(x["salePrice"]) < akt:
            akt = float(x["salePrice"])
        if x.get("offerPrice") and (x.get("offerFrom") or "") <= tani <= (x.get("offerTo") or "9999") \
                and 0 < float(x["offerPrice"]) < akt:
            akt = float(x["offerPrice"])
        kat = " / ".join(x.get("categories") or []) if isinstance(x.get("categories"), list) \
            else str(x.get("category") or "")
        st = x.get("stock")
        dalja.append(dict(dyqani="Globe", id=f"Globe:{x['id']}",
                          emri=str(x.get("name", "")).strip(), kategoria=kat,
                          cmimi=round(akt), cmimi_rregullt=round(cm) if akt < cm else None,
                          monedha="ALL",
                          stok=(st or 0) > 0 if isinstance(st, (int, float)) else bool(st),
                          sasia=st if isinstance(st, (int, float)) else None,
                          kodi=x.get("sku") or "", link=f"https://globe.al/products/{x['id']}",
                          foto=_foto(x.get("image"), x.get("images"), x.get("thumbnail"))))

    # 1) i gjithë katalogu, faqe pas faqeje
    for faqja in range(1, 80):
        try:
            lista = merr("https://globe.al/api/products?includeOutOfStock=true"
                         f"&limit=1000&page={faqja}", json_=True)
        except Exception as e:
            print("  Globe faqja", faqja, e)
            break
        if not lista:
            break
        for x in lista:
            shto(x)
        if len(lista) < 1000:
            break
        time.sleep(1)

    # 2) kategori më kategori — rrjetë sigurie po i doli faqosja ndonjë gjë
    try:
        kategorite = merr("https://globe.al/api/categories", json_=True)
    except Exception:
        kategorite = []
    for k in (kategorite if isinstance(kategorite, list) else []):
        kid = k.get("id")
        if not kid:
            continue
        for faqja in range(1, 20):
            try:
                lista = merr("https://globe.al/api/products?includeOutOfStock=true"
                             f"&categoryId={kid}&limit=1000&page={faqja}", json_=True)
            except Exception:
                break
            if not lista:
                break
            for x in lista:
                shto(x)
            if len(lista) < 1000:
                break
            time.sleep(1)
        time.sleep(0.6)

    # 3) fjalët e kërkimit mbeten si shtresë e fundit, se disa produkte dalin
    #    vetëm te kërkimi — tani pa filtër, se mungonin elektroshtëpiakët
    for q in ("printer", "printera", "multifunksional", "toner", "bojë", "boje", "ink", "cartridge", "kartuç", "skaner", "shirit", "drum",
              "HP", "Canon", "Epson", "Brother", "Xerox", "Kyocera", "Ricoh", "Pantum", "Lexmark", "Samsung",
              "laserjet", "deskjet", "smart tank", "ecotank", "pixma", "i-sensys", "TN-", "CF", "CE", "W1", "W2", "CRG", "GI-", "103", "664", "305", "652",
              "laptop", "kompjuter", "pc gaming", "all in one", "monitor", "ssd", "hard disk", "ram", "usb", "karte memorie", "kabllo hdmi", "kabllo", "adaptor", "hub", "kufje", "maus", "tastierë", "projektor", "router", "switch", "ups", "webcam", "mikrofon", "altoparlant", "karikues", "power bank", "tablet", "procesor", "karte grafike", "kamerë sigurie", "playstation"):
        try:
            lista = merr("https://globe.al/api/products?includeOutOfStock=true"
                         f"&q={urllib.parse.quote(q)}", json_=True)
        except Exception:
            continue
        for x in lista:
            shto(x)
        time.sleep(1)
    print(f"  Globe: {len(dalja)} produkte")
    return dalja


# ------------------------------------------------------------------ dyqane me faqe HTML (nopCommerce)
def _nr(t):
    t = re.sub(r"[^\d.,]", "", t or "")
    if re.search(r"\.\d{2}$", t): t = t[:-3]
    return int(re.sub(r"[^\d]", "", t) or 0)

def _kuti(h):
    """Ndan faqen në kutitë e produkteve (atributi data-productid)."""
    pos = [m.start() for m in re.finditer(r'data-productid="(\d+)"', h)]
    for n, p in enumerate(pos):
        yield re.search(r'data-productid="(\d+)"', h[p:]).group(1), h[p:pos[n + 1] if n + 1 < len(pos) else p + 6000]

def _foto_kutie(b, baza):
    """Adresa e figurës brenda kutisë së produktit, cilado formë të ketë."""
    for rx in (r'<img[^>]+data-src="([^"]+)"',
               r'<img[^>]+data-lazy(?:-src)?="([^"]+)"',
               r'<img[^>]+srcset="([^",\s]+)',
               r'<img[^>]+src="([^"]+)"'):
        m = re.search(rx, b, re.I)
        if not m:
            continue
        u = html.unescape(m.group(1)).strip()
        if not u or u.startswith("data:") or re.search(r"placeholder|no-?image|spacer|blank\.", u, re.I):
            continue
        return urllib.parse.urljoin(baza, u)
    return None


def _lexo_kuti(dyqani, baza, h, pare, dalja, kat=""):
    te_reja = 0
    for pid, b in _kuti(h):
        if pid in pare: continue
        tm = re.search(r'class="[^"]*product-title[^"]*"[^>]*>(?:\s*<a[^>]*href="([^"]+)"[^>]*>)?(.*?)<', b, re.S)
        if not tm: continue
        emri = html.unescape(re.sub(r"\s+", " ", tm.group(2))).strip()
        if not emri or not IT_RX.search(emri): continue
        cm = re.search(r'class="[^"]*(?:actual-price|(?<!old-)price font-bold|price main)[^"]*"[^>]*>(.*?)<', b, re.S)
        if not cm:
            cm = re.search(r'class="price(?! old)[^"]*"[^>]*>(.*?)<', b, re.S)
        if not cm: continue
        old = re.search(r'class="[^"]*old-price[^"]*"[^>]*>(.*?)<', b, re.S)
        link = tm.group(1) or (re.search(r'href="([^"]+)"', b) or [None, ""])[1]
        pare.add(pid); te_reja += 1
        c, o = _nr(cm.group(1)), _nr(old.group(1)) if old else 0
        dalja.append(dict(dyqani=dyqani, id=f"{dyqani}:{pid}", emri=emri, kategoria=kat, cmimi=c,
                          cmimi_rregullt=o if o and o != c else None, monedha="ALL",
                          stok=not re.search(r"out-of-stock|jashtë stok|nuk ka në stok|s'ka", b, re.I), sasia=None,
                          kodi="", link=urllib.parse.urljoin(baza, link),
                          foto=_foto_kutie(b, baza)))
    return te_reja

def infosoft():
    baza, dalja, pare, radha, vizituar = "https://shop.infosoftoffice.al", [], set(), ["/sc", "/sd", "/om", "/on"], set()
    while radha:
        k = radha.pop(0)
        if k in vizituar: continue
        vizituar.add(k)
        for p in range(1, 20):
            h = merr(f"{baza}{k}?pagesize=100&pagenumber={p}")
            if p == 1:
                for sub in re.findall(r'class="sub-category-item".*?href="(/[^"?]+)"', h, re.S):
                    radha.append(sub)
            if _lexo_kuti("Infosoft Office", baza, h, pare, dalja) == 0: break
            time.sleep(1)
    return dalja

def _gjirafa(emri, baza, kategorite=()):
    dalja, pare = [], set()
    for k in kategorite:
        for p in range(1, 40):
            try: h = merr(f"{baza}{k}?pagenumber={p}")
            except urllib.error.HTTPError: break
            if _lexo_kuti(emri, baza, h, pare, dalja) == 0: break
            time.sleep(1)
    for q in ("printer", "printera", "multifunksional", "toner", "bojë printeri", "bojë", "ink", "cartridge", "kartuçë", "skaner",
              "HP printer", "Canon printer", "Epson printer", "Brother printer", "Xerox", "Kyocera", "Pantum",
              "HP toner", "HP ink", "Canon ink", "Epson ink", "Epson 103", "Brother toner", "Canon toner", "ecotank", "smart tank", "pixma",
              "laptop", "kompjuter", "pc gaming", "all in one", "monitor", "ssd", "hard disk", "ram", "usb", "karte memorie", "kabllo hdmi", "kabllo", "adaptor", "hub", "kufje", "maus", "tastierë", "projektor", "router", "switch", "ups", "webcam", "mikrofon", "altoparlant", "karikues", "power bank", "tablet", "procesor", "karte grafike", "kamerë sigurie", "playstation"):
        for p in range(1, 11):
            try: h = merr(f"{baza}/search?q={urllib.parse.quote(q)}&pagenumber={p}")
            except urllib.error.HTTPError: break
            if _lexo_kuti(emri, baza, h, pare, dalja) == 0: break
            time.sleep(1)
    return dalja

def gjirafamall(): return _gjirafa("GjirafaMall", "https://gjirafamall.al")
def gjirafa50(): return _gjirafa("Gjirafa50", "https://gjirafa50.al", ("/printer-ngjyra", "/multifunksional", "/laptop", "/kompjuter", "/monitor",
                                    "/maus", "/tastiere", "/kufje-mikrofon", "/altoparlante", "/kabllo", "/disqe-te-jashtme", "/karta-memorie", "/ups-mbrojtes-per-rryme", "/aksesore",
                                    "/lavatrice", "/tharese-rrobash", "/enelarese", "/lavatrice-tharese"))

# ------------------------------------------------------------------ Shopify (products.json)
def _monedha_shopify(baza):
    """Lexon monedhën e dyqanit nga kryefaqja (p.sh. XitoShop punon me euro)."""
    try: h = merr(baza.rstrip("/") + "/", timeout=30)
    except Exception: return "ALL"
    m = re.search(r'Shopify\.currency\s*=\s*\{[^}]*?"active"\s*:\s*"([A-Z]{3})"', h) or \
        re.search(r'"currency(?:Code)?"\s*:\s*"([A-Z]{3})"', h)
    return (m.group(1) if m else "ALL").upper()


def shopify(emri, baza, filtro=False, monedha=None):
    mon = (monedha or _monedha_shopify(baza)).upper()
    if mon not in ("ALL", "EUR", "USD"): mon = "ALL"
    dalja = []
    for p in range(1, 60):
        d = merr(f"{baza}/products.json?limit=250&page={p}", json_=True)
        lista = (d or {}).get("products") if isinstance(d, dict) else None
        if not lista: break
        for x in lista:
            em = str(x.get("title", "")).strip()
            if filtro and not IT_RX.search(em + " " + str(x.get("product_type", ""))): continue
            v = (x.get("variants") or [{}])[0]
            c = round(float(v.get("price") or 0)); o = round(float(v.get("compare_at_price") or 0))
            dalja.append(dict(dyqani=emri, id=f"{emri}:{x['id']}", emri=em, kategoria=str(x.get("product_type", "")),
                              cmimi=c, cmimi_rregullt=o if o > c else None, monedha=mon, stok=bool(v.get("available", True)),
                              sasia=None, kodi=str(v.get("sku") or ""), link=f"{baza}/products/{x.get('handle','')}",
                              foto=_foto(x.get("images"), (x.get("image") or {}))))
        time.sleep(1)
    return dalja

# ------------------------------------------------------------------ Planet Computers (Magento)
def planet():
    baza, dalja, pare = "https://www.planetcomputers.al", [], set()
    kryesore = merr(baza + "/") or ""
    kat = sorted({u for u in re.findall(r'href="https://www\.planetcomputers\.al(/[a-z0-9\-]+/[a-z0-9\-/]+\.html)"', kryesore)})
    kat = [k for k in kat if not any(k != j and j.startswith(k[:-5] + "/") for j in kat)]
    kat += [k for k in re.findall(r'href="https://www\.planetcomputers\.al(/[a-z0-9\-]+\.html)"', kryesore) if not re.search(r"\d{3,}|-(i[3579]|ryzen|rtx|gb)\b", k)][:40]
    kat = list(dict.fromkeys(kat + ["/paisje-periferike/printer-scanner.html", "/laptop.html", "/kompjuter.html", "/monitor.html", "/komponente-pc.html", "/paisje-periferike.html"]))
    for k in kat:
        for p in range(1, 40):
            try: h = merr(f"{baza}{k}?p={p}&product_list_limit=36")
            except urllib.error.HTTPError: break
            te_reja = 0
            for b in re.split(r'class="[^"]*product-item-info', h or "")[1:]:
                n = (re.search(r'product-image-photo[^>]*\salt="([^"]{5,})"', b) or re.search(r'product-grid-item__name-link"[^>]*title="([^"]+)"', b)
                     or re.search(r'product-grid-item__name-link"[^>]*>\s*([^<]+)<', b) or re.search(r'class="product-item-link"[^>]*>\s*([^<]+)<', b))
                pid = re.search(r'data-product-id="(\d+)"', b)
                fin = re.search(r'data-price-amount="([\d.]+)"\s+data-price-type="finalPrice"', b)
                old = re.search(r'data-price-amount="([\d.]+)"\s+data-price-type="oldPrice"', b)
                ln = re.search(r'href="([^"]+\.html)"', b)
                if not (n and pid and fin) or pid.group(1) in pare: continue
                pare.add(pid.group(1)); te_reja += 1
                c = round(float(fin.group(1))); o = round(float(old.group(1))) if old else 0
                dalja.append(dict(dyqani="Planet Computers", id=f"Planet:{pid.group(1)}", emri=html.unescape(n.group(1)).strip(),
                                  kategoria=k, cmimi=c, cmimi_rregullt=o if o > c else None, monedha="ALL",
                                  stok=not re.search(r"out-of-stock|stock unavailable|jashtë stok", b, re.I), sasia=None, kodi="",
                                  link=ln.group(1) if ln else baza + k,
                                  foto=_foto_kutie(b, baza)))
            if te_reja == 0: break
            time.sleep(1)
    return dalja

# ------------------------------------------------------------------ Toner & Toner (OpenCart)
def tonerandtoner():
    baza, dalja, pare = "https://www.tonerandtoner.al", [], set()
    for kat_id, kat in (("264", "Tonera & Kartuça"), ("5524", "Printera"), ("5626", "New entry")):
        for p in range(1, 80):
            h = merr(f"{baza}/index.php?route=product/search&search=&category_id={kat_id}&sub_category=true&limit=100&page={p}")
            if not h: break
            te_reja = 0
            for blok in re.split(r'<div class="image">', h)[1:]:
                m = re.search(r'product_id=(\d+)[^"]*"[^>]*>([^<]{3,})</a>', blok)
                c = re.search(r'class="price">(.*?)</div>', blok, re.S)
                if not m or not c: continue
                pid = m.group(1)
                if pid in pare: continue
                pare.add(pid); te_reja += 1
                tx = re.sub(r"<[^>]+>", " ", re.sub(r'<span class="price-tax">.*?</span>', "", c.group(1), flags=re.S))
                nr = [int(x.replace(".", "")) for x in re.findall(r"(\d{1,3}(?:\.\d{3})+|\d+)\s*Lek", tx)]
                if not nr: continue
                akt = min(nr); rr = max(nr) if len(nr) > 1 and max(nr) > akt else None
                dalja.append(dict(dyqani="Toner & Toner", id=f"TT:{pid}", emri=html.unescape(m.group(2)).strip(), kategoria=kat,
                                  cmimi=akt, cmimi_rregullt=rr, monedha="ALL", stok=None, sasia=None, kodi="",
                                  link=f"{baza}/index.php?route=product/product&product_id={pid}",
                                  foto=None))  # figurat e tyre bllokohen nga jashtë
            if te_reja == 0: break
            time.sleep(1)
    return dalja

# ------------------------------------------------------------------ Foleja (Shopware)
def foleja():
    baza, dalja, pare = "https://www.foleja.al", [], set()
    h0 = merr(baza + "/Teknologji/") or ""
    kat = sorted(set(re.findall(r'href="(https://www\.foleja\.al/Teknologji/[^/"?#]+/)"', h0)))
    for k in kat:
        for p in range(1, 400):
            h = merr(f"{k}?p={p}")
            te_reja = 0
            for b in re.split(r'class="card product-box', h or "")[1:]:
                a = re.search(r'<a href="(https://www\.foleja\.al/[^"]+)"\s+title="([^"]+)"', b)
                c = re.search(r'(?:whole-original-price|product-price)[^>]*>\s*([\d.,]+)', b)
                if not a or not c: continue
                pid = a.group(1).split("/")[3]
                if pid in pare: continue
                pare.add(pid); te_reja += 1
                cm = int(re.sub(r"\D", "", c.group(1)) or 0)
                lp = re.search(r'list-price-price"\s*>\s*([\d.,]+)', b)
                rr = int(re.sub(r"\D", "", lp.group(1))) if lp else None
                dalja.append(dict(dyqani="Foleja", id=f"Foleja:{pid}", emri=html.unescape(a.group(2)).strip(), kategoria=k.split("/")[-2].replace("-", " "),
                                  cmimi=cm, cmimi_rregullt=rr if rr and rr > cm else None, monedha="ALL", stok=True, sasia=None, kodi=pid,
                                  link=a.group(1), foto=_foto_kutie(b, baza)))
            if te_reja == 0: break
            time.sleep(1)
    return dalja

# ------------------------------------------------------------------ krahasimi dhe njoftimet

# ------------------------------------------------------------------ Lexues universal (sitemap + JSON-LD)
# Punon me Magento, PrestaShop, OpenCart, CS-Cart dhe faqe te ndertuara me dore:
# merr adresat e produkteve nga sitemap-i dhe lexon te dhenat nga JSON-LD / meta tags.
RX_KOZMETIKE = re.compile(r"clinique|rilastil|ziaja|\bserum\b|krem\b|kremi|fytyr|lëkur|lekur|shampo|parfum|"
                          r"flok[eëu]|makeup|make-?up|micellar|exfoliat|cleanser|lotion|gel pastrues|"
                          r"\d+\s*ml\b.*(toner|lotion)|toner.*\d+\s*ml\b", re.I)
RX_LD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)
RX_URL = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.I)

def _ld_objektet(h):
    """Nxjerr çdo objekt JSON-LD nga faqja, edhe kur janë në @graph ose në listë."""
    out = []
    for bllok in RX_LD.findall(h or ""):
        try: d = json.loads(bllok.strip())
        except Exception: continue
        rradhe = d if isinstance(d, list) else [d]
        while rradhe:
            x = rradhe.pop()
            if isinstance(x, dict):
                if isinstance(x.get("@graph"), list): rradhe += x["@graph"]
                if isinstance(x.get("itemListElement"), list): rradhe += x["itemListElement"]
                out.append(x)
            elif isinstance(x, list): rradhe += x
    return out

def _meta_foto(h):
    m = re.search(r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]+content=["\']([^"\']+)', h or "", re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']og:image["\']', h or "", re.I)
    return html.unescape(m.group(1)) if m else ""


def _produkt_nga_ld(h):
    """Kthen (emri, cmimi, cmimi_rregullt, monedha, stok, kodi, foto) ose None."""
    for x in _ld_objektet(h):
        t = x.get("@type")
        t = t if isinstance(t, str) else (t[0] if isinstance(t, list) and t else "")
        if str(t).lower() != "product": continue
        emri = html.unescape(str(x.get("name") or "")).strip()
        if not emri: continue
        of = x.get("offers") or {}
        if isinstance(of, list): of = of[0] if of else {}
        if isinstance(of, dict) and of.get("@type") == "AggregateOffer":
            cm = of.get("lowPrice") or of.get("price")
        else:
            cm = (of or {}).get("price")
        try: cm = round(float(str(cm).replace(",", "").strip())) if cm not in (None, "") else None
        except Exception: cm = None
        dis = str((of or {}).get("availability") or "")
        stok = None if not dis else ("outofstock" not in dis.lower().replace("_", "").replace(" ", ""))
        kodi = str(x.get("sku") or x.get("mpn") or "")
        mon = str((of or {}).get("priceCurrency") or "ALL").upper()
        fo = _foto(x.get("image"))
        return emri, cm, None, ("EUR" if mon == "EUR" else "ALL"), stok, kodi, fo
    return None

def _produkt_nga_meta(h):
    """Rezervë: lexon og:title dhe product:price kur s'ka JSON-LD."""
    def meta(*emrat):
        for e in emrat:
            m = re.search(r'<meta[^>]+(?:property|name)=["\']' + e + r'["\'][^>]+content=["\']([^"\']+)', h, re.I)
            if not m: m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']' + e + r'["\']', h, re.I)
            if m: return html.unescape(m.group(1)).strip()
        return ""
    emri = meta("og:title", "twitter:title")
    if not emri:
        m = re.search(r"<h1[^>]*>(.*?)</h1>", h or "", re.S | re.I)
        emri = html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).strip() if m else ""
    if not emri: return None
    cm = meta("product:price:amount", "og:price:amount")
    try: cm = round(float(cm.replace(",", ""))) if cm else None
    except Exception: cm = None
    mon = (meta("product:price:currency", "og:price:currency") or "ALL").upper()
    dis = meta("product:availability", "og:availability")
    stok = None if not dis else ("out" not in dis.lower())
    fo = _foto(meta("og:image", "og:image:secure_url", "twitter:image"))
    return emri, cm, None, ("EUR" if mon == "EUR" else "ALL"), stok, "", fo

# lejon edhe ndarjen me hapësirë: "29 800 Lek"
RX_CMIM_HTML = [
    re.compile(r"ALL\s*([0-9][0-9.,\s\u00a0]{2,}[0-9])", re.I),
    re.compile(r"Lek[eë]?\s*([0-9][0-9.,\s\u00a0]{2,}[0-9])", re.I),
    re.compile(r"([0-9][0-9.,\s\u00a0]{2,}[0-9])\s*Lek[eë]?\b", re.I),
    re.compile(r"&euro;\s*([0-9][0-9.,^]{1,}[0-9])|€\s*([0-9][0-9.,^]{1,}[0-9])"),
]

def _cmimi_nga_html(h):
    """Rezervë e fundit: gjen çmimin te teksti i faqes. Kthen (cmimi, monedha)."""
    for i, rx in enumerate(RX_CMIM_HTML):
        m = rx.search(h or "")
        if not m: continue
        v = next((g for g in m.groups() if g), None)
        if not v: continue
        v = v.strip().rstrip(".,").replace("\u00a0", "").replace(" ", "").replace("^", ".")
        # 1.234,56 -> 1234.56 ;  1,234.56 -> 1234.56
        if "," in v and "." in v:
            v = v.replace(".", "").replace(",", ".") if v.rfind(",") > v.rfind(".") else v.replace(",", "")
        elif "," in v:
            v = v.replace(",", "." if len(v.split(",")[-1]) == 2 else "")
        else:
            v = v.replace(".", "") if len(v.split(".")[-1]) == 3 else v
        try: c = round(float(v))
        except Exception: continue
        if c < 50: continue
        return c, ("EUR" if i == 3 else "ALL")
    return None, "ALL"


def bashko(*lexuesit):
    """Xhiron çdo lexues dhe i bashkon rezultatet (ndryshe nga provo_radhazi,
    që ndalet te i pari që ia del). Duhet kur një rrugë e vetme s'e mbulon
    gjithë katalogun — p.sh. Globe lexohet me fjalë kërkimi dhe sitemap."""
    def brenda():
        dalja, pare, gabime = [], set(), []
        for lexuesi in lexuesit:
            try:
                for x in lexuesi() or []:
                    if x["id"] in pare: continue
                    pare.add(x["id"]); dalja.append(x)
            except Exception as e:
                gabime.append(f"{type(e).__name__}: {str(e)[:70]}")
        if not dalja and gabime:
            raise RuntimeError("; ".join(gabime))
        return dalja
    return brenda


def gjenerik(emri_dyqanit, baza, rx_url=None, maksimumi=6000, fije=8, filtro=True):
    """Lexon çdo dyqan nga sitemap-i: gjen adresat e produkteve dhe lexon JSON-LD."""
    import concurrent.futures as cf
    hartat, pare_harta, adresa, gabimet_e_hartes = [baza.rstrip("/") + "/sitemap.xml"], set(), [], []
    for prova in (baza.rstrip("/") + "/sitemap_index.xml", baza.rstrip("/") + "/sitemap-index.xml"):
        hartat.append(prova)
    while hartat and len(adresa) < maksimumi * 3:
        u = hartat.pop(0)
        if u in pare_harta: continue
        pare_harta.add(u)
        try: h = merr(u, timeout=45)
        except Exception as e:
            gabimet_e_hartes.append(f"{u.rsplit('/',1)[-1]}: {type(e).__name__} {str(e)[:60]}")
            continue
        for lnk in RX_URL.findall(h):
            lnk = html.unescape(lnk)
            if lnk.endswith(".xml") or "sitemap" in lnk.lower().rsplit("/", 1)[-1]:
                if len(pare_harta) < 40: hartat.append(lnk)
            elif lnk.startswith("http"):
                adresa.append(lnk)
    # mbaj vetëm adresat që duken si produkte IT
    if rx_url is not None:
        adresa = [u for u in adresa if rx_url.search(u)]
    if filtro:
        rx = re.compile(r"printer|printeri|toner|boj|bojra|kartu|cartridge|drum|fotokop|kopjues|skaner|scanner|"
                        r"laptop|kompjuter|monitor|\bssd\b|\bram\b|\bhdd\b|etiket|label|termik|thermal|"
                        r"laserjet|deskjet|officejet|ecotank|pixma|i-sensys|ngjyr|"
                        r"lavatri|lavastovilj|enelar|en[eë]lar|dishwash|washing|tharese|thar[eë]se", re.I)
        adresa = [u for u in adresa if rx.search(u)]
    adresa = list(dict.fromkeys(adresa))[:maksimumi]

    # Shumë faqe kanë vetëm kategoritë në sitemap. Atëherë hyj në kategori dhe nxirr produktet.
    if len(adresa) < 20:
        strehe = urllib.parse.urlparse(baza).netloc.lower().lstrip("www.")
        kandidate = (adresa or [])[:25] + [baza.rstrip("/") + "/"]
        gjetur = []
        for kat_u in kandidate[:26]:
            try: hk = merr(kat_u, timeout=40)
            except Exception: continue
            for lnk in re.findall(r'href=["\']([^"\'#]+)', hk):
                lnk = html.unescape(lnk)
                if lnk.startswith("/"): lnk = baza.rstrip("/") + lnk
                if not lnk.startswith("http"): continue
                if strehe not in urllib.parse.urlparse(lnk).netloc.lower(): continue
                if re.search(r"\.(jpg|jpeg|png|gif|svg|webp|css|js|pdf|xml|zip)(\?|$)", lnk, re.I): continue
                if re.search(r"/(cart|checkout|account|login|register|wishlist|compare|blog|news|tag)/", lnk, re.I): continue
                gjetur.append(lnk.split("?")[0])
            if len(gjetur) > maksimumi * 4: break
        adresa = list(dict.fromkeys(adresa + gjetur))

    if rx_url is not None:
        adresa = [u for u in adresa if rx_url.search(u)]
    if filtro:
        rx2 = re.compile(r"printer|toner|boj|kartu|cartridge|drum|fotokop|kopjues|skaner|scanner|laptop|kompjuter|"
                         r"monitor|\bssd\b|\bram\b|\bhdd\b|etiket|label|termik|thermal|laserjet|deskjet|"
                         r"officejet|ecotank|pixma|i-sensys|ngjyr|desktop|aksesor|"
                         r"lavatri|lavastovilj|enelar|en[eë]lar|dishwash|washing|tharese|thar[eë]se|elektroshtepiake", re.I)
        adresa = [u for u in adresa if rx2.search(u)]
    # jashtë: faqet informative (kushtet, politika, kontakti, blogu…)
    RX_FAQE_JO = re.compile(r"/(kusht|terms|privacy|politik|privat|kontakt|contact|rreth|about|faq|ndihm|help|"
                            r"dergesa|shipping|kthim|return|garanci|blog|lajm|news|karrier|career|punesim|"
                            r"cart|checkout|llogari|account|login|regjistro|register|wishlist|krahaso|compare)", re.I)
    adresa = [u for u in adresa if not RX_FAQE_JO.search(u)]
    adresa = list(dict.fromkeys(adresa))[:maksimumi]
    if not adresa:
        shkaku = ("; ".join(gabimet_e_hartes[:2]) if gabimet_e_hartes
                  else "sitemap-i u hap por s'kishte adresa produktesh")
        raise RuntimeError(f"s'u morën dot adresat — {shkaku}")

    def nje(u):
        try: h = merr(u, timeout=35)
        except Exception: return None
        d = _produkt_nga_ld(h) or _produkt_nga_meta(h)
        if not d: return None
        em, cm, cr, mon, stok, kodi, fo = d
        if not fo:
            fo = _foto(_meta_foto(h))
        if cm is None:
            cm, mon2 = _cmimi_nga_html(h)
            if cm is not None: mon = mon2
        if cm is None: return None          # pa çmim s'është produkt (faqe kategorie, lajm, etj.)
        if filtro and not IT_RX.search(em): return None
        if RX_KOZMETIKE.search(em): return None
        if re.match(r"\s*(kusht|terms|politik|privac|kontakt|rreth nesh|about|faq\b|ndihm|dërgesa|dergesa|"
                    r"kthim|garanci|blog|lajm)", em, re.I): return None
        return dict(dyqani=emri_dyqanit, id=f"{emri_dyqanit}:{u.rsplit('/', 1)[-1][:70] or u[-70:]}",
                    emri=em, kategoria="", cmimi=cm, cmimi_rregullt=cr, monedha=mon,
                    stok=True if stok is None else stok, sasia=None, kodi=kodi, link=u, foto=fo)
    dalja = []
    with cf.ThreadPoolExecutor(fije) as ex:
        for r in ex.map(nje, adresa):
            if r: dalja.append(r)
    if not dalja:
        raise RuntimeError(f"u hapën {len(adresa)} adresa, por asnjëra s'kishte produkt me çmim")
    return dalja


# ------------------------------------------------------------------ MerrJep (njoftime, jo dyqan)
MERRJEP_KERKIME = [
    "Printer", "Printera", "Toner", "Tonera", "Bojra-printeri", "Boje-printeri", "Kartuce",
    "Fotokopje", "Drum-printeri", "Printer-termik", "Printer-etiketash", "Skaner", "Plotter",
]
MERRJEP_SEKSIONE = [
    "/njoftime/elektronika/pjese-pajisje-per-kompjutere",
    "/njoftime/elektronika/ne-shitje",
    "/njoftime/biznes-pune/makina-inventare",
]
RX_MJ_LEJO = re.compile(r"printer|printera|fotokop|kopjues|toner|tonera|boj[eëra]|kartu[cç]|cartridge|\bdrum\b|"
                        r"skaner|scanner|plotter|ploter|laserjet|deskjet|officejet|ecotank|pixma|i-sensys|"
                        r"workcentre|phaser|imagerunner|e-?studio|aficio|taskalfa|ecosys|\bmfp\b|zebra|bixolon|rongta", re.I)
RX_MJ_JO = re.compile(r"iphone|samsung galaxy|\bps[45]\b|playstation|televizor|\btv\b|frigorifer|makin[aë] larëse|"
                      r"airpods|smartwatch|dron|biciklet|celular|tablet\b|lazer co2|laser co2", re.I)

def merrjep(maksimumi_faqeve=12):
    """Lexon njoftimet e MerrJep për printera/tonera. Çmimet janë të përdoruesve, jo dyqanesh."""
    baza, dalja, pare = "https://www.merrjep.al", [], set()
    for seksioni in MERRJEP_SEKSIONE:
        for fjala in MERRJEP_KERKIME:
            for faqja in range(1, maksimumi_faqeve + 1):
                u = f"{baza}{seksioni}/q-{fjala}" + (f"?page={faqja}" if faqja > 1 else "")
                try: h = merr(u, timeout=45)
                except Exception: break
                gjetur = 0
                for x in _ld_objektet(h):
                    t = x.get("@type")
                    t = t if isinstance(t, str) else (t[0] if isinstance(t, list) and t else "")
                    if str(t).lower() not in ("product", "offer", "listitem"): continue
                    it = x.get("item") if str(t).lower() == "listitem" else x
                    if not isinstance(it, dict): continue
                    it_t = it.get("@type")
                    it_t = it_t if isinstance(it_t, str) else (it_t[0] if isinstance(it_t, list) and it_t else "")
                    if str(it_t).lower() != "product": continue
                    em = html.unescape(str(it.get("name") or "")).strip()
                    if not em or not RX_MJ_LEJO.search(em) or RX_MJ_JO.search(em): continue
                    of = it.get("offers") or {}
                    if isinstance(of, list): of = of[0] if of else {}
                    cm = (of or {}).get("price")
                    mon = str((of or {}).get("priceCurrency") or "ALL").upper()
                    try: cm = round(float(cm)) if cm not in (None, "", 0, "0") else None
                    except Exception: cm = None
                    if cm is not None and cm <= 2: cm = None   # "1 lek/euro" = çmimi në inbox
                    lnk = str(it.get("url") or it.get("@id") or u)
                    fo = _foto(it.get("image"))
                    kid = f"MerrJep:{(lnk.rsplit('/', 1)[-1] or em)[:70]}"
                    if kid in pare: continue
                    pare.add(kid); gjetur += 1
                    dalja.append(dict(dyqani="MerrJep (njoftime)", id=kid, emri=em, kategoria=fjala.replace("-", " "),
                                      cmimi=cm, cmimi_rregullt=None, monedha=("EUR" if mon == "EUR" else "ALL"),
                                      stok=True, sasia=None, kodi="", link=lnk, foto=_foto(fo)))
                if gjetur == 0: break
                time.sleep(1)
    if not dalja: raise RuntimeError("MerrJep nuk ktheu asnjë njoftim")
    return dalja

def provo_radhazi(*lexuesit):
    """Provon disa lexues me radhë; kthen të parin që jep produkte."""
    def fn():
        arsyet = []
        for i, l in enumerate(lexuesit, 1):
            try:
                r = l()
                if r: return r
                arsyet.append(f"{i}: s'dha produkte")
            except Exception as e:
                arsyet.append(f"{i}: {type(e).__name__} {str(e)[:70]}")
        raise RuntimeError(" | ".join(arsyet) or "asnjë lexues")
    return fn



# ------------------------------------------------------------------ Lexues me shfletues (per faqet qe i vizatojne cmimet me JavaScript)
# Disa dyqane (Neptun, Big Market, Computer Shop…) nuk i dergojne produktet brenda faqes:
# serveri kthen faqe boshe dhe cmimet i vizaton shfletuesi. Keto lexohen vetem me shfletues te vertete.
# etiketa të ndërfaqes, jo produkte
RX_NDERFAQE = re.compile(r"\s*(filtro|filtra|kategori|n[eë]nkategori|[cç]mim|shiko|shih|t[eë] gjitha|produktet|"
                         r"porosit|bli tani|krahaso|oferta|promocion|zbritje|ndihm|kontakt|menu|kryefaqja|"
                         r"hyr|regjistro|shporta|teknologjia|elektroshtëpiake|elektroshtepiake|renditi|"
                         r"rendit sipas|faqja|me shum|lexo m|detaje|specifikime|p[eë]rshkrim)\b", re.I)
RX_NDERFAQE_BRENDA = re.compile(r"([cç]mim me ulje|shto n[eë] shport|add to cart|shiko t[eë] gjitha|"
                                r"filtro produktet|rendit sipas)", re.I)


# Gjërat e jashtme (reklama, analitika, harta, fonte) s'na duhen: na ngadalësojnë
# dhe një i vetëm që dështon e rrëzon ngarkimin e faqes.
RX_JASHTE = re.compile(r"googletagmanager|google-analytics|doubleclick|googlesyndication|facebook\.net|"
                       r"connect\.facebook|cdninstagram|hotjar|clarity\.ms|tiktok|criteo|taboola|"
                       r"fonts\.gstatic|fonts\.googleapis|openstreetmap|maps\.google|youtube\.com|"
                       r"\.woff2?$|\.ttf$|\.mp4$|\.webm$", re.I)


def _pastro_faqen(f):
    """Ndal gjërat e jashtme dhe figurat — na duhen vetëm emrat dhe çmimet."""
    def filtro(rruga):
        k = rruga.request
        if k.resource_type in ("image", "media", "font") or RX_JASHTE.search(k.url):
            try: return rruga.abort()
            except Exception: return
        try: rruga.continue_()
        except Exception: pass
    try: f.route("**/*", filtro)
    except Exception: pass

JS_LIDHJET = """
() => [...document.querySelectorAll('a[href]')].map(a => a.href)
"""


def kategorite_me_shfletues(baza, maksimumi=60):
    """Hap kryefaqen me shfletues dhe mbledh lidhjet e brendshme (kur sitemap-i s'ka kategori)."""
    from playwright.sync_api import sync_playwright
    strehe = urllib.parse.urlparse(baza).netloc.lower().replace("www.", "")
    out = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage",
                                     "--disable-http2", "--disable-quic"])
        f = b.new_page()
        _pastro_faqen(f)
        try:
            try:
                f.goto(baza.rstrip("/") + "/", wait_until="domcontentloaded", timeout=70000)
            except Exception:
                f.goto(baza.rstrip("/") + "/", wait_until="commit", timeout=70000)   # provë e dytë, më e butë
            f.wait_for_timeout(3000)
            for u in f.evaluate(JS_LIDHJET) or []:
                if strehe in urllib.parse.urlparse(u).netloc.lower() and not re.search(
                        r"\.(jpg|png|svg|css|js|pdf)$|/(cart|checkout|llogari|account|login|kontakt|blog)", u, re.I):
                    out.append(u.split("?")[0])
        finally:
            b.close()
    out = list(dict.fromkeys(out))
    if len(out) < 3:   # kryefaqja s'dha gjë — provo rrugët që ka çdo dyqan
        rr = baza.rstrip("/")
        out += [f"{rr}/{x}" for x in ("shop", "dyqani", "produkte", "products", "kategorite",
                                      "categories", "store", "catalog", "e-shop")]
    # para: lidhjet qe duken si kategori ose produkte; pas: faqet e tjera
    RX_MIRE = re.compile(r"/(category|categories|kategori|product-category|produkte|products|shop|dyqan|koleksion|"
                         r"collections)/|printer|toner|boj|kompjuter|laptop|elektroshtepiak|lavatri|ushqim|pije", re.I)
    mire = [u for u in out if RX_MIRE.search(u)]
    tjera = [u for u in out if u not in set(mire)]
    return (mire + tjera)[:maksimumi]


JS_NXJERR = r"""
() => {
  // shumë faqe shqiptare e shkruajnë monedhën vetëm "L" (p.sh. 2,790 L)
  const CM = /(\d[\d\s.,]{2,12})\s*(lek[eë]?|all|eur|€|l)\b|(?:lek[eë]?|all|eur|€)\s*(\d[\d\s.,]{1,12})/i;
  const out = [];
  // 1) te dhenat e strukturuara, nese i ka
  document.querySelectorAll('script[type="application/ld+json"]').forEach(s => {
    try {
      const rradhe = [JSON.parse(s.textContent)];
      while (rradhe.length) {
        const x = rradhe.pop();
        if (Array.isArray(x)) { rradhe.push(...x); continue; }
        if (!x || typeof x !== 'object') continue;
        if (Array.isArray(x['@graph'])) rradhe.push(...x['@graph']);
        if (Array.isArray(x.itemListElement)) rradhe.push(...x.itemListElement);
        if (x.item) rradhe.push(x.item);
        const t = Array.isArray(x['@type']) ? x['@type'][0] : x['@type'];
        if (String(t).toLowerCase() === 'product' && x.name) {
          let of = x.offers; if (Array.isArray(of)) of = of[0];
          var im = x.image; if (Array.isArray(im)) im = im[0];
          if (im && typeof im === 'object') im = im.url || im.contentUrl || '';
          out.push({emri: String(x.name), cmimi: of && (of.price || of.lowPrice) || null,
                    monedha: (of && of.priceCurrency) || 'ALL', link: x.url || location.href,
                    foto: im || '', nga: 'ld'});
        }
      }
    } catch (e) {}
  });
  if (out.length) return out;
  // 2) ndryshe: gjej elementet qe mbajne cmim dhe merr emrin nga kartela rreth tyre
  const pare = new Set();
  document.querySelectorAll('a, div, li, article').forEach(el => {
    if (el.children.length > 8) return;
    const tx = (el.innerText || '').trim();
    if (!tx || tx.length > 300) return;
    const m = tx.match(CM); if (!m) return;
    let kart = el, hapa = 0;
    while (kart && hapa < 4 && (kart.innerText || '').trim().length < 25) { kart = kart.parentElement; hapa++; }
    if (!kart) return;
    const rreshta = (kart.innerText || '').split('\n').map(x => x.trim()).filter(Boolean);
    const emri = rreshta.find(x => x.length > 8 && !CM.test(x) && !/^(shto|bli|porosit|shiko|detaje|add|buy)/i.test(x));
    if (!emri || pare.has(emri)) return;
    pare.add(emri);
    const a = kart.querySelector('a[href]') || (kart.closest ? kart.closest('a[href]') : null);
    const g = kart.querySelector('img');
    let fo = g ? (g.currentSrc || g.src || g.getAttribute('data-src') || '') : '';
    if (fo && fo.indexOf('data:') === 0) fo = '';
    out.push({emri: emri, cmimi: (m[1] || m[3] || '').trim(),
              monedha: /€|eur/i.test(m[0]) ? 'EUR' : 'ALL',
              link: a ? a.href : location.href, foto: fo, nga: 'dom'});
  });
  return out;
}
"""

def shfletues_i_plote(emri_dyqanit, baza, maksimumi=60, filtro=False):
    """Zbulon kategoritë nga kryefaqja me shfletues, pastaj i lexon."""
    kat = kategorite_me_shfletues(baza, maksimumi=maksimumi)
    return me_shfletues(emri_dyqanit, baza, adresat=kat, pret=3500, filtro=filtro)


def me_shfletues(emri_dyqanit, baza, adresat=None, maksimumi=1200, pret=2500, filtro=False):
    """Hap faqet me shfletues, pret sa vizatohen çmimet, pastaj i lexon."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError("playwright s'është i instaluar (nevojitet vetëm për faqet me JavaScript)")

    def pastro_cmimin(v):
        if v in (None, ""): return None
        v = str(v).replace("\u00a0", "").replace(" ", "").strip()
        if "," in v and "." in v:
            v = v.replace(".", "").replace(",", ".") if v.rfind(",") > v.rfind(".") else v.replace(",", "")
        elif "," in v: v = v.replace(",", "." if len(v.split(",")[-1]) == 2 else "")
        elif v.count(".") == 1 and len(v.split(".")[-1]) == 3: v = v.replace(".", "")
        try: c = round(float(v))
        except Exception: return None
        return c if c >= 20 else None

    # adresat: ato te dhena, ose kategorite nga sitemap-i
    if not adresat:
        adresat = []
        for harta in (baza.rstrip("/") + "/sitemap.xml", baza.rstrip("/") + "/sitemap_index.xml"):
            try: h = merr(harta, timeout=40)
            except Exception: continue
            for u in RX_URL.findall(h):
                u = html.unescape(u)
                if u.endswith(".xml"):
                    try: h2 = merr(u, timeout=40)
                    except Exception: continue
                    adresat += [html.unescape(x) for x in RX_URL.findall(h2)]
                else: adresat.append(u)
            if adresat: break
        adresat = [u for u in dict.fromkeys(adresat) if not re.search(
            r"/(kusht|terms|privac|politik|kontakt|contact|rreth|about|faq|blog|lajm|news|cart|checkout|llogari|account)", u, re.I)]
        adresat = adresat[:maksimumi]
    if not adresat: raise RuntimeError("s'u gjetën adresa për të hapur me shfletues")

    dalja, pare = [], set()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage",
                                     "--disable-http2", "--disable-quic"])
        faqja = b.new_page(viewport={"width": 1400, "height": 1000})
        _pastro_faqen(faqja)
        faqja.set_default_timeout(60000)
        for u in adresat:
            try:
                try:
                    faqja.goto(u, wait_until="domcontentloaded", timeout=60000)
                except Exception:
                    faqja.goto(u, wait_until="commit", timeout=60000)
                faqja.wait_for_timeout(pret)
                faqja.mouse.wheel(0, 4000); faqja.wait_for_timeout(700)   # ngarkim gjatë rrëshqitjes
                faqja.mouse.wheel(0, 6000); faqja.wait_for_timeout(700)
                gjetur = faqja.evaluate(JS_NXJERR)
            except Exception as e:
                print("  ", emri_dyqanit, u[-50:], type(e).__name__); continue
            for x in gjetur or []:
                em = re.sub(r"\s+", " ", str(x.get("emri") or "")).strip()
                if len(em) < 6 or len(em.split()) < 2: continue
                if RX_NDERFAQE.match(em) or RX_NDERFAQE_BRENDA.search(em): continue
                if filtro and not IT_RX.search(em): continue
                if RX_KOZMETIKE.search(em): continue
                cm = pastro_cmimin(x.get("cmimi"))
                if cm is None: continue
                kid = f"{emri_dyqanit}:{em[:70]}"
                if kid in pare: continue
                pare.add(kid)
                dalja.append(dict(dyqani=emri_dyqanit, id=kid, emri=em, kategoria="", cmimi=cm,
                                  cmimi_rregullt=None, monedha=("EUR" if str(x.get("monedha")).upper() == "EUR" else "ALL"),
                                  stok=True, sasia=None, kodi="", link=str(x.get("link") or u),
                                  foto=_foto(x.get("foto"))))
        b.close()
    if not dalja: raise RuntimeError("shfletuesi nuk gjeti asnjë produkt me çmim")
    return dalja

def lexo(path, default):
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception: return default


def shkruaj(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def lek(x):
    return f"{x:,.0f} L".replace(",", ".")


def telegram(tekst):
    tok, chat = os.environ.get("TG_TOKEN", ""), os.environ.get("TG_CHAT", "")
    if not tok:
        print(tekst); return
    pjese, c = [], ""
    for r in tekst.split("\n"):
        if len(c) + len(r) > 3800: pjese.append(c); c = ""
        c += r + "\n"
    pjese.append(c)
    for p in pjese:
        body = urllib.parse.urlencode({"chat_id": chat, "text": p, "disable_web_page_preview": "true"}).encode()
        try: urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=body), timeout=30)
        except Exception as e: print("Telegram:", e)
        time.sleep(1)



def faqja_kompakte(te_reja, hist, tani, dyqane_ok, gabime):
    """Skedar i vogël për faqen: vetëm çfarë i duhet faqes, në formë tabele."""
    ak = [p for p in te_reja.values() if p.get("mungon", 0) < (12 if p["dyqani"] in KERKIM else 2) and p.get("cmimi")]
    dy = sorted({p["dyqani"] for p in ak}); ll = sorted({p["lloji"] for p in ak})
    di, li = {d: i for i, d in enumerate(dy)}, {l: i for i, l in enumerate(ll)}
    hosti = {}
    for p in ak:
        lk = p.get("link") or ""
        if lk.count("/") >= 3: hosti.setdefault(p["dyqani"], "/".join(lk.split("/")[:3]))
    hh = [hosti.get(d, "") for d in dy]
    def lidhja(p):
        lk = p.get("link") or ""; h = hosti.get(p["dyqani"], "")
        return lk[len(h):] if h and lk.startswith(h) else lk
    rr = [[di[p["dyqani"]], li[p["lloji"]], p["emri"], p["cmimi"], p.get("cmimi_rregullt") or 0, 2 if p.get("stok") is None else (1 if p.get("stok") else 0),
           p.get("sasia") if p.get("sasia") is not None else -1, lidhja(p), p.get("modeli") or "",
           p.get("foto") or ""] for p in ak]
    # Ndahet në dy skedarë me të njëjtin fjalor (d/l/h), që faqja të ngarkojë vetëm atë që i duhet
    teknologji = [r for r, p in zip(rr, ak) if grupi(p["lloji"]) == "teknologji"]
    ushqime = [r for r, p in zip(rr, ak) if grupi(p["lloji"]) == "ushqime"]
    baza_fjalorit = {"t": tani, "d": dy, "h": hh, "l": ll, "g": gabime}
    shkruaj(os.path.join(DOCS, "p.json"), dict(baza_fjalorit, p=teknologji, nr_ushqime=len(ushqime)))
    shkruaj(os.path.join(DOCS, "p-ushqime.json"), dict(baza_fjalorit, p=ushqime))
    print(f"faqja: {len(teknologji)} teknologji + {len(ushqime)} ushqime")
    nn = [[n["koha"], n["lloji"], n["dyqani"], n["emri"], n.get("tipi", ""), n.get("link", ""), n.get("cmimi") or n.get("ne") or 0, n.get("nga") or 0]
          for n in hist[:2000]]
    shkruaj(os.path.join(DOCS, "n.json"), nn)


KERKIM = {"GjirafaMall", "Gjirafa50", "Globe", "Blingu"}  # dyqane që lexohen me kërkim, jo të plota
# Burime që rrotullohen: i lexojmë vetëm faqet e para, ndaj një njoftim që del
# jashtë tyre duket "i hequr" pa qenë. Para se ta themi, hapet vetë njoftimi.
VERIFIKO = {"MerrJep (njoftime)"}
MAX_VERIFIKIME = 60  # sa njoftime kontrollohen në një lexim (të tjerat presin radhën)

def vertet_hequr(lidhja):
    """E quan një njoftim të hequr vetëm nëse faqja e tij nuk hapet më."""
    if not lidhja or not str(lidhja).startswith("http"): return True
    for _ in range(2):
        try: h = merr(lidhja, timeout=30)
        except Exception as e:
            if any(k in str(e) for k in ("404", "410", "Gone", "Not Found")): return True
            time.sleep(2); continue
        t = re.sub(r"<[^>]+>", " ", h).lower()
        return any(x in t for x in ("njoftimi nuk u gjet", "nuk u gjet", "nuk ekziston", "u fshi",
                                    "not found", "skaduar", "nuk është aktiv", "nuk eshte aktiv"))
    return False  # s'u mor dot përgjigje — nuk e quajmë të hequr

def main():
    tani = datetime.now(TIRANE).strftime("%Y-%m-%d %H:%M")
    vjeter = {p["id"]: p for p in lexo(F_PROD, {}).get("produktet", [])}
    hist = lexo(F_HIST, [])
    VERSIONI = 2  # 2 = ndjek çdo produkt, jo vetëm printera
    v_vjeter = lexo(F_PROD, {}).get("versioni", 1)
    zgjerim = bool(vjeter) and v_vjeter < VERSIONI
    hera_pare = not vjeter

    # Neptun dhe Office Solution nuk lejojnë lidhje nga serverat e GitHub-it (404/403), ndaj nuk janë aktive.
    burimet = [(e, (lambda e=e, b=b: woo(e, b))) for e, b in WOO] + [
        # --- dyqane të reja (dhjetor 2026) ---
        ("iBuy", lambda: woo("iBuy", "https://ibuy.al")),
        ("Conad", lambda: woo("Conad", "https://conad.al")),
        ("Bestseller", lambda: shopify("Bestseller", "https://bestseller.al")),
        ("Aza Electronics", lambda: gjenerik("Aza Electronics", "https://www.azaelectronics.com",
                                             maksimumi=8000, filtro=False)),
        ("Shop Mania", lambda: gjenerik("Shop Mania", "https://shopmania.al",
                                        maksimumi=8000, filtro=False)),
        ("Maxi", lambda: gjenerik("Maxi", "https://maxi.al", maksimumi=6000, filtro=False)),
        ("Dyqan Mix", provo_radhazi(lambda: woo("Dyqan Mix", "https://dyqanmix.com"),
                                    lambda: gjenerik("Dyqan Mix", "https://dyqanmix.com",
                                                     maksimumi=6000, filtro=False))),
        ("Eco Market", lambda: gjenerik("Eco Market", "https://ecomarket.al",
                                        maksimumi=6000, filtro=False)),
        ("Big Market Online", lambda: gjenerik("Big Market Online", "https://bigmarket.al",
                                               maksimumi=6000, filtro=False)),
        ("Globe", bashko(globe, lambda: gjenerik("Globe", "https://globe.al", maksimumi=15000, filtro=False))), ("GjirafaMall", gjirafamall), ("Toner & Toner", tonerandtoner),
        ("Gjirafa50", gjirafa50), ("Planet Computers", planet),
        ("Digital Albania", lambda: shopify("Digital Albania", "https://digialbania.com")),
        ("Blingu", lambda: shopify("Blingu", "https://blingu.al", filtro=True)),
        ("Foleja", foleja),
        # Shopify
        ("B2B Kancelari", provo_radhazi(lambda: shopify("B2B Kancelari", "https://b2bkancelari.com", filtro=True),
                                        lambda: woo("B2B Kancelari", "https://b2bkancelari.com"),
                                        lambda: gjenerik("B2B Kancelari", "https://b2bkancelari.com", maksimumi=6000),
                                       lambda: shfletues_i_plote("B2B Kancelari", "https://b2bkancelari.com", filtro=True))),
        # Ozone: platforma s'u verifikua dot nga këtu — provohen WooCommerce, Shopify dhe universali
        ("Ozone", provo_radhazi(lambda: woo("Ozone", "https://ozone.al"),
                                lambda: shopify("Ozone", "https://ozone.al", filtro=True),
                                lambda: gjenerik("Ozone", "https://ozone.al", maksimumi=6000),
                                lambda: gjenerik("Ozone", "https://www.ozone.al", maksimumi=6000))),
        ("XitoShop", provo_radhazi(lambda: shopify("XitoShop", "https://xitoshop.com", filtro=True),
                                   lambda: gjenerik("XitoShop", "https://xitoshop.com", maksimumi=6000))),
        ("Aksesore.al", provo_radhazi(lambda: woo("Aksesore.al", "https://aksesore.al"),
                                      lambda: shopify("Aksesore.al", "https://aksesore.al", filtro=True),
                                      lambda: gjenerik("Aksesore.al", "https://aksesore.al", maksimumi=6000))),
        ("Fredi Computers", provo_radhazi(lambda: woo("Fredi Computers", "https://fredicomputers.al"),
                                          lambda: gjenerik("Fredi Computers", "https://fredicomputers.al", maksimumi=300))),
        ("ShitBlej", provo_radhazi(lambda: woo("ShitBlej", "https://shitblej.al"),
                                   lambda: gjenerik("ShitBlej", "https://shitblej.al", maksimumi=6000),
                                  lambda: shfletues_i_plote("ShitBlej", "https://shitblej.al"))),
        ("Albi Computers", lambda: shopify("Albi Computers", "https://albicomputers.al", filtro=True)),
        # Lexuesi universal (sitemap + JSON-LD) — punon me çdo platformë
        ("Pazaro", provo_radhazi(lambda: woo("Pazaro", "https://pazaro.al"),
                                 lambda: gjenerik("Pazaro", "https://pazaro.al", maksimumi=6000),
                                 lambda: shfletues_i_plote("Pazaro", "https://pazaro.al"))),
        ("Aladini", provo_radhazi(lambda: gjenerik("Aladini", "https://aladini.al", maksimumi=6000),
                                  lambda: shfletues_i_plote("Aladini", "https://aladini.al"))),
        # U hoqën: karma.al (faqe e parkuar "Account ready"), teknologji.al (faqe lajmesh),
        # computershopalbania.com dhe europrinty.net (produktet ngarkohen me JavaScript)
        ("Tana", provo_radhazi(lambda: gjenerik("Tana", "https://www.tana.al", maksimumi=6000),
                               lambda: shfletues_i_plote("Tana", "https://www.tana.al"))),
        ("SuperMart", provo_radhazi(lambda: gjenerik("SuperMart", "https://supermart.al", maksimumi=6000),
                                    lambda: shfletues_i_plote("SuperMart", "https://supermart.al"))),
        ("Alba Toner", provo_radhazi(lambda: gjenerik("Alba Toner", "https://albatoner.al", maksimumi=6000),
                                     lambda: shfletues_i_plote("Alba Toner", "https://albatoner.al"))),
        ("Office Solution", provo_radhazi(officesolution, lambda: gjenerik("Office Solution", "https://officesolution.al", maksimumi=6000),
                                         lambda: shfletues_i_plote("Office Solution", "https://officesolution.al"))),
        ("Neptun", provo_radhazi(neptun, lambda: gjenerik("Neptun", "https://www.neptun.al", maksimumi=6000),
                                 lambda: shfletues_i_plote("Neptun", "https://neptun.al", maksimumi=50))),
        ("Infosoft Office", provo_radhazi(infosoft, lambda: gjenerik("Infosoft Office", "https://shop.infosoftoffice.al", maksimumi=6000),
                                         lambda: shfletues_i_plote("Infosoft Office", "https://shop.infosoftoffice.al"))),
        ("Universal", provo_radhazi(lambda: gjenerik("Universal", "https://universal.al", maksimumi=500),
                                    lambda: shfletues_i_plote("Universal", "https://universal.al"))),
        ("Megatek", provo_radhazi(lambda: gjenerik("Megatek", "https://www.megateksa.com/sq", maksimumi=6000),
                                  lambda: gjenerik("Megatek", "https://megateksa.com/sq", maksimumi=6000),
                                  lambda: gjenerik("Megatek", "https://megatek.al", maksimumi=6000),
                                  lambda: shfletues_i_plote("Megatek", "https://www.megateksa.com/sq"))),
        ("Printing Opportunity", provo_radhazi(lambda: gjenerik("Printing Opportunity", "https://www.printingopportunity.al", maksimumi=400),
                                               lambda: shfletues_i_plote("Printing Opportunity", "https://www.printingopportunity.al"))),
        ("Dyqan Taxi", provo_radhazi(lambda: gjenerik("Dyqan Taxi", "https://dyqan.taxi", maksimumi=6000),
                                     lambda: shfletues_i_plote("Dyqan Taxi", "https://dyqan.taxi", filtro=True))),
        # ---------------- USHQIME: supermarketet (çdo produkt, pa filtër teknologjie)
        ("Spar", provo_radhazi(lambda: woo("Spar", "https://shop.spar.al"),
                               lambda: gjenerik("Spar", "https://shop.spar.al", maksimumi=4000, fije=20, filtro=False))),
        ("Eco Market", provo_radhazi(lambda: woo("Eco Market", "https://ecomarket.al"),
                                     lambda: woo("Eco Market", "https://bli.ecomarket.al"),
                                     lambda: gjenerik("Eco Market", "https://ecomarket.al", maksimumi=4000, fije=20, filtro=False),
                                    lambda: shfletues_i_plote("Eco Market", "https://ecomarket.al"))),
        ("Xhangolli", provo_radhazi(lambda: woo("Xhangolli", "https://xhangolli.al"),
                                    lambda: gjenerik("Xhangolli", "https://xhangolli.al", maksimumi=3000, fije=20, filtro=False),
                                   lambda: shfletues_i_plote("Xhangolli", "https://xhangolli.al"))),
        ("Extra Market", provo_radhazi(lambda: woo("Extra Market", "https://extramarket.al"),
                                       lambda: gjenerik("Extra Market", "https://extramarket.al", maksimumi=3000, fije=20, filtro=False),
                                      lambda: shfletues_i_plote("Extra Market", "https://extramarket.al"))),
        ("Marketiim", provo_radhazi(lambda: woo("Marketiim", "https://marketiim.net"),
                                    lambda: shopify("Marketiim", "https://marketiim.net"),
                                    lambda: gjenerik("Marketiim", "https://marketiim.net", maksimumi=2000, fije=20, filtro=False),
                                   lambda: shfletues_i_plote("Marketiim", "https://marketiim.net"))),
        # ---------------- Faqe që i vizatojnë çmimet me JavaScript (lexohen me shfletues)
        ("Gjergji Kompjuter", provo_radhazi(lambda: woo("Gjergji Kompjuter", "https://gjergji-kompjuter.com"),
                                            lambda: gjenerik("Gjergji Kompjuter", "https://gjergji-kompjuter.com", maksimumi=6000),
                                            lambda: shfletues_i_plote("Gjergji Kompjuter", "https://gjergji-kompjuter.com", filtro=True))),
        ("ITD", provo_radhazi(lambda: gjenerik("ITD", "https://itd-al.com", maksimumi=500),
                              lambda: shfletues_i_plote("ITD", "https://itd-al.com", filtro=True))),
        ("Atom Computers", provo_radhazi(lambda: woo("Atom Computers", "https://atom.al"),
                                         lambda: gjenerik("Atom Computers", "https://atom.al", maksimumi=6000),
                                         lambda: shfletues_i_plote("Atom Computers", "https://atom.al", filtro=True))),
        ("Andromeda", provo_radhazi(lambda: woo("Andromeda", "https://andromeda.al"),
                                    lambda: shopify("Andromeda", "https://andromeda.al", filtro=True),
                                    lambda: gjenerik("Andromeda", "https://andromeda.al", maksimumi=6000),
                                    lambda: shfletues_i_plote("Andromeda", "https://andromeda.al", filtro=True))),
        ("Computer Shop Albania", lambda: shfletues_i_plote("Computer Shop Albania", "https://computershopalbania.com", filtro=True)),
        ("Europrinty", lambda: shfletues_i_plote("Europrinty", "https://europrinty.net")),
        ("Big Market", lambda: shfletues_i_plote("Big Market", "https://bigmarket.al")),
        ("Conad", provo_radhazi(lambda: woo("Conad", "https://conadalbania.al"),
                                lambda: shfletues_i_plote("Conad", "https://conadalbania.al"))),
        # Njoftime (jo dyqan) — çmime nga përdoruesit
        ("MerrJep (njoftime)", merrjep)]
    # Universal dhe Infosoft Office nuk lejojnë lidhje nga serverat e GitHub-it (403 / s'përgjigjen).
    te_reja, dyqane_ok, gabime = {}, set(), []
    import concurrent.futures as cf
    def lexo_dyqanin(e_fn):
        emri, fn = e_fn
        try:
            lista = fn()
            if not lista: raise RuntimeError("faqja nuk ktheu asnjë produkt")
            return emri, lista, None
        except Exception as e:
            return emri, None, e
    with cf.ThreadPoolExecutor(12) as ex:  # çdo dyqan lexohet më vete, njëkohësisht
        for emri, lista, e in ex.map(lexo_dyqanin, burimet):
            if e is not None:
                gabime.append(f"{emri}: {e}"); print("GABIM", emri, e); continue
            for p in lista:
                if p.get("monedha") == "EUR":  # p.sh. iStore: kthehet në lekë me kursin e përafërt
                    p["cmimi"] = round((p["cmimi"] or 0) * EUR_LEK) or None
                    p["cmimi_rregullt"] = round(p["cmimi_rregullt"] * EUR_LEK) if p.get("cmimi_rregullt") else None
                    p["monedha"] = "ALL (nga €)"
                if p.get("cmimi") is not None and p["cmimi"] < 100: p["cmimi"] = None  # çmim 0 / i pavërtetë
                p["lloji"] = lloji(p["emri"], p["kategoria"])
                p["marka"] = marka(p["emri"])
                p["modeli"] = modeli(p["emri"])
                te_reja[p["id"]] = p
            dyqane_ok.add(emri)
            print(f"{emri}: {len(lista)} produkte")

    dyqane_vjeter = {p["dyqani"] for p in vjeter.values()}
    dyqane_te_reja = sorted(d for d in dyqane_ok if d not in dyqane_vjeter) if not hera_pare else []
    ndryshime = []
    def ngjarje(lloj, p, **kw):
        ndryshime.append(dict(koha=tani, lloji=lloj, dyqani=p["dyqani"], id=p["id"], emri=p["emri"],
                              tipi=p.get("lloji", ""), link=p.get("link", ""), **kw))

    for pid, p in te_reja.items():
        v = vjeter.get(pid)
        p["pare_heren_e_pare"] = (v or {}).get("pare_heren_e_pare") or tani
        p["mungon"] = 0
        if not v:
            if not hera_pare and not zgjerim and p["dyqani"] not in dyqane_te_reja and p["dyqani"] not in KERKIM: ngjarje("I RI", p, cmimi=p["cmimi"])
            continue
        if v.get("cmimi") and p["cmimi"] and v["cmimi"] != p["cmimi"]:
            ngjarje("ÇMIMI", p, nga=v["cmimi"], ne=p["cmimi"], ndryshimi=round((p["cmimi"] - v["cmimi"]) / v["cmimi"] * 100, 1))
        if v.get("stok") is not None and p["stok"] is not None and v.get("stok") != p["stok"]:
            ngjarje("NË STOK" if p["stok"] else "MBAROI", p, cmimi=p["cmimi"])
    # të hequrit: vetëm nga dyqanet që u lexuan mirë, dhe pasi mungojnë 2 herë radhazi.
    # Te dyqanet që i lexojmë me kërkim (Gjirafa, Globe, Blingu) kërkimi s'i kap gjithmonë të gjitha,
    # ndaj atje s'njoftojmë "u hoq" dhe i mbajmë produktet 5 ditë.
    aktive = {e for e, _ in burimet}
    verifikuar = [0]
    for pid, v in vjeter.items():
        if v["dyqani"] not in aktive: continue  # dyqan i hequr nga lista
        if pid in te_reja or v["dyqani"] not in dyqane_ok:
            if pid not in te_reja: te_reja[pid] = v
            continue
        v = dict(v); v["mungon"] = v.get("mungon", 0) + 1
        kerkim = v["dyqani"] in KERKIM
        verifiko = v["dyqani"] in VERIFIKO
        if v["mungon"] == 2 and v.get("lloji") != "Tjetër" and not zgjerim and not kerkim:
            if verifiko and verifikuar[0] < MAX_VERIFIKIME:
                verifikuar[0] += 1
                if vertet_hequr(v.get("link")): ngjarje("U HOQ", v, cmimi=v.get("cmimi"))
                else: v["mungon"] = 0   # ra jashtë faqeve të lexuara, nuk u hoq
            elif not verifiko:
                ngjarje("U HOQ", v, cmimi=v.get("cmimi"))
        if v["mungon"] < (30 if (kerkim or verifiko) else 6):
            te_reja[pid] = v

    hist = (ndryshime + hist)[:5000]
    shkruaj(F_PROD, {"versioni": VERSIONI, "rifreskuar": tani, "dyqanet": sorted(dyqane_ok), "gabime": gabime,
                     "produktet": sorted(te_reja.values(), key=lambda p: (p["dyqani"], p["emri"]))})
    shkruaj(F_HIST, hist)
    faqja_kompakte(te_reja, hist, tani, dyqane_ok, gabime)

    # ---- Telegram
    faqja = os.environ.get("FAQJA", "")
    if hera_pare:
        nr = {}
        for p in te_reja.values():
            if p["lloji"] != "Tjetër": nr[p["dyqani"]] = nr.get(p["dyqani"], 0) + 1
        telegram("👁️ Vëzhguesi i dyqaneve u ndez.\n\n" + "\n".join(f"• {d}: {n} printera/tonera" for d, n in sorted(nr.items()))
                 + "\n\nNga tani të vjen këtu çdo ndryshim: çmim, model i ri, model i hequr, stok."
                 + (f"\n\nFaqja me të gjitha: {faqja}" if faqja else ""))
        return
    if zgjerim:
        nr = {}
        for p in te_reja.values(): nr[p["lloji"]] = nr.get(p["lloji"], 0) + 1
        telegram(f"📦 Vëzhguesi tani ndjek ÇDO produkt te {len(dyqane_ok)} dyqane: {sum(nr.values())} produkte.\n\n"
                 + "\n".join(f"• {k}: {v}" for k, v in sorted(nr.items(), key=lambda x: -x[1]))
                 + "\n\nNë Telegram vijnë ndryshimet e printerave dhe bojërave; gjithçka tjetër e sheh te faqja, te 'Ndryshimet'."
                 + (f"\n\n{faqja}" if faqja else ""))
        return
    if dyqane_te_reja:
        nr = {d: sum(1 for p in te_reja.values() if p["dyqani"] == d) for d in dyqane_te_reja}
        telegram("➕ U shtuan dyqane të reja te vëzhguesi:\n" + "\n".join(f"• {d}: {n} produkte" for d, n in nr.items())
                 + (f"\n\n{faqja}" if faqja else ""))
    rel = [n for n in ndryshime if n["tipi"] in ("Printer", "Toner/Bojë", "Skaner")]
    te_tjera = len(ndryshime) - len(rel)
    if not rel and te_tjera < 1: return
    ikona = {"ÇMIMI": "💰", "I RI": "🆕", "U HOQ": "❌", "MBAROI": "🔴", "NË STOK": "🟢"}
    seksione = {}
    for n in rel:
        if n["lloji"] == "ÇMIMI":
            shig = "⬇️" if n["ndryshimi"] < 0 else "⬆️"
            r = f"{shig} {n['emri']}\n     {lek(n['nga'])} → {lek(n['ne'])} ({n['ndryshimi']:+.1f}%)".replace("+0.", "+0,").replace("-0.", "-0,") if abs(n['ndryshimi']) < 1 else f"{shig} {n['emri']}\n     {lek(n['nga'])} → {lek(n['ne'])} ({n['ndryshimi']:+.0f}%)"
        else:
            r = f"• {n['emri']}" + (f" — {lek(n['cmimi'])}" if n.get("cmimi") else "")
        seksione.setdefault(n["dyqani"], []).append(f"{ikona[n['lloji']]} {r}" if n["lloji"] != "ÇMIMI" else r)
    msg = f"👁️ NDRYSHIME TE DYQANET – {tani}\n"
    for d, rr in seksione.items():
        msg += f"\n━━━━━━━━━━━━\n🏪 {d}\n\n" + "\n\n".join(rr[:40]) + (f"\n… edhe {len(rr)-40} të tjera" if len(rr) > 40 else "") + "\n"
    if te_tjera: msg += f"\n➕ Edhe {te_tjera} ndryshime te produktet e tjera (laptopë, monitorë, aksesorë…) — shiko faqen, te 'Ndryshimet'.\n"
    if faqja: msg += f"\n📊 Të gjitha: {faqja}"
    telegram(msg)


if __name__ == "__main__":
    main()
