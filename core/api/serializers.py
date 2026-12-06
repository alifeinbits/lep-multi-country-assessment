from rest_framework import serializers

from core.models import Country, CountryMembership, OperationalRecord, RecordStatus

# Django's BigAutoField uses signed 64-bit integers on both supported databases.
MAX_COUNTRY_ID = 2**63 - 1


class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ("id", "name", "code", "requires_registration_review")


class RecordSerializer(serializers.ModelSerializer):
    country = serializers.IntegerField(source="country_id", min_value=1, max_value=MAX_COUNTRY_ID)
    status = serializers.ChoiceField(choices=RecordStatus.choices, read_only=True)

    class Meta:
        model = OperationalRecord
        fields = (
            "id", "country", "beneficiary_reference", "district", "program", "status",
            "registration_date",
        )
        # The database enforces uniqueness after the caller's write scope is checked.
        validators = []


class RecordFilters(serializers.Serializer):
    country = serializers.IntegerField(min_value=1, max_value=MAX_COUNTRY_ID, required=False)
    status = serializers.ChoiceField(choices=RecordStatus.choices, required=False)
    program = serializers.CharField(max_length=100, required=False)
    registered_from = serializers.DateField(required=False)
    registered_to = serializers.DateField(required=False)

    def validate(self, data):
        start = data.get("registered_from")
        end = data.get("registered_to")
        if start and end and start > end:
            raise serializers.ValidationError(
                {"registered_to": "End date must be on or after the start date."}
            )
        return data


class DirectoryEntrySerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    country = serializers.IntegerField(source="country_id", read_only=True)

    class Meta:
        model = CountryMembership
        fields = ("user_id", "username", "country", "role")
