-- the first posting day of a channel: before it no reel gets a place, nobody is reminded and no backup jumps in
alter table public.channels add column starts_on date;
create or replace function app.next_slot(ch text, after timestamptz default now()) returns timestamptz language sql stable security definer set search_path = '' as
$$ with c as (select id, timezone, post_times, greatest(after, starts_on::timestamp at time zone timezone) a from public.channels where id = ch)
   select min(s.t) from c cross join lateral (select ((d::date + pt) at time zone c.timezone) t from generate_series((c.a at time zone c.timezone)::date, (c.a at time zone c.timezone)::date + 30, interval '1 day') d, unnest(c.post_times) pt) s
   where s.t > c.a + interval '5 minutes' and not exists (select 1 from public.reels r where r.channel_id = ch and r.slot = s.t and r.state in ('approved', 'posting', 'posted')) $$;
do $$ declare f text; q text[]; begin
  foreach q slice 1 in array array[
    ['app.use_backup(text,timestamptz)', 'if p_at < s or p_at >=', 'if d < c.starts_on or p_at < s or p_at >='],
    ['app.due(timestamptz)', 'select c.id, c.night,', 'select c.id, c.night, c.starts_on,'],
    ['app.due(timestamptz)', 't >= ''08:45'' and t < ''09:00'' and', 't >= ''08:45'' and t < ''09:00'' and coalesce(starts_on, d) <= d and']] loop
    f := pg_get_functiondef(q[1]::regprocedure); if position(q[2] in f) = 0 then raise exception '% looks different than expected', q[1]; end if; execute replace(f, q[2], q[3]); end loop; end $$;

do $$ declare r record; s timestamptz; begin
  for r in select x.id, x.channel_id, x.slug, c.timezone from public.reels x join public.channels c on c.id = x.channel_id where x.state = 'approved' and x.slot > now() and x.slot < c.starts_on::timestamp at time zone c.timezone order by x.slot loop
    s := app.next_slot_for(r.id); update public.reels set slot = s where id = r.id;
    insert into public.events (channel_id, kind, detail) values (r.channel_id, 'moved', r.slug || ': posting starts later, so it goes out ' || to_char(s at time zone r.timezone, 'DD Mon, HH12:MI am')); end loop; end $$;
