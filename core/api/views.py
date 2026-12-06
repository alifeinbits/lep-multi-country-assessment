from django.db import IntegrityError, transaction
from django.utils.functional import cached_property
from rest_framework import generics
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response

from core.access import CountryAccess
from core.statistics import central_statistics, country_statistics

from .serializers import CountrySerializer, DirectoryEntrySerializer, RecordFilters, RecordSerializer
from .throttles import ReadThrottle, WriteThrottle


class ApiPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100


class TenantApiView(generics.GenericAPIView):
    @cached_property
    def access(self):
        return CountryAccess(self.request.user)

    def get_throttles(self):
        if self.request.method in SAFE_METHODS:
            return [ReadThrottle()]
        return [WriteThrottle()]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "no-store"
        return response


class CountryList(TenantApiView, generics.ListAPIView):
    serializer_class = CountrySerializer

    def get_queryset(self):
        return self.access.countries()


class CountryDetail(TenantApiView, generics.RetrieveAPIView):
    serializer_class = CountrySerializer
    lookup_url_kwarg = "country_id"

    def get_queryset(self):
        return self.access.countries()


class CentralDashboard(TenantApiView):
    def get(self, request):
        if not self.access.is_lep_administrator:
            raise PermissionDenied("The central dashboard requires the LEP administrator role.")
        return Response(central_statistics(self.access.countries()))


class CountryDashboard(TenantApiView):
    def get(self, request, country_id):
        countries = self.access.countries().filter(pk=country_id)
        # The existence check and counts both use the scoped queryset.
        rows = country_statistics(countries)
        if not rows:
            raise NotFound()
        return Response(rows[0])


class RecordList(TenantApiView, generics.ListCreateAPIView):
    serializer_class = RecordSerializer
    pagination_class = ApiPagination

    def get_queryset(self):
        filters = RecordFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        field_lookups = {
            "country": "country_id",
            "status": "status",
            "program": "program",
            "registered_from": "registration_date__gte",
            "registered_to": "registration_date__lte",
        }
        conditions = {field_lookups[key]: value for key, value in filters.validated_data.items()}
        return self.access.records().filter(**conditions).order_by("-registration_date", "-pk")

    def perform_create(self, serializer):
        country_id = serializer.validated_data["country_id"]
        country = self.access.administered_countries().filter(pk=country_id).first()
        if country is None:
            raise PermissionDenied("Record creation requires administration of the submitted country.")

        try:
            with transaction.atomic():
                serializer.save(status=country.initial_record_status)
        except IntegrityError:
            reference = serializer.validated_data["beneficiary_reference"]
            if country.records.filter(beneficiary_reference=reference).exists():
                raise ValidationError(
                    {"beneficiary_reference": "This reference already exists in the country."}
                ) from None
            raise


class UserDirectory(TenantApiView, generics.ListAPIView):
    serializer_class = DirectoryEntrySerializer
    pagination_class = ApiPagination

    def get_queryset(self):
        if not self.access.is_lep_administrator and not self.access.administered_countries().exists():
            raise PermissionDenied("The directory requires a country or LEP administrator role.")
        return self.access.directory().select_related("user").order_by("country_id", "user_id")
