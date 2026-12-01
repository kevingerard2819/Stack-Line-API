from django.urls import path
from warehouse import views

urlpatterns = [
    path('', views.health), path('health/', views.health),
    path('api/auth/login/', views.Login.as_view()),
    path('api/auth/logout/', views.Logout.as_view()),
    path('api/auth/me/', views.Me.as_view()),
    path('api/warehouse/', views.Warehouse.as_view()),
    path('api/loads/', views.Load.as_view()),
    path('api/unloads/', views.Unload.as_view()),
    path('api/analytics/', views.Analytics.as_view()),
    path('api/users/', views.Users.as_view()),
    path('api/users/<int:pk>/', views.UserDetail.as_view()),
]
