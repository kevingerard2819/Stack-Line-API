from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        AUDITOR = 'auditor', 'Auditor'
        TECHNICIAN = 'technician', 'Technician'
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.AUDITOR)


class Pallet(models.Model):
    number = models.CharField(max_length=40, unique=True)
    barcode = models.CharField(max_length=80, unique=True)
    product = models.CharField(max_length=120)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(1000000)])
    loaded_at = models.DateTimeField(auto_now_add=True)
    unloaded_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(quantity__gte=1) & Q(quantity__lte=1000000), name='valid_quantity')]


class Location(models.Model):
    code = models.CharField(max_length=2, primary_key=True)
    pallet = models.OneToOneField(Pallet, on_delete=models.PROTECT, null=True, blank=True, related_name='location')
    class Meta:
        ordering = ['code']
        constraints = [models.CheckConstraint(condition=Q(code__regex=r'^[A-E][1-5]$') & ~Q(code='A1'), name='storage_location_only')]


class Shuttle(models.Model):
    identifier = models.CharField(max_length=32, unique=True)
    status = models.CharField(max_length=32, default='Ready')
    battery = models.PositiveSmallIntegerField(validators=[MaxValueValidator(100)])
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(battery__lte=100), name='valid_battery')]


class Movement(models.Model):
    action = models.CharField(max_length=6, choices=[('load', 'Load'), ('unload', 'Unload')])
    pallet = models.ForeignKey(Pallet, on_delete=models.PROTECT)
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    actor = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at', '-id']


class DailyOccupancy(models.Model):
    day = models.DateField(unique=True)
    occupied = models.PositiveSmallIntegerField(validators=[MaxValueValidator(24)])
    source = models.CharField(max_length=16, default='sample')
    class Meta:
        ordering = ['day']
        constraints = [models.CheckConstraint(condition=Q(occupied__lte=24), name='valid_occupancy')]
