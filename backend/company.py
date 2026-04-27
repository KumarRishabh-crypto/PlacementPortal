from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from backend.database import db, Company, PlacementDrive, Application
from datetime import datetime

company_bp = Blueprint("company", __name__, url_prefix="/company")


# -------------------- ACCESS CONTROL --------------------
def company_only():
    return current_user.is_authenticated and current_user.role == "company"


def get_company():
    """Always return the logged-in user's Company row"""
    return Company.query.filter_by(user_id=current_user.id).first()


# ---------------- DASHBOARD ----------------
@company_bp.route("/dashboard")
@login_required
def dashboard():
    if not company_only():
        flash("Please login as company to continue", "warning")
        return redirect("/login")

    company = get_company()
    if not company:
        flash("Company profile not found", "danger")
        return redirect("/login")

    # ✅ Stats
    total_drives = PlacementDrive.query.filter_by(company_id=company.id).count()

    total_apps = (
        Application.query
        .join(PlacementDrive)
        .filter(PlacementDrive.company_id == company.id)
        .count()
    )

    selected = (
        Application.query
        .join(PlacementDrive)
        .filter(
            PlacementDrive.company_id == company.id,
            Application.status == "selected"
        )
        .count()
    )

    drives = (
        PlacementDrive.query
        .filter_by(company_id=company.id)
        .order_by(PlacementDrive.created_at.desc())
        .all()
    )

    return render_template(
        "company/dashboard.html",
        company=company,
        drives=drives,
        total_drives=total_drives,
        total_apps=total_apps,
        selected=selected
    )


# ---------------- VIEW DRIVES PAGE ----------------
@company_bp.route("/placement-drives")
@login_required
def placement_drives():
    if not company_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    company = get_company()
    if not company:
        flash("Company profile not found", "danger")
        return redirect("/login")

    drives = PlacementDrive.query.filter_by(company_id=company.id).all()

    return render_template(
        "company/company_placement_drives.html",
        drives=drives,
        company=company
    )


# ---------------- CREATE DRIVE ----------------
@company_bp.route("/placement-drives/create", methods=["POST"])
@login_required
def create_drive():
    if not company_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    company = get_company()
    if not company:
        flash("Company profile not found", "danger")
        return redirect("/login")

    deadline = datetime.strptime(
        request.form.get("deadline"),
        "%Y-%m-%d"
    ).date()

    drive = PlacementDrive(
        company_id=company.id,  # ✅ CORRECT FK
        job_title=request.form.get("job_title"),
        description=request.form.get("job_description"),
        eligibility=request.form.get("eligibility"),
        min_cgpa=request.form.get("min_cgpa") or None,
        deadline=deadline,
        status="pending"
    )

    db.session.add(drive)
    db.session.commit()

    flash("Placement drive created and sent for admin approval", "success")
    return redirect(url_for("company.placement_drives"))


# -------------------- APPLICATIONS --------------------
@company_bp.route("/applications")
@login_required
def applications():
    if not company_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    company = get_company()
    if not company:
        flash("Company profile not found", "danger")
        return redirect("/login")

    apps = (
        Application.query
        .join(PlacementDrive)
        .filter(PlacementDrive.company_id == company.id)
        .all()
    )

    return render_template(
        "company/company_applications.html",
        apps=apps,
        company=company
    )


# -------------------- UPDATE APPLICATION STATUS --------------------
@company_bp.route("/application/<int:app_id>/<status>")
@login_required
def update_application_status(app_id, status):
    if not company_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    if status not in ["shortlisted", "selected", "rejected"]:
        flash("Invalid application status", "danger")
        return redirect(url_for("company.applications"))

    company = get_company()
    if not company:
        flash("Company profile not found", "danger")
        return redirect("/login")

    app = Application.query.get_or_404(app_id)

    # ✅ STRONG SECURITY CHECK
    if app.drive.company_id != company.id:
        flash("Unauthorized action", "danger")
        return redirect(url_for("company.applications"))

    app.status = status
    db.session.commit()

    flash(f"Application marked as {status}", "success")
    return redirect(url_for("company.applications"))


# -------------------- DRIVE APPLICATIONS (MODAL) --------------------
@company_bp.route("/drive/<int:drive_id>/applications")
@login_required
def drive_applications(drive_id):
    if not company_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    company = get_company()
    if not company:
        flash("Company profile not found", "danger")
        return redirect("/login")

    drive = PlacementDrive.query.get_or_404(drive_id)

    if drive.company_id != company.id:
        flash("Unauthorized action", "danger")
        return redirect(url_for("company.placement_drives"))

    apps = (
        Application.query
        .filter_by(drive_id=drive.id)
        .all()
    )

    return render_template(
        "company/_applications_modal.html",
        drive=drive,
        apps=apps
    )


# -------------------- EDIT DRIVE --------------------
@company_bp.route("/drive/<int:drive_id>/edit", methods=["POST"])
@login_required
def edit_drive(drive_id):
    if not company_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    company = get_company()
    if not company:
        flash("Company profile not found", "danger")
        return redirect("/login")

    drive = PlacementDrive.query.get_or_404(drive_id)

    if drive.company_id != company.id:
        flash("Unauthorized action", "danger")
        return redirect(url_for("company.placement_drives"))

    drive.job_title = request.form["job_title"]
    drive.eligibility = request.form["eligibility"]
    drive.min_cgpa = request.form.get("min_cgpa") or None
    drive.deadline = datetime.strptime(
        request.form["deadline"], "%Y-%m-%d"
    ).date()

    db.session.commit()
    flash("Drive updated successfully", "success")
    return redirect(url_for("company.placement_drives"))


# -------------------- CLOSE DRIVE --------------------
@company_bp.route("/drive/<int:drive_id>/close")
@login_required
def close_drive(drive_id):
    if not company_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    company = get_company()
    if not company:
        flash("Company profile not found", "danger")
        return redirect("/login")

    drive = PlacementDrive.query.get_or_404(drive_id)

    if drive.company_id != company.id:
        flash("Unauthorized action", "danger")
        return redirect(url_for("company.placement_drives"))

    drive.status = "closed"
    db.session.commit()

    flash("Drive closed successfully", "warning")
    return redirect(url_for("company.placement_drives"))
