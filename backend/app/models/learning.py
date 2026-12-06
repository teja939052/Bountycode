"""Learning domain models — skills, skill states, attempts, evidence, mastery, SRS, repair."""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    Date,
    CheckConstraint,
    Index,
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Skill(Base):
    """Canonical skill definition — from content/lesson_definitions.py and world registries."""

    __tablename__ = "skills"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    topic: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sub_topic: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    difficulty: Mapped[str] = mapped_column(String(50), nullable=False)  # easy, medium, hard, expert
    prerequisites: Mapped[list[UUID]] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb"), nullable=False
    )
    content_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    prerequisite_links: Mapped[list["SkillPrerequisite"]] = relationship(
        back_populates="skill", foreign_keys="SkillPrerequisite.skill_id", cascade="all, delete-orphan"
    )
    learner_states: Mapped[list["LearnerSkillState"]] = relationship(back_populates="skill", cascade="all, delete-orphan")


class SkillPrerequisite(Base):
    """Skill prerequisite relationship — DAG for learning paths."""

    __tablename__ = "skill_prerequisites"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    skill_id: Mapped[UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    prerequisite_skill_id: Mapped[UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    skill: Mapped["Skill"] = relationship(back_populates="prerequisite_links", foreign_keys=[skill_id])

    __table_args__ = (
        UniqueConstraint("skill_id", "prerequisite_skill_id", name="uq_skill_prerequisite"),
    )


class LearnerSkillState(Base):
    """Per-user-per-skill mastery state — migrated from MongoDB `skill_graphs`."""

    __tablename__ = "learner_skill_state"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    score: Mapped[float] = mapped_column(Integer, default=0, nullable=False)  # 0-100 percent
    mastery_level: Mapped[str] = mapped_column(String(50), default="beginner", nullable=False)  # beginner, intermediate, advanced, master
    total_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_practiced: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="skill_states")
    skill: Mapped["Skill"] = relationship(back_populates="learner_states")

    __table_args__ = (
        UniqueConstraint("user_id", "skill_id", name="uq_learner_skill_state"),
    )


class LearningAttempt(Base):
    """Immutable learning attempt record — one per question/activity interaction."""

    __tablename__ = "learning_attempts"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("skills.id", ondelete="SET NULL"), nullable=True, index=True)
    question_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    activity_type: Mapped[str] = mapped_column(String(50), nullable=False)  # practice, repair, retest, mock, lesson
    score: Mapped[float] = mapped_column(Integer, nullable=False)  # 0-10
    evidence_type: Mapped[str] = mapped_column(String(50), nullable=False)  # independent, assisted, hint, repair
    passing_score: Mapped[float] = mapped_column(Integer, default=7, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    attempt_metadata: Mapped[dict] = mapped_column(JSONB, default=dict, server_default=text("'{}'::jsonb"), nullable=False)
    assessment_session_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), nullable=True, index=True)
    encounter_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped["User"] = relationship(back_populates="learning_attempts")
    skill: Mapped[Optional["Skill"]] = relationship()


class LearningEvidence(Base):
    """Evidence of learning — immutable, append-only. Never overwritten."""

    __tablename__ = "learning_evidence"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    attempt_id: Mapped[UUID] = mapped_column(ForeignKey("learning_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("skills.id", ondelete="SET NULL"), nullable=True, index=True)
    evidence_data: Mapped[dict] = mapped_column(JSONB, default=dict, server_default=text("'{}'::jsonb"), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(50), nullable=False)  # solution, hint, repair, transfer
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped["User"] = relationship()


class MasterySnapshot(Base):
    """Mastery level snapshots — historical record of skill mastery changes."""

    __tablename__ = "mastery_snapshots"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    mastery_level: Mapped[str] = mapped_column(String(50), nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score_at_snapshot: Mapped[float] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ReviewCard(Base):
    """Spaced repetition card — migrated from MongoDB `srs_cards`."""

    __tablename__ = "review_cards"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    problem_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    next_review: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(50), default="medium", nullable=False)
    interval: Mapped[int] = mapped_column(Integer, default=1, nullable=False)  # days
    repetitions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ease_factor: Mapped[int] = mapped_column(BigInteger, default=2500, nullable=False)  # SM-2 ease factor * 1000
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "problem_id", name="uq_review_card"),
    )


class RepairMission(Base):
    """Repair mission — diagnostic → guided practice → retest flow."""

    __tablename__ = "repair_missions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="open", nullable=False)  # open, in_progress, completed, failed
    tier: Mapped[str] = mapped_column(String(50), default="repair", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    remediation_attempts: Mapped[list["RemediationAttempt"]] = relationship(back_populates="repair_mission", cascade="all, delete-orphan")


class RemediationAttempt(Base):
    """Individual remediation attempt within a repair mission."""

    __tablename__ = "remediation_attempts"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    repair_mission_id: Mapped[UUID] = mapped_column(ForeignKey("repair_missions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    score: Mapped[float] = mapped_column(Integer, nullable=False)  # 0-10
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    repair_mission: Mapped["RepairMission"] = relationship(back_populates="remediation_attempts")


class DailyChallengeUser(Base):
    """Per-user daily challenge state.

    Migrated from MongoDB `daily_challenges_users` collection.
    """

    __tablename__ = "daily_challenges_users"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    challenge_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    challenge_type: Mapped[str] = mapped_column(String(50), nullable=False, default="coding")
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="in_progress"
    )  # in_progress, completed, abandoned
    score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "challenge_date", name="uq_daily_challenges_user_date"),
    )

    user: Mapped["User"] = relationship()


class LearningModule(Base):
    """Learning module definition — migrated from MongoDB `learning_modules` collection."""

    __tablename__ = "learning_modules"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    question_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(50), nullable=False, default="beginner")
    estimated_time_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    steps: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"), nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    badge_reward: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    company_tags: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"), nullable=False)
    topic: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class UserLearningProgress(Base):
    """Per-user per-module progress — migrated from MongoDB `user_learning_progress` collection."""

    __tablename__ = "user_learning_progress"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    module_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("learning_modules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    completed_steps: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"), nullable=False)
    current_step: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    xp_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    badge_unlocked: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "module_id", name="uq_user_learning_progress"),
        {"extend_existing": True},
    )


class QuestionEncounter(Base):
    """A server-created encounter joining a learner, session, and question."""

    __tablename__ = "question_encounters"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_session_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    question_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "assessment_session_id", "question_id", name="uq_question_encounter"),
    )


class BKTObservation(Base):
    """Immutable Bayesian knowledge-tracing observation for an encounter."""

    __tablename__ = "bkt_observations"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    encounter_id: Mapped[UUID] = mapped_column(ForeignKey("question_encounters.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    mastery_level: Mapped[str] = mapped_column(String(50), nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score_at_snapshot: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "encounter_id", name="uq_bkt_observation"),
    )

    user: Mapped["User"] = relationship()


class DiagnosticSession(Base):
    """Durable diagnostic session — PostgreSQL-backed, replaces in-memory dict.

    One row per active diagnostic session. Tracks assigned questions,
    submitted answers, misconceptions detected, completion state, and
    links to QuestionEncounter / LearningAttempt records via
    assessment_session_id. Survives backend restarts and works across
    multiple workers.
    """

    __tablename__ = "diagnostic_sessions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[UUID] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    objective_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    assessment_session_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False, index=True, unique=True
    )
    status: Mapped[str] = mapped_column(
        String(50), default="in_progress", nullable=False
    )  # in_progress | completed | abandoned
    questions: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb"), nullable=False
    )
    answers: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb"), nullable=False
    )
    misconceptions: Mapped[list[dict]] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb"), nullable=False
    )
    mastery_estimate: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    next_action: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    current_question_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "skill_id",
            "assessment_session_id",
            name="uq_diagnostic_session_user_skill_assessment",
        ),
    )

    user: Mapped["User"] = relationship()
    skill: Mapped["Skill"] = relationship()


class RetestAttempt(Base):
    """Server-authoritative retest attempt for misconception resolution.

    One row per retest. Created by the server when a repair plan is issued.
    The client never supplies retest_passed or retest_unassisted — those are
    derived from server-graded attempt records.
    """

    __tablename__ = "retest_attempts"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    diagnostic_session_id: Mapped[UUID] = mapped_column(
        ForeignKey("diagnostic_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    misconception_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    question_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    assessment_session_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False, index=True
    )
    encounter_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False, index=True
    )
    skill_id: Mapped[UUID] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(50), default="pending", nullable=False
    )  # pending | passed | failed
    correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hints_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    independence_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship()
    skill: Mapped["Skill"] = relationship()


class LearningSession(Base):
    """Durable lesson session — PostgreSQL-backed, replaces in-memory dict.

    One row per (user_id, lesson_id) active session. Tracks current step,
    state, submissions, hints used, simulation state, and completion.
    """

    __tablename__ = "learning_sessions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lesson_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    content_version: Mapped[str] = mapped_column(String(100), nullable=False, default="1.0")
    current_step_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    state: Mapped[str] = mapped_column(String(50), default="presenting", nullable=False)
    step_results: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb"), nullable=False
    )
    submissions: Mapped[list] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb"), nullable=False
    )
    hints_used: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb"), nullable=False
    )
    simulation_states: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb"), nullable=False
    )
    max_retries_per_step: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "lesson_id",
            name="uq_learning_session_user_lesson",
        ),
    )

    user: Mapped["User"] = relationship()


class DailyLearningMission(Base):
    """Budget reservation and formative navigation, never a mastery record."""
    __tablename__ = "daily_learning_missions"
    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    study_date: Mapped[date] = mapped_column(Date, nullable=False)
    action_id: Mapped[str] = mapped_column(String(300), nullable=False)
    content_id: Mapped[str] = mapped_column(String(255), nullable=False)
    content_version: Mapped[str] = mapped_column(String(100), nullable=False)
    skill_id: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress", server_default="in_progress")
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    step_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    phase: Mapped[str] = mapped_column(String(20), nullable=False, default="learn", server_default="learn")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("user_id", "study_date", "action_id", name="uq_daily_learning_mission_action"),
        CheckConstraint("status IN ('in_progress','completed','cancelled')", name="ck_daily_learning_mission_status"),
        CheckConstraint("estimated_minutes BETWEEN 1 AND 720 AND step_index >= 0 AND revision >= 0", name="ck_daily_learning_mission_bounds"),
        CheckConstraint("phase IN ('learn','assessment')", name="ck_daily_learning_mission_phase"),
        Index("uq_daily_learning_mission_active", "user_id", "study_date", unique=True, postgresql_where=text("status = 'in_progress'")),
    )
