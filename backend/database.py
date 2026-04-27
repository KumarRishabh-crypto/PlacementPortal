from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

# -------------------- USERS --------------------
class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

    role = db.Column(db.String(20), nullable=False)  # admin / student / company
    status = db.Column(db.String(20), default="active")  # active / blocked

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    student = db.relationship(
        "Student",
        backref="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    company = db.relationship(
        "Company",
        backref="user",
        uselist=False,
        cascade="all, delete-orphan"
    )


# -------------------- STUDENTS --------------------
class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )

    roll_no = db.Column(db.String(50), unique=True, nullable=False)
    branch = db.Column(db.String(100), nullable=False)
    cgpa = db.Column(db.Float, nullable=False)
    phone = db.Column(db.String(20))
    year = db.Column(db.Integer, nullable=False)

    applications = db.relationship(
        "Application",
        backref="student",
        cascade="all, delete-orphan"
    )
    resume = db.Column(db.String(255)) 

# -------------------- COMPANIES --------------------
class Company(db.Model):
    __tablename__ = "companies"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )

    company_name = db.Column(db.String(150), nullable=False)
    hr_name = db.Column(db.String(100))
    hr_email = db.Column(db.String(120))
    hr_phone = db.Column(db.String(20))
    website = db.Column(db.String(150))

    approval_status = db.Column(
        db.String(20),
        default="pending"
    )  # pending / approved / rejected

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    drives = db.relationship(
        "PlacementDrive",
        backref="company",
        cascade="all, delete-orphan"
    )


# -------------------- PLACEMENT DRIVES --------------------
class PlacementDrive(db.Model):
    __tablename__ = "placement_drives"

    id = db.Column(db.Integer, primary_key=True)

    company_id = db.Column(
        db.Integer,
        db.ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False
    )

    job_title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    eligibility = db.Column(db.String(200))
    min_cgpa = db.Column(db.Float)

    deadline = db.Column(db.Date, nullable=False)

    status = db.Column(
        db.String(20),
        default="pending"
    )  # pending / approved / closed / rejected

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    applications = db.relationship(
        "Application",
        backref="drive",
        cascade="all, delete-orphan"
    )


# -------------------- APPLICATIONS --------------------
class Application(db.Model):
    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False
    )

    drive_id = db.Column(
        db.Integer,
        db.ForeignKey("placement_drives.id", ondelete="CASCADE"),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        default="applied"
    )  # applied / shortlisted / selected / rejected

    applied_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint(
            "student_id",
            "drive_id",
            name="unique_application"
        ),
    )
