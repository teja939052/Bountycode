-- BountyCode — Add the Supabase Auth ownership key to the canonical user table
--
-- The ORM identity model has always exposed this nullable bridge column so a
-- Supabase subject can be linked to one application user while legacy password
-- sessions remain available during the staged auth migration.

ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS supabase_auth_user_id UUID;

CREATE UNIQUE INDEX IF NOT EXISTS ix_users_supabase_auth_user_id
    ON public.users (supabase_auth_user_id)
    WHERE supabase_auth_user_id IS NOT NULL;
