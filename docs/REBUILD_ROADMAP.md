# Rebuild Roadmap

This repo currently contains a Django project skeleton (`crimemanagement/`) with placeholder apps (`account/`, `core/`, `crime/`) but no domain models yet.

## Milestone 1: Data Layer
- Implement models for Crime/Case/Victim/Suspect/Evidence/EvidenceFile + Profile.
- Add Case assignment (`Case.assigned_to` many-to-many to users) for permission control.
- Create admin registrations.
- Create and apply migrations.

## Milestone 2: Auth + Permissions
- Use Django authentication for login/logout.
- Restrict all pages to authenticated users.
- Enforce:
  - admin-only: create crimes/cases, assign officers
  - officer: access only assigned cases

## Milestone 3: Core UI
- Dashboard with counts.
- Case list + case detail with add forms (victim/suspect/evidence + file uploads).
- Bootstrap styling and basic navigation.

## Milestone 4: Hardening
- Media upload configuration (MEDIA_ROOT/MEDIA_URL).
- Basic server-side validation and error handling.
- Add a small set of smoke tests (optional).

