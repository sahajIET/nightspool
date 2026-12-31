-- the owner, 28 Dec 2026: "Backup is for all the times." At every posting time where no approved reel stands, the oldest backup takes the place. Once per posting time, also when it is taken back afterwards
create or replace function app.use_backup(ch text, p_at timestamptz default now()) returns uuid language plpgsql security definer set search_path = '' as $$
declare c public.channels; s timestamptz; d date; b public.reels;
begin
  select * into c from public.channels where id = ch and not paused for update; if c.id is null then return null; end if;
  d := (p_at at time zone c.timezone)::date; select max((d + t) at time zone c.timezone) into s from unnest(c.post_times) t where (d + t) at time zone c.timezone <= p_at;
  if s is null or d < c.starts_on or p_at >= s + interval '30 minutes' then return null; end if;
  if exists (select 1 from public.reels r where r.channel_id = ch and r.slot = s and r.state in ('approved', 'posting', 'posted')) then return null; end if;
  if exists (select 1 from public.events e where e.channel_id = ch and e.kind = 'backup' and e.at >= s and e.at <= p_at) then return null; end if;
  select * into b from public.reels r where r.channel_id = ch and r.state = 'backup' and app.cleared(r.id) order by r.created_at, r.id limit 1 for update;
  if b.id is null then return null; end if;
  update public.reels set state = 'approved', slot = s where id = b.id; delete from public.mails where name = 'post:' || ch || ':' || b.id;
  insert into public.events (at, channel_id, kind, detail) values (p_at, ch, 'backup', 'no approved reel was ready for ' || to_char(s at time zone c.timezone, 'FMHH12:MI am') || ', so your backup goes out: ' || b.title);
  return b.id;
end $$;

-- the reminder comes 15 minutes before every posting time. The first of the day as before; a later one only when its place is still empty
do $$ declare f text := pg_get_functiondef('app.due(timestamptz)'::regprocedure); a text; b text; begin
  a := 'select ''reminder'', id, d::text from c where t >= ''08:45'' and t < ''09:00'' and coalesce(starts_on, d) <= d and exists (';
  b := 'select ''reminder'', id, d::text || case when pt = c.early then '''' else to_char(pt, ''-HH24MI'') end from c cross join lateral unnest(c.post_times) pt where t >= pt - interval ''15 minutes'' and t < pt and coalesce(starts_on, d) <= d and (pt = c.early or not exists (select 1 from public.reels r where r.channel_id = c.id and r.slot = (c.d + pt) at time zone c.timezone and r.state in (''approved'', ''posting'', ''posted''))) and exists (';
  if position(a in f) = 0 or position('select c.id, c.night, c.starts_on,' in f) = 0 then raise exception 'due() looks different than expected'; end if;
  execute replace(replace(f, a, b), 'select c.id, c.night, c.starts_on,', 'select c.id, c.night, c.starts_on, c.timezone, c.post_times, (select min(x) from unnest(c.post_times) x) early,'); end $$;
