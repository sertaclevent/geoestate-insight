import random
from decimal import Decimal

from django.core.management.base import BaseCommand

from properties.models import Property


CITY_DISTRICT_PROFILE = {
    "Berlin": {
        "Mitte": {"lat": 52.5200, "lng": 13.4050, "ppsqm": (5800, 8200)},
        "Charlottenburg": {"lat": 52.5070, "lng": 13.3030, "ppsqm": (5200, 7800)},
        "Neukolln": {"lat": 52.4810, "lng": 13.4350, "ppsqm": (4400, 6400)},
        "Prenzlauer Berg": {"lat": 52.5380, "lng": 13.4240, "ppsqm": (5600, 7900)},
    },
    "Hamburg": {
        "Eimsbuttel": {"lat": 53.5780, "lng": 9.9510, "ppsqm": (4700, 7200)},
        "Altona": {"lat": 53.5520, "lng": 9.9340, "ppsqm": (4600, 6900)},
        "Winterhude": {"lat": 53.5960, "lng": 10.0030, "ppsqm": (5000, 7600)},
    },
    "Munich": {
        "Schwabing": {"lat": 48.1660, "lng": 11.5860, "ppsqm": (7200, 10200)},
        "Maxvorstadt": {"lat": 48.1510, "lng": 11.5740, "ppsqm": (7000, 9800)},
        "Sendling": {"lat": 48.1170, "lng": 11.5300, "ppsqm": (6100, 8600)},
    },
}

PROPERTY_TYPES = [
    Property.PropertyType.APARTMENT,
    Property.PropertyType.HOUSE,
    Property.PropertyType.VILLA,
]

PROPERTY_TITLE_PREFIX = {
    Property.PropertyType.APARTMENT: ["Modern Apartment", "City Flat", "Renovated Apartment"],
    Property.PropertyType.HOUSE: ["Family House", "Townhouse", "Garden House"],
    Property.PropertyType.VILLA: ["Luxury Villa", "Premium Villa", "Detached Villa"],
}


class Command(BaseCommand):
    help = "Generate synthetic residential property data for demo usage."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=300,
            help="Number of synthetic properties to generate.",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete all current properties before seeding.",
        )
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Seed only if there are no properties in database.",
        )

    def handle(self, *args, **options):
        count = max(1, options["count"])
        should_reset = options["reset"]
        if_empty = options["if_empty"]

        existing = Property.objects.count()
        if if_empty and existing > 0:
            self.stdout.write(
                self.style.WARNING(
                    f"Skipped seeding. Database already has {existing} properties."
                )
            )
            return

        if should_reset:
            Property.objects.all().delete()
            self.stdout.write(self.style.WARNING("Existing properties deleted."))

        created = 0
        city_names = list(CITY_DISTRICT_PROFILE.keys())

        while created < count:
            city = random.choice(city_names)
            district = random.choice(list(CITY_DISTRICT_PROFILE[city].keys()))
            profile = CITY_DISTRICT_PROFILE[city][district]

            property_type = random.choices(
                population=PROPERTY_TYPES,
                weights=[0.68, 0.25, 0.07],
                k=1,
            )[0]
            area_sqm = self._random_area(property_type)
            rooms = self._random_rooms(property_type, area_sqm)

            ppsqm_min, ppsqm_max = profile["ppsqm"]
            price_per_sqm = random.uniform(ppsqm_min, ppsqm_max)
            market_noise = random.uniform(0.93, 1.08)
            price_eur = Decimal(str(round(price_per_sqm * market_noise * area_sqm, 2)))

            lat_offset = random.uniform(-0.035, 0.035)
            lng_offset = random.uniform(-0.045, 0.045)
            latitude = Decimal(str(round(profile["lat"] + lat_offset, 6)))
            longitude = Decimal(str(round(profile["lng"] + lng_offset, 6)))

            title = f"{random.choice(PROPERTY_TITLE_PREFIX[property_type])} in {district}"
            address = f"{random.randint(1, 120)} Example Str, {district}"
            description = (
                f"Synthetic demo listing for {city}/{district}. "
                "Used for map visualization and valuation workflows."
            )

            Property.objects.create(
                title=title,
                description=description,
                city=city,
                district=district,
                address=address,
                latitude=latitude,
                longitude=longitude,
                property_type=property_type,
                rooms=rooms,
                area_sqm=Decimal(str(round(area_sqm, 2))),
                price_eur=price_eur,
            )
            created += 1

        self.stdout.write(self.style.SUCCESS(f"Created {created} synthetic properties."))

    @staticmethod
    def _random_area(property_type: str) -> float:
        if property_type == Property.PropertyType.APARTMENT:
            return random.uniform(45, 140)
        if property_type == Property.PropertyType.HOUSE:
            return random.uniform(90, 220)
        return random.uniform(180, 420)

    @staticmethod
    def _random_rooms(property_type: str, area_sqm: float) -> int:
        if property_type == Property.PropertyType.APARTMENT:
            return max(1, min(6, int(area_sqm // 28)))
        if property_type == Property.PropertyType.HOUSE:
            return max(3, min(8, int(area_sqm // 35)))
        return max(5, min(12, int(area_sqm // 45)))

