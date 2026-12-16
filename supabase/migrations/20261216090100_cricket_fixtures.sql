-- Canonical, server-managed storage for verified India men's international
-- fixtures. This migration creates the table only; it does not import the
-- JSON registry or change the current FastAPI fixture source.
create table if not exists public.cricket_fixtures (
    id text primary key
        check (id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$'),
    teams jsonb not null
        check (
            case
                when jsonb_typeof(teams) <> 'array' then false
                when jsonb_array_length(teams) <> 2 then false
                else jsonb_typeof(teams -> 0) = 'string'
                    and jsonb_typeof(teams -> 1) = 'string'
                    and length(btrim(teams ->> 0)) > 0
                    and length(btrim(teams ->> 1)) > 0
                    and ((lower(btrim(teams ->> 0)) = 'india') <> (lower(btrim(teams ->> 1)) = 'india'))
            end
        ),
    format text not null check (format in ('TEST', 'ODI', 'T20I')),
    gender text not null check (gender = 'men'),
    competition_type text not null check (competition_type = 'international'),
    team_level text not null check (team_level = 'senior'),
    scheduled_start timestamptz not null,
    venue text,
    source_url text
        check (source_url is null or source_url ~ '^https?://[^[:space:]]+$'),
    verification_status text not null default 'unverified'
        check (verification_status in ('unverified', 'verified', 'rejected')),
    verified_at timestamptz,
    status text not null default 'scheduled'
        check (status in ('scheduled', 'completed', 'cancelled', 'postponed', 'rescheduled', 'abandoned')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (
        verification_status <> 'verified'
        or (verified_at is not null and source_url is not null)
    )
);

comment on table public.cricket_fixtures is
    'Canonical India men senior international fixture records. Eligibility and verification freshness are enforced by the shared backend normalizer.';
comment on column public.cricket_fixtures.scheduled_start is
    'PostgreSQL timestamptz stores the UTC instant; clients must provide timezone-aware values.';
comment on column public.cricket_fixtures.verified_at is
    'Timestamp when a human checked the official source; backend eligibility retains the seven-day freshness rule.';

create index if not exists idx_cricket_fixtures_upcoming
    on public.cricket_fixtures (scheduled_start)
    where status = 'scheduled' and verification_status = 'verified';

create or replace function public.prepare_cricket_fixture_update()
returns trigger
language plpgsql
set search_path = pg_catalog
as $$
begin
    new.updated_at := pg_catalog.now();

    if old.verification_status = 'verified'
        and (
            new.teams is distinct from old.teams
            or new.format is distinct from old.format
            or new.gender is distinct from old.gender
            or new.competition_type is distinct from old.competition_type
            or new.team_level is distinct from old.team_level
            or new.scheduled_start is distinct from old.scheduled_start
            or new.venue is distinct from old.venue
            or new.source_url is distinct from old.source_url
        )
    then
        -- Require a separate, deliberate verification after schedule or
        -- classification details have changed. This also overrides attempts
        -- to edit and re-verify in a single UPDATE statement.
        new.verification_status := 'unverified';
        new.verified_at := null;
    end if;

    return new;
end;
$$;
revoke all on function public.prepare_cricket_fixture_update() from public, anon, authenticated;

drop trigger if exists cricket_fixtures_prepare_update on public.cricket_fixtures;
create trigger cricket_fixtures_prepare_update
    before update on public.cricket_fixtures
    for each row execute function public.prepare_cricket_fixture_update();

alter table public.cricket_fixtures enable row level security;
revoke all on table public.cricket_fixtures from public, anon, authenticated, service_role;
grant select, insert, update, delete on table public.cricket_fixtures to authenticated;
-- The existing FastAPI service uses its server-only service role to read data.
-- Keep that trusted server path read-only for this table.
grant select on table public.cricket_fixtures to service_role;

drop policy if exists cricket_fixtures_admin_manage on public.cricket_fixtures;
create policy cricket_fixtures_admin_manage
    on public.cricket_fixtures
    for all
    to authenticated
    using (
        exists (
            select 1
            from public.cricket_fixture_admins as admins
            where admins.user_id = (select auth.uid())
        )
    )
    with check (
        exists (
            select 1
            from public.cricket_fixture_admins as admins
            where admins.user_id = (select auth.uid())
        )
    );
