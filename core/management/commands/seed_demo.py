from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Country, OperationalRecord

DEMO_COUNTRIES = (
    ("westeros", "Westeros", 120, False),
    ("essos", "Essos", 85, True),
    ("ulthos", "Ulthos", 95, False),
)


class Command(BaseCommand):
    help = "Seed synthetic country and beneficiary records in a demo database."

    @transaction.atomic
    def handle(self, *args, **options):
        for code, name, count, requires_review in DEMO_COUNTRIES:
            country, _ = Country.objects.get_or_create(
                code=code,
                defaults={"name": name, "requires_registration_review": requires_review},
            )
            created = 0
            for number in range(1, count + 1):
                _, was_created = OperationalRecord.objects.get_or_create(
                    country=country,
                    beneficiary_reference=f"DEMO-{number:03}",
                    defaults={
                        "district": f"Demo district {(number - 1) % 3 + 1}",
                        "program": "Livelihoods",
                        "status": country.initial_record_status,
                        "registration_date": date(2026, 1, 1),
                    },
                )
                created += was_created
            self.stdout.write(f"{country.name}: {created} demo records added")
