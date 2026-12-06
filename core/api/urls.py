from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("countries/", views.CountryList.as_view(), name="countries"),
    path("countries/<int:country_id>/", views.CountryDetail.as_view(), name="country-detail"),
    path("dashboard/", views.CentralDashboard.as_view(), name="central-dashboard"),
    path(
        "countries/<int:country_id>/dashboard/",
        views.CountryDashboard.as_view(),
        name="country-dashboard",
    ),
    path("records/", views.RecordList.as_view(), name="records"),
    path("users/", views.UserDirectory.as_view(), name="users"),
]
