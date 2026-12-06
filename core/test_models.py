from datetime import date
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Country, CountryMembership, MembershipRole, OperationalRecord, RecordStatus


class DataIntegrityTests(TestCase):
    def setUp(self):
        self.westeros = Country.objects.create(name="Westeros", code="westeros")
        self.essos = Country.objects.create(name="Essos", code="essos")
        self.user = get_user_model().objects.create_user("officer")
        self.record = {
            "beneficiary_reference": "REF-1",
            "district": "North",
            "program": "Livelihoods",
            "status": RecordStatus.REGISTERED,
            "registration_date": date(2026, 1, 1),
        }

    def test_record_reference_is_unique_within_each_country(self):
        OperationalRecord.objects.create(country=self.westeros, **self.record)
        OperationalRecord.objects.create(country=self.essos, **self.record)
        with self.assertRaises(IntegrityError), transaction.atomic():
            OperationalRecord.objects.create(country=self.westeros, **self.record)

    def test_invalid_record_status_is_rejected_by_database(self):
        self.record["status"] = "invalid"
        with self.assertRaises(IntegrityError), transaction.atomic():
            OperationalRecord.objects.create(country=self.westeros, **self.record)

    def test_memberships_are_unique_within_each_country(self):
        for country in (self.westeros, self.essos):
            CountryMembership.objects.create(
                user=self.user, country=country, role=MembershipRole.OFFICER
            )
        with self.assertRaises(IntegrityError), transaction.atomic():
            CountryMembership.objects.create(
                user=self.user, country=self.westeros, role=MembershipRole.ADMINISTRATOR
            )

    def test_invalid_role_is_rejected_by_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            CountryMembership.objects.create(user=self.user, country=self.westeros, role="invalid")

    def test_seed_is_repeatable_and_preserves_existing_configuration(self):
        for _ in range(2):
            call_command("seed_demo", stdout=StringIO())
        self.assertEqual(OperationalRecord.objects.count(), 300)
        self.assertEqual(self.westeros.records.count(), 120)
        self.assertEqual(self.essos.records.count(), 85)
        self.assertEqual(Country.objects.get(code="ulthos").records.count(), 95)
        self.essos.refresh_from_db()
        self.assertFalse(self.essos.requires_registration_review)
