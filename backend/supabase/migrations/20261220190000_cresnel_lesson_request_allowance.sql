-- Server-only allowance. One stable module ID, per authenticated BountyCode user.
-- No prompts, responses, grading state or learner evidence is stored here.
CREATE TABLE IF NOT EXISTS public.lesson_coaching_allowances (
  user_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
  lesson_id varchar(255) NOT NULL,
  used integer NOT NULL CHECK (used >= 1 AND used <= 3),
  PRIMARY KEY (user_id, lesson_id)
);
ALTER TABLE public.lesson_coaching_allowances ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.lesson_coaching_allowances FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON public.lesson_coaching_allowances TO service_role;
