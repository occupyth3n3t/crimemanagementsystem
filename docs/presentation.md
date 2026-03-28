---
marp: true
title: Crime Management System — Case Access & Permissions
paginate: true
footer: Crime Management System
---

# Crime Management System
## Case Access & Permissions

**Objective:** Explain how case access works today and how we can evolve it safely.

---

# Agenda

- What the system does (high level)
- The “who can see what” problem
- Current case-access rule (in code)
- How assignments drive access
- Risks, testing, and next steps

---

# System Overview

- Central artifact: **Case**
- Users interact through:
  - Case list/search
  - Case detail views
  - Updates, notes, and status changes
- Data must be protected by **authentication + authorization**

---

# Key Entities

- **User**
  - authenticated vs anonymous
  - staff/superuser vs regular user
- **Case**
  - assigned investigators/handlers
  - sensitive fields (victims, suspects, evidence)
- **Assignment**
  - relationship that grants access to a specific case

---

# The Access-Control Goal

- **Least privilege** by default
- Allow access when there’s a clear business reason:
  - user is an administrator, or
  - user is explicitly assigned to the case
- Keep rules **simple, testable, and auditable**

---

# Current Policy (Code)

From `crime/permissions.py`:

```py
def user_can_access_case(user, case):
    if not user or not user.is_authenticated:
        return False
    if user.is_staff or user.is_superuser:
        return True
    return case.assigned_to.filter(pk=user.pk).exists()
```

---

# What This Means

- Anonymous users: **never allowed**
- Authenticated admins:
  - `is_staff` or `is_superuser` ⇒ **always allowed**
- Regular authenticated users:
  - allowed **only if assigned** to the case

# Why Staff/Superuser Override?

- Operational needs:
  - break-glass access for urgent response
  - oversight and compliance review
  - support and incident response
- Risk tradeoff:
  - strong admin accounts are critical assets
  - requires logging + strong authentication

---

# Case Assignment as the “Gate”

- `case.assigned_to` is the core access list
- Benefits:
  - explicit and readable
  - easy to reason about “who has access”
  - supports least-privilege workflows
- Practical workflow:
  - create case → assign handlers → access becomes available

---

# Typical Request Flow (Example)

1. User signs in
2. User requests case detail page
3. Server loads `Case`
4. Permission check:
   - admin? allow
   - assigned? allow
   - otherwise deny (404/403, depending on design)
5. Render case details only if allowed

---

# Security Considerations

- Prefer **deny-by-default**
- Use consistent checks in:
  - views/controllers
  - API endpoints
  - templates (avoid leaking links/counts)
- Avoid information leaks:
  - “case exists” responses can reveal sensitive metadata

---

# Edge Cases to Handle

- Inactive/disabled users (even if assigned)
- Assignment changes:
  - access should update immediately
  - cached permissions must be invalidated correctly
- Bulk views:
  - list pages must filter to only accessible cases
- Admin usage:
  - ensure admin access is logged for audits

---

# Testing Strategy

- Unit tests for `user_can_access_case`:
  - anonymous ⇒ false
  - staff ⇒ true
  - superuser ⇒ true
  - assigned user ⇒ true
  - unassigned user ⇒ false
- Integration tests:
  - case detail route returns allow/deny correctly
  - list/search never returns inaccessible cases

---

# Auditability & Observability

- Log authorization outcomes for sensitive actions:
  - view case
  - export/print
  - modify status or assignments
- Track “who accessed what, when, and why”
- Add dashboards for unusual admin activity

---

# Next Steps (Evolution)

- Define a **permission matrix** per action:
  - view, edit, assign, close, export
- Add **role/group-based** permissions beyond admin:
  - supervisor, investigator, analyst, clerk
- Add “break-glass” workflow:
  - time-limited access + mandatory reason + alerts

---

# Q&A

- What access rules feel too strict or too permissive?
- Which actions need separate permissions (beyond “view”)?
- What audit requirements do we need to meet?
