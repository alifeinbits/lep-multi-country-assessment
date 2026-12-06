from django.db.models import Count, Q

from .models import RecordStatus


def country_statistics(countries):
    rows = countries.annotate(
        beneficiaries=Count("records"),
        registered=Count("records", filter=Q(records__status=RecordStatus.REGISTERED)),
        pending_review=Count("records", filter=Q(records__status=RecordStatus.PENDING_REVIEW)),
    ).values("id", "code", "name", "beneficiaries", "registered", "pending_review")
    return list(rows)


def central_statistics(countries):
    breakdown = country_statistics(countries)
    return {
        "beneficiaries": sum(country["beneficiaries"] for country in breakdown),
        "registered": sum(country["registered"] for country in breakdown),
        "pending_review": sum(country["pending_review"] for country in breakdown),
        "countries": breakdown,
    }
