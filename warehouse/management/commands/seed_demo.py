import os
from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from warehouse.models import User, Location, Pallet, Shuttle, Movement, DailyOccupancy

class Command(BaseCommand):
    help = 'Idempotently create demo users, the warehouse, and reproducible synthetic history. Never resets stock.'
    @transaction.atomic
    def handle(self, *args, **options):
        credentials = []
        for role in ['admin', 'auditor', 'technician']:
            prefix = f'EVAL_{role.upper()}'
            username, password = os.environ.get(f'{prefix}_USERNAME'), os.environ.get(f'{prefix}_PASSWORD')
            if not username or not password:
                raise CommandError(f'Provide {prefix}_USERNAME and {prefix}_PASSWORD. There are no default passwords.')
            if not 12 <= len(password) <= 128 or any(c.isspace() for c in password):
                raise CommandError(f'{prefix}_PASSWORD must be 12–128 characters without whitespace.')
            credentials.append((role, username, password))
        usernames = [item[1] for item in credentials]
        if len(set(usernames)) != 3:
            raise CommandError('Demo usernames must be different.')
        for role, username, password in credentials:
            user, _ = User.objects.get_or_create(username=username, defaults={'role': role, 'first_name': f'Demo {role.title()}'})
            if user.role != role:
                raise CommandError(f'Existing username has a different role: {username}. No changes saved.')
            user.is_active = True
            user.set_password(password)
            user.save()
            if hasattr(user, 'auth_token'):
                user.auth_token.delete()
        first_setup = not Location.objects.exists()
        for column in 'ABCDE':
            for row in range(1, 6):
                code = f'{column}{row}'
                if code != 'A1':
                    Location.objects.get_or_create(code=code)
        Shuttle.objects.get_or_create(identifier='SH-001', defaults={'status': 'Ready', 'battery': 86})
        if first_setup:
            products = [('A2', 'Precision bearings', 240), ('A3', 'Control modules', 48), ('A5', 'Cable assemblies', 120), ('B1', 'Hydraulic valves', 36), ('B3', 'Safety equipment', 80), ('B4', 'Steel fasteners', 600), ('C2', 'Sensor kits', 64), ('C3', 'Motor assemblies', 24), ('C5', 'Packaging supplies', 300), ('D1', 'Power supplies', 72), ('D4', 'Drive belts', 160), ('E2', 'Filter cartridges', 96), ('E4', 'Pneumatic fittings', 200), ('E5', 'Mounting brackets', 180)]
            actor = User.objects.get(username=credentials[2][1])
            for i, (code, product, quantity) in enumerate(products, 1):
                pallet = Pallet.objects.create(number=f'PLT-{1000+i}', barcode=f'STL-{100000+i}', product=product, quantity=quantity)
                Location.objects.filter(code=code).update(pallet=pallet)
                Movement.objects.create(action='load', pallet=pallet, location_id=code, actor=actor)
        today = timezone.localdate()
        for days_ago, count in zip(range(6, 0, -1), [8, 11, 10, 15, 12, 14]):
            DailyOccupancy.objects.get_or_create(day=today - timedelta(days=days_ago), defaults={'occupied': count, 'source': 'sample'})
        self.stdout.write(self.style.SUCCESS('Demo accounts and warehouse prepared. Existing stock preserved.'))
