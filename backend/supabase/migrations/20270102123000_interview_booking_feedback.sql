-- Persist the feedback already produced by the interview-booking submit route.
-- Booking score remains the existing compact 0–10 integer summary.
ALTER TABLE interview_bookings
    ADD COLUMN IF NOT EXISTS ai_feedback JSONB;

ALTER TABLE interview_bookings
    ADD COLUMN IF NOT EXISTS completed_at TIMESTAMPTZ;
