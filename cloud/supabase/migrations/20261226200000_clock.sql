-- the clock: every 5 minutes it looks at what is due, in each channel's own time. Each email has a name and goes out once.
create extension if not exists pg_cron; create extension if not exists pg_net;
create table public.mails (name text primary key, tries int not null default 0, sent_at timestamptz, last_error text, created_at timestamptz not null default now());
alter table public.mails enable row level security; revoke all on public.mails from anon, authenticated; grant all on public.mails to service_role;

alter table public.channels add column night boolean not null default false;      -- the night run is on: only then is missing work worth an email

create function app.due(at timestamptz default now()) returns table (kind text, channel text, ref text, name text) language sql stable security definer set search_path = '' as $$
  with c as (select c.id, c.night, (at at time zone c.timezone)::time t, (at at time zone c.timezone)::date d from public.channels c where not c.paused),
  j as (
    select 'topics' kind, id channel, d::text ref from c where t >= '00:30' and t < '01:05' and (night or exists (select 1 from public.topics x where x.channel_id = c.id and x.offered_for = c.d and x.state in ('offered', 'chosen')))
    union all select 'asleep', id, d::text from c where night and t >= '01:45' and t < '02:20' and exists (select 1 from public.topics x where x.channel_id = c.id and x.offered_for = c.d and x.state = 'chosen')
      and not exists (select 1 from public.events e where e.kind = 'mac' and e.at > due.at - interval '50 minutes' and e.at <= due.at)
    union all select 'reels', id, d::text from c where t >= '08:00' and t < '08:35' and (night or exists (select 1 from public.reels r where r.channel_id = c.id and r.state = 'waiting'))
    union all select 'reminder', id, d::text from c where t >= '08:45' and t < '09:00' and exists (select 1 from public.reels r where r.channel_id = c.id and r.state = 'waiting' and r.created_at < due.at - interval '40 minutes')
    union all select 'post', r.channel_id, r.id::text from public.reels r join c on c.id = r.channel_id where r.state = 'approved' and r.slot <= due.at and r.slot > due.at - interval '3 hours')
  select j.kind, j.channel, j.ref, j.kind || ':' || j.channel || ':' || j.ref from j where not exists (select 1 from public.mails m where m.name = j.kind || ':' || j.channel || ':' || j.ref and (m.sent_at is not null or m.tries >= 3)) $$;

create function app.tick() returns int language plpgsql security definer set search_path = '' as $$
declare j record; n int := 0; c record;
begin
  for c in select id, (now() at time zone timezone)::date d from public.channels where not paused and (now() at time zone timezone)::time >= '01:15' and (now() at time zone timezone)::time < '01:50' loop
    if app.fill_topics(c.id, c.d) > 0 then insert into public.events (channel_id, kind, detail) values (c.id, 'topics', 'no choice by 1:15 am, the best scored topics were taken'); end if; end loop;
  for j in select * from app.due() loop
    perform net.http_post(url := (select decrypted_secret from vault.decrypted_secrets where name = 'studio_url') || '/functions/v1/mail', timeout_milliseconds := 60000,
      headers := jsonb_build_object('content-type', 'application/json', 'x-studio', (select decrypted_secret from vault.decrypted_secrets where name = 'studio_token')), body := jsonb_build_object('kind', j.kind, 'channel', j.channel, 'ref', j.ref));
    n := n + 1; end loop;
  return n;
end $$;
-- one sender at a time: only who gets the name may send that email
create function public.claim_mail(p_name text) returns boolean language sql security definer set search_path = '' as
$$ with x as (insert into public.mails as m (name, tries) values (p_name, 1) on conflict (name) do update set tries = m.tries + 1 where m.sent_at is null and m.tries < 3 returning 1) select exists (select 1 from x) $$;
revoke execute on function app.due(timestamptz), app.tick() from public, anon, authenticated; revoke execute on function public.claim_mail(text) from public, anon, authenticated; grant execute on function public.claim_mail(text) to service_role; grant execute on function app.due(timestamptz) to service_role;
select cron.schedule('studio-clock', '*/5 * * * *', 'select app.tick()');
select cron.schedule('studio-tidy', '17 20 * * *', $$delete from cron.job_run_details where end_time < now() - interval '3 days'; delete from public.events where at < now() - interval '180 days'$$);
