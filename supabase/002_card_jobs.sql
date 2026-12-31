-- E-paper cards: the web page tells a loader about a new card (or ping / colour
-- test / clear) by adding a row here; the loader asks for its new rows every
-- couple of seconds through next_card_jobs(). Run once in the Supabase SQL editor,
-- after setup.sql. (ntfy.sh refuses messages sent from the kit's web page.)

create table if not exists public.card_jobs (
  id bigint generated always as identity primary key,
  code text not null check (code ~ '^[a-z0-9]{8}$'),
  kind text not null check (kind in ('card', 'ping', 'test', 'clear')),
  url text check (url is null or url ~ '^https://[a-z0-9]+\.supabase\.co/storage/v1/object/public/cards/[a-z0-9]{8}/[a-z0-9-]{8,40}\.bin$'),
  label text check (label is null or char_length(label) <= 40),
  created_at timestamptz not null default now(),
  check ((kind = 'card') = (url is not null))
);
create index if not exists card_jobs_code_id on public.card_jobs (code, id);

-- Anyone with the page may add a job; no one can read, change or delete the
-- table directly. Loaders read only their own jobs, through the function below.
alter table public.card_jobs enable row level security;
-- New Supabase projects don't grant table access to the API roles by default.
grant insert on public.card_jobs to anon, authenticated;
drop policy if exists "card_jobs: anyone can add a job" on public.card_jobs;
create policy "card_jobs: anyone can add a job"
  on public.card_jobs for insert to anon, authenticated with check (true);

-- A loader's new jobs since the last one it saw (only from the last 2 minutes,
-- so a loader that was off doesn't replay old cards). Also drops day-old jobs.
create or replace function public.next_card_jobs(p_code text, p_after bigint)
returns table (id bigint, kind text, url text, label text)
language plpgsql security definer set search_path = public as $$
begin
  delete from card_jobs where created_at < now() - interval '1 day';
  return query
    select j.id, j.kind, j.url, j.label from card_jobs j
    where j.code = p_code and j.id > p_after and j.created_at > now() - interval '2 minutes'
    order by j.id limit 5;
end;
$$;
revoke all on function public.next_card_jobs(text, bigint) from public;
grant execute on function public.next_card_jobs(text, bigint) to anon, authenticated;
