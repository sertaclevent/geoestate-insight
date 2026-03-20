from django.urls import path

from .views import (
    PropertyDetailView,
    PropertyListView,
    PropertyStatisticsView,
    PurchaseOpportunitiesView,
    SuperuserLoginView,
    SuperuserLogoutView,
    SuperuserPropertyCreateView,
    ValuationEstimateView,
)

urlpatterns = [
    path("properties/", PropertyListView.as_view(), name="property-list"),
    path("properties/<int:pk>/", PropertyDetailView.as_view(), name="property-detail"),
    path("statistics/", PropertyStatisticsView.as_view(), name="property-statistics"),
    path("opportunities/", PurchaseOpportunitiesView.as_view(), name="property-opportunities"),
    path("valuation/", ValuationEstimateView.as_view(), name="property-valuation"),
    path("auth/superuser-login/", SuperuserLoginView.as_view(), name="superuser-login"),
    path("auth/superuser-logout/", SuperuserLogoutView.as_view(), name="superuser-logout"),
    path("admin/properties/", SuperuserPropertyCreateView.as_view(), name="superuser-property-create"),
]
