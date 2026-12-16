# -*- coding: utf-8 -*-
"""Aktyvuoja neaktyvius skelbimus pagal sutartas isimtis.

Skirtumas nuo `aktyvuok_istrigusius`: sita komanda tikrina SAVININKA
(svetimu zmoniu skelbimu neliecia), laikosi ID isimciu saraso, apima
visus tris modelius ir be `--daryk` NIEKO nekeicia.

    manage.py aktyvuoti_skelbimus                 # tik parodo plana
    manage.py aktyvuoti_skelbimus --daryk         # aktyvuoja
    manage.py aktyvuoti_skelbimus --daryk --iki 10    # tik pirmus 10
    manage.py aktyvuoti_skelbimus --id 801 802    # tik nurodytus

Laiskai NESIUNCIAMI, nebent duotas --laiskai: masinis aktyvavimas kitaip
uzpildytu prenumeratoriu pastus vienu kartu.
"""
from django.core.management.base import BaseCommand

from apps.listings.aktyvavimo_taisykles import KANDIDATU_BUSENOS, _pavadinimas, priezastis_nelieti
from apps.listings.models import Listing, Truck, WheelListing

MODELIAI = {'Listing': Listing, 'Truck': Truck, 'WheelListing': WheelListing}


class Command(BaseCommand):
    help = 'Aktyvuoja neaktyvius skelbimus (be --daryk tik parodo plana)'

    def add_arguments(self, parser):
        parser.add_argument('--daryk', action='store_true',
                            help='tikrai aktyvuoti (be sio - tik parodo)')
        parser.add_argument('--iki', type=int, default=None,
                            help='aktyvuoti ne daugiau kaip tiek (dalimis)')
        parser.add_argument('--modelis', choices=sorted(MODELIAI), default=None,
                            help='tik vienas modelis')
        parser.add_argument('--id', type=int, nargs='+', default=None,
                            help='tik sie ID (isimtys vis tiek galioja)')
        parser.add_argument('--dienos', type=int, default=None,
                            help='galiojimo dienos (numatytai 30)')
        parser.add_argument('--laiskai', action='store_true',
                            help='siusti „skelbimas paskelbtas" laiskus')

    def handle(self, *args, **o):
        pasirinkti = MODELIAI if not o['modelis'] else {o['modelis']: MODELIAI[o['modelis']]}

        aktyvuotini, praleisti = [], []
        for vardas, Modelis in pasirinkti.items():
            qs = Modelis.objects.filter(status__in=KANDIDATU_BUSENOS).select_related('seller')
            if o['id']:
                qs = qs.filter(pk__in=o['id'])
            for obj in qs.order_by('id'):
                priezastis = priezastis_nelieti(obj)
                (praleisti if priezastis else aktyvuotini).append((vardas, obj, priezastis))

        self.stdout.write(f'Kandidatu (status in {KANDIDATU_BUSENOS}): '
                          f'{len(aktyvuotini) + len(praleisti)}')
        self.stdout.write(f'  aktyvuotini: {len(aktyvuotini)}')
        self.stdout.write(f'  praleidziami: {len(praleisti)}')

        if praleisti:
            self.stdout.write('\nPRALEIDZIAMI:')
            for vardas, obj, priezastis in praleisti:
                self.stdout.write(f'  {vardas}#{obj.pk:<6} {_pavadinimas(obj)[:40]:<40} '
                                  f'{priezastis}')

        if o['iki'] is not None:
            if len(aktyvuotini) > o['iki']:
                self.stdout.write(self.style.WARNING(
                    f'\n--iki {o["iki"]}: is {len(aktyvuotini)} imami pirmi {o["iki"]}.'))
            aktyvuotini = aktyvuotini[:o['iki']]

        self.stdout.write('\nAKTYVUOTINI:')
        for vardas, obj, _p in aktyvuotini:
            self.stdout.write(f'  {vardas}#{obj.pk:<6} {_pavadinimas(obj)[:40]:<40} '
                              f'{obj.price or 0:>9.0f}  {obj.status}')
        if not aktyvuotini:
            self.stdout.write('  (nieko)')

        if not o['daryk']:
            self.stdout.write(self.style.WARNING(
                '\nBANDYMAS — nieko nepakeista. Vykdyti: prideti --daryk'))
            return

        aktyvuota, laisku, klaidu = 0, 0, 0
        for vardas, obj, _p in aktyvuotini:
            dienos = o['dienos'] or obj.DEFAULT_ACTIVE_DAYS
            try:
                obj.activate(days=dienos)
                aktyvuota += 1
            except Exception as e:                      # noqa: BLE001
                klaidu += 1
                self.stderr.write(f'  {vardas}#{obj.pk} nepavyko: {e}')
                continue
            if o['laiskai'] and vardas == 'Listing' and obj.seller_id:
                try:
                    from apps.listings.views import _send_listing_published_email
                    _send_listing_published_email(obj, obj.seller)
                    laisku += 1
                except Exception as e:                  # noqa: BLE001
                    self.stderr.write(f'  {vardas}#{obj.pk} laiskas nepavyko: {e}')

        self.stdout.write(self.style.SUCCESS(
            f'\nAktyvuota: {aktyvuota}, laisku: {laisku}, klaidu: {klaidu}'))
        if not o['laiskai']:
            self.stdout.write('Laiskai nesiusti (--laiskai neduotas).')
