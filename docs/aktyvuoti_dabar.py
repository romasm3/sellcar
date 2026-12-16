"""4-5 ZINGSNIAI: aktyvavimas per .update() + patikra. RASO I DB.

    venv/bin/python manage.py shell < docs/aktyvuoti_dabar.py

Saugiklis: be aplinkos kintamojo AKTYVUOTI=taip tik parodo plana ir
nieko nekeicia — kad atsitiktinis ipaste nieko nepaskelbtu.

Naudojamas .update(), NE .activate(): activate() nunulina priminimu
skaitliukus ir atveria kelia laiskams prenumeratoriams. .update()
nekviecia save(), todel jokie signalai nesuveikia.
"""
import os
from datetime import timedelta

from django.utils import timezone

from apps.listings.aktyvavimo_taisykles import (
    ISIMTYS_PAGAL_ID, SAVININKO_ETALONAS, kandidatai, pavadinimas,
    priezastis_nelieti, savininkas,
)
from apps.listings.models import Listing, Truck, WheelListing

MODELIAI = [('Listing', Listing), ('Truck', Truck), ('WheelListing', WheelListing)]
DIENOS = 30

seller = savininkas()
print(f'Savininkas pagal Listing id={SAVININKO_ETALONAS}: {seller.email}')

# ─── Ka imsim (ta pati logika, kaip plane) ───
imsim = {}
for vardas, Modelis in MODELIAI:
    imsim[vardas] = [obj.pk for obj in kandidatai(Modelis, seller)
                     if priezastis_nelieti(obj) is None]
    print(f'  {vardas:<14} {len(imsim[vardas]):>4}  {imsim[vardas]}')

viso_imsim = sum(len(v) for v in imsim.values())
print(f'VISO AKTYVUOSIM: {viso_imsim}')

if os.environ.get('AKTYVUOTI') != 'taip':
    print('\nAKTYVUOTI != taip — BANDYMAS, nieko nepakeista.')
    print('Vykdyti:  AKTYVUOTI=taip venv/bin/python manage.py shell < docs/aktyvuoti_dabar.py')
    raise SystemExit(0)

# ─── 4. AKTYVAVIMAS per queryset.update() ───
dabar = timezone.now()
nauja_pabaiga = dabar + timedelta(days=DIENOS)
pakeista = {}

for vardas, Modelis in MODELIAI:
    idai = imsim[vardas]
    if not idai:
        pakeista[vardas] = 0
        continue
    # ID issirenkam PRIES rasyma: po pirmojo update() activated_at
    # jau nebera tuscias, todel antroji uzklausa pagautu tuos pacius
    # dar karta ir skaiciai meluotu.
    be_datos_idai = list(Modelis.objects
                         .filter(pk__in=idai, activated_at__isnull=True)
                         .values_list('pk', flat=True))
    su_data_idai = [i for i in idai if i not in be_datos_idai]

    be_datos = su_data = 0
    if be_datos_idai:
        be_datos = Modelis.objects.filter(pk__in=be_datos_idai).update(
            status='active', is_shadow_banned=False,
            expires_at=nauja_pabaiga, activated_at=dabar)
    if su_data_idai:
        su_data = Modelis.objects.filter(pk__in=su_data_idai).update(
            status='active', is_shadow_banned=False, expires_at=nauja_pabaiga)

    pakeista[vardas] = be_datos + su_data
    assert pakeista[vardas] == len(idai), (
        f'{vardas}: pakeista {pakeista[vardas]}, o turejo {len(idai)}')
    print(f'{vardas}: pakeista {pakeista[vardas]} is {len(idai)} '
          f'(activated_at uzpildyta {be_datos}, palikta {su_data})')

# ─── 5. PATIKRA ───
print()
print('=' * 70)
print('5. PATIKRA')
print('=' * 70)
viso_viesu = 0
for vardas, Modelis in MODELIAI:
    n = Modelis.objects.filter(status='active', is_shadow_banned=False).count()
    viso_viesu += n
    print(f'  {vardas:<14} viesame sarase: {n}')
print(f'  VISO VIESU: {viso_viesu}')

print('\nAr tarp aktyviu pateko kas nors is NEIMK saraso:')
bedu = []
for vardas, Modelis in MODELIAI:
    blogi = Modelis.objects.filter(pk__in=ISIMTYS_PAGAL_ID, status='active')
    for obj in blogi:
        bedu.append(f'  !!! {vardas}#{obj.pk} „{pavadinimas(obj)}" — '
                    f'{ISIMTYS_PAGAL_ID[obj.pk]}')
    nuliai = Modelis.objects.filter(seller=seller, status='active', price=0)
    for obj in nuliai:
        bedu.append(f'  !!! {vardas}#{obj.pk} „{pavadinimas(obj)}" — kaina 0')
print('\n'.join(bedu) if bedu else '  NE — svaru.')

print()
print('SUVESTINE — aktyvuota pagal modeli:')
for vardas, _M in MODELIAI:
    print(f'  {vardas:<14} {pakeista.get(vardas, 0)}')
print(f'  IS VISO: {sum(pakeista.values())}')
print(f'  Galioja iki: {nauja_pabaiga:%Y-%m-%d %H:%M} ({DIENOS} d.)')
