from django.urls import path
from . import views

app_name = 'jobs'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('login/', views.UserLoginView.as_view(), name='login'),
    path('logout/', views.UserLogoutView.as_view(), name='logout'),
    path('register/seeker/', views.SeekerRegisterView.as_view(), name='register_seeker'),
    path('register/employer/', views.EmployerRegisterView.as_view(), name='register_employer'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/edit/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('jobs/new/', views.JobCreateView.as_view(), name='job_create'),
    path('jobs/<int:pk>/', views.JobDetailView.as_view(), name='job_detail'),
    path('jobs/<int:pk>/edit/', views.JobUpdateView.as_view(), name='job_edit'),
    path('jobs/<int:pk>/delete/', views.JobDeleteView.as_view(), name='job_delete'),
    path('jobs/<int:pk>/apply/', views.JobApplyView.as_view(), name='job_apply'),
    path('search/', views.JobSearchView.as_view(), name='job_search'),
    path('applications/<int:pk>/status/', views.ApplicationStatusUpdateView.as_view(), name='application_status_update'),
]
