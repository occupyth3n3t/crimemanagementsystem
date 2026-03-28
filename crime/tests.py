from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from django.test import TestCase
from django.urls import reverse
from django.utils.datastructures import MultiValueDict

from .forms import EvidenceFileOnlyUploadForm, EvidenceUploadForm
from .models import Crime, Case, Evidence, EvidenceFile, Suspect


class EvidenceUploadValidationTests(SimpleTestCase):
    def test_multiple_files_allowed_and_cleaned(self):
        file1 = SimpleUploadedFile('photo.png', b'\x89PNG\r\n\x1a\n', content_type='image/png')
        file2 = SimpleUploadedFile('note.txt', b'hello', content_type='text/plain')
        form = EvidenceFileOnlyUploadForm(
            data={},
            files=MultiValueDict({'files': [file1, file2]}),
        )
        self.assertTrue(form.is_valid(), form.errors.as_json())
        self.assertEqual(len(form.cleaned_data['files']), 2)

    def test_rejects_disallowed_mime_type(self):
        bad = SimpleUploadedFile('malware.exe', b'MZ...', content_type='application/x-msdownload')
        form = EvidenceFileOnlyUploadForm(
            data={},
            files=MultiValueDict({'files': [bad]}),
        )
        self.assertFalse(form.is_valid())
        self.assertIn('files', form.errors)

    def test_optional_files_field_can_be_empty(self):
        form = EvidenceUploadForm(
            data={
                'evidence_name': 'Knife',
                'description': 'Found at scene',
                'date_collected': '2026-03-17',
            },
            files=MultiValueDict({}),
        )
        self.assertTrue(form.is_valid(), form.errors.as_json())
        self.assertEqual(form.cleaned_data['files'], [])


class CrimePermissionsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.officer = User.objects.create_user(username='officer', password='pass12345', is_staff=False)
        self.other_officer = User.objects.create_user(username='other', password='pass12345', is_staff=False)
        self.admin = User.objects.create_user(username='admin', password='pass12345', is_staff=True)

    def test_officer_can_list_all_crimes(self):
        Crime.objects.create(crime_name='A', description='a')
        Crime.objects.create(crime_name='B', description='b')

        self.client.force_login(self.officer)
        resp = self.client.get(reverse('crime_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'A')
        self.assertContains(resp, 'B')

    def test_crime_list_search_filters_results(self):
        Crime.objects.create(crime_name='Phone Theft', description='x', created_by=self.officer)
        Crime.objects.create(crime_name='Bank Fraud', description='y', created_by=self.officer)

        self.client.force_login(self.officer)
        resp = self.client.get(reverse('crime_list'), {'q': 'Fraud'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Bank Fraud')
        self.assertNotContains(resp, 'Phone Theft')

    def test_officer_can_create_edit_and_delete_own_crime(self):
        self.client.force_login(self.officer)

        resp = self.client.get(reverse('crime_create'))
        self.assertEqual(resp.status_code, 200)

        resp = self.client.post(
            reverse('crime_create'),
            data={'crime_name': 'Robbery', 'description': 'Test'},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        crime = Crime.objects.get(crime_name='Robbery')
        self.assertEqual(crime.created_by, self.officer)

        resp = self.client.post(
            reverse('crime_update', kwargs={'pk': crime.pk}),
            data={'crime_name': 'Robbery (Updated)', 'description': 'Test2'},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        crime.refresh_from_db()
        self.assertEqual(crime.crime_name, 'Robbery (Updated)')

        resp = self.client.get(reverse('crime_delete', kwargs={'pk': crime.pk}))
        self.assertEqual(resp.status_code, 200)

        resp = self.client.post(reverse('crime_delete', kwargs={'pk': crime.pk}), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Crime.objects.filter(pk=crime.pk).exists())

    def test_officer_cannot_delete_someone_elses_crime(self):
        crime = Crime.objects.create(crime_name='Burglary', description='x', created_by=self.officer)
        self.client.force_login(self.other_officer)
        resp = self.client.get(reverse('crime_delete', kwargs={'pk': crime.pk}))
        self.assertEqual(resp.status_code, 404)
        resp = self.client.post(reverse('crime_delete', kwargs={'pk': crime.pk}))
        self.assertEqual(resp.status_code, 404)

    def test_admin_can_delete_crime_without_cases(self):
        crime = Crime.objects.create(crime_name='Theft', description='x', created_by=self.officer)
        self.client.force_login(self.admin)
        resp = self.client.post(reverse('crime_delete', kwargs={'pk': crime.pk}), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Crime.objects.filter(pk=crime.pk).exists())


class CrimeDataQualityTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='u', password='pass12345', is_staff=True)
        self.crime = Crime.objects.create(crime_name='Fraud', description='x', created_by=self.user)

    def test_case_number_auto_generated_and_unique(self):
        c1 = Case.objects.create(crime=self.crime, case_title='Case 1', description='')
        c2 = Case.objects.create(crime=self.crime, case_title='Case 2', description='')
        self.assertTrue(c1.case_number)
        self.assertTrue(c2.case_number)
        self.assertNotEqual(c1.case_number, c2.case_number)
        self.assertTrue(c1.case_number.startswith('CASE-'))
        self.assertIsNone(c1.created_by)

    def test_evidencefile_model_rejects_disallowed_file_type(self):
        case = Case.objects.create(crime=self.crime, case_title='Case', description='')
        evidence = Evidence.objects.create(case=case, evidence_name='Doc', description='')
        bad = SimpleUploadedFile('malware.exe', b'MZ...', content_type='application/x-msdownload')
        ef = EvidenceFile(evidence=evidence, uploaded_by=self.user, file=bad)
        with self.assertRaises(ValidationError):
            ef.full_clean()

    def test_suspect_image_model_requires_image(self):
        case = Case.objects.create(crime=self.crime, case_title='Case', description='')
        bad = SimpleUploadedFile('not-image.pdf', b'%PDF-1.4', content_type='application/pdf')
        suspect = Suspect(case=case, full_name='X', gender='male', address='', image=bad)
        with self.assertRaises(ValidationError):
            suspect.full_clean()

    def test_case_create_view_sets_created_by(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse('case_create'),
            data={
                'crime': self.crime.id,
                'case_number': '',
                'case_title': 'Created via view',
                'description': '',
                'date_reported': '2026-03-17T10:30',
                'status': 'open',
                'assigned_to': [],
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        case = Case.objects.get(case_title='Created via view')
        self.assertEqual(case.created_by, self.user)
