from django.db import OperationalError
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_handler

def exception_handler(exc, context):
    if isinstance(exc, OperationalError) and 'locked' in str(exc).lower():
        return Response({'detail': 'Warehouse is busy. Refresh and try again.'}, status=409)
    return drf_handler(exc, context)
