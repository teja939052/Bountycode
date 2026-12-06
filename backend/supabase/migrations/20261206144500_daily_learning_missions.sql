-- Daily plan reservations; never a learning evidence or reward ledger.
CREATE TABLE public.daily_learning_missions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
  study_date date NOT NULL,
  action_id varchar(300) NOT NULL,
  content_id varchar(255) NOT NULL,
  content_version varchar(100) NOT NULL,
  skill_id varchar(255) NOT NULL,
  domain varchar(100) NOT NULL,
  title text NOT NULL,
  estimated_minutes integer NOT NULL,
  status varchar(20) NOT NULL DEFAULT 'in_progress',
  revision integer NOT NULL DEFAULT 0,
  step_index integer NOT NULL DEFAULT 0,
  phase varchar(20) NOT NULL DEFAULT 'learn',
  created_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  CONSTRAINT uq_daily_learning_mission_action UNIQUE (user_id,study_date,action_id),
  CONSTRAINT ck_daily_learning_mission_status CHECK (status IN ('in_progress','completed','cancelled')),
  CONSTRAINT ck_daily_learning_mission_bounds CHECK (estimated_minutes BETWEEN 1 AND 720 AND step_index >= 0 AND revision >= 0),
  CONSTRAINT ck_daily_learning_mission_phase CHECK (phase IN ('learn','assessment'))
);
CREATE UNIQUE INDEX uq_daily_learning_mission_active ON public.daily_learning_missions(user_id,study_date) WHERE status='in_progress';
ALTER TABLE public.daily_learning_missions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.daily_learning_missions FROM PUBLIC, anon, authenticated;
