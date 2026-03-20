from decimal import Decimal

from django.contrib.auth import authenticate
from django.db.models import Avg, Count, DecimalField, ExpressionWrapper, F, Max, Min, Q
from rest_framework import generics, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import apply_property_filters
from .models import Property
from .permissions import IsSuperUser
from .serializers import (
    PropertyCreateSerializer,
    PropertyDetailSerializer,
    PropertyListSerializer,
    SuperuserLoginSerializer,
    ValuationRequestSerializer,
)


def _parse_limit(raw_limit: str | None, default: int = 20) -> int:
    if raw_limit in (None, ""):
        return default
    try:
        value = int(raw_limit)
    except (TypeError, ValueError):
        return default
    return max(1, min(value, 200))


class PropertyListView(generics.ListAPIView):
    serializer_class = PropertyListSerializer

    def get_queryset(self):
        queryset = Property.objects.all()
        return apply_property_filters(queryset, self.request.query_params)


class PropertyDetailView(generics.RetrieveAPIView):
    serializer_class = PropertyDetailSerializer
    queryset = Property.objects.all()


class PropertyStatisticsView(APIView):
    def get(self, request):
        queryset = apply_property_filters(Property.objects.all(), request.query_params)

        aggregated = queryset.aggregate(
            avg_price=Avg("price_eur"),
            min_price=Min("price_eur"),
            max_price=Max("price_eur"),
            avg_area_sqm=Avg("area_sqm"),
            avg_rooms=Avg("rooms"),
        )

        count = queryset.count()
        avg_price_per_sqm = None
        if count > 0:
            total = Decimal("0.00")
            for item in queryset.only("price_eur", "area_sqm").iterator():
                total += item.price_eur / item.area_sqm
            avg_price_per_sqm = round(total / count, 2)

        response = {
            "total_properties": count,
            "avg_price": aggregated["avg_price"],
            "min_price": aggregated["min_price"],
            "max_price": aggregated["max_price"],
            "avg_area_sqm": aggregated["avg_area_sqm"],
            "avg_rooms": round(aggregated["avg_rooms"], 2) if aggregated["avg_rooms"] else None,
            "avg_price_per_sqm": avg_price_per_sqm,
        }
        return Response(response, status=status.HTTP_200_OK)


class ValuationEstimateView(APIView):
    def post(self, request):
        serializer = ValuationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        city = validated["city"]
        district = validated.get("district", "")
        property_type = validated.get("property_type")
        area_sqm = validated["area_sqm"]

        district_filter = Q(city__iexact=city)
        if district:
            district_filter &= Q(district__iexact=district)
        if property_type:
            district_filter &= Q(property_type=property_type)

        district_qs = Property.objects.filter(district_filter)

        source = "district"
        if not district_qs.exists():
            source = "city"
            city_q = Q(city__iexact=city)
            if property_type:
                city_q &= Q(property_type=property_type)
            district_qs = Property.objects.filter(city_q)

        if not district_qs.exists():
            source = "global"
            district_qs = Property.objects.all()
            if property_type:
                district_qs = district_qs.filter(property_type=property_type)

        if not district_qs.exists():
            return Response(
                {"detail": "No benchmark data available for valuation."},
                status=status.HTTP_404_NOT_FOUND,
            )

        total = Decimal("0.00")
        count = 0
        for item in district_qs.only("price_eur", "area_sqm"):
            total += item.price_eur / item.area_sqm
            count += 1
        benchmark_price_per_sqm = round(total / count, 2)
        estimated_price = round(benchmark_price_per_sqm * area_sqm, 2)

        return Response(
            {
                "benchmark_source": source,
                "benchmark_samples": count,
                "benchmark_price_per_sqm": benchmark_price_per_sqm,
                "estimated_price": estimated_price,
                "currency": "EUR",
            },
            status=status.HTTP_200_OK,
        )


class PurchaseOpportunitiesView(APIView):
    """
    Returns properties considered attractive for purchase based on:
    estimated_price > asking_price
    """

    def get(self, request):
        limit = _parse_limit(request.query_params.get("limit"), default=20)
        filtered_qs = apply_property_filters(Property.objects.all(), request.query_params)

        if not filtered_qs.exists():
            return Response({"count": 0, "results": []}, status=status.HTTP_200_OK)

        price_per_sqm_expr = ExpressionWrapper(
            F("price_eur") / F("area_sqm"),
            output_field=DecimalField(max_digits=18, decimal_places=6),
        )

        base_qs = Property.objects.all()

        district_map = {
            (row["city"], row["district"], row["property_type"]): (
                row["avg_price_per_sqm"],
                row["samples"],
            )
            for row in base_qs.values("city", "district", "property_type").annotate(
                avg_price_per_sqm=Avg(price_per_sqm_expr),
                samples=Count("id"),
            )
            if row["avg_price_per_sqm"] is not None
        }
        city_map = {
            (row["city"], row["property_type"]): (row["avg_price_per_sqm"], row["samples"])
            for row in base_qs.values("city", "property_type").annotate(
                avg_price_per_sqm=Avg(price_per_sqm_expr),
                samples=Count("id"),
            )
            if row["avg_price_per_sqm"] is not None
        }
        global_type_map = {
            row["property_type"]: (row["avg_price_per_sqm"], row["samples"])
            for row in base_qs.values("property_type").annotate(
                avg_price_per_sqm=Avg(price_per_sqm_expr),
                samples=Count("id"),
            )
            if row["avg_price_per_sqm"] is not None
        }
        global_all = base_qs.aggregate(
            avg_price_per_sqm=Avg(price_per_sqm_expr),
            samples=Count("id"),
        )

        opportunities: list[dict] = []
        for item in filtered_qs.values(
            "id",
            "title",
            "city",
            "district",
            "latitude",
            "longitude",
            "property_type",
            "rooms",
            "area_sqm",
            "price_eur",
        ):
            city = item["city"]
            district = item["district"]
            property_type = item["property_type"]
            area_sqm = item["area_sqm"]
            asking_price = item["price_eur"]

            benchmark_source = "district"
            benchmark_data = district_map.get((city, district, property_type))
            if benchmark_data is None:
                benchmark_source = "city"
                benchmark_data = city_map.get((city, property_type))
            if benchmark_data is None:
                benchmark_source = "global"
                benchmark_data = global_type_map.get(property_type)
            if benchmark_data is None and global_all["avg_price_per_sqm"] is not None:
                benchmark_source = "global_all"
                benchmark_data = (
                    global_all["avg_price_per_sqm"],
                    global_all["samples"],
                )

            if benchmark_data is None:
                continue

            benchmark_price_per_sqm, benchmark_samples = benchmark_data
            estimated_price = round(benchmark_price_per_sqm * area_sqm, 2)

            if estimated_price <= asking_price:
                continue

            upside_amount = round(estimated_price - asking_price, 2)
            upside_percent = round((upside_amount / asking_price) * Decimal("100"), 2)
            asking_price_per_sqm = round(asking_price / area_sqm, 2)

            opportunities.append(
                {
                    **item,
                    "asking_price_per_sqm": asking_price_per_sqm,
                    "benchmark_source": benchmark_source,
                    "benchmark_samples": benchmark_samples,
                    "benchmark_price_per_sqm": round(benchmark_price_per_sqm, 2),
                    "estimated_price": estimated_price,
                    "upside_amount": upside_amount,
                    "upside_percent": upside_percent,
                }
            )

        opportunities.sort(
            key=lambda row: (row["upside_percent"], row["upside_amount"]),
            reverse=True,
        )
        opportunities = opportunities[:limit]

        return Response(
            {
                "count": len(opportunities),
                "results": opportunities,
            },
            status=status.HTTP_200_OK,
        )


class SuperuserLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SuperuserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if not user:
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_superuser:
            return Response(
                {"detail": "Only superusers can access data entry."},
                status=status.HTTP_403_FORBIDDEN,
            )

        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {"token": token.key, "username": user.username},
            status=status.HTTP_200_OK,
        )


class SuperuserLogoutView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsSuperUser]

    def post(self, request):
        if request.auth:
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SuperuserPropertyCreateView(generics.CreateAPIView):
    queryset = Property.objects.all()
    serializer_class = PropertyCreateSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsSuperUser]
