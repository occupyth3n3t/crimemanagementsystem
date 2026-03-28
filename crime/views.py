from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import Http404
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    AdminCaseForm,
    CaseForm,
    CrimeForm,
    EvidenceFileOnlyUploadForm,
    EvidenceUploadForm,
    SuspectForm,
    VictimForm,
)
from .models import Case, Crime, Evidence, EvidenceFile, Suspect, Victim
from .permissions import user_can_access_case

User = get_user_model()


def _is_admin(user) -> bool:
    return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


def _get_accessible_case_or_404(request, pk: int) -> Case:
    case = get_object_or_404(Case, pk=pk)
    if not user_can_access_case(request.user, case):
        raise Http404("Case not found")
    return case


def _accessible_cases(request):
    if _is_admin(request.user):
        return Case.objects.all()
    return Case.objects.filter(assigned_to=request.user)


@login_required
def case_list(request):
    q = (request.GET.get('q') or '').strip()
    if _is_admin(request.user):
        cases = Case.objects.select_related('crime', 'created_by').all()
    else:
        cases = (
            Case.objects.select_related('crime', 'created_by')
            .filter(assigned_to=request.user)
        )

    if q:
        case_filter = (
            Q(case_number__icontains=q)
            | Q(case_title__icontains=q)
            | Q(crime__crime_name__icontains=q)
            | Q(created_by__username__icontains=q)
        )
        cases = cases.filter(case_filter)

    cases = cases.order_by('date_reported', 'id')
    return render(request, 'crime/case_list.html', {'cases': cases, 'q': q})


@login_required
@user_passes_test(_is_admin)
def case_create(request):
    if request.method == 'POST':
        form = AdminCaseForm(request.POST)
        if form.is_valid():
            case = form.save(commit=False)
            case.created_by = request.user
            case.save()
            form.save_m2m()
            messages.success(request, 'Case created.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = AdminCaseForm()
    return render(request, 'crime/case_form.html', {'form': form, 'mode': 'create'})


@login_required
def case_update(request, pk: int):
    case = _get_accessible_case_or_404(request, pk)
    form_cls = AdminCaseForm if _is_admin(request.user) else CaseForm
    if request.method == 'POST':
        form = form_cls(request.POST, instance=case)
        if form.is_valid():
            form.save()
            messages.success(request, 'Case updated.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = form_cls(instance=case)
    return render(request, 'crime/case_form.html', {'form': form, 'mode': 'edit', 'case': case})


@login_required
def case_detail(request, pk: int):
    case = _get_accessible_case_or_404(request, pk)

    context = {
        'case': case,
    }
    return render(request, 'crime/case_detail.html', context)


@login_required
def victim_create(request, pk: int):
    case = _get_accessible_case_or_404(request, pk)
    if request.method == 'POST':
        form = VictimForm(request.POST)
        if form.is_valid():
            victim = form.save(commit=False)
            victim.case = case
            victim.save()
            messages.success(request, 'Victim added.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = VictimForm()
    return render(request, 'crime/victim_form.html', {'case': case, 'form': form, 'mode': 'create'})


@login_required
def victim_update(request, pk: int, victim_id: int):
    case = _get_accessible_case_or_404(request, pk)
    victim = get_object_or_404(Victim, pk=victim_id, case=case)
    if request.method == 'POST':
        form = VictimForm(request.POST, instance=victim)
        if form.is_valid():
            form.save()
            messages.success(request, 'Victim updated.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = VictimForm(instance=victim)
    return render(request, 'crime/victim_form.html', {'case': case, 'form': form, 'mode': 'edit', 'victim': victim})


@login_required
def victim_delete(request, pk: int, victim_id: int):
    case = _get_accessible_case_or_404(request, pk)
    victim = get_object_or_404(Victim, pk=victim_id, case=case)
    if request.method == 'POST':
        victim.delete()
        messages.success(request, 'Victim deleted.')
    return redirect('case_detail', pk=case.pk)


@login_required
def suspect_create(request, pk: int):
    case = _get_accessible_case_or_404(request, pk)
    if request.method == 'POST':
        form = SuspectForm(request.POST, request.FILES)
        if form.is_valid():
            suspect = form.save(commit=False)
            suspect.case = case
            suspect.save()
            messages.success(request, 'Suspect added.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = SuspectForm()
    return render(request, 'crime/suspect_form.html', {'case': case, 'form': form, 'mode': 'create'})


@login_required
def suspect_update(request, pk: int, suspect_id: int):
    case = _get_accessible_case_or_404(request, pk)
    suspect = get_object_or_404(Suspect, pk=suspect_id, case=case)
    if request.method == 'POST':
        form = SuspectForm(request.POST, request.FILES, instance=suspect)
        if form.is_valid():
            form.save()
            messages.success(request, 'Suspect updated.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = SuspectForm(instance=suspect)
    return render(
        request,
        'crime/suspect_form.html',
        {'case': case, 'form': form, 'mode': 'edit', 'suspect': suspect},
    )


@login_required
def suspect_delete(request, pk: int, suspect_id: int):
    case = _get_accessible_case_or_404(request, pk)
    suspect = get_object_or_404(Suspect, pk=suspect_id, case=case)
    if request.method == 'POST':
        if suspect.image:
            suspect.image.delete(save=False)
        suspect.delete()
        messages.success(request, 'Suspect deleted.')
    return redirect('case_detail', pk=case.pk)


@login_required
def evidence_create(request, pk: int):
    case = _get_accessible_case_or_404(request, pk)
    if request.method == 'POST':
        form = EvidenceUploadForm(request.POST, request.FILES)
        if form.is_valid():
            files = form.cleaned_data.get('files') or []
            evidence = form.save(commit=False)
            evidence.case = case
            evidence.save()
            for f in files:
                EvidenceFile.objects.create(evidence=evidence, uploaded_by=request.user, file=f)
            messages.success(request, 'Evidence added.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = EvidenceUploadForm()
    return render(request, 'crime/evidence_form.html', {'case': case, 'form': form, 'mode': 'create'})


@login_required
def evidence_update(request, pk: int, evidence_id: int):
    case = _get_accessible_case_or_404(request, pk)
    evidence = get_object_or_404(Evidence, pk=evidence_id, case=case)
    if request.method == 'POST':
        form = EvidenceUploadForm(request.POST, request.FILES, instance=evidence)
        if form.is_valid():
            files = form.cleaned_data.get('files') or []
            form.save()
            for f in files:
                EvidenceFile.objects.create(evidence=evidence, uploaded_by=request.user, file=f)
            messages.success(request, 'Evidence updated.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = EvidenceUploadForm(instance=evidence)
    return render(
        request,
        'crime/evidence_form.html',
        {'case': case, 'form': form, 'mode': 'edit', 'evidence': evidence},
    )


@login_required
def evidence_delete(request, pk: int, evidence_id: int):
    case = _get_accessible_case_or_404(request, pk)
    evidence = get_object_or_404(Evidence, pk=evidence_id, case=case)
    if request.method == 'POST':
        for ef in evidence.files.all():
            ef.file.delete(save=False)
        evidence.delete()
        messages.success(request, 'Evidence deleted.')
    return redirect('case_detail', pk=case.pk)


@login_required
def evidence_file_upload(request, pk: int, evidence_id: int):
    case = _get_accessible_case_or_404(request, pk)
    evidence = get_object_or_404(Evidence, pk=evidence_id, case=case)
    if request.method == 'POST':
        form = EvidenceFileOnlyUploadForm(request.POST, request.FILES)
        if form.is_valid():
            files = form.cleaned_data.get('files') or []
            for f in files:
                EvidenceFile.objects.create(evidence=evidence, uploaded_by=request.user, file=f)
            messages.success(request, 'Files uploaded.')
            return redirect('case_detail', pk=case.pk)
    else:
        form = EvidenceFileOnlyUploadForm()
    return render(
        request,
        'crime/evidence_file_upload.html',
        {'case': case, 'evidence': evidence, 'form': form},
    )


@login_required
def evidence_file_delete(request, file_id: int):
    ef = get_object_or_404(EvidenceFile.objects.select_related('evidence__case'), pk=file_id)
    case = ef.evidence.case
    if not user_can_access_case(request.user, case):
        raise Http404("Not found")
    if request.method == 'POST':
        ef.file.delete(save=False)
        ef.delete()
        messages.success(request, 'File deleted.')
    return redirect('case_detail', pk=case.pk)


@login_required
def victim_list(request):
    q = (request.GET.get('q') or '').strip()
    cases = _accessible_cases(request)
    victims = (
        Victim.objects.select_related('case', 'case__crime')
        .filter(case__in=cases)
    )
    if q:
        victims = victims.filter(
            Q(full_name__icontains=q)
            | Q(gender__icontains=q)
            | Q(address__icontains=q)
            | Q(case__case_number__icontains=q)
            | Q(case__case_title__icontains=q)
            | Q(case__crime__crime_name__icontains=q)
        )
    victims = victims.order_by('id')
    return render(request, 'crime/victim_list.html', {'victims': victims, 'q': q})


@login_required
def suspect_list(request):
    q = (request.GET.get('q') or '').strip()
    cases = _accessible_cases(request)
    suspects = (
        Suspect.objects.select_related('case', 'case__crime')
        .filter(case__in=cases)
    )
    if q:
        suspects = suspects.filter(
            Q(full_name__icontains=q)
            | Q(gender__icontains=q)
            | Q(address__icontains=q)
            | Q(case__case_number__icontains=q)
            | Q(case__case_title__icontains=q)
            | Q(case__crime__crime_name__icontains=q)
        )
    suspects = suspects.order_by('id')
    return render(request, 'crime/suspect_list.html', {'suspects': suspects, 'q': q})


@login_required
def evidence_list(request):
    q = (request.GET.get('q') or '').strip()
    cases = _accessible_cases(request)
    evidence_items = (
        Evidence.objects.select_related('case', 'case__crime')
        .prefetch_related('files')
        .filter(case__in=cases)
    )
    if q:
        evidence_items = (
            evidence_items.filter(
                Q(evidence_name__icontains=q)
                | Q(description__icontains=q)
                | Q(case__case_number__icontains=q)
                | Q(case__case_title__icontains=q)
                | Q(case__crime__crime_name__icontains=q)
                | Q(files__file__icontains=q)
            )
            .distinct()
        )
    evidence_items = evidence_items.order_by('date_collected', 'id')
    return render(request, 'crime/evidence_list.html', {'evidence_items': evidence_items, 'q': q})


@login_required
def crime_list(request):
    q = (request.GET.get('q') or '').strip()
    crimes = Crime.objects.select_related('created_by').all()
    if q:
        crime_filter = (
            Q(crime_name__icontains=q)
            | Q(description__icontains=q)
            | Q(created_by__username__icontains=q)
        )
        if q.isdigit():
            crime_filter = crime_filter | Q(id=int(q))
        crimes = crimes.filter(crime_filter)
    crimes = crimes.order_by('recorded_at', 'id')
    return render(request, 'crime/crime_list.html', {'crimes': crimes, 'q': q})


@login_required
def crime_create(request):
    if request.method == 'POST':
        form = CrimeForm(request.POST)
        if form.is_valid():
            crime = form.save(commit=False)
            crime.created_by = request.user
            crime.save()
            messages.success(request, 'Crime created.')
            return redirect('crime_list')
    else:
        form = CrimeForm()
    return render(request, 'crime/crime_form.html', {'form': form, 'mode': 'create'})


@login_required
def crime_detail(request, pk: int):
    crime = get_object_or_404(Crime, pk=pk)
    cases = _accessible_cases(request).filter(crime=crime).order_by('date_reported', 'id')
    return render(request, 'crime/crime_detail.html', {'crime': crime, 'cases': cases})


@login_required
def crime_update(request, pk: int):
    crime = get_object_or_404(Crime, pk=pk)
    if request.method == 'POST':
        form = CrimeForm(request.POST, instance=crime)
        if form.is_valid():
            form.save()
            messages.success(request, 'Crime updated.')
            return redirect('crime_detail', pk=crime.pk)
    else:
        form = CrimeForm(instance=crime)
    return render(request, 'crime/crime_form.html', {'form': form, 'mode': 'edit', 'crime': crime})


@login_required
def crime_delete(request, pk: int):
    crime = get_object_or_404(Crime, pk=pk)
    can_delete = _is_admin(request.user) or (crime.created_by_id == request.user.id)
    if not can_delete:
        raise Http404("Not found")
    if request.method == 'POST':
        if crime.cases.exists():
            messages.error(request, 'Cannot delete a crime that has cases.')
            return redirect('crime_detail', pk=crime.pk)
        crime.delete()
        messages.success(request, 'Crime deleted.')
        return redirect('crime_list')
    return render(request, 'crime/crime_confirm_delete.html', {'crime': crime})
