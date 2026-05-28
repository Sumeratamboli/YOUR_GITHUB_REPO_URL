from django.urls import path
from . import views

urlpatterns = [
    # Public Portal
    path('', views.index, name='index'),
    path('api/search/', views.search_ajax, name='search_ajax'),
    path('verify/<str:certificate_id>/', views.verify_certificate, name='verify_certificate'),
    path('sample_certificates.xlsx', views.download_sample_excel, name='download_sample_excel'),
    
    # Custom Admin Dashboard
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/login/', views.admin_login_view, name='admin_login'),
    path('dashboard/logout/', views.admin_logout_view, name='admin_logout'),
    path('dashboard/upload/', views.admin_upload, name='admin_upload'),
    path('dashboard/certificates/', views.admin_list, name='admin_list'),
    path('dashboard/certificates/create/', views.admin_create, name='admin_create'),
    path('dashboard/certificates/<str:certificate_id>/delete/', views.admin_delete, name='admin_delete'),
]
