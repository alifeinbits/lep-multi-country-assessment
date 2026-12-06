from django.conf import settings
from django.db import models


class MembershipRole(models.TextChoices):
    ADMINISTRATOR = "administrator", "Country administrator"
    OFFICER = "officer", "Country officer"


class RecordStatus(models.TextChoices):
    REGISTERED = "registered", "Registered"
    PENDING_REVIEW = "pending_review", "Pending review"


class Country(models.Model):
    name = models.CharField(max_length=100)
    code = models.SlugField(max_length=32, unique=True)
    requires_registration_review = models.BooleanField(default=False)

    class Meta:
        ordering = ["name", "pk"]
        verbose_name_plural = "countries"

    def __str__(self):
        return self.name

    @property
    def initial_record_status(self):
        if self.requires_registration_review:
            return RecordStatus.PENDING_REVIEW
        return RecordStatus.REGISTERED


class CountryMembership(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="country_memberships"
    )
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="memberships")
    role = models.CharField(max_length=16, choices=MembershipRole.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "country"], name="unique_user_country_membership"
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=MembershipRole.values),
                name="valid_country_membership_role",
            ),
        ]
        indexes = [models.Index(fields=["country", "role"], name="membership_country_role")]

    def __str__(self):
        return f"{self.user} / {self.country} ({self.get_role_display()})"


class OperationalRecord(models.Model):
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="records")
    beneficiary_reference = models.CharField(max_length=64)
    district = models.CharField(max_length=100)
    program = models.CharField(max_length=100)
    status = models.CharField(max_length=16, choices=RecordStatus.choices)
    registration_date = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["country", "beneficiary_reference"], name="unique_country_beneficiary"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=RecordStatus.values), name="valid_record_status"
            ),
        ]
        indexes = [
            models.Index(
                fields=["country", "registration_date"], name="record_country_date"
            ),
            models.Index(
                fields=["country", "status", "registration_date"], name="record_country_status_date"
            ),
        ]

    def __str__(self):
        return f"{self.country.code} / {self.beneficiary_reference}"
