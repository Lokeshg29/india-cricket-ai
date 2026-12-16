-- Server-controlled allowlist for fixture administration.
-- Apply after the owner has an account in Supabase Auth.
create table if not exists public.cricket_fixture_admins (
    user_id uuid primary key references auth.users(id) on delete restrict,
    created_at timestamptz not null default now()
);

alter table public.cricket_fixture_admins enable row level security;

revoke all on table public.cricket_fixture_admins from public, anon, authenticated;
grant select on table public.cricket_fixture_admins to authenticated;

drop policy if exists cricket_fixture_admins_read_own_membership
    on public.cricket_fixture_admins;
create policy cricket_fixture_admins_read_own_membership
    on public.cricket_fixture_admins
    for select
    to authenticated
    using (auth.uid() = user_id);

-- Only this explicitly listed Supabase Auth user is an initial administrator.
insert into public.cricket_fixture_admins (user_id)
values ('b590fddd-e4b3-4f50-84ed-90485851cf09')
on conflict (user_id) do nothing;
