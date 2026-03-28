from django.contrib import admin

from .models import Crime, Case, Victim, Suspect, Evidence, EvidenceFile


@admin.register(Crime)
class CrimeAdmin(admin.ModelAdmin):
    list_display = ('id', 'crime_name', 'created_by', 'recorded_at')
    search_fields = ('crime_name',)


@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ('id', 'case_number', 'case_title', 'crime', 'created_by', 'status', 'date_reported')
    list_filter = ('status', 'crime')
    search_fields = ('case_number', 'case_title')
    filter_horizontal = ('assigned_to',)


@admin.register(Victim)
class VictimAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'case')
    search_fields = ('full_name',)


@admin.register(Suspect)
class SuspectAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'case')
    search_fields = ('full_name',)


class EvidenceFileInline(admin.TabularInline):
    model = EvidenceFile
    extra = 0


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = ('id', 'evidence_name', 'case', 'date_collected')
    inlines = (EvidenceFileInline,)


@admin.register(EvidenceFile)
class EvidenceFileAdmin(admin.ModelAdmin):
    list_display = ('id', 'evidence', 'uploaded_by', 'uploaded_at')
