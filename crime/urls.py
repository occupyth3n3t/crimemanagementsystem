from django.urls import path

from . import views

urlpatterns = [
    path('cases/', views.case_list, name='case_list'),
    path('cases/new/', views.case_create, name='case_create'),
    path('cases/<int:pk>/', views.case_detail, name='case_detail'),
    path('cases/<int:pk>/edit/', views.case_update, name='case_update'),
    path('cases/<int:pk>/victims/new/', views.victim_create, name='victim_create'),
    path('cases/<int:pk>/victims/<int:victim_id>/edit/', views.victim_update, name='victim_update'),
    path('cases/<int:pk>/victims/<int:victim_id>/delete/', views.victim_delete, name='victim_delete'),

    path('cases/<int:pk>/suspects/new/', views.suspect_create, name='suspect_create'),
    path('cases/<int:pk>/suspects/<int:suspect_id>/edit/', views.suspect_update, name='suspect_update'),
    path('cases/<int:pk>/suspects/<int:suspect_id>/delete/', views.suspect_delete, name='suspect_delete'),

    path('cases/<int:pk>/evidence/new/', views.evidence_create, name='evidence_create'),
    path('cases/<int:pk>/evidence/<int:evidence_id>/edit/', views.evidence_update, name='evidence_update'),
    path('cases/<int:pk>/evidence/<int:evidence_id>/delete/', views.evidence_delete, name='evidence_delete'),
    path('cases/<int:pk>/evidence/<int:evidence_id>/upload/', views.evidence_file_upload, name='evidence_file_upload'),
    path('evidence-files/<int:file_id>/delete/', views.evidence_file_delete, name='evidence_file_delete'),

    path('crimes/', views.crime_list, name='crime_list'),
    path('crimes/new/', views.crime_create, name='crime_create'),
    path('crimes/<int:pk>/', views.crime_detail, name='crime_detail'),
    path('crimes/<int:pk>/edit/', views.crime_update, name='crime_update'),
    path('crimes/<int:pk>/delete/', views.crime_delete, name='crime_delete'),
    path('victims/', views.victim_list, name='victim_list'),
    path('suspects/', views.suspect_list, name='suspect_list'),
    path('evidence/', views.evidence_list, name='evidence_list'),
]
