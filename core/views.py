from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from .access import CountryAccess
from .statistics import central_statistics, country_statistics


@never_cache
@login_required
def dashboard(request):
    access = CountryAccess(request.user)
    if access.is_lep_administrator:
        summary = central_statistics(access.countries())
        context = {"summary": summary, "countries": summary["countries"]}
    else:
        context = {"countries": country_statistics(access.countries())}
    return render(request, "core/dashboard.html", context)


@never_cache
@login_required
def country_dashboard(request, country_id):
    access = CountryAccess(request.user)
    countries = country_statistics(access.countries().filter(pk=country_id))
    if not countries:
        raise Http404
    return render(
        request, "core/dashboard.html", {"countries": countries, "country": countries[0]}
    )


def health(request):
    return JsonResponse({"status": "ok"})
