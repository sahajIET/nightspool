-- the live status of the studio, and changes that reach an open page by themselves. Nothing here can post, approve or change a reel
alter table public.channels add column avatar text not null default '';                 -- the channel's picture, a path in the storage box "films"

-- the heartbeat of the Mac that makes the reels: one row per channel, written every minute while it is awake (studio/pulse.py)
create table public.pulse (channel_id text primary key references public.channels on delete cascade, at timestamptz not null default now(), data jsonb not null default '{}');
alter table public.pulse enable row level security; revoke all on public.pulse from anon, authenticated; grant select on public.pulse to authenticated; grant all on public.pulse to service_role;
create policy see on public.pulse for select to authenticated using (app.sees(channel_id));

-- is everything running? For the channels this person may see, and for nobody else
create function public.health() returns jsonb language sql stable security definer set search_path = '' as $$
  select jsonb_build_object(
    'now', now(),
    'tick', (select max(d.end_time) from cron.job_run_details d join cron.job j using (jobid) where j.command = 'select app.tick()' and d.status = 'succeeded'),
    'channels', coalesce((select jsonb_object_agg(c.id, jsonb_build_object(
      'at', p.at, 'mac', coalesce(p.data, '{}'),
      'mail', (select jsonb_build_object('at', max(m.sent_at), 'bad', max(m.last_error) filter (where m.sent_at is null and m.created_at > now() - interval '1 day')) from public.mails m where split_part(m.name, ':', 2) = c.id),
      'apps', (select coalesce(jsonb_object_agg(a, jsonb_build_object('on', a = any (c.apps), 'key', exists (select 1 from vault.secrets v where v.name = 'key_' || a),
                 'bad', (select e.detail from public.events e where e.channel_id = c.id and e.kind = 'key' and not e.ok and e.detail like a || ':%' and e.at > now() - interval '25 hours' order by e.at desc limit 1))), '{}')
               from unnest(array['instagram', 'youtube']) a)))
      from public.channels c left join public.pulse p on p.channel_id = c.id where app.sees(c.id)), '{}'))
  where (select id from app.me()) is not null $$;
revoke execute on function public.health() from public, anon; grant execute on function public.health() to authenticated;

-- an open page hears about changes. Each person only gets the rows the policies above and before let them see
do $$ declare t text; begin
  if not exists (select 1 from pg_publication where pubname = 'supabase_realtime') then create publication supabase_realtime; end if;
  foreach t in array array['channels', 'topics', 'reels', 'posts', 'comments', 'pulse'] loop
    if not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = t) then execute format('alter publication supabase_realtime add table public.%I', t); end if; end loop; end $$;
