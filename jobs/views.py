from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView
from django.views.generic import View, TemplateView, CreateView, UpdateView, DeleteView, DetailView, ListView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy, reverse
from django.contrib import messages
from django.db.models import Q

from .models import User, SeekerProfile, EmployerProfile, Job, Application
from .forms import SeekerRegistrationForm, EmployerRegistrationForm, SeekerProfileForm, EmployerProfileForm, JobForm, ApplicationForm

# Mixins for Role-Based Access Control
class SeekerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_seeker

    def handle_no_permission(self):
        messages.error(self.request, "Access denied. Only Job Seekers can access this page.")
        return redirect('jobs:home')

class EmployerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_employer

    def handle_no_permission(self):
        messages.error(self.request, "Access denied. Only Employers can access this page.")
        return redirect('jobs:home')

# Home View
class HomeView(TemplateView):
    template_name = 'jobs/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['latest_jobs'] = Job.objects.filter(is_active=True)[:6]
        return context

# Auth Views
class UserLoginView(LoginView):
    template_name = 'jobs/login.html'
    
    def form_valid(self, form):
        messages.success(self.request, f"Welcome back, {form.get_user().username}!")
        return super().form_valid(form)

class UserLogoutView(View):
    def get(self, request):
        logout(request)
        messages.success(request, "You have been logged out successfully.")
        return redirect('jobs:home')

class SeekerRegisterView(CreateView):
    model = User
    form_class = SeekerRegistrationForm
    template_name = 'jobs/register_seeker.html'
    success_url = reverse_lazy('jobs:login')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Registration successful! You can now log in.")
        return response

class EmployerRegisterView(CreateView):
    model = User
    form_class = EmployerRegistrationForm
    template_name = 'jobs/register_employer.html'
    success_url = reverse_lazy('jobs:login')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Registration successful! You can now log in.")
        return response

# Profile Views
class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'jobs/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_seeker:
            profile, created = SeekerProfile.objects.get_or_create(user=user)
            context['profile'] = profile
        elif user.is_employer:
            profile, created = EmployerProfile.objects.get_or_create(user=user)
            context['profile'] = profile
        return context

class ProfileEditView(LoginRequiredMixin, View):
    template_name = 'jobs/profile_edit.html'

    def get(self, request):
        user = request.user
        if user.is_seeker:
            profile, created = SeekerProfile.objects.get_or_create(user=user)
            form = SeekerProfileForm(instance=profile)
        elif user.is_employer:
            profile, created = EmployerProfile.objects.get_or_create(user=user)
            form = EmployerProfileForm(instance=profile)
        else:
            messages.warning(request, "Please register as a seeker or employer first.")
            return redirect('jobs:home')
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        user = request.user
        if user.is_seeker:
            profile = user.seeker_profile
            form = SeekerProfileForm(request.POST, request.FILES, instance=profile)
        elif user.is_employer:
            profile = user.employer_profile
            form = EmployerProfileForm(request.POST, request.FILES, instance=profile)
        else:
            return redirect('jobs:home')

        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('jobs:profile')
        return render(request, self.template_name, {'form': form})

# Dashboard View
class DashboardView(LoginRequiredMixin, View):
    def get(self, request):
        user = request.user
        if user.is_seeker:
            applications = Application.objects.filter(seeker=user).select_related('job', 'job__employer__employer_profile')
            context = {
                'applications': applications,
            }
            return render(request, 'jobs/dashboard_seeker.html', context)
        elif user.is_employer:
            jobs = Job.objects.filter(employer=user)
            applications = Application.objects.filter(job__employer=user).select_related('job', 'seeker__seeker_profile')
            context = {
                'jobs': jobs,
                'applications': applications,
            }
            return render(request, 'jobs/dashboard_employer.html', context)
        else:
            messages.error(request, "Dashboard is only available for Job Seekers or Employers.")
            return redirect('jobs:home')

# Job CRUD Views
class JobDetailView(DetailView):
    model = Job
    template_name = 'jobs/job_detail.html'
    context_object_name = 'job'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_authenticated:
            if user.is_seeker:
                context['has_applied'] = Application.objects.filter(job=self.object, seeker=user).exists()
                if context['has_applied']:
                    context['application'] = Application.objects.get(job=self.object, seeker=user)
            elif user.is_employer and self.object.employer == user:
                context['applications'] = self.object.applications.all().select_related('seeker__seeker_profile')
        return context

class JobCreateView(EmployerRequiredMixin, CreateView):
    model = Job
    form_class = JobForm
    template_name = 'jobs/job_form.html'

    def form_valid(self, form):
        form.instance.employer = self.request.user
        messages.success(self.request, "Job posted successfully!")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('jobs:job_detail', kwargs={'pk': self.object.pk})

class JobUpdateView(EmployerRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Job
    form_class = JobForm
    template_name = 'jobs/job_form.html'

    def test_func(self):
        job = self.get_object()
        return self.request.user == job.employer

    def handle_no_permission(self):
        messages.error(self.request, "Access denied. You can only edit your own jobs.")
        return redirect('jobs:home')

    def form_valid(self, form):
        messages.success(self.request, "Job updated successfully!")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('jobs:job_detail', kwargs={'pk': self.object.pk})

class JobDeleteView(EmployerRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Job
    template_name = 'jobs/job_confirm_delete.html'
    success_url = reverse_lazy('jobs:dashboard')

    def test_func(self):
        job = self.get_object()
        return self.request.user == job.employer

    def handle_no_permission(self):
        messages.error(self.request, "Access denied. You can only delete your own jobs.")
        return redirect('jobs:home')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, "Job deleted successfully.")
        return super().delete(request, *args, **kwargs)

# Apply to Job View
class JobApplyView(SeekerRequiredMixin, View):
    template_name = 'jobs/job_apply.html'

    def get(self, request, pk):
        job = get_object_or_404(Job, pk=pk, is_active=True)
        if Application.objects.filter(job=job, seeker=request.user).exists():
            messages.info(request, "You have already applied for this job.")
            return redirect('jobs:job_detail', pk=pk)
        
        profile, created = SeekerProfile.objects.get_or_create(user=request.user)
        form = ApplicationForm()
        return render(request, self.template_name, {'job': job, 'profile': profile, 'form': form})

    def post(self, request, pk):
        job = get_object_or_404(Job, pk=pk, is_active=True)
        if Application.objects.filter(job=job, seeker=request.user).exists():
            messages.info(request, "You have already applied for this job.")
            return redirect('jobs:job_detail', pk=pk)

        form = ApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            application.job = job
            application.seeker = request.user
            if not application.resume:
                profile = request.user.seeker_profile
                if profile.resume:
                    application.resume = profile.resume
            application.save()
            messages.success(request, f"Successfully applied for {job.title}!")
            return redirect('jobs:dashboard')
        return render(request, self.template_name, {'job': job, 'form': form})

# Advanced Search and Filters
class JobSearchView(ListView):
    model = Job
    template_name = 'jobs/job_search.html'
    context_object_name = 'jobs'
    paginate_by = 10

    def get_queryset(self):
        queryset = Job.objects.filter(is_active=True)
        
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(employer__employer_profile__company_name__icontains=query)
            )

        job_type = self.request.GET.get('job_type')
        if job_type:
            queryset = queryset.filter(job_type=job_type)

        location = self.request.GET.get('location')
        if location:
            queryset = queryset.filter(location__icontains=location)

        min_salary = self.request.GET.get('min_salary')
        if min_salary:
            try:
                queryset = queryset.filter(salary_max__gte=int(min_salary))
            except ValueError:
                pass

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['job_types'] = Job.JOB_TYPES
        params = self.request.GET.copy()
        if 'page' in params:
            del params['page']
        context['query_params'] = params.urlencode()
        return context

# Application Status Update View for Employers
class ApplicationStatusUpdateView(EmployerRequiredMixin, View):
    def post(self, request, pk):
        application = get_object_or_404(Application, pk=pk, job__employer=request.user)
        status = request.POST.get('status')
        if status in ['Accepted', 'Rejected', 'Pending']:
            application.status = status
            application.save()
            messages.success(request, f"Application status for {application.seeker.first_name} {application.seeker.last_name} updated to {status}.")
        else:
            messages.error(request, "Invalid status choice.")
        return redirect('jobs:dashboard')
