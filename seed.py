import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'job_portal.settings')
django.setup()

from django.contrib.auth import get_user_model
from jobs.models import SeekerProfile, EmployerProfile, Job, Application

User = get_user_model()

def seed_db():
    print("Seeding database...")
    
    # 1. Create Seeker
    seeker_user, created = User.objects.get_or_create(
        username="seeker1",
        defaults={
            "email": "seeker1@amdox.in",
            "first_name": "John",
            "last_name": "Doe",
            "is_seeker": True
        }
    )
    if created:
        seeker_user.set_password("testpass123")
        seeker_user.save()
        print("Created seeker user 'seeker1'")
    
    seeker_profile, created = SeekerProfile.objects.get_or_create(
        user=seeker_user,
        defaults={
            "phone": "+1 555-0199",
            "bio": "I am a passionate software engineer with 3+ years of experience working with Python, Django, and modern frontend technologies. I enjoy building responsive web apps with rich aesthetics.",
            "skills": "Python, Django, Javascript, CSS, HTML5, PostgreSQL"
        }
    )
    if created:
        print("Created seeker profile")

    # 2. Create Employer
    employer_user, created = User.objects.get_or_create(
        username="employer1",
        defaults={
            "email": "employer1@amdox.in",
            "is_employer": True
        }
    )
    if created:
        employer_user.set_password("testpass123")
        employer_user.save()
        print("Created employer user 'employer1'")

    employer_profile, created = EmployerProfile.objects.get_or_create(
        user=employer_user,
        defaults={
            "company_name": "Amdox Solutions",
            "company_website": "https://amdox.in",
            "company_description": "Amdox Solutions is a leading tech agency specializing in providing advanced web application development, system integrations, and state-of-the-art software solutions. We focus on clean architectures and premium user experiences."
        }
    )
    if created:
        print("Created employer profile")

    # 3. Create Jobs
    jobs_data = [
        {
            "title": "Full Stack Python Developer",
            "description": "We are seeking a talented Full Stack Developer proficient in Python and Django to join our dynamic team. You will be responsible for developing core application logic, designing APIs, and building fluid user interfaces.\n\nKey Qualifications:\n- Strong knowledge of Django ORM, REST APIs, and authentication flow.\n- Intermediate knowledge of modern Javascript (Vite/React) or Vanilla CSS styling.\n- Experience in writing testing suites.\n\nBenefits:\n- Flexible remote working arrangements.\n- Health insurance and wellness allowances.",
            "qualifications": "3+ years of experience in Django/Python development.\nBachelor's degree in Computer Science or equivalent experience.\nExperience with SQL databases.",
            "responsibilities": "Collaborate with product designers to implement responsive layouts.\nWrite clean, maintainable, and documentable code.\nDeploy and manage application instances on AWS/Heroku.",
            "job_type": "Full-time",
            "location": "Remote / New York",
            "salary_min": 85000,
            "salary_max": 115000,
        },
        {
            "title": "Backend Engineering Intern",
            "description": "Looking for a proactive intern eager to learn backend system development. You will work alongside senior engineers to design databases, write utility scripts, and build features for our certificate verification portals.",
            "qualifications": "Enrolled in or graduated from a technical college degree program.\nFamiliarity with python basics.\nBasic understanding of relational databases.",
            "responsibilities": "Assist in building internal tool APIs.\nReview code and participate in sprint meetings.\nWrite unit tests.",
            "job_type": "Internship",
            "location": "Boston, MA",
            "salary_min": 30000,
            "salary_max": 45000,
        },
        {
            "title": "Lead UI/UX Designer & Developer",
            "description": "Are you passionate about high-end visual design, dark modes, glassmorphism, and smooth web layouts? We need a creative lead to completely overhaul our main products' visual aesthetics.",
            "qualifications": "Experience in Figma, HTML5, and vanilla CSS transitions.\nPortfolio showing outstanding visual designs.",
            "responsibilities": "Design layout systems, style tokens, and dark theme variables.\nImplement components in HTML/CSS templates.",
            "job_type": "Contract",
            "location": "Remote",
            "salary_min": 90000,
            "salary_max": 130000,
        }
    ]

    for job_info in jobs_data:
        job, created = Job.objects.get_or_create(
            employer=employer_user,
            title=job_info["title"],
            defaults=job_info
        )
        if created:
            print(f"Created job posting: '{job.title}'")

    # 4. Create Application
    applied_job = Job.objects.filter(employer=employer_user).first()
    if applied_job:
        app, created = Application.objects.get_or_create(
            job=applied_job,
            seeker=seeker_user,
            defaults={
                "cover_letter": "Hello Amdox team, I am John Doe. I am highly interested in your software development position. I have been building apps in Python and Django for over three years. I think my background with clean CSS and web applications is a perfect fit.",
                "status": "Pending"
            }
        )
        if created:
            print("Created a sample application from John Doe to Full Stack Python Developer")

    # Create admin / superuser
    admin_user = User.objects.filter(is_superuser=True).first()
    if not admin_user:
        admin_user = User.objects.create_superuser(
            username="admin",
            email="admin@amdox.in",
            password="adminpassword"
        )
        print("Created superuser 'admin' with password 'adminpassword'")

    print("Seeding completed successfully!")

if __name__ == "__main__":
    seed_db()
