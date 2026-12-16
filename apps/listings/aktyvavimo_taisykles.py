# -*- coding: utf-8 -*-
"""Kas gali ir kas NEGALI buti aktyvuota.

Specifikacija (zmogaus nurodyta):
  - savininkas: tas pats, kuriam priklauso Listing id=767, TIK jo;
  - kandidatai: status in ('draft', 'expired') IR is_shadow_banned=False;
  - NEIMTI: ID isimciu saraso; pavadinime „Untitled" ar „TESTAS";
    kaina 0; be nuotrauku.

Naudoja ir planas, ir vykdymas — kad jie niekada neissiskirtu.
"""
SAVININKO_ETALONAS = 767          # Listing, pagal kuri nustatomas savininkas
KANDIDATU_BUSENOS = ('draft', 'expired')

TESTINIAI = {930, 931, 932, 933, 934}
TUSTI_JUODRASCIAI = {778, 779, 780, 781, 828, 829, 830, 831, 832}
ATSKIRAI_TIKRINTI = {777}

ISIMTYS_PAGAL_ID = {
    **{i: 'testinis' for i in TESTINIAI},
    **{i: 'tuscias juodrastis' for i in TUSTI_JUODRASCIAI},
    **{i: 'atskirai tikrinti' for i in ATSKIRAI_TIKRINTI},
}

# Pavadinime bet kurioje vietoje, nepaisant raidziu dydzio.
DRAUDZIAMI_ZODZIAI = ('untitled', 'testas')


def savininkas():
    """Grazina naudotoja, kuriam priklauso Listing id=SAVININKO_ETALONAS.

    Jei to skelbimo nebera (pvz. istryne `valyti_juodrascius`), geriau
    sustoti su aiskia zinute, nei tyliai aktyvuoti ne to zmogaus skelbimus.
    """
    from apps.listings.models import Listing
    try:
        return Listing.objects.select_related('seller').get(pk=SAVININKO_ETALONAS).seller
    except Listing.DoesNotExist:
        raise SystemExit(
            f'STOP: Listing id={SAVININKO_ETALONAS} neegzistuoja, todel '
            f'savininko nustatyti negalima. Nurodyk kita etalonini ID '
            f'(SAVININKO_ETALONAS faile apps/listings/aktyvavimo_taisykles.py) '
            f'arba pasakyk el. pasta tiesiogiai.')


def pavadinimas(obj):
    tekstas = (getattr(obj, 'title', '') or '').strip()
    if not tekstas:
        dalys = [getattr(obj, 'brand_name', '') or '',
                 getattr(obj, 'model_name', '') or '']
        tekstas = ' '.join(d for d in dalys if d).strip()
    return tekstas


def kandidatai(Modelis, seller):
    """Kandidatu queryset: tik to savininko, tik neaktyvus, be shadow ban."""
    return (Modelis.objects
            .filter(seller=seller, status__in=KANDIDATU_BUSENOS, is_shadow_banned=False)
            .prefetch_related('images').order_by('id'))


def priezastis_nelieti(obj, foto=None):
    """Grazina teksta, KODEL skelbimo imti negalima, arba None.

    `foto` — nuotrauku skaicius; jei neduotas, suskaiciuojamas. Niekada
    nieko nekeicia.
    """
    pagal_id = ISIMTYS_PAGAL_ID.get(obj.pk)
    if pagal_id:
        return f'saraso isimtis: {pagal_id}'

    vardas = pavadinimas(obj)
    zemas = vardas.lower()
    for zodis in DRAUDZIAMI_ZODZIAI:
        if zodis in zemas:
            return f'pavadinime „{zodis}"'

    if (obj.price or 0) == 0:
        return 'kaina 0'

    if (obj.images.count() if foto is None else foto) == 0:
        return 'be nuotrauku'

    return None


def nepilnas(obj):
    """Ar skelbimui truksta to, ko reikalauja pati svetaine (kaina/vieta).

    NEBLOKUOJA — tik ispejimui. Zmogaus NEIMK sarase sios salygos nera,
    todel ji tik parodoma, o sprendima priima zmogus.
    """
    from apps.listings.models import Listing
    if isinstance(obj, Listing):
        from apps.listings.views import _skelbimas_uzpildytas
        return not _skelbimas_uzpildytas(obj)
    return not bool(
        (obj.price or 0) > 0
        and (getattr(obj, 'country', '') or '').strip()
        and (getattr(obj, 'city', '') or '').strip()
        and (getattr(obj, 'city', '') or '').strip() != '—'
    )
