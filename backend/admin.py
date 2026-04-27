from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from backend.database import db, User, Student, Company, PlacementDrive, Application
from sqlalchemy import func

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

# -------------------- ACCESS CHECK --------------------
def admin_only():
    if current_user.role != "admin":
        return False
    return True


# -------------------- DASHBOARD --------------------
@admin_bp.route("/dashboard")
@login_required
def dashboard():
    if not admin_only():
        return "Unauthorized", 403

    total_students = Student.query.count()
    total_companies = Company.query.count()
    total_drives = (
        PlacementDrive.query
        .join(Company)
        .filter(Company.approval_status == "approved")
        .count()
    )
    total_applications = Application.query.count()

    pending_companies = Company.query.filter_by(approval_status="pending").all()
    pending_drives = (
        db.session.query(PlacementDrive, Company)
        .join(Company, PlacementDrive.company_id == Company.id)
        .filter(
            PlacementDrive.status == "pending",
            Company.approval_status == "approved"
        )
        .all()
    )

    shortlisted = Application.query.filter_by(status="shortlisted").count()
    selected = Application.query.filter_by(status="selected").count()
    new_applications = Application.query.filter_by(status="applied").count()

    return render_template(
        "admin/dashboard.html",
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applications=total_applications,
        pending_companies=pending_companies,
        pending_drives=pending_drives,
        shortlisted=shortlisted,
        selected=selected,
        new_applications=new_applications
    )


# -------------------- COMPANY MANAGEMENT --------------------
@admin_bp.route("/companies")
@login_required
def companies():
    if current_user.role != "admin":
        return "Unauthorized", 403

    companies = (
        db.session.query(Company, User)
        .join(User, Company.user_id == User.id)
        .all()
    )

    return render_template("admin/admin_companies.html", companies=companies)

# ---------------- APPROVE COMPANY ----------------
@admin_bp.route("/company/approve/<int:company_id>")
@login_required
def approve_company(company_id):
    if current_user.role != "admin":
        return "Unauthorized", 403

    company = Company.query.get_or_404(company_id)
    company.approval_status = "approved"
    db.session.commit()

    flash(f"{company.company_name} approved successfully", "success")
    return redirect(url_for("admin.dashboard"))


# ---------------- REJECT COMPANY ----------------
@admin_bp.route("/company/reject/<int:company_id>")
@login_required
def reject_company(company_id):
    if current_user.role != "admin":
        return "Unauthorized", 403

    company = Company.query.get_or_404(company_id)
    company.approval_status = "rejected"
    db.session.commit()

    flash(f"{company.company_name} rejected", "danger")
    return redirect(url_for("admin.dashboard"))

@admin_bp.route("/company/toggle/<int:user_id>")
@login_required
def toggle_company(user_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    user = User.query.get_or_404(user_id)

    user.status = "blocked" if user.status == "active" else "active"
    db.session.commit()

    flash("Company status updated", "warning")
    return redirect(url_for("admin.companies"))

@admin_bp.route("/company/delete/<int:user_id>")
@login_required
def delete_company(user_id):
    if current_user.role != "admin":
        return "Unauthorized", 403
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()

    flash("Company deleted permanently", "danger")
    return redirect(url_for("admin.companies"))

# -------------------- STUDENT MANAGEMENT --------------------
@admin_bp.route("/students")
@login_required
def students():
    if not admin_only():
        return "Unauthorized", 403

    students = (
        db.session.query(Student, User)
        .join(User, Student.user_id == User.id)
        .all()
    )

    return render_template("admin/admin_students.html", students=students)

@admin_bp.route("/student/<int:user_id>/block")
@login_required
def block_student(user_id):
    if not admin_only():
        return "Unauthorized", 403

    user = User.query.get_or_404(user_id)
    user.status = "blocked"
    db.session.commit()

    flash("Student blocked", "warning")
    return redirect(url_for("admin.students"))


@admin_bp.route("/student/<int:user_id>/activate")
@login_required
def activate_student(user_id):
    if not admin_only():
        return "Unauthorized", 403

    user = User.query.get_or_404(user_id)
    user.status = "active"
    db.session.commit()

    flash("Student activated", "success")
    return redirect(url_for("admin.students"))

@admin_bp.route("/student/<int:user_id>/delete")
@login_required
def delete_student(user_id):
    if not admin_only():
        return "Unauthorized", 403

    user = User.query.get_or_404(user_id)
    db.session.delete(user)   # cascades to Student
    db.session.commit()

    flash("Student deleted permanently", "danger")
    return redirect(url_for("admin.students"))


# -------------------- PLACEMENT DRIVE MANAGEMENT --------------------
@admin_bp.route("/placement-drives")
@login_required
def placement_drives():
    if not admin_only():
        return "Unauthorized", 403

    # ✅ SQLite-safe application count
    app_count_subq = (
        db.session.query(
            Application.drive_id,
            func.count(Application.id).label("app_count")
        )
        .group_by(Application.drive_id)
        .subquery()
    )

    # ✅ ONLY drives from approved companies
    drives = (
        db.session.query(
            PlacementDrive,
            Company,
            func.coalesce(app_count_subq.c.app_count, 0)
        )
        .join(Company, PlacementDrive.company_id == Company.id)
        .filter(Company.approval_status == "approved")
        .outerjoin(app_count_subq, app_count_subq.c.drive_id == PlacementDrive.id)
        .order_by(PlacementDrive.created_at.desc())
        .all()
    )

    return render_template(
        "admin/placement_drives.html",
        drives=drives
    )


@admin_bp.route("/drive/<int:drive_id>/approve")
@login_required
def approve_drive(drive_id):
    if not admin_only():
        return "Unauthorized", 403

    drive = PlacementDrive.query.get_or_404(drive_id)

    # safety check
    if drive.company.approval_status != "approved":
        flash("Company is not approved", "danger")
        return redirect(url_for("admin.placement_drives"))

    drive.status = "approved"
    db.session.commit()

    flash(f"Drive '{drive.job_title}' approved", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/drive/<int:drive_id>/reject")
@login_required
def reject_drive(drive_id):
    if not admin_only():
        return "Unauthorized", 403

    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = "rejected"
    db.session.commit()

    flash(f"Drive '{drive.job_title}' rejected", "danger")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/applications")
@login_required
def admin_applications():

    if not admin_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    search = request.args.get("search", "")
    status = request.args.get("status", "")
    sort = request.args.get("sort", "")

    query = (
        Application.query
        .join(Student)
        .join(User)             
        .join(PlacementDrive)
        .join(Company)
    )

    if search:
        query = query.filter(
            User.name.ilike(f"%{search}%") |                 
            Student.roll_no.ilike(f"%{search}%") |
            PlacementDrive.job_title.ilike(f"%{search}%") |
            Company.company_name.ilike(f"%{search}%")
        )

    if status:
        query = query.filter(Application.status == status)

    if sort == "cgpa":
        query = query.order_by(Student.cgpa.desc())
    elif sort == "date":
        query = query.order_by(Application.applied_at.desc())

    applications = query.all()

    return render_template(
        "admin/applications.html",
        applications=applications
    )
