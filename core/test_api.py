from datetime import date
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.core.management import call_command
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .access import LEP_ADMINISTRATORS
from .api.throttles import ReadThrottle, WriteThrottle
from .models import Country, CountryMembership, MembershipRole, OperationalRecord, RecordStatus


class AssessmentApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.westeros = Country.objects.get(code="westeros")
        cls.essos = Country.objects.get(code="essos")
        cls.ulthos = Country.objects.get(code="ulthos")
        users = get_user_model().objects
        cls.headquarters = users.create_user("headquarters", email="hq@example.invalid")
        cls.westeros_admin = users.create_user("westeros_admin", email="wa@example.invalid")
        cls.essos_admin = users.create_user("essos_admin", email="ea@example.invalid")
        cls.officer = users.create_user("officer")
        cls.unassigned = users.create_superuser("unassigned")
        cls.headquarters.groups.add(Group.objects.get(name=LEP_ADMINISTRATORS))

        for user, country, role in (
            (cls.westeros_admin, cls.westeros, MembershipRole.ADMINISTRATOR),
            (cls.westeros_admin, cls.essos, MembershipRole.OFFICER),
            (cls.essos_admin, cls.essos, MembershipRole.ADMINISTRATOR),
            (cls.officer, cls.westeros, MembershipRole.OFFICER),
        ):
            CountryMembership.objects.create(user=user, country=country, role=role)
        cls.tokens = {
            user.pk: Token.objects.create(user=user).key
            for user in (
                cls.headquarters, cls.westeros_admin, cls.essos_admin, cls.officer, cls.unassigned
            )
        }

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.records_url = reverse("api:records")
        self.users_url = reverse("api:users")
        self.country_list_url = reverse("api:countries")
        self.central_url = reverse("api:central-dashboard")

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.tokens[user.pk]}")

    def record_input(self, country, reference="NEW-001", **overrides):
        return {
            "country": country.pk,
            "beneficiary_reference": reference,
            "district": "North",
            "program": "Enterprise",
            "registration_date": "2026-12-05",
            **overrides,
        }

    def test_api_requires_token_on_every_route(self):
        routes = (
            self.country_list_url,
            reverse("api:country-detail", args=[self.westeros.pk]),
            self.central_url,
            reverse("api:country-dashboard", args=[self.westeros.pk]),
            self.records_url,
            self.users_url,
        )
        self.client.force_login(self.headquarters)
        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response["WWW-Authenticate"], "Token")
                self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(self.client.post(self.records_url, {}, format="json").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Token invalid")
        self.assertEqual(self.client.get(self.country_list_url).status_code, 401)

    def test_membership_limits_country_list_detail_and_stats(self):
        self.authenticate(self.officer)
        result = self.client.get(self.country_list_url).json()
        self.assertEqual([country["id"] for country in result], [self.westeros.pk])
        for name in ("country-detail", "country-dashboard"):
            with self.subTest(route=name):
                allowed = self.client.get(reverse(f"api:{name}", args=[self.westeros.pk]))
                hidden = self.client.get(reverse(f"api:{name}", args=[self.essos.pk]))
                unknown = self.client.get(reverse(f"api:{name}", args=[9999]))
                self.assertEqual(allowed.status_code, 200)
                self.assertEqual(hidden.status_code, 404)
                self.assertEqual(hidden.json(), unknown.json())
        self.assertEqual(allowed.json()["beneficiaries"], 120)
        self.assertEqual(self.client.get(self.central_url).status_code, 403)

    def test_unassigned_superuser_has_no_implicit_tenant_access(self):
        self.authenticate(self.unassigned)
        self.assertEqual(self.client.get(self.country_list_url).json(), [])
        self.assertEqual(self.client.get(self.records_url).json()["count"], 0)
        self.assertEqual(self.client.get(self.users_url).status_code, 403)
        self.assertEqual(self.client.get(self.central_url).status_code, 403)

    def test_dashboard_reads_persisted_data_and_includes_empty_countries(self):
        Country.objects.create(name="Sothoryos", code="sothoryos")
        self.authenticate(self.headquarters)
        response = self.client.get(self.central_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["beneficiaries"], 300)
        expected_counts = {"westeros": 120, "essos": 85, "ulthos": 95, "sothoryos": 0}
        self.assertEqual(
            {row["code"]: row["beneficiaries"] for row in response.json()["countries"]},
            expected_counts,
        )
        self.assertEqual(response.json()["registered"], 215)
        self.assertEqual(response.json()["pending_review"], 85)

        self.authenticate(self.essos_admin)
        create = self.client.post(
            self.records_url,
            self.record_input(self.essos, status=RecordStatus.REGISTERED),
            format="json",
        )
        self.assertEqual(create.status_code, 201)
        self.assertEqual(create.json()["status"], RecordStatus.PENDING_REVIEW)
        stats = self.client.get(reverse("api:country-dashboard", args=[self.essos.pk])).json()
        self.assertEqual(stats["beneficiaries"], 86)
        self.assertEqual(stats["pending_review"], 86)
        self.authenticate(self.headquarters)
        self.assertEqual(self.client.get(self.central_url).json()["beneficiaries"], 301)

    def test_record_filters_and_pagination_remain_country_scoped(self):
        for country in (self.westeros, self.essos):
            OperationalRecord.objects.create(
                country=country,
                beneficiary_reference="MATCH",
                district="North",
                program="Enterprise",
                status=RecordStatus.REGISTERED,
                registration_date=date(2026, 12, 5),
            )

        self.authenticate(self.officer)
        result = self.client.get(self.records_url, {"page_size": 999}).json()
        self.assertEqual(result["count"], 121)
        self.assertEqual(len(result["results"]), 100)
        self.assertIsNotNone(result["next"])
        second = self.client.get(self.records_url, {"page_size": 100, "page": 2}).json()
        listed = result["results"] + second["results"]
        self.assertEqual(len({row["id"] for row in listed}), 121)
        self.assertEqual({row["country"] for row in listed}, {self.westeros.pk})

        result = self.client.get(
            self.records_url,
            {
                "country": self.westeros.pk,
                "status": RecordStatus.REGISTERED,
                "program": "Enterprise",
                "registered_from": "2026-12-05",
                "registered_to": "2026-12-05",
            },
        ).json()
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["results"][0]["beneficiary_reference"], "MATCH")
        result = self.client.get(self.records_url, {"country": self.essos.pk}).json()
        self.assertEqual(result["count"], 0)

        for bad_filters in (
            {"country": "invalid"},
            {"status": "invalid"},
            {"registered_from": "2026-12-06", "registered_to": "2026-12-05"},
        ):
            self.assertEqual(self.client.get(self.records_url, bad_filters).status_code, 400)

    def test_record_creation_requires_administration_of_the_requested_country(self):
        for user, country in (
            (self.officer, self.westeros),
            (self.westeros_admin, self.essos),
            (self.westeros_admin, self.ulthos),
            (self.headquarters, self.westeros),
        ):
            with self.subTest(user=user.username, country=country.code):
                self.authenticate(user)
                payload = self.record_input(country, reference="DEMO-001")
                response = self.client.post(self.records_url, payload, format="json")
                self.assertEqual(response.status_code, 403)
                self.assertNotIn("beneficiary_reference", response.json())
        self.assertEqual(OperationalRecord.objects.count(), 300)

    def test_record_creation_validates_fields_and_duplicate_references(self):
        self.authenticate(self.westeros_admin)
        malformed = self.record_input(self.westeros, district=" ", registration_date="bad-date")
        response = self.client.post(self.records_url, malformed, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"district", "registration_date"})

        valid = self.record_input(self.westeros)
        created = self.client.post(self.records_url, valid, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["status"], RecordStatus.REGISTERED)
        self.assertEqual(created.json()["country"], self.westeros.pk)
        duplicate = self.client.post(self.records_url, valid, format="json")
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("beneficiary_reference", duplicate.json())
        self.assertEqual(OperationalRecord.objects.count(), 301)

    def test_directory_projects_only_roles_in_administered_countries(self):
        self.authenticate(self.westeros_admin)
        response = self.client.get(self.users_url, {"page_size": 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 2)
        self.assertIsNotNone(response.json()["next"])
        rows = self.client.get(self.users_url).json()["results"]
        self.assertEqual({row["username"] for row in rows}, {"westeros_admin", "officer"})
        self.assertEqual({row["country"] for row in rows}, {self.westeros.pk})
        self.assertEqual(set(rows[0]), {"user_id", "username", "country", "role"})

        self.authenticate(self.officer)
        self.assertEqual(self.client.get(self.users_url).status_code, 403)
        self.authenticate(self.headquarters)
        response = self.client.get(self.users_url)
        self.assertEqual(response.json()["count"], 4)

    def test_membership_change_takes_effect_on_the_same_token(self):
        self.authenticate(self.officer)
        self.assertEqual(self.client.get(self.records_url).json()["count"], 120)
        CountryMembership.objects.filter(user=self.officer).delete()
        self.assertEqual(self.client.get(self.records_url).json()["count"], 0)

    def test_read_and_write_limits_are_independent_and_keyed_to_the_user(self):
        with (
            patch.object(ReadThrottle, "rate", "1/min", create=True),
            patch.object(WriteThrottle, "rate", "1/min", create=True),
        ):
            self.authenticate(self.westeros_admin)
            self.assertEqual(self.client.get(self.country_list_url).status_code, 200)
            limited = self.client.get(self.records_url)
            self.assertEqual(limited.status_code, 429)
            self.assertGreater(int(limited["Retry-After"]), 0)

            payload = self.record_input(self.westeros)
            self.assertEqual(self.client.post(self.records_url, payload, format="json").status_code, 201)
            limited = self.client.post(self.records_url, payload, format="json")
            self.assertEqual(limited.status_code, 429)
            self.assertGreater(int(limited["Retry-After"]), 0)

            self.authenticate(self.officer)
            self.assertEqual(self.client.get(self.country_list_url).status_code, 200)
