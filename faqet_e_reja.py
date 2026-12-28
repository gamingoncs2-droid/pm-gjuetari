#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ndërtuesi i faqeve të reja — teknoservis.al

Ndërton faqe për kërkimet që njerëzit bëjnë e ne s'i mbulojmë, duke klonuar
strukturën e një faqeje ekzistuese dhe duke vënë përmbajtje të vërtetë.

Para se të ngarkojë, mat sa i ngjan secila faqe atyre që kemi. Nëse ngjan
shumë, nuk e nxjerr fare — faqe të holla e të ngjashme e ulin sajtin, nuk e
ngjitin. Këtë mësim e pagoi projekti një herë: 34 faqe modelesh u fshinë.
"""

from __future__ import annotations

import difflib
import html as html_lib
import os
import re
import sys

RRENJA = "faqja"
SHABLLONI = "faqja/servis-fotokopje-tirane/index.html"
KUFIRI_NGJASHMERISE = 0.62      # mbi kaq, faqja nuk del


# ─────────────────────────── përmbajtja ──────────────────────────────

def seksioni(titulli: str, paragrafet: list[str]) -> str:
    trup = "".join(
        f'<p class="mt-4 text-[16.5px] leading-[1.75] text-[var(--txt-2)]">{p}</p>'
        for p in paragrafet
    )
    return (
        '<section class="defer-paint wrap py-12 md:py-16">'
        f'<h2 class="text-[clamp(1.5rem,3vw,2.1rem)] font-bold" data-rv>{titulli}</h2>'
        f"{trup}</section>"
    )


def lista(titulli: str, hyrje: str, pikat: list[str]) -> str:
    rreshta = "".join(
        f'<li class="flex gap-3 py-2.5"><span class="mt-2 h-1.5 w-1.5 shrink-0 '
        f'rounded-full bg-brand-500"></span>'
        f'<span class="text-[16px] leading-[1.7] text-[var(--txt-2)]">{p}</span></li>'
        for p in pikat
    )
    return (
        '<section class="defer-paint wrap py-12 md:py-16">'
        f'<h2 class="text-[clamp(1.5rem,3vw,2.1rem)] font-bold" data-rv>{titulli}</h2>'
        f'<p class="mt-4 text-[16.5px] leading-[1.75] text-[var(--txt-2)]">{hyrje}</p>'
        f'<ul class="mt-5 max-w-[62ch]">{rreshta}</ul></section>'
    )


FAQET = [
    {
        "slug": "fotokopje-e-noterizuar-tirane",
        "titulli": "Fotokopje për noterizim në Tiranë",
        "h1": "Fotokopje për noterizim",
        "pershkrimi": (
            "Fotokopje të pastra e të lexueshme për dokumente që do t'i çoni te noteri, "
            "në Tiranë. Rruga 5 Maji, Zogu i Zi. E hënë – E shtunë, 08:30 – 20:30."
        ),
        "hyrje": (
            "Noteri vulos kopjen vetëm nëse ajo është e pastër dhe lexohet e gjitha — "
            "vula, firma, numrat dhe çdo shkronjë e vogël. Këtu i bëjmë kopjet në "
            "atë cilësi, që të mos ju kthejë mbrapsht."
        ),
        "trupi": [
            seksioni("Noterizimin e bën noteri, kopjen e bëjmë ne", [
                "Të jemi të qartë që në fillim: vulën e noterizimit e vë vetëm noteri. "
                "Ne nuk noterizojmë dhe askush tjetër përveç noterit nuk e bën dot këtë.",
                "Ajo që bëjmë ne është pjesa që shpesh e prish punën: kopja. Noteri e krahason "
                "kopjen me origjinalin dhe e kthen mbrapsht nëse diçka del e zbehtë, e prerë "
                "në cep, me hije nga skaneri ose me vula që nuk dallohen. Kopjet tona dalin "
                "në atë cilësi që noteri nuk ka çfarë t'i thotë.",
            ]),
            lista(
                "Merrni me vete origjinalin",
                "Noteri duhet ta shohë origjinalin me sy për ta krahasuar me kopjen. "
                "Pa të, nuk vulos. Këto janë dokumentet që na vijnë më shpesh:",
                [
                    "Diplomë dhe listë notash — shpesh me vula të thata që duan kujdes",
                    "Kartë identiteti dhe pasaportë",
                    "Certifikatë pronësie, kontratë shitblerjeje, hartë treguese",
                    "Çertifikatë familjare dhe lindjeje",
                    "Leje drejtimi dhe dokumente mjeti",
                    "Dokumente shoqërie — ekstrakt QKB, statut, vendim",
                ],
            ),
            seksioni("Çfarë e prish një kopje", [
                "Vulat e thata dhe ato me ngjyrë të hapur janë problemi më i shpeshtë. "
                "Në një makinë të parregulluar ato humbasin fare dhe kopja del sikur dokumenti "
                "nuk ka vulë. Ne i nxjerrim duke e ngritur kontrastin aq sa duhet, pa e nxirë "
                "pjesën tjetër.",
                "Problemi i dytë është dokumenti i palosur ose i vjetër: në skaner lë hije "
                "të zeza përgjatë palosjes. Për këto e bëjmë kopjen me kapak të shtypur dhe, "
                "kur duhet, faqe për faqe.",
                "I treti është përmasa. Dokumentet e vjetra shpesh nuk janë A4 të saktë. "
                "Nëse zvogëlohen pa u menduar, teksti i vogël nuk lexohet më.",
            ]),
            seksioni("Edhe në PDF, nëse ju duhet", [
                "Shumë institucione sot e duan dokumentin edhe si skedar. Jua japim të skanuar "
                "në PDF, faqe për faqe ose të gjitha në një skedar të vetëm, dhe ua dërgojmë "
                "me WhatsApp ose email ndërsa jeni ende këtu.",
            ]),
        ],
    },
    {
        "slug": "fotokopje-karte-identiteti-tirane",
        "titulli": "Fotokopje e kartës së identitetit në Tiranë",
        "h1": "Fotokopje e kartës së identitetit",
        "pershkrimi": (
            "Të dy anët e kartës së identitetit në një faqe A4, të qarta dhe në përmasë "
            "të saktë. Rruga 5 Maji, Zogu i Zi, Tiranë."
        ),
        "hyrje": (
            "Kërkesa është gjithmonë e njëjta: të dy anët, në një faqe, që të lexohet çdo "
            "shifër. Duket punë e vogël derisa ta kthejnë mbrapsht."
        ),
        "trupi": [
            seksioni("Të dy anët në një faqe", [
                "Zyrat e kërkojnë kartën me të dy anët, sepse pjesa e pasme mban numrin "
                "personal, datën e lëshimit dhe atë të skadencës. Një kopje vetëm e anës së "
                "parë kthehet mbrapsht pothuajse gjithmonë.",
                "I vendosim të dyja anët në të njëjtën faqe A4, pa i zvogëluar. Kjo ka rëndësi: "
                "shumë makina e ulin automatikisht përmasën kur vendosen dy objekte, dhe atëherë "
                "shifrat e vogla të numrit personal nuk dallohen më.",
            ]),
            lista(
                "Bardhezi apo me ngjyra",
                "Varet nga ku e çoni. Pyesni para se të vini, ose merrni të dyja:",
                [
                    "Bardhezi — e pranojnë shumica e zyrave dhe bankave",
                    "Me ngjyra — e duan kur dokumenti shërben si identifikim vizual",
                    "Të dyja — kur s'jeni i sigurt, kushton pak dhe ju kursen një rrugë",
                ],
            ),
            seksioni("Edhe pasaporta dhe lejet", [
                "E njëjta punë vlen për pasaportën, lejen e drejtimit dhe lejen e qëndrimit. "
                "Për pasaportën kopjohet faqja me fotografinë; nëse ju duhet edhe vula e hyrjes, "
                "na e tregoni faqen dhe e nxjerrim edhe atë.",
                "Nëse karta ka humbur ngjyrën ose është gërvishtur, e rregullojmë sa të jetë e "
                "lexueshme pa e ndryshuar përmbajtjen.",
            ]),
            seksioni("Gabimi që e kthen kopjen mbrapsht", [
                "Më i shpeshti është cepi i prerë. Karta vendoset shumë afër skajit të xhamit "
                "dhe një shirit i hollë mbetet jashtë — shpesh pikërisht aty ku është data e "
                "skadencës. Zyra e sheh menjëherë dhe e kthen.",
                "I dyti është kopja e kopjes. Kur dikush sjell një fotokopje të vjetër për ta "
                "shumëfishuar, cilësia bie çdo herë: teksti trashet, sfondi gri errësohet dhe "
                "shifrat mbyllen. Sillni kartën origjinale, jo kopjen e saj.",
                "I treti është karta brenda një mbajtëseje plastike. Plastika hedh shkëlqim dhe "
                "lë një bandë të bardhë mbi tekst. Nxirreni para se ta vendosni.",
            ]),
            seksioni("Sa kopje t'ju duhen", [
                "Praktikat e zakonshme — punësim, bankë, shkollë, sigurime — kërkojnë nga një "
                "kopje secila, po shpesh ju kërkohet edhe një e dytë për dosjen tuaj. "
                "Nëse jeni duke nisur një praktikë me disa hapa, merrni disa kopje njëherësh; "
                "ju kursen kthimin.",
                "Nëse ju duhet edhe si skedar, jua japim PDF-në në telefon përpara se të dilni.",
            ]),
        ],
    },
    {
        "slug": "fotokopje-diplome-tirane",
        "titulli": "Fotokopje diplome dhe liste notash në Tiranë",
        "h1": "Fotokopje diplome",
        "pershkrimi": (
            "Kopje diplome dhe liste notash me vula e firma të qarta, në A4 ose A3, "
            "plus skanim në PDF. Rruga 5 Maji, Zogu i Zi, Tiranë."
        ),
        "hyrje": (
            "Diploma është dokumenti që kthehet mbrapsht më shpesh nga të gjithë, "
            "dhe gjithmonë për të njëjtën arsye: vula nuk duket."
        ),
        "trupi": [
            seksioni("Vula e thatë është e gjithë çështja", [
                "Diplomat shqiptare mbajnë vulë të thatë — një gjurmë e ngritur pa ngjyrë. "
                "Në një fotokopje normale ajo zhduket plotësisht, sepse makina sheh vetëm "
                "ndryshim ngjyre, jo relief.",
                "Zgjidhja nuk është ta nxish gjithë faqen. Ne e ndryshojmë mënyrën si e ndriçon "
                "skaneri dokumentin, që relievi të hedhë hije të lehtë dhe vula të dalë e dukshme "
                "ndërsa teksti mbetet i pastër.",
            ]),
            lista(
                "Si e duan institucionet",
                "Pyetja e parë që duhet t'i bëni atij që ua kërkon dokumentin:",
                [
                    "A e duan me ngjyra apo bardhezi",
                    "A e duan të noterizuar — atëherë ju duhet edhe origjinali për te noteri",
                    "A duhet edhe lista e notave, që shpesh është disa faqe",
                    "A e duan edhe si PDF për ngarkim online",
                ],
            ),
            seksioni("Diploma të vjetra dhe të mëdha", [
                "Diplomat e viteve të shkuara shpesh janë më të mëdha se A4 dhe në letër të "
                "trashë. Këto i bëjmë në A3 ose i skanojmë në pjesë dhe i bashkojmë, që asgjë "
                "të mos pritet në cep.",
                "Nëse letra është zverdhur ose ka njolla nga koha, kopja mund të dalë më e "
                "pastër se origjinali — pa e prekur përmbajtjen, vetëm duke hequr sfondin.",
            ]),
            seksioni("Skanim në PDF për aplikime", [
                "Për aplikime universitare, konkurse dhe portale shtetërore shpesh duhet "
                "skedari, jo letra. Jua japim PDF me rezolucion të mjaftueshëm për lexim dhe "
                "jo aq të rëndë sa ta refuzojë portali.",
                "Nëse portali kërkon një skedar të vetëm për diplomën bashkë me listën e notave, "
                "i bashkojmë të gjitha faqet në një PDF me radhën e duhur. Nëse i do veç e veç, "
                "i ndajmë. Na thoni si e kërkon formulari dhe e dorëzojmë gati.",
            ]),
            seksioni("Merrni më shumë se një kopje", [
                "Diploma rrallë kopjohet vetëm një herë. Mes punësimit, njohjes së diplomës, "
                "konkurseve dhe dosjes suaj, dalin tri-katër kopje brenda pak javësh — dhe "
                "çdo herë duhet të nxirrni origjinalin nga shtëpia.",
                "Kur e keni dokumentin në dorë, bëni disa kopje njëherësh dhe mbani edhe PDF-në. "
                "Herën tjetër printoni nga skedari pa e prekur më origjinalin, që ai të mos "
                "konsumohet nga kalimet e vazhdueshme në skaner.",
            ]),
        ],
    },
    {
        "slug": "fotokopje-a3-tirane",
        "titulli": "Fotokopje dhe printime A3 në Tiranë",
        "h1": "Fotokopje dhe printime A3",
        "pershkrimi": (
            "Kopje dhe printime A3, bardhezi ose me ngjyra, për plane, tabela, postera "
            "dhe dokumente të mëdha. Rruga 5 Maji, Zogu i Zi, Tiranë."
        ),
        "hyrje": (
            "A3 është dyfishi i A4 — 29,7 × 42 cm. Kur dokumenti nuk hyn në A4, "
            "zvogëlimi e bën të palexueshëm."
        ),
        "trupi": [
            seksioni("Kur ju duhet vërtet A3", [
                "Planet e ndërtimit, skemat elektrike, tabelat me shumë kolona dhe hartat "
                "humbasin kuptim kur shtypen në A4: vijat bashkohen dhe shifrat e vogla "
                "mbyllen. Në A3 mbeten të lexueshme.",
                "E kundërta vlen gjithashtu. Një dokument A3 mund të zvogëlohet në A4 nëse "
                "teksti është mjaft i madh — ju themi para se ta bëjmë nëse do të dalë mirë "
                "apo jo, që të mos paguani dy herë.",
            ]),
            lista(
                "Çfarë bëjmë në A3",
                "Të njëjtat punë si në A4, vetëm më të mëdha:",
                [
                    "Fotokopje A3 bardhezi dhe me ngjyra",
                    "Printim nga skedari juaj — PDF, Word, Excel, AutoCAD i eksportuar në PDF",
                    "Skanim A3 në PDF, për plane dhe vizatime",
                    "Zmadhim nga A4 në A3 dhe zvogëlim nga A3 në A4",
                    "Letër më e trashë për postera dhe njoftime që rrinë në mur",
                ],
            ),
            seksioni("Sillni skedarin si të doni", [
                "Me USB, me WhatsApp ose me email — nuk ka rëndësi. Nëse skedari është i rëndë, "
                "dërgojeni përpara se të vini dhe e gjeni gati.",
                "Për plane në AutoCAD, eksportojini në PDF para se t'i dërgoni. Kështu printohen "
                "pikërisht siç i keni parë në ekran, pa u zhvendosur shkronjat.",
            ]),
            seksioni("Letra ka rëndësi sa edhe përmasa", [
                "Letra e zakonshme 80 gramëshe është e mirë për kopje pune dhe për plane që do "
                "t'i mbani në dosje. Nëse fleta do të qëndrojë në mur ose do të kalojë dorë më "
                "dorë në kantier, ajo palohet dhe grisset shpejt.",
                "Për ato raste përdorim letër më të trashë, që e mban formën dhe nuk e lë ngjyrën "
                "të kalojë nga mbrapa. Për postera dhe njoftime vitrine kjo është dallimi mes "
                "një flete që duket profesionale dhe njërës që duket e harruar.",
            ]),
            seksioni("Nga origjinali në letër, pa humbur asgjë", [
                "Kur sillni një plan të vjetër të palosur, palosjet dalin si vija të zeza në "
                "kopje. E shtypim fletën të sheshtë dhe, kur duhet, e skanojmë në dy pjesë e "
                "i bashkojmë, që vijat e projektit të mos ndërpriten.",
                "Nëse origjinali është më i madh se A3 — si disa harta dhe plane të vjetra — "
                "na e tregoni para se ta prisni. Shpesh ka mënyrë ta nxjerrim të plotë në dy "
                "flete që puqen, në vend që të zvogëlohet deri sa të mos lexohet.",
            ]),
        ],
    },
    {
        "slug": "printer-me-qera-tirane",
        "titulli": "Printer me qira në Tiranë — toneri brenda",
        "h1": "Printer me qira për zyra",
        "pershkrimi": (
            "Makina, toneri, servisi dhe pjesët në një shumë fikse në muaj. Pa blerje "
            "në fillim dhe pa faturë surprizë kur prishet. Tiranë."
        ),
        "hyrje": (
            "Një zyrë e vogël nuk e ndien koston e printerit kur e blen. E ndien dy vjet "
            "më vonë, kur fuseri shkon dhe toneri kushton sa gjysma e makinës. Me qira "
            "ajo kosto bëhet një shifër e njëjtë çdo muaj, dhe mbaron aty."
        ),
        "trupi": [
            seksioni("Çfarë hyn brenda", [
                "Makinën e sjellim, e instalojmë në rrjetin tuaj dhe e lidhim me kompjuterat "
                "që printojnë. Ajo mbetet e jona — ju paguani përdorimin, jo pronësinë.",
                "Brenda shumës mujore hyjnë toneri, servisi, pjesët që konsumohen dhe dalja "
                "jonë te zyra juaj kur diçka nuk shkon. Nuk ka faturë veç për fuserin, veç "
                "për drumin, veç për rrotullat.",
                "Nëse makina prishet dhe nuk rregullohet po atë ditë, ju lëmë një tjetër në "
                "vend të saj derisa të kthehet e juaja. Zyra nuk rri pa printuar.",
            ]),
            lista(
                "Kujt i del llogaria",
                "Qiraja nuk është për këdo. Ka kuptim kur printoni çdo ditë dhe kur një "
                "ditë pa printer ju ndal punën:",
                [
                    "Agjenci udhëtimi dhe zyra aplikimesh — bileta, formularë, kopje pasaportash",
                    "Zyra përkthimesh dhe noterë — volum i lartë, çdo ditë",
                    "Studio kontabiliteti — fatura, bilance, deklarata në afat",
                    "Studio avokatie — dosje të trasha që duan printim e skanim",
                    "Klinika dhe laboratorë — rezultate që dalin në çast",
                    "Dyqane me faturim — ku printeri është pjesë e arkës",
                ],
            ),
            seksioni("Pse zyrat e zgjedhin para blerjes", [
                "Arsyeja e parë është që paraja nuk del e gjitha në fillim. Një multifunksional "
                "zyre i mirë kushton sa disa muaj qira; me qira ato para ju mbeten në biznes.",
                "E dyta është që kostoja bëhet e parashikueshme. Kur blini, nuk dini sa do t'ju "
                "dalë viti: varet nga sa printoni dhe çfarë prishet. Me qira e dini që në fillim.",
                "E treta është që makina nuk plaket në duart tuaja. Kur modeli vjetrohet ose "
                "volumi juaj rritet, e ndërrojmë me një tjetër që ju del. Ju nuk mbeteni me një "
                "makinë që s'e shet dot dhe s'e përballon dot punën.",
            ]),
            seksioni("Si e nisim", [
                "Hapi i parë është një vizitë. Shohim sa printoni në muaj — kjo lexohet nga "
                "numëruesi i makinës që keni tani — dhe çfarë ju duhet: bardhezi apo me ngjyra, "
                "A4 apo edhe A3, me skanim në email apo pa të.",
                "Nga ai numër del makina e duhur dhe shuma mujore. Pa e parë volumin, çdo çmim "
                "që ju jep dikush është hamendje: një zyrë që nxjerr 500 faqe në muaj dhe një "
                "që nxjerr 5000 nuk mund të kenë të njëjtin kontratë.",
                "Pastaj e sjellim makinën, e lidhim dhe e lëmë duke punuar. Faturimi nis kur "
                "nis printimi, jo kur nënshkruhet letra.",
            ]),
            seksioni("Çfarë mbetet jashtë", [
                "Letra nuk hyn brenda — atë e blini ju, ose e merrni te ne bashkë me të tjerat. "
                "E mbajmë jashtë sepse secila zyrë ka preferencën e vet dhe nuk duam ta paguani "
                "dy herë.",
                "Jashtë mbetet edhe dëmtimi nga përdorimi i gabuar: letër e lagur, kapëse të "
                "harruara brenda, derdhje mbi makinë. Këto i rregullojmë, por i faturojmë veç, "
                "dhe jua themi sa kushtojnë para se t'i prekim.",
                "Nëse zhvendoseni në një adresë tjetër, makinën e transportojmë e rilidhim ne. "
                "Mos e lëvizni vetë: një multifunksional zyre dëmtohet lehtë nga ngritja e "
                "gabuar dhe nga transporti pa e bllokuar skanerin.",
            ]),
            seksioni("Edhe nëse keni makinën tuaj", [
                "Jo çdo zyrë do të heqë dorë nga makina që ka blerë. Për ato bëjmë kontratë "
                "mirëmbajtjeje: e njëjta logjikë — një shumë fikse në muaj për toner, servis "
                "dhe pjesë — vetëm se makina mbetet e juaja.",
                "Kjo ka kuptim kur makina është ende e re dhe pjesët gjenden. Kur ajo ka hyrë "
                "në moshë dhe pjesët nisin të mungojnë, jua themi hapur: atëherë qiraja ju del "
                "më lirë sesa mbajtja e saj gjallë.",
            ]),
        ],
    },
]


# ─────────────────────────── ndërtimi ────────────────────────────────

def pastro_tekstin(html_str: str) -> str:
    """Vetëm teksti i përmbajtjes — pa meny, pa fundfaqe, pa kod.

    Pa këtë, çdo faqe do t'i ngjante çdo faqeje, sepse menyja dhe fundi
    janë të njëjtë kudo.
    """
    nis = html_str.find("<main")
    mbyll = html_str.find("</main>")
    if nis != -1 and mbyll != -1:
        html_str = html_str[nis:mbyll]
    teksti = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_str, flags=re.S | re.I)
    teksti = re.sub(r"<[^>]+>", " ", teksti)
    return re.sub(r"\s+", " ", html_lib.unescape(teksti)).strip().lower()


def nga_shablloni(faqja: dict, shabllon: str) -> str:
    h = shabllon

    titulli_plote = f"{faqja['titulli']} | P&amp;M Servis"
    adresa = f"https://teknoservis.al/{faqja['slug']}/"

    h = re.sub(r"<title>.*?</title>", f"<title>{titulli_plote}</title>", h, flags=re.S)
    h = re.sub(r'(<meta name="description" content=")[^"]*(")',
               rf"\g<1>{faqja['pershkrimi']}\g<2>", h)
    h = re.sub(r'(<meta property="og:title" content=")[^"]*(")',
               rf"\g<1>{titulli_plote}\g<2>", h)
    h = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
               rf"\g<1>{faqja['pershkrimi']}\g<2>", h)
    h = re.sub(r'(<meta property="og:url" content=")[^"]*(")', rf"\g<1>{adresa}\g<2>", h)
    h = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")',
               rf"\g<1>{titulli_plote}\g<2>", h)
    h = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")',
               rf"\g<1>{faqja['pershkrimi']}\g<2>", h)
    h = re.sub(r'(<link rel="canonical" href=")[^"]*(")', rf"\g<1>{adresa}\g<2>", h)

    # koka e faqes: rruga dhe titulli i madh
    h = re.sub(r"(<span>)[^<]*(</span>\s*</nav>)", rf"\g<1>{faqja['h1']}\g<2>", h, count=1)
    h = re.sub(r"(<h1[^>]*>).*?(</h1>)", rf"\g<1>{faqja['h1']}\g<2>", h, flags=re.S, count=1)

    # paragrafi hyres menjehere pas h1
    h = re.sub(r"(</h1>\s*<p[^>]*>).*?(</p>)", rf"\g<1>{faqja['hyrje']}\g<2>",
               h, flags=re.S, count=1)

    # zevendeso gjithcka nga seksioni i dyte deri te fundi i main
    fillimi = h.find("</section>", h.find("<main"))
    fundi = h.find("</main>")
    if fillimi == -1 or fundi == -1:
        raise RuntimeError("s'u gjet struktura e faqes")
    h = h[: fillimi + len("</section>")] + "".join(faqja["trupi"]) + h[fundi:]
    return h


def me_te_ngjashmet(teksti: str, te_tjerat: dict[str, str], sa: int = 3):
    pikat = []
    for rruga, tjeter in te_tjerat.items():
        raporti = difflib.SequenceMatcher(None, teksti, tjeter).ratio()
        pikat.append((raporti, rruga))
    pikat.sort(reverse=True)
    return pikat[:sa]


def main() -> int:
    with open(SHABLLONI, encoding="utf-8") as f:
        shabllon = f.read()

    ekzistueset = {}
    for rrenja, _, skedaret in os.walk(RRENJA):
        if "index.html" in skedaret:
            rruga = os.path.join(rrenja, "index.html")
            with open(rruga, encoding="utf-8") as f:
                ekzistueset[rruga] = pastro_tekstin(f.read())

    dolen, u_refuzuan = [], []
    for faqja in FAQET:
        shtegu = os.path.join(RRENJA, faqja["slug"])
        if os.path.exists(os.path.join(shtegu, "index.html")):
            print(f"  {faqja['slug']}: e ka tashmë")
            continue

        e_re = nga_shablloni(faqja, shabllon)
        teksti = pastro_tekstin(e_re)
        fjale = len(teksti.split())
        afersia = me_te_ngjashmet(teksti, ekzistueset)

        if fjale < 300:
            u_refuzuan.append((faqja["slug"], f"vetëm {fjale} fjalë"))
            continue
        if afersia and afersia[0][0] > KUFIRI_NGJASHMERISE:
            u_refuzuan.append((
                faqja["slug"],
                f"{afersia[0][0]*100:.0f}% e ngjashme me {afersia[0][1]}",
            ))
            continue

        os.makedirs(shtegu, exist_ok=True)
        with open(os.path.join(shtegu, "index.html"), "w", encoding="utf-8") as f:
            f.write(e_re)
        ekzistueset[os.path.join(shtegu, "index.html")] = teksti
        dolen.append((faqja["slug"], fjale, afersia[0][0] if afersia else 0))
        print(f"  {faqja['slug']}: {fjale} fjalë, më e ngjashmja {afersia[0][0]*100:.0f}%")

    print(f"\nu ndërtuan: {len(dolen)} · u refuzuan: {len(u_refuzuan)}")
    for slug, arsyeja in u_refuzuan:
        print(f"  refuzuar {slug}: {arsyeja}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
