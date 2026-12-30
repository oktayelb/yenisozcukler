from django.db import migrations

FOREIGN_WORDS = {
    'aciani': 'travma', 'acik-azaltma': 'ihale', 'acinc': 'vicdan', 'acunbilim': 'coğrafya',
    'agdirac': 'asansör', 'agingic': 'merdiven', 'ahiralim': 'kâhin', 'akilazar': 'sapyoseksüel',
    'alavere': 'trade-off', 'albayrak': 'red flag', 'albeni-kizi': 'pick me girl',
    'algilac': 'sensör', 'altombul': 'domates', 'an-i-ziyan': 'doomscrolling', 'anim': 'mantık',
    'anlasik': 'mutabık', 'asmalik': 'rekor', 'avcil': 'vahşi', 'ayakcil': 'ayak fetişisti',
    'ayrinik': 'disjoint', 'babalay': 'dad joke', 'baci': 'hemşire',
    'baglamabagli': 'context-dependent', 'bakiskan': 'flörtöz', 'bat': 'cad',
    'bay-kilmak': 'müreffeh kılmak', 'begenti': 'crush', 'bekler': 'garson', 'beklesim': 'deadlock',
    'benbegenmezlik': 'imposter sendromu', 'bencem': 'fikir', 'bilgilemek': 'inform',
    'bilimlik': 'üniversite', 'bilseme': 'felsefe', 'birsimdi': 'derhal', 'bodun': 'millet',
    'bombask': 'love bombing', 'burgu': 'kamuflaj', 'buyumsemek': 'overestimate',
    'buyurac': 'script', 'buyurgu': 'ültimatom', 'carcurice': 'shopaholic', 'cavat': 'megafon',
    'cebi-yetmek': 'afford', 'cenecizgisi': 'jawline', 'ceperk': 'security', 'cigiran': 'vokal',
    'cinsiyet-imrenimi': 'gender envy', 'ciziyazi': 'illüstrasyon', 'cocukadam': 'manchild',
    'cogaltim': 'kopyalamak', 'cokizlekli': 'multithreaded', 'cozenduz': 'mühendis',
    'cozmen': 'mühendis', 'curukiz': 'fujoshi', 'deliriyem': 'rage bait', 'demiarz': 'petrichor',
    'demir-at': 'bisiklet', 'dikke': 'normal vektör', 'dileklik': 'marteniçka', 'dipkat': 'bodrum',
    'disgoru': 'aura', 'disidegmez': 'incel', 'disiloglan': 'femboy', 'dogrudas': 'collinear',
    'dortet': 'tetrat', 'doyunmak': 'tatmin olmak', 'durgu': 'telefon',
    'durgusallik': 'situationship', 'durmalik': 'mola', 'dusduzen': 'ütopya',
    'dusre': 'hayal dünyası', 'duyusum': 'empati', 'duzge': 'dosya', 'duzuldu': 'defter',
    'eg': 'keyif', 'egrimotu': 'kenevir', 'egsiz': 'keyifsiz', 'eldelemek': 'kontrol etmek',
    'elsel': 'manuel', 'ercik': 'manlet', 'erim': 'menzil', 'erkeevi': 'santral',
    'erobur': 'yamyam', 'erteletken': 'procrastinator', 'ertmek': 'inşa etmek', 'eskin': 'liminal',
    'etkil': 'vibe', 'etyemez': 'vejetaryen', 'evdes': 'housemate',
    'evveliye-ve-ahiriye': 'prequel', 'gayrikil': 'non-binary', 'geccinsel': 'transgender',
    'gecmissemek': 'nostalji', 'gelisken': 'teknoloji', 'genel-kani': 'stereotype',
    'gerceksemek': 'manifest', 'gibileme': 'taklit', 'gicirlasmak': 'looksmaxxing',
    'gokgozu': 'drone', 'gokluk': 'şemsiye', 'gokuzay': 'aerospace', 'gonulpare': 'maşuk',
    'goremek': 'sight', 'gorunmen': 'manken', 'gozmek': 'visualize', 'gunduslemek': 'daydreaming',
    'guventi': 'garanti', 'h-arklamak': 'kanalize etmek', 'hareketlem': 'spor',
    'hayatpare': 'slice of life', 'herazar': 'panseksüel', 'herbildik': 'polymath',
    'herbokolog': 'ultracrepidarian', 'ikizle': 'kopyalamak', 'ilgun': 'dünya', 'ilkbicim': 'demo',
    'inc': 'huzur', 'incek': 'sebeb-i huzur', 'incel': 'kâğıt', 'isiksacan': 'lamba',
    'isilerke': 'elektrik', 'iskinlanmak': 'revival', 'islik': 'ofis', 'istec': 'prompt',
    'isteksiz': 'slacker', 'istenik': 'ideal', 'itec': 'thruster', 'izlek': 'thread',
    'karabasanlik': 'distopya', 'kavuskan': 'mıknatıs', 'kendikircik': 'self-doubt',
    'kendirenc': 'irade', 'kendivan': 'diskografi', 'kendizginlemek': 'self-control',
    'kenetler': 'fermuar', 'keyfekoder': 'vibe coder', 'khs': 'ssd', 'kipirgan': 'hiperaktif',
    'kiragilatmak': 'demotive etmek', 'kiskirtkan': 'provokatör', 'kivranc2': 'cringe',
    'kizilkagan': 'king crimson', 'komurtozu': 'karbon', 'korecan': 'kpopper', 'koresu': 'kpopper',
    'koyma': 'alternatif', 'koymalik': 'sehpa', 'koytu': 'sehpa', 'kudurtac': 'rage bait',
    'kulanim': 'kolonizasyon', 'kurkcul': 'furry', 'kurunum': 'şüphe', 'kusat': 'alet',
    'mahsuliyet': 'commodification', 'mazisim': 'deadname', 'meksufistan': 'amerika',
    'memelik': 'sütyen', 'memetak': 'sütyen', 'mezcizm': 'füzyonizm', 'naazar': 'aseksüel',
    'nacaba': 'nonchalant', 'neyis': 'şey', 'nicelbilim': 'matematik', 'nicelleme': 'matematik',
    'ob': 'vicarious', 'obusey': 'obje', 'ocusogut': 'treant', 'od': 'zaman',
    'odekazan': 'pay-to-win', 'odtozu': 'oksijen', 'oko': 'pvp', 'olcke': 'cetvel',
    'onarimevi': 'tamirhane', 'onlec': 'prezervatif', 'otekalan': 'yadigar', 'oy': 'zaman',
    'oybilim': 'tarih', 'oye': 'tarih', 'oygec': 'saat', 'oyle': 'zamanlamak',
    'oz-devinimli': 'otomatik', 'oz-im': 'imza', 'ozcati': 'konsept', 'ozdekote': 'metafizik',
    'ozekocagi': 'nükleer reaktör', 'ozira': 'profil', 'ozyinelemsel': 'recursive',
    'parcal': 'pixel', 'parlanti': 'pırlanta', 'pekiyacilik': 'whataboutism', 'pesci': 'stalker',
    'rub': 'ram', 'sakimak': 'tweet atmak', 'saklagi': 'kamuflaj', 'saksiz': 'aşikâr',
    'sanis': 'şans', 'savaskar': 'warmonger', 'sayan': 'zaman', 'saydoku': 'sudoku', 'sds': 'hdd',
    'sekerlek': 'lolipop', 'seritsel': 'şnitzel', 'sevisgec': 'seks oyuncağı', 'sevmistik': 'ex',
    'sevsov': 'love-hate', 'sicragan': 'bouncy', 'sinak': 'laboratuvar', 'sinalgi': 'televizyon',
    'sirakitan': 'casus', 'siraktaran': 'casus', 'sisaretci': 'fat pointer', 'siske': 'pompa',
    'solunc': 'rahatlık', 'somurgen': 'parazit', 'sonbozan': 'spoiler', 'sortolon': 'kapri',
    'sozmantigi': 'semantik', 'soztakisi': 'sentaks', 'sudoguran': 'hidrojen', 'suihtimal': 'risk',
    'sungu': 'performans', 'superyapim': 'blockbuster', 'surecen': 'dakik', 'surecik': 'saniye',
    'suruncek': 'krem', 'sutozu': 'hidrojen', 'tapkin': 'dindar', 'tasansu': 'sel',
    'temaskar': 'touchy-feely', 'tepkimec': 'reaktör', 'tezgen': 'katalizör', 'tezlik': 'frekans',
    'tika-basa': 'tikka masala', 'tiktuzagi': 'clickbait', 'topku': 'koleksiyon', 'tozey': 'orijin',
    'tukurgen': 'lama', 'turesyar': 'mübaşir', 'tutsanik': 'münzevi', 'tutsanmak': 'izole etmek',
    'uflet': 'flüt', 'ulusyonu': 'cumhuriyet', 'umursak': 'overthinker', 'unalgi': 'radyo',
    'usdam': 'akademi', 'usdusu': 'lucid rüya', 'usenc': 'tembellik', 'usenti': 'inertia',
    'uskat': 'iq', 'usolan': 'insan', 'uzakyol': 'telefon', 'uzal': 'teknik', 'uzkul': 'robot',
    'uzuk': 'mesafe', 'vargi': 'vasıta', 'vecizelik-ozdeyislik': 'quotable', 'vere': 'para',
    'vurga': 'baget', 'y-alazini-almak': 'take the edge off', 'yadlamak': 'let go',
    'yagissavan': 'şemsiye', 'yakalam': 'closure', 'yalimini-kirmak-almak': 'take the edge off',
    'yanilcak': 'bug', 'yansal': 'peron', 'yansicam': 'ayna', 'yapayazmak': 'teşebbüs etmek',
    'yariskan': 'competitive', 'yasamac': 'ikigai', 'yazac': 'kalem', 'yazikazi': 'text mining',
    'yemeksever': 'foodie', 'yikicilik': 'momentum', 'yineleyin': 'hâlâ', 'yokteyl': 'mocktail',
    'yolgosteren': 'rehber', 'yonenme': 'self-control', 'yukselgec': 'asansör',
    'yumrunmak': 'curl up', 'yunup': 'abdest', 'z-bukum': 'z-fold', 'zirvana': 'zirve',
    'zoru': 'dert',
}


def fill_foreign_words(apps, schema_editor):
    Word = apps.get_model('words', 'Word')
    for slug, foreign_word in FOREIGN_WORDS.items():
        Word.objects.filter(slug=slug, foreign_word='').update(foreign_word=foreign_word)


class Migration(migrations.Migration):

    dependencies = [
        ('words', '0009_word_foreign_word'),
    ]

    operations = [
        migrations.RunPython(fill_foreign_words, migrations.RunPython.noop),
    ]
