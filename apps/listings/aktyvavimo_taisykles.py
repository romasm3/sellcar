# -*- coding: utf-8 -*-
"""Kas gali ir kas NEGALI buti aktyvuota — viena vieta abiem skriptam.

Naudoja ir `docs/neaktyvus_skelbimai.py` (planas, tik skaito), ir
`manage.py aktyvuoti_skelbimus` (vykdymas). Taisykles cia, kad planas
ir vykdymas niekada neissiskirtu.
"""

# Savininkai, kuriu skelbimus leista liesti. Visi kiti — NELIECIAMI.
SAVI_PASTAI = ('romasm3@gmail.com', 'romasm333@gmail.com')

# Busenos, kurias laikome kandidatemis aktyvavimui.
KANDIDATU_BUSENOS = ('draft', 'expired')

# ─── Rankiniu budu nurodytos israiskos (zmogaus sarasas) ───
TESTINIAI = {930, 931, 932, 933, 934}
TUSTI_JUODRASCIAI = {778, 779, 780, 781, 828, 829, 830, 831, 832}
ATSKIRAI_TIKRINTI = {777}          # „Untitled draft", 0 EUR, bet 29 nuotraukos

ISIMTYS_PAGAL_ID = {
    **{i: 'testinis' for i in TESTINIAI},
    **{i: 'tuscias juodrastis' for i in TUSTI_JUODRASCIAI},
    **{i: 'atskirai tikrinti (zmogus dar nenusprende)' for i in ATSKIRAI_TIKRINTI},
}

# ─── Bendra taisykle: pavadinimo pradzia IR nuline kaina ───
# Skaitoma kaip (prasideda bet kuriuo is sitU) IR (kaina == 0).
# Nulines kainos salyga taikoma VISIEMS priesdeliams — kitaip vien „T"
# issluotu teisetus „Toyota", „Transit", „Tesla" skelbimus.
ITARTINI_PRIESDELIAI = ('Untitled', 'TESTAS', 'T')


def _pavadinimas(obj):
    tekstas = (getattr(obj, 'title', '') or '').strip()
    if not tekstas:
        dalys = [getattr(obj, 'brand_name', '') or '',
                 getattr(obj, 'model_name', '') or '']
        tekstas = ' '.join(d for d in dalys if d).strip()
    return tekstas


def priezastis_nelieti(obj):
    """Grazina teksta, KODEL skelbimo liesti negalima, arba None.

    None reiskia „aktyvuoti galima". Niekada nieko nekeicia.
    """
    el_pastas = (getattr(getattr(obj, 'seller', None), 'email', '') or '').strip()
    if el_pastas.lower() not in SAVI_PASTAI:
        return f'svetimas savininkas ({el_pastas or "nezinomas"})'

    pagal_id = ISIMTYS_PAGAL_ID.get(obj.pk)
    if pagal_id:
        return f'saraso isimtis: {pagal_id}'

    if getattr(obj, 'is_shadow_banned', False):
        return 'shadow_banned (nematomas net esant active)'

    kaina = obj.price or 0
    pavadinimas = _pavadinimas(obj)
    if kaina == 0:
        for priesdelis in ITARTINI_PRIESDELIAI:
            if pavadinimas.startswith(priesdelis):
                return f'bendra taisykle: „{priesdelis}…" IR kaina 0'
        if not pavadinimas:
            return 'bendra taisykle: be pavadinimo IR kaina 0'

    # Ir galiausiai — pacios svetaines reikalavimas. Ta pacia salyga
    # tikrina planu puslapis ir nemokamas publikavimas, todel pusiau
    # tuscias skelbimas i svetaine nepakliuva ir pro cia.
    if not uzpildytas(obj):
        return 'neuzpildytas (truksta kainos, salies ar miesto)'

    return None


def uzpildytas(obj):
    """Ar skelbime yra tai, be ko svetaine jo neskelbia.

    Listing — naudojama pacios svetaines funkcija `_skelbimas_uzpildytas`,
    kad planas ir svetaine niekada neissiskirtu. Truck/WheelListing savo
    tokios funkcijos neturi, todel tikrinama bendroji dalis: kaina ir vieta.
    """
    from apps.listings.models import Listing

    if isinstance(obj, Listing):
        from apps.listings.views import _skelbimas_uzpildytas
        return _skelbimas_uzpildytas(obj)

    return bool(
        (obj.price or 0) > 0
        and (getattr(obj, 'country', '') or '').strip()
        and (getattr(obj, 'city', '') or '').strip()
        and (getattr(obj, 'city', '') or '').strip() != '—'
    )


def del_bendros_taisykles_tik_del_t(obj):
    """True, jei skelbima atmete TIK platusis „T" priesdelis.

    Tokius verta perziureti akimis: „T" pagauna ir Toyota, Transit, Tesla.
    """
    pavadinimas = _pavadinimas(obj)
    if (obj.price or 0) != 0 or not pavadinimas:
        return False
    if pavadinimas.startswith('Untitled') or pavadinimas.startswith('TESTAS'):
        return False
    return pavadinimas.startswith('T')
