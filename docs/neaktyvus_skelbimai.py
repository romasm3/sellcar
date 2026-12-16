"""3 ZINGSNIS: planas — ka aktyvuosim. TIK SKAITYMAS, nieko nekeicia.

    venv/bin/python manage.py shell < docs/neaktyvus_skelbimai.py
"""
from apps.listings.aktyvavimo_taisykles import (
    ISIMTYS_PAGAL_ID, SAVININKO_ETALONAS, KANDIDATU_BUSENOS, kandidatai,
    nepilnas, pavadinimas, priezastis_nelieti, savininkas,
)
from apps.listings.models import Listing, Truck, WheelListing

MODELIAI = [('Listing', Listing), ('Truck', Truck), ('WheelListing', WheelListing)]

seller = savininkas()
print(f'Savininkas pagal Listing id={SAVININKO_ETALONAS}: '
      f'{seller.email} (user id={seller.pk})')
print(f'Kandidatai: status in {KANDIDATU_BUSENOS}, is_shadow_banned=False, '
      f'tik sio savininko')
print()
print('=' * 104)
print(f"{'SPREND.':<11}{'MODELIS':<14}{'ID':>6}  {'PAVADINIMAS':<40}{'KAINA':>9}  "
      f"{'BUSENA':<9}{'FOTO':>5}  PRIEZASTIS")
print('=' * 104)

imsim = {}
praleisim, ispejimai = [], []

for vardas, Modelis in MODELIAI:
    imsim[vardas] = []
    for obj in kandidatai(Modelis, seller):
        foto = obj.images.count()
        priezastis = priezastis_nelieti(obj, foto=foto)
        if priezastis:
            praleisim.append((vardas, obj.pk, pavadinimas(obj), priezastis))
        else:
            imsim[vardas].append(obj.pk)
            if nepilnas(obj):
                ispejimai.append(f'{vardas}#{obj.pk} — „{pavadinimas(obj)}"')
        print(f'{"PRALEISTI" if priezastis else "AKTYVUOTI":<11}{vardas:<14}{obj.pk:>6}  '
              f'{(pavadinimas(obj) or "(be pavadinimo)")[:40]:<40}'
              f'{(obj.price or 0):>9.0f}  {obj.status:<9}{foto:>5}  {priezastis or ""}')

print('=' * 104)
viso = sum(len(v) for v in imsim.values())
for vardas, _M in MODELIAI:
    print(f'  {vardas:<14} aktyvuosim: {len(imsim[vardas]):>4}   ID: {imsim[vardas]}')
print(f'\nBENDRAS SKAICIUS: {viso}')
print(f'PRALEIDZIAMA: {len(praleisim)}')
for vardas, pk, vardas_sk, priezastis in praleisim:
    print(f'  {vardas}#{pk:<6} {vardas_sk[:40]:<40} {priezastis}')

print()
print('ISPEJIMAS — praeina pagal tavo NEIMK sarasa, bet pacios svetaines')
print('uzpildymo salygos NEATITINKA (truksta salies/miesto). Nebloka, tik rodau:')
for e in ispejimai or ['  (nera)']:
    print(f'  {e}')

print()
print('NEIMK saraso ID — ar jie dar egzistuoja ir kokios busenos:')
for pk in sorted(ISIMTYS_PAGAL_ID):
    rasta = []
    for vardas, Modelis in MODELIAI:
        o = Modelis.objects.filter(pk=pk).first()
        if o:
            rasta.append(f'{vardas}: {o.status}, „{pavadinimas(o)[:30]}"')
    print(f'  {pk}: {" | ".join(rasta) if rasta else "NEBERA (istrintas)"}')

print()
print('NIEKO NEPAKEISTA. Vykdymas: docs/aktyvuoti_dabar.py')
