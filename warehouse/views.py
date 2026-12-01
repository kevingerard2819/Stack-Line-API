from datetime import timedelta
from django.contrib.auth import authenticate
from django.db import transaction, IntegrityError, connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from .models import Location, Pallet, Shuttle, Movement, DailyOccupancy, User
from .permissions import StockPermission, AuditPermission, AdminPermission
from .serializers import LoadSerializer, PalletSerializer, UserSerializer, user_data

def health(request):
    with connection.cursor() as cursor:
        cursor.execute('SELECT 1')
    return JsonResponse({'status': 'ok', 'service': 'stackline-api'})

class LoginThrottle(AnonRateThrottle):
    scope = 'login'

class Login(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]
    def post(self, request):
        username, password = request.data.get('username'), request.data.get('password')
        if not isinstance(username, str) or not isinstance(password, str) or len(username) > 150 or len(password) > 128:
            return Response({'detail': 'Enter a valid username and password.'}, status=400)
        user = authenticate(username=username, password=password)
        if not user:
            return Response({'detail': 'Incorrect username or password.'}, status=401)
        token, _ = Token.objects.get_or_create(user=user)
        if token.created < timezone.now() - timedelta(hours=12):
            token.delete()
            token = Token.objects.create(user=user)
        return Response({'token': token.key, 'user': user_data(user)})

class Logout(APIView):
    def post(self, request):
        request.auth.delete()
        return Response(status=204)

class Me(APIView):
    def get(self, request):
        return Response(user_data(request.user))

class Warehouse(APIView):
    def get(self, request):
        locations = Location.objects.select_related('pallet').all()
        rows = [{'code': item.code, 'pallet': PalletSerializer(item.pallet).data if item.pallet_id else None} for item in locations]
        movements = Movement.objects.select_related('pallet', 'actor').all()[:12]
        shuttle = Shuttle.objects.order_by('id').first()
        return Response({
            'locations': rows, 'occupied': sum(row['pallet'] is not None for row in rows), 'capacity': 24,
            'user': user_data(request.user), 'updated_at': timezone.now(),
            'shuttle': {'identifier': shuttle.identifier, 'status': shuttle.status, 'battery': shuttle.battery} if shuttle else None,
            'movements': [{'id': m.id, 'action': m.action, 'number': m.pallet.number, 'product': m.pallet.product, 'location': m.location_id, 'actor': m.actor.username, 'created_at': m.created_at} for m in movements],
        })

class Load(APIView):
    permission_classes = [StockPermission]
    def post(self, request):
        serializer = LoadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data.copy()
        code = values.pop('location')
        if not Location.objects.filter(code=code).exists():
            raise serializers.ValidationError({'location': 'Unknown storage location.'})
        try:
            with transaction.atomic():
                pallet = Pallet.objects.create(**values)
                claimed = Location.objects.filter(code=code, pallet__isnull=True).update(pallet=pallet)
                if not claimed:
                    raise serializers.ValidationError({'location': 'This location is occupied. Choose a free location.'})
                Movement.objects.create(action='load', pallet=pallet, location_id=code, actor=request.user)
        except IntegrityError:
            return Response({'detail': 'Pallet number or barcode already exists. Use a unique identifier, including for previously unloaded pallets.'}, status=409)
        return Response(PalletSerializer(pallet).data, status=status.HTTP_201_CREATED)

class Unload(APIView):
    permission_classes = [StockPermission]
    def post(self, request):
        class Input(serializers.Serializer):
            location = serializers.RegexField(r'^[A-E][1-5]$')
            pallet_id = serializers.IntegerField(min_value=1)
        serializer = Input(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data['location']
        pallet_id = serializer.validated_data['pallet_id']
        with transaction.atomic():
            released = Location.objects.filter(code=code, pallet_id=pallet_id).update(pallet=None)
            if not released:
                return Response({'detail': 'The location changed or is already empty. Refresh before unloading.'}, status=409)
            Pallet.objects.filter(pk=pallet_id).update(unloaded_at=timezone.now())
            Movement.objects.create(action='unload', pallet_id=pallet_id, location_id=code, actor=request.user)
        return Response({'detail': f'Pallet unloaded from {code}. It has left warehouse stock.'})

class Analytics(APIView):
    permission_classes = [AuditPermission]
    def get(self, request):
        today = timezone.localdate()
        records = {x.day: x for x in DailyOccupancy.objects.filter(day__gte=today - timedelta(days=6), day__lt=today)}
        occupied = Location.objects.filter(pallet__isnull=False).count()
        history = []
        for days_ago in range(6, -1, -1):
            day = today - timedelta(days=days_ago)
            item = records.get(day)
            count = occupied if days_ago == 0 else item.occupied if item else None
            history.append({'day': day.isoformat(), 'occupied': count, 'free': 24 - count if count is not None else None, 'source': 'live' if days_ago == 0 else item.source if item else 'missing'})
        return Response({'history': history, 'occupied': occupied, 'free': 24 - occupied, 'total_movements': Movement.objects.count(), 'total_units': sum(Location.objects.filter(pallet__isnull=False).values_list('pallet__quantity', flat=True))})

class Users(APIView):
    permission_classes = [AdminPermission]
    def get(self, request):
        return Response([user_data(user) for user in User.objects.order_by('username')])
    def post(self, request):
        serializer = UserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(user_data(serializer.save()), status=201)

class UserDetail(APIView):
    permission_classes = [AdminPermission]
    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return Response(user_data(serializer.save()))
