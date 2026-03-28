from __future__ import annotations

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.forms.widgets import ClearableFileInput
from django.utils import timezone

from .models import Crime, Case, Victim, Suspect, Evidence
from .validators import validate_evidence_uploaded_file

User = get_user_model()

COMMON_CRIME_NAMES = (
    'Assault',
    'Arson',
    'Burglary',
    'Domestic Violence',
    'Drug Offense',
    'DUI / DWI',
    'Extortion',
    'Forgery',
    'Fraud',
    'Homicide',
    'Kidnapping',
    'Robbery',
    'Sexual Assault',
    'Theft',
    'Vandalism',
)


class MultiFileInput(ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, file_validators=None, **kwargs):
        self.file_validators = list(file_validators or [])
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if data in self.empty_values or data == []:
            if self.required:
                raise ValidationError(self.error_messages['required'], code='required')
            return []

        if not isinstance(data, (list, tuple)):
            data = [data]

        cleaned_files = []
        errors = []
        for item in data:
            try:
                cleaned = super().clean(item, initial)
                for validator in self.file_validators:
                    validator(cleaned)
                cleaned_files.append(cleaned)
            except ValidationError as exc:
                errors.extend(exc.error_list)

        if errors:
            raise ValidationError(errors)
        return cleaned_files


class CrimeForm(forms.ModelForm):
    class Meta:
        model = Crime
        fields = ('crime_name', 'description')
        widgets = {
            'crime_name': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'list': 'common-crimes',
                    'placeholder': 'Select or type a crime name',
                },
            ),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.common_crime_names = COMMON_CRIME_NAMES
        self.fields['crime_name'].help_text = 'Pick a common crime name or type a custom one.'


class CaseForm(forms.ModelForm):
    class Meta:
        model = Case
        fields = ('crime', 'case_number', 'case_title', 'description', 'date_reported', 'status')
        widgets = {
            'crime': forms.Select(attrs={'class': 'form-select'}),
            'case_number': forms.TextInput(attrs={'class': 'form-control'}),
            'case_title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'date_reported': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['crime'].label_from_instance = lambda obj: f'#{obj.pk} - {obj.crime_name}'
        self.fields['case_number'].required = False
        self.fields['case_number'].help_text = 'Leave blank to auto-generate.'
        if self.instance and getattr(self.instance, 'pk', None) and self.instance.date_reported:
            dt = self.instance.date_reported
            if timezone.is_aware(dt):
                dt = timezone.localtime(dt)
            self.initial['date_reported'] = dt.strftime('%Y-%m-%dT%H:%M')


class AdminCaseForm(forms.ModelForm):
    assigned_to = forms.ModelMultipleChoiceField(
        required=False,
        queryset=User.objects.none(),
        widget=forms.SelectMultiple(attrs={'class': 'form-select', 'size': 8}),
        label='Assign officers',
        help_text='Select officers who can access this case.',
    )

    class Meta:
        model = Case
        fields = ('crime', 'case_number', 'case_title', 'description', 'date_reported', 'status', 'assigned_to')
        widgets = {
            'crime': forms.Select(attrs={'class': 'form-select'}),
            'case_number': forms.TextInput(attrs={'class': 'form-control'}),
            'case_title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'date_reported': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['crime'].label_from_instance = lambda obj: f'#{obj.pk} - {obj.crime_name}'
        # Treat non-staff users as officers; admins are staff.
        self.fields['assigned_to'].queryset = User.objects.filter(is_active=True, is_staff=False).order_by('username')
        self.fields['case_number'].required = False
        self.fields['case_number'].help_text = 'Leave blank to auto-generate.'
        if self.instance and getattr(self.instance, 'pk', None) and self.instance.date_reported:
            dt = self.instance.date_reported
            if timezone.is_aware(dt):
                dt = timezone.localtime(dt)
            self.initial['date_reported'] = dt.strftime('%Y-%m-%dT%H:%M')


class VictimForm(forms.ModelForm):
    class Meta:
        model = Victim
        fields = ('full_name', 'gender', 'address')
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
        }


class SuspectForm(forms.ModelForm):
    class Meta:
        model = Suspect
        fields = ('full_name', 'gender', 'address', 'image')
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class EvidenceForm(forms.ModelForm):
    class Meta:
        model = Evidence
        fields = ('evidence_name', 'description', 'date_collected')
        widgets = {
            'evidence_name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'date_collected': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class EvidenceUploadForm(EvidenceForm):
    files = MultipleFileField(
        required=False,
        file_validators=[validate_evidence_uploaded_file],
        widget=MultiFileInput(attrs={'multiple': True, 'class': 'form-control'}),
        help_text='Upload one or more files (optional). Allowed: images, video, audio, PDF, and common documents.',
    )


class EvidenceFileOnlyUploadForm(forms.Form):
    files = MultipleFileField(
        required=True,
        file_validators=[validate_evidence_uploaded_file],
        widget=MultiFileInput(attrs={'multiple': True, 'class': 'form-control'}),
        help_text='Upload one or more files. Allowed: images, video, audio, PDF, and common documents.',
    )
