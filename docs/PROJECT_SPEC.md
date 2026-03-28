# Crime Management System (Rebuild Spec)

Source: `yahaya_uba.docx` (Feb 2026).

## Goal
Build a secure, web-based Crime Management System for a single police station that lets authorized staff store, update, and retrieve crime administration records.

## Scope (In/Out)
- In scope: crime classification, case registration, suspect/victim profiling, evidence documentation, file attachments, controlled case updates.
- Out of scope: public crime reporting, automated report generation, predictive analytics, geospatial mapping.

## Roles and Access Control
- Authentication required for all features.
- Administrators (`is_staff`/admin) can create crimes and cases and assign officers to cases.
- Officers can view and update only cases assigned to them.
- Permission enforcement is based on a Case-to-User assignment (many-to-many).

## Core Data Entities
Relational schema with these entities:
- User (Django auth user)
- Profile (user profile image)
- Crime: `crime_name`, `description`
- Case: belongs to a Crime; fields include `case_title`, `description`, `date_reported`, `status`
- Victim: belongs to a Case; `full_name`, `gender`, `address`
- Suspect: belongs to a Case; `full_name`, `gender`, `address`, `image`
- Evidence: belongs to a Case; `evidence_name`, `description`, `date_collected`
- EvidenceFile: belongs to an Evidence; also links `uploaded_by`; stores an uploaded file

## Primary Screens / Flows
- Login page: authenticate user.
- Dashboard: overview stats (cases, suspects, evidence).
- Case list: admins see all cases; officers see assigned cases.
- Case detail:
  - view/edit case details and status (subject to permissions)
  - add suspects, victims, evidence
  - upload/manage evidence files

