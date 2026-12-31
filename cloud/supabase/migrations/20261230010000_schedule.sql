-- the owner decides when the night starts, in which time zone, how many reels a day (1 to 5) and which voice speaks. Everything that counted on 12:30 and 1:15 am now asks app.night
alter table public.channels add column night_at time not null default '00:30';         -- the topics are ready. One hour earlier the Mac starts to look for them, 45 minutes later the best scores are taken
alter table public.channels add column voice jsonb not null default '{"engine":"device"}';      -- device: the cloned voice on the Mac; elevenlabs: the owner's own account there

alter table public.channels drop constraint channels_stock_check; alter table public.channels add constraint channels_stock_check check (stock between 1 and 30);

-- the night that makes the reels of one day: 12:30 am belongs to the same day, 10 pm to the evening before
create function app.night(ch text, d date) returns table (day date, search timestamptz, start timestamptz, closes timestamptz, ends timestamptz, first timestamptz) language sql stable security definer set search_path = '' as $$
  with c as (select id, timezone z, night_at, case when night_at < '12:00' then d else d - 1 end::timestamp + night_at as s from public.channels where id = ch),
       p as (select c.z, c.s, (select min((g::date + x) at time zone c.z) from generate_series(d::timestamp, d::timestamp + interval '1 day', interval '1 day') g, unnest(app.times(ch, g::date)) x where (g::date + x) at time zone c.z >= (c.s at time zone c.z) + interval '3 hours') f from c)      -- the first post that new reels can still be ready for
  select d, (s at time zone z) - interval '1 hour', s at time zone z, (s at time zone z) + interval '45 minutes', least(f - interval '80 minutes', (s at time zone z) + interval '10 hours'), f from p $$;
-- the night that is running or comes next
create function app.night_now(ch text, at timestamptz default now()) returns table (day date, search timestamptz, start timestamptz, closes timestamptz, ends timestamptz, first timestamptz) language sql stable security definer set search_path = '' as $$
  select n.* from public.channels c cross join lateral generate_series(((at at time zone c.timezone)::date - 1)::timestamp, ((at at time zone c.timezone)::date + 2)::timestamp, interval '1 day') g cross join lateral app.night(ch, g::date) n where c.id = ch and n.ends > at order by n.day limit 1 $$;

create or replace function app.per_night(ch text) returns int language sql stable security definer set search_path = '' as $$ select least(5, cardinality(post_times)) from public.channels where id = ch $$;      -- as many as the plan needs. How many really get ready depends on Claude's limits and the time (studio/capacity.py)

-- what the Mac reports once a minute, and what it gets back: when the next night starts and which voice speaks
create function public.beat(p_channel text, p_data jsonb) returns jsonb language plpgsql security definer set search_path = '' as $$
begin
  insert into public.pulse (channel_id, at, data) values (p_channel, now(), p_data) on conflict (channel_id) do update set at = now(), data = excluded.data;
  return (select jsonb_build_object('night', c.night, 'paused', c.paused, 'timezone', c.timezone, 'voice', c.voice, 'want', app.per_night(c.id), 'plan', (select to_jsonb(n) from app.night_now(c.id) n)) from public.channels c where c.id = p_channel);
end $$;
create function public.night_plan(p_channel text, p_day date default null) returns jsonb language sql stable security definer set search_path = '' as
$$ select to_jsonb(n) || jsonb_build_object('want', app.per_night(p_channel), 'voice', c.voice, 'timezone', c.timezone) from public.channels c cross join lateral (select * from app.night_now(p_channel) where p_day is null union all select * from app.night(p_channel, p_day) where p_day is not null) n where c.id = p_channel $$;
revoke execute on function public.beat(text, jsonb), public.night_plan(text, date) from public, anon, authenticated; grant execute on function public.beat(text, jsonb), public.night_plan(text, date) to service_role;

-- the switches of a channel. Direct writing is over: this function knows who may turn which one
create function public.set_channel(p_channel text, p_change jsonb) returns public.channels language plpgsql security definer set search_path = '' as $$
declare c public.channels; me public.people := app.me(); k text; v jsonb; w text; z text; soon timestamptz := now() + interval '30 minutes'; n int;
begin
  if me.id is null or not app.sees(p_channel) then raise exception 'not found'; end if;
  if not (app.approves(p_channel) or app.is_owner()) then raise exception 'you can watch this channel, but not change it'; end if;
  select * into c from public.channels where id = p_channel for update;
  for k, v in select * from jsonb_each(p_change) loop
    if k in ('approval_rule', 'timezone') and not app.owns(p_channel) then raise exception 'only the owner of the channel can change this'; end if;
    case k
      when 'paused' then c.paused := (v #>> '{}')::boolean; w := case when c.paused then 'paused everything' else 'started everything again' end;
      when 'songs' then c.songs := (v #>> '{}')::boolean; w := 'switched songs ' || case when c.songs then 'on' else 'off' end;
      when 'replies' then c.replies := (v #>> '{}')::boolean; w := 'switched automatic replies ' || case when c.replies then 'on' else 'off' end;
      when 'night_at' then
        c.night_at := (v #>> '{}')::time; if extract(epoch from c.night_at)::int % 300 <> 0 then raise exception 'choose a time in steps of 5 minutes'; end if;
        w := 'set the start of the night to ' || to_char(('2026-01-01'::date + c.night_at), 'FMHH12:MI am');
      when 'voice' then
        if v ->> 'engine' not in ('device', 'elevenlabs') or v ->> 'engine' is null then raise exception 'this voice is not known'; end if;
        if v ->> 'engine' <> 'device' and not coalesce((select (p.data -> 'voices' -> (v ->> 'engine') ->> 'ok')::boolean from public.pulse p where p.channel_id = p_channel), false) then raise exception 'connect it on your Mac first'; end if;
        c.voice := jsonb_build_object('engine', v ->> 'engine'); w := 'chose the voice: ' || case v ->> 'engine' when 'device' then 'on the Mac' else 'ElevenLabs' end;
      when 'approval_rule' then
        if v #>> '{}' not in ('any', 'all', 'majority') then raise exception 'this rule is not known'; end if; c.approval_rule := v #>> '{}';
        w := 'changed who must approve: ' || case c.approval_rule when 'any' then 'one yes is enough' when 'all' then 'everyone' else 'the majority' end;
      when 'timezone' then
        z := v #>> '{}'; if not exists (select 1 from pg_catalog.pg_timezone_names t where t.name = z) then raise exception 'this time zone is not known'; end if;
        if z <> c.timezone then                                                       -- planned reels keep their time on the clock: 9 am stays 9 am
          if exists (select 1 from public.reels r where r.channel_id = c.id and r.state = 'approved' and r.slot >= now() and (r.slot < soon or (r.slot at time zone c.timezone) at time zone z < soon)) then raise exception 'a reel goes out too soon for this. Please change it after the next post'; end if;
          create temp table if not exists moving (id uuid, slot timestamptz) on commit drop; delete from moving;
          insert into moving select r.id, (r.slot at time zone c.timezone) at time zone z from public.reels r where r.channel_id = c.id and r.state = 'approved' and r.slot >= now();
          update public.reels r set slot = null from moving m where r.id = m.id; update public.channels set timezone = z where id = c.id; update public.reels r set slot = m.slot from moving m where r.id = m.id; get diagnostics n = row_count;
          c.timezone := z; w := 'changed the time zone to ' || z;
        end if;
      else raise exception 'this cannot be changed here'; end case;
    if w is not null then insert into public.events (channel_id, kind, detail) values (c.id, 'settings', me.name || ' ' || w); w := null; end if;
  end loop;
  update public.channels set paused = c.paused, songs = c.songs, replies = c.replies, night_at = c.night_at, voice = c.voice, approval_rule = c.approval_rule where id = c.id returning * into c; return c;
end $$;

-- 1 to 5 reels a day; the number of planned reels that is "enough" grows with the plan
do $$ declare f text; g text; x text[]; begin
  foreach x slice 1 in array array[
    ['public.set_plan(text,time[],date,boolean,text)', 'if cardinality(q) not between 1 and 3 or cardinality(q) <> cardinality(p_times) then raise exception ''choose 1, 2 or 3 different times''; end if;', 'if cardinality(q) not between 1 and 5 or cardinality(q) <> cardinality(p_times) then raise exception ''choose 1 to 5 different times''; end if;'],
    ['public.set_plan(text,time[],date,boolean,text)', 'update public.channels set post_times = p, special = s where id = p_channel;', 'update public.channels set post_times = p, special = s, stock = greatest(6, 3 * cardinality(p)) where id = p_channel;'],
    ['app.due(timestamptz)', 'from public.channels c where not c.paused),', 'from public.channels c where not c.paused),
  nights as (select c.id, c.night, n.day, n.start, n.closes from c cross join lateral (select * from app.night(c.id, c.d) union all select * from app.night(c.id, c.d + 1)) n),'],
    ['app.due(timestamptz)', 'select ''topics'' kind, id channel, d::text ref from c where t >= ''00:30'' and t < ''01:05'' and (night or exists (select 1 from public.topics x where x.channel_id = c.id and x.offered_for = c.d and x.state in (''offered'', ''chosen'')))',
      'select ''topics'' kind, id channel, day::text ref from nights where at >= start and at < start + interval ''35 minutes'' and (night or exists (select 1 from public.topics x where x.channel_id = nights.id and x.offered_for = nights.day and x.state in (''offered'', ''chosen'')))'],
    ['app.due(timestamptz)', 'select ''asleep'', id, d::text from c where night and t >= ''01:45'' and t < ''02:20'' and exists (select 1 from public.topics x where x.channel_id = c.id and x.offered_for = c.d and x.state = ''chosen'')',
      'select ''asleep'', id, day::text from nights where night and at >= closes + interval ''30 minutes'' and at < closes + interval ''65 minutes'' and exists (select 1 from public.topics x where x.channel_id = nights.id and x.offered_for = nights.day and x.state = ''chosen'')'],
    ['app.tick()', 'for c in select id, (now() at time zone timezone)::date d from public.channels where not paused and (now() at time zone timezone)::time >= ''01:15'' and (now() at time zone timezone)::time < ''01:50'' loop',
      'for c in select x.id, n.day d, to_char(n.closes at time zone x.timezone, ''FMHH12:MI am'') w from public.channels x cross join lateral (select * from app.night(x.id, (now() at time zone x.timezone)::date) union all select * from app.night(x.id, (now() at time zone x.timezone)::date + 1)) n where not x.paused and now() >= n.closes and now() < n.closes + interval ''35 minutes'' loop'],
    ['app.tick()', '''no choice by 1:15 am, the best scored topics were taken''', '''no choice by '' || c.w || '', the best scored topics were taken'''],
    ['public.health()', '''at'', p.at, ''mac'', coalesce(p.data, ''{}''),', '''at'', p.at, ''mac'', coalesce(p.data, ''{}''), ''night'', (select to_jsonb(n) from app.night_now(c.id) n),']] loop
    f := pg_get_functiondef(x[1]::regprocedure); if position(x[2] in f) = 0 then raise exception '% looks different than expected: %', x[1], left(x[2], 90); end if; g := replace(f, x[2], x[3]); execute g;
  end loop; end $$;

-- who owns a channel: its owner, and the owner of this studio
create function app.owns(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select app.is_owner() or exists (select 1 from public.channel_people c where c.channel_id = ch and c.role = 'owner' and c.person_id = (select id from app.me())) $$;

revoke execute on function app.night(text, date), app.night_now(text, timestamptz), app.per_night(text), app.owns(text) from public, anon, authenticated; grant execute on function app.night(text, date), app.night_now(text, timestamptz), app.per_night(text), app.owns(text) to service_role; grant execute on function app.owns(text) to authenticated;
revoke execute on function public.set_channel(text, jsonb) from public, anon; grant execute on function public.set_channel(text, jsonb) to authenticated;
drop policy owner_edits on public.channels; revoke update on public.channels from authenticated;
