from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import Pallet, User

class PalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pallet
        fields = ['id', 'number', 'barcode', 'product', 'quantity', 'loaded_at']

class LoadSerializer(serializers.Serializer):
    number = serializers.RegexField(r'^[A-Za-z0-9][A-Za-z0-9._-]*$', max_length=40)
    barcode = serializers.RegexField(r'^[A-Za-z0-9][A-Za-z0-9._-]*$', max_length=80)
    product = serializers.CharField(max_length=120, allow_blank=False)
    quantity = serializers.IntegerField(min_value=1, max_value=1000000)
    location = serializers.RegexField(r'^[A-E][1-5]$')
    def validate_location(self, value):
        if value == 'A1':
            raise serializers.ValidationError('A1 is the transfer point, not storage.')
        return value
    def validate_number(self, value):
        return value.upper()
    def validate_barcode(self, value):
        return value.upper()

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, max_length=128, trim_whitespace=False)
    role = serializers.ChoiceField(choices=['auditor', 'technician'])
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'role', 'is_active', 'password']
        read_only_fields = ['id']
        extra_kwargs = {'first_name': {'max_length': 80}}
    def validate(self, attrs):
        if self.instance is None and not attrs.get('password'):
            raise serializers.ValidationError({'password': 'A password is required.'})
        if self.instance and self.instance.role == 'admin':
            raise serializers.ValidationError('Admin accounts are managed through a trusted operator, not this form.')
        if 'password' in attrs:
            candidate = self.instance or User(username=attrs.get('username', ''), first_name=attrs.get('first_name', ''))
            try:
                validate_password(attrs['password'], candidate)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({'password': exc.messages})
        return attrs
    def create(self, validated_data):
        password = validated_data.pop('password')
        return User.objects.create_user(password=password, **validated_data)
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save(update_fields=['password'])
        if password or not instance.is_active or 'role' in validated_data:
            instance.auth_token.delete() if hasattr(instance, 'auth_token') else None
        return instance

def user_data(user):
    return {'id': user.id, 'username': user.username, 'first_name': user.first_name, 'role': user.role, 'is_active': user.is_active}
