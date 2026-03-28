from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from crime.models import Case, Crime, Evidence, Suspect, Victim


@login_required
def dashboard(request):
    is_admin = request.user.is_staff or request.user.is_superuser
    accessible_cases = Case.objects.all() if is_admin else Case.objects.filter(assigned_to=request.user)

    suspects = Suspect.objects.filter(case__in=accessible_cases)
    victims = Victim.objects.filter(case__in=accessible_cases)
    evidence = Evidence.objects.filter(case__in=accessible_cases)

    case_count = Case.objects.count() if is_admin else accessible_cases.count()
    crime_count = Crime.objects.count() if is_admin else Crime.objects.filter(cases__in=accessible_cases).distinct().count()
    suspect_count = Suspect.objects.count() if is_admin else suspects.count()
    victim_count = Victim.objects.count() if is_admin else victims.count()
    evidence_count = Evidence.objects.count() if is_admin else evidence.count()

    my_case_count = Case.objects.filter(assigned_to=request.user).count()

    q = (request.GET.get('q') or '').strip()
    results = None
    if q:
        results = (
            accessible_cases.select_related('crime')
            .filter(case_title__icontains=q)
            .order_by('-date_reported', '-id')[:10]
        )

    context = {
        'crime_count': crime_count,
        'case_count': case_count,
        'my_case_count': my_case_count,
        'suspect_count': suspect_count,
        'victim_count': victim_count,
        'evidence_count': evidence_count,
        'q': q,
        'results': results,
    }
    return render(request, "core/dashboard.html", context)
