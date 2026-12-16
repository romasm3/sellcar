"""Neaktyviu skelbimu PLANAS — TIK SKAITYMAS, nieko nekeicia.

Paleidimas serveryje (/root/autoleft):
    venv/bin/python manage.py shell < docs/neaktyvus_skelbimai.py

Isveda:
  1) kiek skelbimu kiekvienoje busenoje (visi trys modeliai);
  2) lentele: ka AKTYVUOTI ir ka PRALEISTI (su priezastimi);
  3) atskirus ispejimus, kuriuos butina perziureti akimis.

Taisykles gyvena apps/listings/aktyvavimo_taisykles.py — tos pacios,
kurias naudos ir `manage.py aktyvuoti_skelbimus`.
"""
from django.db.models import Count

from apps.listings.models import Listing, Truck, WheelListing
from apps.listings.aktyvavimo_taisykles import (
    ISIMTYS_PAGAL_ID, KANDIDATU_BUSENOS, _pavadinimas,
    del_bendros_taisykles_tik_del_t, priezastis_nelieti,
)

MODELIAI = [('Listing', Listing), ('Truck', Truck), ('WheelListing', WheelListing)]

print('=' * 118)
print('1. BUSENU SUVESTINE')
print('=' * 118)
for vardas, Modelis in MODELIAI:
    print(f'\n--- {vardas} (viso: {Modelis.objects.count()}) ---')
    for e in Modelis.objects.values('status').annotate(n=Count('id')).order_by('-n'):
        print(f"  {e['status'] or '(tuscia)':<12} {e['n']:>6}")
    print(f"  {'shadow_banned':<12} "
          f"{Modelis.objects.filter(is_shadow_banned=True).count():>6}"
          f"  (nematomi NET esant active)")

print()
print('=' * 118)
print(f'2. PLANAS  (kandidatai: status in {KANDIDATU_BUSENOS})')
print('=' * 118)
print(f"{'SPREND.':<11}{'MODELIS':<13}{'ID':>6}  {'PAVADINIMAS':<40}{'KAINA':>9}  "
      f"{'BUSENA':<9}{'FOTO':>5}  PRIEZASTIS / SAVININKAS")
print('-' * 118)

aktyvuoti, praleisti = [], []
itartinas_t, isimtys_ne_listing, be_nuotrauku_aktyvuojamu = [], [], []
itartinas_vardas_su_kaina = []

for vardas, Modelis in MODELIAI:
    qs = (Modelis.objects.filter(status__in=KANDIDATU_BUSENOS)
          .select_related('seller').prefetch_related('images').order_by('id'))
    for obj in qs:
        zyme = f'{vardas}#{obj.pk}'
        foto = obj.images.count()
        priezastis = priezastis_nelieti(obj)
        sprendimas = 'PRALEISTI' if priezastis else 'AKTYVUOTI'

        if priezastis:
            praleisti.append(zyme)
            if obj.pk in ISIMTYS_PAGAL_ID and vardas != 'Listing':
                isimtys_ne_listing.append(f'{zyme} — „{_pavadinimas(obj)}"')
            if del_bendros_taisykles_tik_del_t(obj):
                itartinas_t.append(f'{zyme} — „{_pavadinimas(obj)}"')
        else:
            aktyvuoti.append(zyme)
            if foto == 0:
                be_nuotrauku_aktyvuojamu.append(zyme)
            pav = _pavadinimas(obj)
            if pav.startswith('Untitled') or pav.startswith('TESTAS'):
                itartinas_vardas_su_kaina.append(f'{zyme} — „{pav}", {obj.price or 0:.0f}')

        uodega = priezastis or (getattr(obj.seller, 'email', '') or '—')
        print(f'{sprendimas:<11}{vardas:<13}{obj.pk:>6}  '
              f'{(_pavadinimas(obj) or "(be pavadinimo)")[:40]:<40}'
              f'{(obj.price or 0):>9.0f}  {obj.status:<9}{foto:>5}  {uodega[:40]}')

print('-' * 118)
print(f'AKTYVUOTI: {len(aktyvuoti)}   PRALEISTI: {len(praleisti)}')
print()
print('=' * 118)
print('3. KA BUTINA PERZIURETI AKIMIS')
print('=' * 118)
print(f'\na) Atmesti TIK del platataus „T" priesdelio ({len(itartinas_t)}) —')
print('   „T" pagauna ir Toyota, Transit, Tesla. Patikrink, ar cia tikrai siuksles:')
for e in itartinas_t or ['   (nera)']:
    print(f'   {e}')
print(f'\nb) Saraso ID sutapo NE Listing lenteleje ({len(isimtys_ne_listing)}) —')
print('   ID eilutes 777-934 greiciausiai yra Listing. Truck/WheelListing turi')
print('   savo numeracija, todel sie galejo buti atmesti per klaida:')
for e in isimtys_ne_listing or ['   (nera)']:
    print(f'   {e}')
print(f'\nc) „Untitled"/„TESTAS" pavadinimu, BET kaina > 0 ({len(itartinas_vardas_su_kaina)}) —')
print('   bendroji taisykle reikalauja IR nulines kainos, todel sie PRAEINA.')
print('   Jei tokius irgi reikia praleisti — pasakyk, taisykle sugriezinsiu:')
for e in itartinas_vardas_su_kaina or ['   (nera)']:
    print(f'   {e}')
print(f'\nd) Aktyvuojami BE NUOTRAUKU ({len(be_nuotrauku_aktyvuojamu)}) —')
print('   matysis sarase, bet atrodys prastai:')
print(f"   {', '.join(be_nuotrauku_aktyvuojamu) or '(nera)'}")
print()
print('NIEKO NEPAKEISTA — sis skriptas tik skaito.')
print('Vykdymas: manage.py aktyvuoti_skelbimus  (be --daryk — irgi tik rodo)')
