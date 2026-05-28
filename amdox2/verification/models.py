import uuid
from django.db import models

class Certificate(models.Model):
    certificate_id = models.CharField(
        max_length=50, 
        unique=True, 
        primary_key=True,
        help_text="Unique custom certificate identifier (e.g. CERT-2026-0001)"
    )
    student_name = models.CharField(max_length=255)
    student_email = models.EmailField(blank=True, null=True)
    internship_domain = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField()
    grade = models.CharField(max_length=50, blank=True, null=True)
    issue_date = models.DateField(auto_now_add=True)
    verification_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.certificate_id} - {self.student_name} ({self.internship_domain})"

    class Meta:
        ordering = ['-issue_date']


class VerificationLog(models.Model):
    certificate = models.ForeignKey(
        Certificate, 
        on_delete=models.CASCADE, 
        related_name='verifications'
    )
    verified_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"Verified {self.certificate.certificate_id} at {self.verified_at}"

    class Meta:
        ordering = ['-verified_at']
