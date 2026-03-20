from decimal import Decimal, InvalidOperation

from django.db.models import QuerySet

from .models import Property


def _to_decimal(value: str | None) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(value)
    except (InvalidOperation, TypeError):
        return None


def _to_int(value: str | None) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def apply_property_filters(queryset: QuerySet[Property], params) -> QuerySet[Property]:
    city = params.get("city")
    district = params.get("district")
    property_type = params.get("property_type")
    rooms = _to_int(params.get("rooms"))
    search = params.get("search")

    min_price = _to_decimal(params.get("min_price"))
    max_price = _to_decimal(params.get("max_price"))
    min_sqm = _to_decimal(params.get("min_sqm"))
    max_sqm = _to_decimal(params.get("max_sqm"))
    min_lat = _to_decimal(params.get("min_lat"))
    max_lat = _to_decimal(params.get("max_lat"))
    min_lng = _to_decimal(params.get("min_lng"))
    max_lng = _to_decimal(params.get("max_lng"))

    if city:
        queryset = queryset.filter(city__iexact=city)
    if district:
        queryset = queryset.filter(district__iexact=district)
    if property_type:
        queryset = queryset.filter(property_type=property_type)
    if rooms is not None:
        queryset = queryset.filter(rooms=rooms)
    if min_price is not None:
        queryset = queryset.filter(price_eur__gte=min_price)
    if max_price is not None:
        queryset = queryset.filter(price_eur__lte=max_price)
    if min_sqm is not None:
        queryset = queryset.filter(area_sqm__gte=min_sqm)
    if max_sqm is not None:
        queryset = queryset.filter(area_sqm__lte=max_sqm)
    if min_lat is not None:
        queryset = queryset.filter(latitude__gte=min_lat)
    if max_lat is not None:
        queryset = queryset.filter(latitude__lte=max_lat)
    if min_lng is not None:
        queryset = queryset.filter(longitude__gte=min_lng)
    if max_lng is not None:
        queryset = queryset.filter(longitude__lte=max_lng)
    if search:
        queryset = queryset.filter(title__icontains=search)

    return queryset

