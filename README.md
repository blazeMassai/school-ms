# School Management System (Django)

A starter school administration system for student registration, class-based examination reports and annual school fee tracking.

## Requirements
- Python 3.10+
- pip

## Run locally
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000/ and sign in with the superuser account.
Admin setup: http://127.0.0.1:8000/admin/

## First-time setup
1. In Admin, create classes (e.g. Standard One, Standard Two, ... Standard Seven) and set each class's annual fee.
2. Create an Academic Year (e.g. 2026) and mark it current.
3. Create subjects (Mathematics, English, Kiswahili, Science, etc.).
4. Register students from the Students page or Admin.
5. In Fees & Payments, create annual fee accounts for all students or one class. The charge copies the current annual fee from each student's class.
6. In Admin, create an Examination with year, term and class. Add student subject marks in its Results inline, or use the Results admin page.
7. View class totals, averages, grades and positions from Examinations & Results.

## Fee calculations
Each student has one fee charge per academic year. Multiple instalment payments are allowed. The system calculates paid amount and balance from payment records. Payments greater than the remaining balance are rejected. Changing a class's annual fee later does not silently change existing student fee accounts.

## Default grading scale
A: 80–100, B: 70–79, C: 60–69, D: 50–59, F: below 50. Adjust `Result.grade` in `school/models.py` to match your school's approved grading policy.

## Important before production
This is a functional starter/MVP, not yet a hardened production deployment. Set a strong `SECRET_KEY`, set `DEBUG=False`, configure `ALLOWED_HOSTS`, use PostgreSQL, HTTPS, secure backups and role-based staff permissions. Review local student-data privacy requirements. Add your school's official grading policy, receipt format, logo and any required report fields before live use.

## Role-based dashboards (added)
Create staff and parent login accounts in Django Admin under **Authentication and Authorization → Users**. Then create a matching **User profile** for each account and choose one role:
- `HEADTEACHER`: school-wide dashboard and management access.
- `TEACHER`: assigned class/student access and mark entry.
- `BURSAR`: fee accounts and payment recording.
- `PARENT`: parent portal for linked children only.

For teachers, create **Teacher class assignments** and select the teacher, class and (optionally) subject. Leaving subject blank grants the teacher all subjects for that assigned class. For parents, create **Parent student links** connecting each parent login to the relevant student record. A parent account only sees students explicitly linked to it.

After updating this version, run:
```bash
python manage.py makemigrations school
python manage.py migrate
```

The role dashboards are available from the main login. Use a superuser/headteacher account to configure users, profiles, teacher assignments and parent links in Django Admin. Keep public parent accounts as non-staff users; do not grant them Django admin access.
