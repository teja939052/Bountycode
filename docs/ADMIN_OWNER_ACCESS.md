# Founder console: Google-only access

The founder console is available only after Supabase Google OAuth. BountyCode no longer asks for a TOTP authenticator or AAL2. Keep Google's own account protection enabled.

Both server-only Render settings are mandatory: ADMIN_USER_ID (the exact existing public.users UUID) and ADMIN_EMAILS (the corresponding email). The backend checks the signed Supabase token, OAuth authentication method, linked auth user UUID, provider-verified Google identity and stored Google subject, and live session on every founder request. Other OAuth providers, password and recovery sessions, subscriptions and editable metadata cannot grant administrator permissions. Legacy password sessions remain available to students but never grant founder permissions.

The old /security/mfa URL redirects to /admin, which remains guarded. The app no longer enrolls or verifies TOTP factors. Existing Supabase factors are not automatically deleted from user accounts. Do not expose server owner settings to the frontend.

After deployment, sign out and sign in using Google; verify the founder console works and a separate student account gets 403 on the admin API. If access fails, check the configured owner UUID and email, linked Google subject, and active OAuth session. Never publish tokens or setup secrets.
