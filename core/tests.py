from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .access import LEP_ADMINISTRATORS
from .models import Country, CountryMembership, MembershipRole


class HealthEndpointTests(TestCase):
    def test_health_endpoint_returns_ok(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.westeros = Country.objects.create(name="Westeros", code="westeros")
        cls.essos = Country.objects.create(name="Essos", code="essos")
        cls.officer = get_user_model().objects.create_user("country_officer")
        CountryMembership.objects.create(
            user=cls.officer, country=cls.westeros, role=MembershipRole.OFFICER
        )
        cls.lep_admin = get_user_model().objects.create_user("headquarters")
        cls.lep_admin.groups.add(Group.objects.get(name=LEP_ADMINISTRATORS))

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, reverse("login") + "?next=/")

    def test_country_dashboard_renders_only_authorized_countries(self):
        self.client.force_login(self.officer)
        overview = self.client.get(reverse("dashboard"))
        self.assertContains(overview, "Westeros")
        self.assertNotContains(overview, "Essos")
        allowed = self.client.get(reverse("country-dashboard", args=[self.westeros.pk]))
        self.assertContains(allowed, "Westeros dashboard")
        denied = self.client.get(reverse("country-dashboard", args=[self.essos.pk]))
        self.assertEqual(denied.status_code, 404)

    def test_headquarters_sees_all_countries_in_central_dashboard(self):
        self.client.force_login(self.lep_admin)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Central dashboard")
        self.assertContains(response, "Westeros")
        self.assertContains(response, "Essos")
