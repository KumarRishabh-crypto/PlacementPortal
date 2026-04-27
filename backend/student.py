import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from datetime import date
from backend.database import db, Student, Company, PlacementDrive, Application

student_bp = Blueprint("student", __name__, url_prefix="/student")


# -------------------- ACCESS CONTROL --------------------
def student_only():
    return current_user.is_authenticated and current_user.role == "student"


def get_student():
    """Always return logged-in student's row"""
    return Student.query.filter_by(user_id=current_user.id).first()

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() == "pdf"


# -------------------- DASHBOARD --------------------
@student_bp.route("/dashboard")
@login_required
def dashboard():
    if not student_only():
        flash("Please login as student to continue", "warning")
        return redirect("/login")

    student = get_student()
    if not student:
        flash("Student profile not found", "danger")
        return redirect("/login")

    applied = Application.query.filter_by(student_id=student.id).count()
    shortlisted = Application.query.filter_by(
        student_id=student.id, status="shortlisted"
    ).count()
    selected = Application.query.filter_by(
        student_id=student.id, status="selected"
    ).count()

    applications = (
        Application.query
        .filter_by(student_id=student.id)
        .order_by(Application.applied_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "student/dashboard.html",
        user=current_user,
        student=student,
        applied=applied,
        shortlisted=shortlisted,
        selected=selected,
        applications=applications
    )


# -------------------- VIEW PLACEMENT DRIVES --------------------
@student_bp.route("/drives")
@login_required
def placement_drives():
    if not student_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    student = get_student()
    if not student:
        flash("Student profile not found", "danger")
        return redirect("/login")

    drives = (
        db.session.query(PlacementDrive, Company)
        .join(Company)
        .filter(
            PlacementDrive.status == "approved",
            Company.approval_status == "approved",
            PlacementDrive.deadline >= date.today()
        )
        .order_by(PlacementDrive.created_at.desc())
        .all()
    )

    applied_drive_ids = {
        app.drive_id
        for app in Application.query.filter_by(student_id=student.id).all()
    }

    return render_template(
        "student/drives.html",
        user=current_user,
        student=student,
        drives=drives,
        applied_drive_ids=applied_drive_ids,
    )


# -------------------- APPLY TO DRIVE --------------------
@student_bp.route("/apply/<int:drive_id>", methods=["POST"])
@login_required
def apply(drive_id):
    if not student_only():
        flash("Please login as student to apply", "warning")
        return redirect("/login")

    student = get_student()
    if not student:
        flash("Student profile not found", "danger")
        return redirect("/login")

    drive = PlacementDrive.query.get_or_404(drive_id)

    if (
        drive.status != "approved"
        or drive.company.approval_status != "approved"
        or drive.deadline < date.today()
    ):
        flash("This drive is no longer available", "danger")
        return redirect(url_for("student.placement_drives"))

    if Application.query.filter_by(
        student_id=student.id,
        drive_id=drive.id
    ).first():
        flash("You have already applied to this drive", "warning")
        return redirect(url_for("student.placement_drives"))

    if drive.min_cgpa is not None and student.cgpa < drive.min_cgpa:
        flash("You do not meet the CGPA requirement", "danger")
        return redirect(url_for("student.placement_drives"))

    if not student.resume:
        flash("Please upload your resume before applying", "danger")
        return redirect("/student/profile")

    exists = Application.query.filter_by(
        student_id=student.id,
        drive_id=drive_id
    ).first()

    if exists:
        flash("Already applied to this drive", "warning")
        return redirect("/student/drives")
    
    application = Application(
        student_id=student.id,
        drive_id=drive.id,
        status="applied"
    )

    db.session.add(application)
    db.session.commit()

    flash("Application submitted successfully", "success")
    return redirect(url_for("student.placement_drives"))


# -------------------- MY APPLICATIONS --------------------
@student_bp.route("/applications")
@login_required
def applications():
    if not student_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    student = get_student()
    if not student:
        flash("Student profile not found", "danger")
        return redirect("/login")

    applications = (
        db.session.query(Application, PlacementDrive, Company)
        .join(PlacementDrive, Application.drive_id == PlacementDrive.id)
        .join(Company, PlacementDrive.company_id == Company.id)
        .filter(Application.student_id == student.id)
        .order_by(Application.applied_at.desc())
        .all()
    )

    return render_template(
        "student/applications.html",
        user=current_user,
        student=student,
        applications=applications
    )


@student_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if not student_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    student = get_student()

    if request.method == "POST":

        # ---------------- BASIC PROFILE UPDATE ----------------
        current_user.name = request.form.get("name")
        student.phone = request.form.get("phone")
        student.cgpa = float(request.form.get("cgpa"))
        student.year = int(request.form.get("year"))

        # ---------------- RESUME UPLOAD ----------------
        file = request.files.get("resume")

        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Only PDF resumes are allowed", "danger")
                return redirect(url_for("student.profile"))

            upload_dir = current_app.config.get("UPLOAD_FOLDER")

            # 🔥 ENSURE DIRECTORY EXISTS
            os.makedirs(upload_dir, exist_ok=True)

            filename = f"student_{student.id}.pdf"
            file_path = os.path.join(upload_dir, filename)

            file.save(file_path)

            student.resume = filename


        # ---------------- PASSWORD CHANGE (PLAIN TEXT, SAFE) ----------------
        current_password = request.form.get("current_password", "").strip()
        new_password = request.form.get("new_password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()

        # 🚨 Only run password logic if user typed NEW password
        if new_password:
            if current_password != current_user.password:
                flash("Current password is incorrect", "danger")
                return redirect(url_for("student.profile"))

            if new_password != confirm_password:
                flash("New passwords do not match", "danger")
                return redirect(url_for("student.profile"))

            current_user.password = new_password
            flash("Password updated successfully", "success")


        db.session.commit()
        flash("Profile updated successfully", "success")
        return redirect(url_for("student.profile"))

    return render_template(
        "student/profile.html",
        user=current_user,
        student=student
    )

@student_bp.route("/resume/delete", methods=["POST"])
@login_required
def delete_resume():
    if not student_only():
        flash("Unauthorized access", "danger")
        return redirect("/login")

    student = get_student()

    if not student or not student.resume:
        flash("No resume found to delete", "warning")
        return redirect(url_for("student.profile"))

    upload_dir = current_app.config.get("UPLOAD_FOLDER")
    file_path = os.path.join(upload_dir, student.resume)

    # 🔥 delete file from disk
    if os.path.exists(file_path):
        os.remove(file_path)

    # 🔥 delete from DB
    student.resume = None
    db.session.commit()

    flash("Resume deleted successfully", "success")
    return redirect(url_for("student.profile"))