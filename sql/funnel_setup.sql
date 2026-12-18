-- Anonymous visitor funnel for lunabylena.com. Run once in the Supabase SQL editor.
-- Only adds a new table and new functions; nothing existing is touched.
-- No names, emails, IP addresses or birth data are stored.

create table if not exists public.funnel_events (
  visit  text not null,
  kind   text not null,
  step   text not null,
  device text not null default '',
  source text not null default '',
  at     timestamptz not null default now(),
  primary key (visit, kind, step)
);
create index if not exists funnel_events_at on public.funnel_events (at);

-- Nobody can reach the table directly; only the two functions below can, and they need the key.
alter table public.funnel_events enable row level security;
revoke all on public.funnel_events from anon, authenticated;

create or replace function public.funnel_key_ok(p_key text) returns boolean
language sql immutable set search_path = '' as $$
  select coalesce(encode(sha256(convert_to(p_key, 'UTF8')), 'hex') = 'ec432b9dfd56e8f79d82488a716376a75a506d61eb73f30818153417ba77b24a', false)
$$;

create or replace function public.funnel_track(
  p_key text, p_visit text, p_kind text, p_step text, p_device text, p_source text
) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.funnel_key_ok(p_key) then raise exception 'not allowed'; end if;
  insert into public.funnel_events (visit, kind, step, device, source)
  values (left(p_visit, 40), left(p_kind, 20), left(p_step, 30), left(p_device, 10), left(p_source, 60))
  on conflict do nothing;
end $$;

create or replace function public.funnel_report(p_key text, p_days int) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if not public.funnel_key_ok(p_key) then raise exception 'not allowed'; end if;
  select coalesce(jsonb_agg(to_jsonb(t)), '[]'::jsonb) into result from (
    select ((at at time zone 'Europe/Madrid')::date)::text as day, kind, step, device, source, count(*)::int as n
    from public.funnel_events
    where (at at time zone 'Europe/Madrid')::date > (now() at time zone 'Europe/Madrid')::date - p_days
    group by 1, 2, 3, 4, 5
  ) t;
  return result;
end $$;

revoke all on function public.funnel_key_ok(text) from public, anon, authenticated;
revoke all on function public.funnel_track(text, text, text, text, text, text) from public, authenticated;
revoke all on function public.funnel_report(text, int) from public, authenticated;
grant execute on function public.funnel_track(text, text, text, text, text, text) to anon;
grant execute on function public.funnel_report(text, int) to anon;
