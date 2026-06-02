from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from Pelelangan import views as pelelangan_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('loginadmin/', pelelangan_views.login_admin, name='loginadmin'),
    path('dashboard/', pelelangan_views.dashboard, name='dashboard'),
    path('logout/', pelelangan_views.logout_admin, name='logout'),
    path('dashboard-admin/', pelelangan_views.dashboard, name='admin_dashboard'),
    
    # NASABAH URL (PUBLIK - TIDAK BUTUH LOGIN)
    path('nasabah/dashboard/', pelelangan_views.nasabah_dashboard, name='nasabah_dashboard'),
    path('nasabah/ajukan-minat/', pelelangan_views.ajukan_minat, name='ajukan_minat'),
    
    # Root redirect ke dashboard nasabah (PUBLIK)
    path('', pelelangan_views.nasabah_dashboard, name='home'),

    path('', include('Pelelangan.urls')),
]