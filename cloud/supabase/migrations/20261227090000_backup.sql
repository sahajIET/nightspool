-- the backup reel: a finished reel the approver said yes to in advance. It goes out at the first posting time of the day, and only when a reel waits and nobody answered.
alter table public.reels add column for_backup boolean not null default false;        -- proposed by the studio as a backup: does not count as a reel that waits
alter table public.decisions add column backup boolean not null default false;        -- what this yes was for
alter table public.reels drop constraint reels_state_check;
alter table public.reels add constraint reels_state_check check (state in ('waiting', 'approved', 'backup', 'change', 'skipped', 'posting', 'posted', 'failed'));

-- was the yes meant as "keep it as a backup"? One approver: the last word counts. All must agree: one "backup" is enough to hold it back
create function app.kept_back(r_id uuid) returns boolean language sql stable security definer set search_path = '' as
$$ with r as (select r.id, r.film_sha, c.approval_rule from public.reels r join public.channels c on c.id = r.channel_id where r.id = r_id),
   last as (select distinct on (d.person_id) d.* from public.decisions d join r on r.id = d.reel_id where d.film_sha = r.film_sha order by d.person_id, d.at desc, d.id desc), yes as (select * from last where answer = 'yes')
   select case when exists (select 1 from yes where bypass) then false when (select approval_rule from r) = 'all' then exists (select 1 from yes where backup) else coalesce((select backup from yes order by at desc, id desc limit 1), false) end $$;

drop function public.decide(uuid, text, text, text, int, text, boolean);
create function public.decide(p_reel uuid, p_answer text, p_film_sha text, p_words text default '', p_cover int default null, p_caption text default null, p_bypass boolean default false, p_backup boolean default false)
returns public.reels language plpgsql security definer set search_path = '' as $$
declare r public.reels; me public.people := app.me();
begin
  select * into r from public.reels where id = p_reel for update;
  if me.id is null or r.id is null or not app.sees(r.channel_id) then raise exception 'not found'; end if;
  if p_bypass and not me.is_owner then raise exception 'not found'; end if;
  if not p_bypass and not app.approves(r.channel_id) then raise exception 'you can watch this channel, but not approve for it'; end if;
  if r.state in ('posting', 'posted') then raise exception 'this reel is already going out'; end if;
  if p_film_sha is distinct from r.film_sha then raise exception 'the film changed, please watch it again'; end if;
  if p_answer = 'change' and length(trim(coalesce(p_words, ''))) = 0 then raise exception 'please write what to change'; end if;
  insert into public.decisions (reel_id, person_id, answer, words, film_sha, bypass, backup, at) values (r.id, me.id, p_answer, coalesce(p_words, ''), r.film_sha, p_bypass, p_answer = 'yes' and coalesce(p_backup, false), clock_timestamp());
  if p_cover is not null then if p_cover not between 1 and cardinality(r.cover_paths) then raise exception 'no such cover'; end if; r.cover := p_cover; end if;
  if length(trim(coalesce(p_caption, ''))) > 0 then r.caption := p_caption; end if;
  if p_answer = 'change' then r.state := 'change'; r.slot := null;
  elsif p_answer = 'skip' then r.state := 'skipped'; r.slot := null;
  elsif not app.cleared(r.id) then r.state := 'waiting'; r.slot := null;
  elsif app.kept_back(r.id) then r.state := 'backup'; r.slot := null;
  else if r.state <> 'approved' then r.slot := app.next_slot_for(r.id); delete from public.mails where name = 'post:' || r.channel_id || ':' || r.id; end if; r.state := 'approved'; end if;      -- a new place means a new "time to post" email
  update public.reels set state = r.state, slot = r.slot, cover = r.cover, caption = r.caption where id = r.id returning * into r;
  insert into public.events (channel_id, kind, detail) values (r.channel_id, 'decision', r.slug || ': ' || case when p_bypass then 'published by owner' else me.name || ' said ' || p_answer || case when p_answer = 'yes' and p_backup then ', as a backup' else '' end end);
  return r;
end $$;
revoke execute on function public.decide(uuid, text, text, text, int, text, boolean, boolean) from public, anon; grant execute on function public.decide(uuid, text, text, text, int, text, boolean, boolean) to authenticated;

-- 9 am and no answer: the oldest backup takes the place. Once a day at most, also when it is taken back afterwards
create function app.use_backup(ch text, p_at timestamptz default now()) returns uuid language plpgsql security definer set search_path = '' as $$
declare c public.channels; s timestamptz; d date; b public.reels;
begin
  select * into c from public.channels where id = ch and not paused for update; if c.id is null then return null; end if;
  d := (p_at at time zone c.timezone)::date; s := (d + (select min(t) from unnest(c.post_times) t)) at time zone c.timezone;
  if p_at < s or p_at >= s + interval '30 minutes' then return null; end if;
  if exists (select 1 from public.reels r where r.channel_id = ch and r.slot = s and r.state in ('approved', 'posting', 'posted')) then return null; end if;
  if exists (select 1 from public.events e where e.channel_id = ch and e.kind = 'backup' and e.at >= s and e.at <= p_at) then return null; end if;
  if not exists (select 1 from public.reels r where r.channel_id = ch and r.state = 'waiting' and not r.for_backup and r.created_at < s and coalesce(r.post_on, d) <= d) then return null; end if;
  select * into b from public.reels r where r.channel_id = ch and r.state = 'backup' and app.cleared(r.id) order by r.created_at, r.id limit 1 for update;
  if b.id is null then return null; end if;
  update public.reels set state = 'approved', slot = s where id = b.id; delete from public.mails where name = 'post:' || ch || ':' || b.id;
  insert into public.events (at, channel_id, kind, detail) values (p_at, ch, 'backup', 'no answer by ' || to_char(s at time zone c.timezone, 'FMHH12:MI am') || ', so your backup goes out: ' || b.title);
  return b.id;
end $$;

create or replace function app.due(at timestamptz default now()) returns table (kind text, channel text, ref text, name text) language sql stable security definer set search_path = '' as $$
  with c as (select c.id, c.night, (at at time zone c.timezone)::time t, (at at time zone c.timezone)::date d from public.channels c where not c.paused),
  j as (
    select 'topics' kind, id channel, d::text ref from c where t >= '00:30' and t < '01:05' and (night or exists (select 1 from public.topics x where x.channel_id = c.id and x.offered_for = c.d and x.state in ('offered', 'chosen')))
    union all select 'asleep', id, d::text from c where night and t >= '01:45' and t < '02:20' and exists (select 1 from public.topics x where x.channel_id = c.id and x.offered_for = c.d and x.state = 'chosen')
      and not exists (select 1 from public.events e where e.kind = 'mac' and e.at > due.at - interval '50 minutes' and e.at <= due.at)
    union all select 'reels', id, d::text from c where t >= '08:00' and t < '08:35' and (night or exists (select 1 from public.reels r where r.channel_id = c.id and r.state = 'waiting' and not r.for_backup))
    union all select 'reminder', id, d::text from c where t >= '08:45' and t < '09:00' and exists (select 1 from public.reels r where r.channel_id = c.id and r.state = 'waiting' and not r.for_backup and coalesce(r.post_on, c.d) <= c.d and r.created_at < due.at - interval '40 minutes')
    union all select 'post', r.channel_id, r.id::text from public.reels r join c on c.id = r.channel_id where r.state = 'approved' and r.slot <= due.at and r.slot > due.at - interval '3 hours')
  select j.kind, j.channel, j.ref, j.kind || ':' || j.channel || ':' || j.ref from j where not exists (select 1 from public.mails m where m.name = j.kind || ':' || j.channel || ':' || j.ref and (m.sent_at is not null or m.tries >= 3)) $$;

do $$ declare f text := pg_get_functiondef('app.tick()'::regprocedure); begin
  if position('for j in select * from app.due() loop' in f) = 0 then raise exception 'tick() looks different than expected'; end if;
  execute replace(f, 'for j in select * from app.due() loop', 'perform app.use_backup(x.id) from public.channels x;' || chr(10) || '  for j in select * from app.due() loop'); end $$;
revoke execute on function app.kept_back(uuid), app.use_backup(text, timestamptz), app.due(timestamptz), app.tick() from public, anon, authenticated;
grant execute on function app.kept_back(uuid), app.use_backup(text, timestamptz), app.due(timestamptz) to service_role;
