from django.utils.functional import cached_property

from .models import Country, CountryMembership, MembershipRole, OperationalRecord

LEP_ADMINISTRATORS = "LEP Administrators"


class CountryAccess:
    def __init__(self, user):
        self.user = user

    @cached_property
    def is_lep_administrator(self):
        return self.user.groups.filter(name=LEP_ADMINISTRATORS).exists()

    def countries(self):
        if self.is_lep_administrator:
            return Country.objects.all()
        return Country.objects.filter(memberships__user=self.user)

    def records(self):
        return OperationalRecord.objects.filter(country__in=self.countries())

    def administered_countries(self):
        return Country.objects.filter(
            memberships__user=self.user, memberships__role=MembershipRole.ADMINISTRATOR
        )

    def directory(self):
        if self.is_lep_administrator:
            return CountryMembership.objects.all()
        return CountryMembership.objects.filter(country__in=self.administered_countries())
