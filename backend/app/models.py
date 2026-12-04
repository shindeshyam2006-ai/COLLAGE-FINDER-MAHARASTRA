from sqlalchemy import Boolean, Column, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


class College(Base):
    __tablename__ = "colleges"

    id = Column(Integer, primary_key=True, index=True)
    dte_code = Column(String(20), unique=True, index=True, nullable=False)
    admission_portal = Column(String(30), nullable=False, default="MHT-CET CAP")  # 'MHT-CET CAP' or 'JoSAA'
    name = Column(String(300), nullable=False, index=True)
    short_name = Column(String(120), nullable=True)
    city = Column(String(100), nullable=True, index=True)
    district = Column(String(100), nullable=True, index=True)
    region = Column(String(80), nullable=True)
    address = Column(Text, nullable=True)
    university = Column(String(200), nullable=True)
    status = Column(String(80), nullable=True)  # Government, Un-Aided, University, etc.
    autonomous = Column(Boolean, default=False, index=True)
    autonomous_since = Column(Integer, nullable=True)
    newly_autonomous = Column(Boolean, default=False, index=True)
    is_new_2026 = Column(Boolean, default=False)
    minority_status = Column(String(120), nullable=True)
    established_year = Column(Integer, nullable=True)
    naac_grade = Column(String(20), nullable=True)
    nirf_rank = Column(Integer, nullable=True)
    nirf_band = Column(String(40), nullable=True)
    nirf_year = Column(Integer, nullable=True)
    nirf_score = Column(Float, nullable=True)
    tuition_fee = Column(Integer, nullable=True)
    development_fee = Column(Integer, nullable=True)
    fees_per_year = Column(Integer, nullable=True)
    fee_source = Column(String(200), nullable=True)
    total_intake = Column(Integer, nullable=True)
    website_url = Column(String(400), nullable=True)
    admission_url = Column(String(400), nullable=True)
    maps_url = Column(String(400), nullable=True)
    cetcell_url = Column(String(400), nullable=True)
    hostel = Column(Boolean, nullable=True)
    description = Column(Text, nullable=True)
    logo_url = Column(String(500), nullable=True)
    cover_image_url = Column(String(500), nullable=True)
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)
    momentum_tag = Column(String(20), default="Stable")  # Rising / Stable / Falling
    momentum_reason = Column(String(300), nullable=True)
    cutoff_delta_2y = Column(Float, nullable=True)
    base_score = Column(Float, nullable=True, index=True)
    data_source = Column(String(200), nullable=False)
    data_year = Column(Integer, nullable=False)

    branches = relationship("Branch", back_populates="college", cascade="all, delete-orphan")
    placements = relationship("Placement", back_populates="college", cascade="all, delete-orphan")
    insights = relationship("CollegeInsight", back_populates="college", cascade="all, delete-orphan")


class Branch(Base):
    __tablename__ = "branches"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    choice_code = Column(String(30), nullable=False, index=True)
    branch_name = Column(String(250), nullable=False)
    branch_group = Column(String(80), nullable=False, index=True)
    intake = Column(Integer, nullable=True)
    tfws_intake = Column(Integer, nullable=True)
    nba_accredited = Column(Boolean, default=False)
    gender_restriction = Column(String(40), default="Co-Education")
    university = Column(String(200), nullable=True)
    data_source = Column(String(200), nullable=False)
    data_year = Column(Integer, nullable=False)

    college = relationship("College", back_populates="branches")
    cutoffs = relationship("Cutoff", back_populates="branch", cascade="all, delete-orphan")


class Cutoff(Base):
    __tablename__ = "cutoffs"

    id = Column(Integer, primary_key=True, index=True)
    branch_id = Column(Integer, ForeignKey("branches.id", ondelete="CASCADE"), nullable=False, index=True)
    exam_type = Column(String(30), nullable=False, index=True)  # MHT-CET, JEE-Main-CAP, JEE-Main-JoSAA, JEE-Advanced-JoSAA
    year = Column(Integer, nullable=False, index=True)
    cap_round = Column(Integer, nullable=False)
    is_final_for_category = Column(Boolean, default=False, index=True)
    category = Column(String(30), nullable=False, index=True)  # OPEN, OBC, SC, ST, VJ, NT1, NT2, NT3, SBC, SEBC, EWS, TFWS, AI, MI
    gender = Column(String(20), nullable=False, index=True)  # General, Female, Both
    seat_type = Column(String(40), nullable=False, index=True)
    quota_scope = Column(String(40), nullable=False, index=True)  # State Level, Home University, Other than Home University, All India, Minority, Home State, Other State
    stage = Column(String(30), nullable=True)
    closing_percentile = Column(Float, nullable=True)
    opening_rank = Column(Integer, nullable=True)
    closing_rank = Column(Integer, nullable=True)
    source = Column(String(200), nullable=False)

    branch = relationship("Branch", back_populates="cutoffs")

    __table_args__ = (
        Index("ix_cutoffs_lookup", "exam_type", "year", "is_final_for_category", "category", "gender"),
    )


class Placement(Base):
    __tablename__ = "placements"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    branch_id = Column(Integer, ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)
    year = Column(Integer, nullable=False)
    intake_count = Column(Integer, nullable=True)
    graduated_count = Column(Integer, nullable=True)
    students_placed = Column(Integer, nullable=True)
    higher_studies_count = Column(Integer, nullable=True)
    highest_package_lpa = Column(Float, nullable=True)
    average_package_lpa = Column(Float, nullable=True)
    median_package_lpa = Column(Float, nullable=True)
    top_recruiters = Column(Text, nullable=True)
    source = Column(String(250), nullable=False)

    college = relationship("College", back_populates="placements")


class CollegeInsight(Base):
    __tablename__ = "college_insights"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True, index=True)
    insight_type = Column(String(40), nullable=False, index=True)  # NEWLY_AUTONOMOUS, SHARP_RISE, SHARP_DROP, NEW_INSTITUTE, CAP_UPDATE
    title = Column(String(250), nullable=False)
    description = Column(Text, nullable=False)
    metric_value = Column(Float, nullable=True)
    year = Column(Integer, nullable=False)
    source = Column(String(200), nullable=False)

    college = relationship("College", back_populates="insights")
