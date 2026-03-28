from django.conf import settings
from django.db import models
from django.utils import timezone

from .validators import validate_evidence_uploaded_file, validate_suspect_image_uploaded_file


def generate_case_number() -> str:
    today = timezone.localdate()
    import uuid

    return f'CASE-{today:%Y%m%d}-{uuid.uuid4().hex[:8].upper()}'


class Crime(models.Model):
    crime_name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    recorded_at = models.DateTimeField(default=timezone.now, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_crimes',
    )

    def __str__(self) -> str:
        return self.crime_name


class Case(models.Model):
    STATUS_OPEN = 'open'
    STATUS_UNDER_INVESTIGATION = 'investigation'
    STATUS_CLOSED = 'closed'

    STATUS_CHOICES = (
        (STATUS_OPEN, 'Open'),
        (STATUS_UNDER_INVESTIGATION, 'Under Investigation'),
        (STATUS_CLOSED, 'Closed'),
    )

    crime = models.ForeignKey(Crime, on_delete=models.PROTECT, related_name='cases')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_cases',
    )
    case_number = models.CharField(
        max_length=32,
        unique=True,
        blank=True,
        null=True,
        help_text='Unique case identifier. Leave blank to auto-generate.',
    )
    case_title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    date_reported = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default=STATUS_OPEN)

    # Case assignment for permission control (admins can see all; officers see assigned)
    assigned_to = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='assigned_cases',
        blank=True,
        verbose_name='Assigned officers',
    )

    def __str__(self) -> str:
        return f'{self.case_title} ({self.crime.crime_name})'

    def save(self, *args, **kwargs):
        if not self.case_number:
            # Avoid persisting empty strings; generate a unique value.
            for _ in range(10):
                candidate = generate_case_number()
                if not Case.objects.filter(case_number=candidate).exists():
                    self.case_number = candidate
                    break
        super().save(*args, **kwargs)


class Victim(models.Model):
    GENDER_MALE = 'male'
    GENDER_FEMALE = 'female'
    GENDER_OTHER = 'other'

    GENDER_CHOICES = (
        (GENDER_MALE, 'Male'),
        (GENDER_FEMALE, 'Female'),
        (GENDER_OTHER, 'Other'),
    )

    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='victims')
    full_name = models.CharField(max_length=255)
    gender = models.CharField(max_length=16, choices=GENDER_CHOICES)
    address = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return self.full_name


class Suspect(models.Model):
    GENDER_MALE = 'male'
    GENDER_FEMALE = 'female'
    GENDER_OTHER = 'other'

    GENDER_CHOICES = (
        (GENDER_MALE, 'Male'),
        (GENDER_FEMALE, 'Female'),
        (GENDER_OTHER, 'Other'),
    )

    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='suspects')
    full_name = models.CharField(max_length=255)
    gender = models.CharField(max_length=16, choices=GENDER_CHOICES)
    address = models.CharField(max_length=255, blank=True)
    image = models.FileField(
        upload_to='suspect_images/',
        blank=True,
        null=True,
        validators=[validate_suspect_image_uploaded_file],
    )

    def __str__(self) -> str:
        return self.full_name


class Evidence(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='evidence_items')
    evidence_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    date_collected = models.DateField(default=timezone.now)

    def __str__(self) -> str:
        return self.evidence_name


class EvidenceFile(models.Model):
    evidence = models.ForeignKey(Evidence, on_delete=models.CASCADE, related_name='files')
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='uploaded_evidence_files',
    )
    file = models.FileField(
        upload_to='evidence_files/',
        validators=[validate_evidence_uploaded_file],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f'File({self.id}) for Evidence({self.evidence_id})'
