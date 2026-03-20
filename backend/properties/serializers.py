from decimal import Decimal

from rest_framework import serializers

from .models import Property


class PropertyListSerializer(serializers.ModelSerializer):
    price_per_sqm = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = (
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
            "price_per_sqm",
        )

    def get_price_per_sqm(self, obj: Property) -> Decimal:
        return round(obj.price_eur / obj.area_sqm, 2)


class PropertyDetailSerializer(PropertyListSerializer):
    class Meta(PropertyListSerializer.Meta):
        fields = PropertyListSerializer.Meta.fields + (
            "address",
            "description",
            "created_at",
            "updated_at",
        )


class ValuationRequestSerializer(serializers.Serializer):
    city = serializers.CharField(max_length=100)
    district = serializers.CharField(max_length=100, required=False, allow_blank=True)
    property_type = serializers.ChoiceField(
        choices=Property.PropertyType.choices, required=False, allow_null=True
    )
    area_sqm = serializers.DecimalField(max_digits=8, decimal_places=2, min_value=1)


class SuperuserLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)


class PropertyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Property
        fields = (
            "id",
            "title",
            "description",
            "city",
            "district",
            "address",
            "latitude",
            "longitude",
            "property_type",
            "rooms",
            "area_sqm",
            "price_eur",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")
