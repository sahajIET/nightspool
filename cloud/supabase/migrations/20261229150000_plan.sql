-- the posting plan: how many reels a day and when, for every day (post_times) or for one day only (special). Everything that asks for a posting time asks app.times or app.places
alter table public.channels add column special jsonb not null default '{}';      -- {"2027-01-05": ["09:00", "14:00", "19:00"]}

create function app.times_of(p time[], s jsonb, d date) returns time[] language sql stable set search_path = '' as
$$ select array(select x from (select jsonb_array_elements_text(s -> to_char(d, 'YYYY-MM-DD'))::time x union all select unnest(p) where not s ? to_char(d, 'YYYY-MM-DD')) q order by x) $$;
create function app.times(ch text, d date) returns time[] language sql stable security definer set search_path = '' as $$ select app.times_of(post_times, special, d) from public.channels where id = ch $$;
create function app.per_night(ch text) returns int language sql stable security definer set search_path = '' as $$ select least(2, cardinality(post_times)) from public.channels where id = ch $$;      -- the night makes two reels at most

-- every free place of a plan after a moment. A day never gets more reels than its plan says, also when the times were changed after its first reel went out
create function app.places(ch text, p time[], s jsonb, after timestamptz, skip uuid[] default '{}', ahead int default 75) returns setof timestamptz language sql stable security definer set search_path = '' as $$
  with c as (select timezone z, greatest((after at time zone timezone)::date, starts_on) d0 from public.channels where id = ch),
  used as (select r.slot, (r.slot at time zone c.z)::date d from c join public.reels r on r.channel_id = ch where r.slot >= c.d0::timestamp at time zone c.z and r.state in ('approved', 'posting', 'posted', 'failed') and r.id <> all (skip)),
  days as (select c.z, g::date d, app.times_of(p, s, g::date) tt from c, generate_series(c.d0::timestamp, c.d0::timestamp + make_interval(days => ahead), interval '1 day') g),
  spots as (select q.d, q.n, q.t, row_number() over (partition by q.d order by q.t desc) k from (select d, cardinality(tt) n, (d + x) at time zone z t from days, unnest(tt) x) q where q.t > after and not exists (select 1 from used u where u.slot = q.t))
  select t from spots where k <= n - (select count(*) from used u where u.d = spots.d) order by t $$;

create or replace function app.next_slot(ch text, after timestamptz default now()) returns timestamptz language sql stable security definer set search_path = '' as
$$ select min(t) from public.channels c, app.places(ch, c.post_times, c.special, after + interval '5 minutes') t where c.id = ch $$;

-- the planned reels in a new plan: same order, a reel about a day stays on its day, a gap the owner left stays a gap
create function app.lay(ch text, p time[], s jsonb) returns table (reel uuid, was timestamptz, place timestamptz) language plpgsql stable security definer set search_path = '' as $$
declare c public.channels; r record; soon timestamptz := now() + interval '30 minutes'; ids uuid[]; spots timestamptz[]; gaps timestamptz[]; taken timestamptz[] := '{}'; done jsonb := '{}'; cur timestamptz := soon; low timestamptz := soon; prev timestamptz := soon; home timestamptz; t timestamptz; o time[]; n time[]; i int;
begin
  select * into c from public.channels where id = ch;
  select coalesce(array_agg(x.id), '{}') into ids from public.reels x where x.channel_id = ch and x.state = 'approved' and x.slot >= soon;
  spots := array(select app.places(ch, p, s, soon, ids)); gaps := array(select app.places(ch, c.post_times, c.special, soon));
  for pass in 1..2 loop
    for r in select x.id, x.slot, x.for_day, (x.slot at time zone c.timezone)::date d, (x.slot at time zone c.timezone)::time h from public.reels x where x.id = any (ids) order by x.slot loop
      o := app.times_of(c.post_times, c.special, r.d); n := app.times_of(p, s, r.d); i := greatest(1, (select count(*) from unnest(o) x where x <= r.h));      -- its own place that day: first stays first, or the same time
      home := (r.d + case when cardinality(o) <> cardinality(n) and r.h = any (n) then r.h else n[least(i, cardinality(n))] end) at time zone c.timezone;
      if pass = 1 then
        if r.for_day = r.d then
          select x into t from unnest(spots) x where (x at time zone c.timezone)::date = r.d and x <> all (taken) order by abs(extract(epoch from x - home)), x limit 1;
          if t is not null then taken := taken || t; done := done || jsonb_build_object(r.id, t); end if;
        end if; continue;
      end if;
      if exists (select 1 from unnest(gaps) g where g > prev and g < r.slot) then low := greatest(low, home); end if; prev := r.slot;
      if done ? r.id::text then t := (done ->> r.id::text)::timestamptz;
      else select min(x) into t from unnest(spots) x where x > cur and x >= low and x <> all (taken); cur := t; if t is null then raise exception 'there is no room for all planned reels'; end if; end if;
      reel := r.id; was := r.slot; place := t; return next;
    end loop;
  end loop;
end $$;

-- show a new plan (p_save false) or save it. p_day: only this day; p_times null there: back to the plan of every day
create function public.set_plan(p_channel text, p_times time[], p_day date default null, p_save boolean default false, p_seen text default null) returns json language plpgsql security definer set search_path = '' as $$
declare c public.channels; me public.people := app.me(); q time[]; p time[]; s jsonb; today date; moves json; seen text; n int; k text; w text;
begin
  if me.id is null or not app.sees(p_channel) then raise exception 'not found'; end if;
  if not app.approves(p_channel) then raise exception 'you can watch this channel, but not change its plan'; end if;
  select * into c from public.channels where id = p_channel for update; today := (now() at time zone c.timezone)::date; p := c.post_times; s := c.special;
  q := array(select distinct x from unnest(p_times) x order by x); k := to_char(p_day, 'YYYY-MM-DD');
  if p_day is null or p_times is not null then
    if cardinality(q) not between 1 and 3 or cardinality(q) <> cardinality(p_times) then raise exception 'choose 1, 2 or 3 different times'; end if;
    if exists (select 1 from unnest(q) x where x < '06:00' or x > '23:00' or extract(epoch from x)::int % 300 <> 0) then raise exception 'choose times between 6 am and 11 pm'; end if;
    if exists (select 1 from unnest(q) a, unnest(q) b where b > a and b - a < interval '1 hour') then raise exception 'leave at least one hour between two reels'; end if;
  end if;
  if p_day is null then p := q; else
    if p_day < greatest(today, c.starts_on) then raise exception 'nothing is posted on that day'; end if; if p_day > today + 60 then raise exception 'that is too far away'; end if;
    s := s - k; if p_times is not null and q <> array(select x from unnest(p) x order by x) then s := s || jsonb_build_object(k, (select json_agg(to_char(x, 'HH24:MI') order by x) from unnest(q) x)); end if;
  end if;
  select coalesce(jsonb_object_agg(e.key, e.value), '{}') into s from jsonb_each(s) e where e.key::date >= today and app.times_of(p, s, e.key::date) <> array(select x from unnest(p) x order by x);      -- past days and days that are normal again
  select coalesce(json_agg(json_build_object('id', l.reel, 'was', l.was, 'slot', l.place) order by l.place), '[]') into moves from app.lay(p_channel, p, s) l;
  seen := md5(p::text || s::text || moves::text);
  if p_save then
    if p_seen is distinct from seen then raise exception 'the calendar changed meanwhile, please look at it again'; end if;
    select count(*) into n from json_to_recordset(moves) x(id uuid, was timestamptz, slot timestamptz) where x.slot <> x.was;
    update public.channels set post_times = p, special = s where id = p_channel;
    update public.reels r set slot = null from json_to_recordset(moves) x(id uuid, was timestamptz, slot timestamptz) where r.id = x.id and x.slot <> x.was; update public.reels r set slot = x.slot from json_to_recordset(moves) x(id uuid, was timestamptz, slot timestamptz) where r.id = x.id and x.slot <> x.was;
    delete from public.mails m using json_to_recordset(moves) x(id uuid, was timestamptz, slot timestamptz) where m.name = 'post:' || p_channel || ':' || x.id and x.slot <> x.was;
    w := (select string_agg(to_char(today + x, 'FMHH12:MI am'), ', ' order by x) from unnest(app.times_of(p, s, coalesce(p_day, today + 9999))) x);
    insert into public.events (channel_id, kind, detail) values (p_channel, 'plan', me.name || ' changed ' || case when p_day is null then 'the plan for every day' else 'the plan for ' || to_char(p_day, 'FMDD Mon') end || ': ' || w || case n when 0 then '' when 1 then '. 1 reel moved' else '. ' || n || ' reels moved' end);
  end if;
  return json_build_object('times', (select json_agg(to_char(x, 'HH24:MI') order by x) from unnest(p) x), 'special', s, 'moves', moves, 'seen', seen);
end $$;

-- the places that still counted on the same times for every day
do $$ declare f text; g text; x text[]; begin
  foreach x slice 1 in array array[
    ['app.use_backup(text,timestamptz)', 'from unnest(c.post_times) t where', 'from unnest(app.times(ch, d)) t where'],
    ['app.use_backup(text,timestamptz)', 'if exists (select 1 from public.events e where', 'if not exists (select 1 from app.places(ch, c.post_times, c.special, s - interval ''1 second'', ''{}'', 0) t where t = s) then return null; end if;      -- the day has all its reels already, its times were changed' || chr(10) || '  if exists (select 1 from public.events e where'],
    ['public.move_reel(uuid,timestamptz,text)', '= any (c.post_times))', '= any (app.times(c.id, (p_slot at time zone c.timezone)::date)))'],
    ['public.choose_topic(uuid,boolean)', 'select cardinality(post_times) into m from public.channels where id = t.channel_id;', 'm := app.per_night(t.channel_id);'],
    ['app.fill_topics(text,date)', 'cardinality(c.post_times) -', 'app.per_night(c.id) -'],
    ['app.due(timestamptz)', 'c.post_times, (select min(x) from unnest(c.post_times) x) early,', 'app.times(c.id, (at at time zone c.timezone)::date) post_times, (app.times(c.id, (at at time zone c.timezone)::date))[1] early,'],
    ['app.due(timestamptz)', 't >= ''08:00'' and t < ''08:35''', 't >= early - interval ''60 minutes'' and t < early - interval ''25 minutes''']] loop
    f := pg_get_functiondef(x[1]::regprocedure); g := replace(f, x[2], x[3]); if g = f then raise exception '% looks different than expected', x[1]; end if; execute g;
  end loop; end $$;

revoke execute on function app.times_of(time[], jsonb, date), app.times(text, date), app.per_night(text), app.places(text, time[], jsonb, timestamptz, uuid[], int), app.lay(text, time[], jsonb) from public, anon, authenticated;
grant execute on function app.times_of(time[], jsonb, date), app.times(text, date), app.per_night(text), app.places(text, time[], jsonb, timestamptz, uuid[], int), app.lay(text, time[], jsonb) to service_role;
revoke execute on function public.set_plan(text, time[], date, boolean, text) from public, anon; grant execute on function public.set_plan(text, time[], date, boolean, text) to authenticated;
