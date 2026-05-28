import json
import os
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, Http404, FileResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Count
from django.utils.timezone import now
from datetime import timedelta
from django.conf import settings

from .models import Certificate, VerificationLog
from .parser import parse_certificate_excel

# Helper: check if user is admin
def is_admin(user):
    return user.is_authenticated and user.is_staff

# ----------------------------------------------------
# PUBLIC PORTAL VIEWS
# ----------------------------------------------------

def index(request):
    """Renders the beautiful glassmorphic home portal with the search bar."""
    return render(request, 'verification/index.html')


def search_ajax(request):
    """AJAX endpoint for instant certificate verification."""
    query = request.GET.get('q', '').strip()
    if not query:
        return JsonResponse({'found': False, 'message': 'No query provided.'})
    
    try:
        # Search by exact ID (case-insensitive)
        cert = Certificate.objects.get(certificate_id__iexact=query, is_active=True)
        return JsonResponse({
            'found': True,
            'certificate_id': cert.certificate_id,
            'student_name': cert.student_name,
            'student_email': cert.student_email or 'N/A',
            'internship_domain': cert.internship_domain,
            'start_date': cert.start_date.strftime('%B %d, %Y'),
            'end_date': cert.end_date.strftime('%B %d, %Y'),
            'grade': cert.grade or 'N/A',
            'verification_url': f"/verify/{cert.certificate_id}/"
        })
    except Certificate.DoesNotExist:
        return JsonResponse({'found': False, 'message': 'Certificate not found. Please verify the ID.'})


def verify_certificate(request, certificate_id):
    """Renders a high-fidelity dynamic certificate page and logs verification."""
    cert = get_object_or_404(Certificate, certificate_id__iexact=certificate_id, is_active=True)
    
    # Extract IP address
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
        
    user_agent = request.META.get('HTTP_USER_AGENT', 'Unknown')
    
    # Log verification attempt (only if not accessed by the logged in admin to avoid self-pollution)
    if not is_admin(request.user):
        VerificationLog.objects.create(
            certificate=cert,
            ip_address=ip,
            user_agent=user_agent
        )
        
    # Absolute URL for QR Code generation (points back to this view)
    # We will build a dynamic QR Code client side using the standard public url
    scheme = 'https' if request.is_secure() else 'http'
    verification_url = f"{scheme}://{request.get_host()}/verify/{cert.certificate_id}/"
    
    context = {
        'certificate': cert,
        'verification_url': verification_url,
        'verification_time': now(),
    }
    return render(request, 'verification/certificate.html', context)


def download_sample_excel(request):
    """Serves the generated sample Excel spreadsheet directly."""
    file_path = os.path.join(settings.BASE_DIR, 'sample_certificates.xlsx')
    if os.path.exists(file_path):
        response = FileResponse(open(file_path, 'rb'), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="sample_certificates.xlsx"'
        return response
    raise Http404("Sample template file not found.")


# ----------------------------------------------------
# ADMIN PORTAL VIEWS
# ----------------------------------------------------

def admin_login_view(request):
    """Bespoke Login page for custom Admin Dashboard."""
    if is_admin(request.user):
        return redirect('admin_dashboard')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('admin_dashboard')
        else:
            messages.error(request, "Invalid admin credentials.")
            
    return render(request, 'verification/admin/login.html')


def admin_logout_view(request):
    """Logs out admin and redirects to home."""
    logout(request)
    messages.info(request, "Logged out successfully.")
    return redirect('index')


@login_required(login_url='admin_login')
@user_passes_test(is_admin, login_url='admin_login')
def admin_dashboard(request):
    """Renders analytics, recent activities, and stats charts."""
    # Key Stats
    total_certs = Certificate.objects.count()
    active_certs = Certificate.objects.filter(is_active=True).count()
    total_verifications = VerificationLog.objects.count()
    
    # Verification history of last 7 days for line chart
    today = now().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    verification_counts = []
    day_labels = []
    
    for day in days:
        count = VerificationLog.objects.filter(verified_at__date=day).count()
        verification_counts.append(count)
        day_labels.append(day.strftime('%a')) # E.g., 'Mon', 'Tue'
        
    # Domain distribution for doughnut chart
    domain_data = (
        Certificate.objects.values('internship_domain')
        .annotate(count=Count('certificate_id'))
        .order_by('-count')[:5]
    )
    
    # Recent Activities
    recent_verifications = VerificationLog.objects.select_related('certificate').order_by('-verified_at')[:8]
    recent_certificates = Certificate.objects.order_by('-issue_date')[:5]
    
    context = {
        'total_certs': total_certs,
        'active_certs': active_certs,
        'total_verifications': total_verifications,
        'recent_verifications': recent_verifications,
        'recent_certificates': recent_certificates,
        'day_labels': json.dumps(day_labels),
        'verification_counts': json.dumps(verification_counts),
        'domain_labels': json.dumps([item['internship_domain'] for item in domain_data]),
        'domain_counts': json.dumps([item['count'] for item in domain_data]),
    }
    return render(request, 'verification/admin/dashboard.html', context)


@login_required(login_url='admin_login')
@user_passes_test(is_admin, login_url='admin_login')
def admin_upload(request):
    """Excel uploading page and AJAX parser endpoint."""
    if request.method == 'POST' and request.FILES.get('file'):
        uploaded_file = request.FILES['file']
        
        # Save temp file
        temp_dir = os.path.join(settings.BASE_DIR, 'media', 'temp')
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = os.path.join(temp_dir, uploaded_file.name)
        
        with open(temp_path, 'wb+') as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)
                
        # Parse Excel
        result = parse_certificate_excel(temp_path)
        
        # Clean up temp file
        try:
            os.remove(temp_path)
        except Exception:
            pass
            
        return JsonResponse(result)
        
    return render(request, 'verification/admin/upload.html')


@login_required(login_url='admin_login')
@user_passes_test(is_admin, login_url='admin_login')
def admin_list(request):
    """Interactive certificate catalog showing all records with filters."""
    query = request.GET.get('q', '').strip()
    domain = request.GET.get('domain', '').strip()
    
    certs = Certificate.objects.all()
    if query:
        certs = certs.filter(
            student_name__icontains=query
        ) | certs.filter(
            certificate_id__icontains=query
        ) | certs.filter(
            student_email__icontains=query
        )
        
    if domain:
        certs = certs.filter(internship_domain=domain)
        
    # Get all unique domains for filter dropdown
    domains = Certificate.objects.values_list('internship_domain', flat=True).distinct()
    
    context = {
        'certificates': certs,
        'domains': domains,
        'selected_domain': domain,
        'search_query': query,
    }
    return render(request, 'verification/admin/list.html', context)


@login_required(login_url='admin_login')
@user_passes_test(is_admin, login_url='admin_login')
def admin_create(request):
    """Renders manual creation form and processes creation."""
    if request.method == 'POST':
        cert_id = request.POST.get('certificate_id', '').strip()
        name = request.POST.get('student_name', '').strip()
        email = request.POST.get('student_email', '').strip() or None
        domain = request.POST.get('internship_domain', '').strip()
        start = request.POST.get('start_date', '').strip()
        end = request.POST.get('end_date', '').strip()
        grade = request.POST.get('grade', '').strip() or None
        
        errors = []
        if not cert_id: errors.append("Certificate ID is required.")
        if not name: errors.append("Student Name is required.")
        if not domain: errors.append("Internship Domain is required.")
        if not start: errors.append("Start Date is required.")
        if not end: errors.append("End Date is required.")
        
        if Certificate.objects.filter(certificate_id=cert_id).exists():
            errors.append(f"Certificate ID '{cert_id}' already exists.")
            
        if start and end and start > end:
            errors.append("Start date cannot be after End date.")
            
        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'verification/admin/create.html', {
                'certificate_id': cert_id,
                'student_name': name,
                'student_email': email or '',
                'internship_domain': domain,
                'start_date': start,
                'end_date': end,
                'grade': grade or '',
            })
            
        try:
            Certificate.objects.create(
                certificate_id=cert_id,
                student_name=name,
                student_email=email,
                internship_domain=domain,
                start_date=start,
                end_date=end,
                grade=grade
            )
            messages.success(request, f"Certificate {cert_id} created successfully!")
            return redirect('admin_list')
        except Exception as e:
            messages.error(request, f"Failed to create certificate: {str(e)}")
            
    return render(request, 'verification/admin/create.html')


@login_required(login_url='admin_login')
@user_passes_test(is_admin, login_url='admin_login')
def admin_delete(request, certificate_id):
    """Deletes a certificate."""
    cert = get_object_or_404(Certificate, certificate_id=certificate_id)
    cert.delete()
    messages.success(request, f"Certificate {certificate_id} has been deleted.")
    return redirect('admin_list')
