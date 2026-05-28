from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, SeekerProfile, EmployerProfile, Job, Application

class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Role Information', {'fields': ('is_seeker', 'is_employer')}),
    )
    list_display = ['username', 'email', 'is_seeker', 'is_employer', 'is_staff']

admin.site.register(User, CustomUserAdmin)
admin.site.register(SeekerProfile)
admin.site.register(EmployerProfile)

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'employer', 'job_type', 'location', 'created_at', 'is_active']
    list_filter = ['job_type', 'is_active', 'created_at']
    search_fields = ['title', 'description', 'location']

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ['job', 'seeker', 'status', 'applied_at']
    list_filter = ['status', 'applied_at']
    search_fields = ['job__title', 'seeker__username']
