from django.core.management.base import BaseCommand

from store.models import Category, Product

DATA = {
    ('Coffee', 'coffee'): [
        ('Kumbakonam Degree Kaapi Powder', 'kumbakonam-degree-kaapi', '250 g pack', 289, 40, '#4A2C1A', 'DK',
         'A classic 80:20 blend of peaberry coffee and chicory, ground medium for a South Indian filter. Strong, frothy and best with full-fat milk.'),
        ('Plantation A Filter Coffee', 'plantation-a-filter', '250 g pack', 349, 25, '#6B3E26', 'PA',
         'Single-estate Arabica from the Biligiriranga hills with a light chicory note. Smooth and low in bitterness.'),
        ('Steel Dabara Set', 'steel-dabara-set', 'Set of 2', 449, 18, '#8A8F94', 'DS',
         'Stainless steel tumbler and dabara, the way kaapi is meant to be cooled and poured. Dishwasher safe.'),
        ('Two-Chamber Filter', 'two-chamber-filter', '4 cup', 799, 12, '#5C6770', 'FP',
         'Heavy steel drip filter with a pressing disc. Makes four cups of decoction in about twenty minutes.'),
    ],
    ('Pantry', 'pantry'): [
        ('Idli Milagai Podi', 'idli-milagai-podi', '200 g jar', 129, 60, '#B3261E', 'MP',
         'Roasted lentils, red chilli and sesame ground coarse. Mix with gingelly oil and eat with idli or dosa.'),
        ('Cold-Pressed Gingelly Oil', 'gingelly-oil', '500 ml bottle', 325, 30, '#C48A12', 'GO',
         'Sesame oil from wooden-press (chekku) extraction. Nutty, golden and good for tempering and podi.'),
        ('Sun-Dried Vadam Mix', 'vadam-mix', '150 g box', 165, 35, '#9C6B30', 'VM',
         'Onion, sago and mixed vadams, sun-dried in Madurai. Fry in oil for a crunchy side for rasam rice.'),
        ('Kolhapuri Rasam Powder', 'rasam-powder', '100 g pack', 99, 50, '#A8372B', 'RP',
         'Pepper and cumin forward rasam powder. A teaspoon is enough for a pot.'),
        ('Palm Jaggery Cubes', 'palm-jaggery', '300 g pack', 189, 0, '#6A4B2A', 'PJ',
         'Karupatti from Tirunelveli. Out of stock until the next batch arrives.'),
    ],
    ('Sweets', 'sweets'): [
        ('Mysore Pak', 'mysore-pak', '250 g box', 275, 20, '#D9A416', 'MY',
         'Ghee-rich gram flour sweet made in small batches. Melts rather than crumbles.'),
        ('Adhirasam', 'adhirasam', 'Box of 8', 220, 22, '#7A4A22', 'AD',
         'Rice and jaggery discs fried in ghee, a Deepavali favourite. Stays fresh for a week.'),
        ('Thenkuzhal Murukku', 'murukku', '200 g pack', 140, 45, '#C9822A', 'TM',
         'Crisp rice and urad flour spirals, lightly salted. Packed fresh each week.'),
    ],
}


class Command(BaseCommand):
    help = 'Load sample categories and products.'

    def handle(self, *args, **options):
        for (cname, cslug), items in DATA.items():
            cat, _ = Category.objects.get_or_create(slug=cslug, defaults={'name': cname})
            for name, slug, unit, price, stock, color, mark, desc in items:
                Product.objects.update_or_create(slug=slug, defaults=dict(
                    category=cat, name=name, unit=unit, price=price, stock=stock,
                    color=color, mark=mark, description=desc))
        self.stdout.write(self.style.SUCCESS(f'{Product.objects.count()} products loaded.'))
