"""Neaktyvių skelbimų inventorizacija — TIK SKAITYMAS, nieko nekeičia.

Paleidimas serveryje (/root/autoleft):
    venv/bin/python manage.py shell < docs/neaktyvus_skelbimai.py

Išveda:
  1) kiek skelbimų kiekvienoje būsenoje (visi trys modeliai);
  2) lentelę su kandidatais aktyvavimui (draft + expired):
     modelis | ID | pavadinimas | kaina | būsena | nuotraukų sk. | savininkas | sukurta
"""
from django.db.models import Count

from apps.listings.models import Listing, Truck, WheelListing

MODELIAI = [('Listing', Listing), ('Truck', Truck), ('WheelListing', WheelListing)]
# Kandidatai: ko dar nematyti svetainėje. 'sold'/'archived' SĄMONINGAI neįtraukti.
KANDIDATU_BUSENOS = ('draft', 'expired')
# Savininkai, kurių skelbimus leista liesti. Visi kiti — tik išvardinti.
SAVI = ('romasm3@gmail.com', 'romasm333@gmail.com')


def pavadinimas(obj):
    tekstas = (getattr(obj, 'title', '') or '').strip()
    if not tekstas:
        dalys = [getattr(obj, 'brand_name', '') or '', getattr(obj, 'model_name', '') or '']
        tekstas = ' '.join(d for d in dalys if d).strip()
    return (tekstas or f'(be pavadinimo) #{obj.pk}')[:42]


print('=' * 100)
print('1. BUSENU SUVESTINE')
print('=' * 100)
for vardas, Modelis in MODELIAI:
    print(f'\n--- {vardas} (viso: {Modelis.objects.count()}) ---')
    for e in Modelis.objects.values('status').annotate(n=Count('id')).order_by('-n'):
        print(f"  {e['status'] or '(tuscia)':<12} {e['n']:>6}")
    shadow = Modelis.objects.filter(is_shadow_banned=True).count()
    print(f"  {'shadow_banned':<12} {shadow:>6}  (nematomi NET esant active)")

print()
print('=' * 100)
print(f'2. KANDIDATAI AKTYVAVIMUI  (status in {KANDIDATU_BUSENOS})')
print('=' * 100)
print(f"{'MODELIS':<13}{'ID':>6}  {'PAVADINIMAS':<42}{'KAINA':>10}  "
      f"{'BUSENA':<9}{'FOTO':>5}  {'SAVININKAS':<30}{'SUKURTA':<11}")
print('-' * 100)

viso = 0
be_nuotrauku = []
svetimi = []
for vardas, Modelis in MODELIAI:
    qs = (Modelis.objects.filter(status__in=KANDIDATU_BUSENOS)
          .select_related('seller').prefetch_related('images').order_by('id'))
    for obj in qs:
        viso += 1
        foto = obj.images.count()
        zyme = f'{vardas}#{obj.pk}'
        if foto == 0:
            be_nuotrauku.append(zyme)
        el_pastas = (getattr(obj.seller, 'email', '') or '—')
        if el_pastas not in SAVI:
            svetimi.append(f'{zyme} ({el_pastas})')
        sukurta = getattr(obj, 'created_at', None)
        print(f'{vardas:<13}{obj.pk:>6}  {pavadinimas(obj):<42}'
              f'{(obj.price or 0):>10.0f}  {obj.status:<9}{foto:>5}  '
              f'{el_pastas[:30]:<30}'
              f'{sukurta.strftime("%Y-%m-%d") if sukurta else "—":<11}')

print('-' * 100)
print(f'VISO KANDIDATU: {viso}')
print(f'BE NUOTRAUKU ({len(be_nuotrauku)}): {", ".join(be_nuotrauku) or "nera"}')
print(f'SVETIMI SAVININKAI ({len(svetimi)}): {", ".join(svetimi) or "nera"}')
print()
print('Svetimu zmoniu skelbimu aktyvuoti NEGALIMA be ju leidimo — tik isvardinti.')
print('NIEKO NEPAKEISTA — sis skriptas tik skaito.')
