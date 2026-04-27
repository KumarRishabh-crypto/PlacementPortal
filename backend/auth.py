from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user
from backend.database import db, User, Student, Company
from sqlalchemy.exc import IntegrityError

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/")
def home():
    return redirect("/login")


# ---------------- LOGIN ----------------
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")

        user = User.query.filter_by(email=email, role=role).first()

        if not user or user.password != password:
            flash("Invalid email or password", "danger")
            return redirect(url_for("auth.login"))

        if user.status != "active":
            flash("Your account is inactive. Contact admin.", "warning")
            return redirect(url_for("auth.login"))

        # Company approval check
        if role == "company":
            company = Company.query.filter_by(user_id=user.id).first()
            if not company or company.approval_status != "approved":
                flash("Company not approved by admin yet", "warning")
                return redirect(url_for("auth.login"))

        login_user(user)

        flash("Login successful", "success")

        if role == "admin":
            return redirect("/admin/dashboard")
        elif role == "company":
            return redirect("/company/dashboard")
        elif role == "student":
            return redirect("/student/dashboard")

    return render_template("common/login.html")


# ---------------- LOGOUT ----------------
@auth_bp.route("/logout")
def logout():
    logout_user()
    flash("Logged out successfully", "info")
    return redirect(url_for("auth.login"))


# ---------------- STUDENT REGISTER ----------------
@auth_bp.route("/register/student", methods=["GET", "POST"])
def register_student():
    if request.method == "POST":
        try:
            # ---------------- CREATE USER ----------------
            user = User(
                name=request.form.get("name"),
                email=request.form.get("email"),
                password=request.form.get("password"),
                role="student",
                status="active"
            )
            db.session.add(user)
            db.session.flush()  # ✅ get user.id without commit

            # ---------------- CREATE STUDENT ----------------
            student = Student(
                user_id=user.id,
                roll_no=request.form.get("roll_no"),
                branch=request.form.get("department"),
                cgpa=float(request.form.get("cgpa")),
                phone=request.form.get("phone"),
                year=int(request.form.get("year"))
            )
            db.session.add(student)
            db.session.commit()

            flash("Student registered successfully. Please login.", "success")
            return redirect(url_for("auth.login"))

        except IntegrityError as e:
            db.session.rollback()
            msg = str(e.orig).lower()

            if "roll_no" in msg:
                flash("Roll number already exists", "danger")
            elif "email" in msg:
                flash("Email already registered", "danger")
            else:
                flash("Duplicate entry detected", "danger")

            return redirect(url_for("auth.register_student"))

        except Exception:
            db.session.rollback()
            flash("Something went wrong. Please try again.", "danger")
            return redirect(url_for("auth.register_student"))

    return render_template("student_register.html")


# ---------------- COMPANY REGISTER ----------------
@auth_bp.route("/register/company", methods=["GET", "POST"])
def register_company():
    if request.method == "POST":
        try:
            # ---------------- CREATE USER ----------------
            user = User(
                name=request.form.get("company_name"),
                email=request.form.get("email"),
                password=request.form.get("password"),
                role="company",
                status="active"
            )
            db.session.add(user)
            db.session.flush()  # ✅ get user.id

            # ---------------- CREATE COMPANY ----------------
            company = Company(
                user_id=user.id,
                company_name=request.form.get("company_name"),
                hr_name=request.form.get("hr_name"),
                hr_email=request.form.get("email"),
                hr_phone=request.form.get("phone"),
                website=request.form.get("website"),
                approval_status="pending"
            )
            db.session.add(company)
            db.session.commit()

            flash("Company registered. Await admin approval.", "info")
            return redirect(url_for("auth.login"))

        except IntegrityError as e:
            db.session.rollback()
            msg = str(e.orig).lower()

            if "email" in msg:
                flash("Email already registered", "danger")
            elif "company_name" in msg:
                flash("Company already registered", "danger")
            else:
                flash("Duplicate entry detected", "danger")

            return redirect(url_for("auth.register_company"))

        except Exception:
            db.session.rollback()
            flash("Something went wrong. Please try again.", "danger")
            return redirect(url_for("auth.register_company"))

    return render_template("company_register.html")
