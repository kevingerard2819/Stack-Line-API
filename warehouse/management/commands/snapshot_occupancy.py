from django.core.management.base import BaseCommand
from django.utils import timezone
from warehouse.models import DailyOccupancy, Location

class Command(BaseCommand):
    help = 'Record occupancy for the current UTC day. Run near 23:59 UTC for end-of-day snapshots.'
    def handle(self, *args, **options):
        DailyOccupancy.objects.update_or_create(day=timezone.localdate(), defaults={'occupied': Location.objects.filter(pallet__isnull=False).count(), 'source': 'snapshot'})
        self.stdout.write('Current UTC daily snapshot saved.')
