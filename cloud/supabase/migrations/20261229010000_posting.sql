-- automatic posting. The database decides what may go out and when; the function "post" only carries it out. Off until channels.apps names an app
alter table public.channels add column apps text[] not null default '{}' check (apps <@ '{instagram,youtube}');      -- where the studio posts by itself; for the rest the "time to post" email comes as before
alter table public.reels add column busy_till timestamptz;                                                          -- somebody is working on it: nobody else may
alter table public.posts drop constraint posts_state_check;
alter table public.posts add constraint posts_state_check check (state in ('started', 'going', 'online', 'failed'));  -- going: the last call was sent, look before sending it again
alter table public.posts add column film_sha text not null default '', add column box text, add column box_at timestamptz, add column box_of text, add column cover int, add column song jsonb, add column commented boolean not null default false;
comment on column public.posts.box is 'Instagram: the packed reel, not visible to anybody until it is published';

-- the keys to YouTube and Instagram lie in the vault. Only the studio's own function can read them
create function public.studio_key(p_name text) returns jsonb language sql stable security definer set search_path = '' as
$$ select decrypted_secret::jsonb from vault.decrypted_secrets where name = 'key_' || p_name $$;
create function public.set_studio_key(p_name text, p_value jsonb) returns void language plpgsql security definer set search_path = '' as $$
declare i uuid; begin if p_name !~ '^[a-z_]{2,30}$' then raise exception 'bad name'; end if; select id into i from vault.secrets where name = 'key_' || p_name;
  if i is null then perform vault.create_secret(p_value::text, 'key_' || p_name); else perform vault.update_secret(i, p_value::text); end if; end $$;

-- may this reel be prepared (p_go false, up to 25 minutes before) or go out (p_go true) at this moment? Every condition is asked again here, whoever calls
create function public.claim_reel(p_reel uuid, p_go boolean, p_at timestamptz default now()) returns jsonb language plpgsql security definer set search_path = '' as $$
declare r public.reels; c public.channels;
begin
  select * into r from public.reels where id = p_reel for update; if r.id is null then return null; end if;
  select * into c from public.channels where id = r.channel_id;
  if c.paused or cardinality(c.apps) = 0 or r.slot is null or r.state not in ('approved', 'posting') or r.busy_till > p_at then return null; end if;
  if c.starts_on is null or (r.slot at time zone c.timezone)::date < c.starts_on or (p_at at time zone c.timezone)::date < c.starts_on then return null; end if;
  if not app.cleared(r.id) then return null; end if;
  if p_go then if p_at < r.slot or p_at >= r.slot + interval '3 hours' then return null; end if;
  elsif r.state <> 'approved' or p_at >= r.slot or p_at < r.slot - interval '25 minutes' then return null; end if;
  update public.posts set film_sha = r.film_sha, remote_id = null, box = null, box_at = null, box_of = null, cover = null, song = null, tries = 0, last_error = null, state = 'started' where reel_id = r.id and state <> 'online' and film_sha <> r.film_sha;
  if r.state = 'approved' then update public.posts set state = 'started', tries = 0 where reel_id = r.id and state = 'failed'; end if;                                   -- a new yes after a failure: three new tries
  insert into public.posts (reel_id, platform, film_sha) select r.id, a, r.film_sha from unnest(c.apps) a on conflict (reel_id, platform) do nothing;
  update public.reels set busy_till = p_at + interval '3 minutes', state = case when p_go then 'posting' else state end where id = r.id returning * into r;
  return jsonb_build_object('reel', to_jsonb(r), 'channel', jsonb_build_object('id', c.id, 'handle', c.handle, 'apps', c.apps), 'posts', (select jsonb_agg(to_jsonb(p)) from public.posts p where p.reel_id = r.id and p.platform = any (c.apps)),
    'songs', (select coalesce(jsonb_agg(x.s), '[]') from (select p.song ->> 'id' s from public.posts p join public.reels q on q.id = p.reel_id where q.channel_id = c.id and p.song is not null and p.reel_id <> r.id order by p.created_at desc limit 14) x));
end $$;

-- the work is done or stopped: what is the state of the reel now?
create function public.release_reel(p_reel uuid) returns text language plpgsql security definer set search_path = '' as $$
declare r public.reels; n int; on_ int; bad int; w text;
begin
  select * into r from public.reels where id = p_reel for update; if r.id is null then return null; end if;
  select count(*), count(p.id) filter (where p.state = 'online'), count(p.id) filter (where p.state = 'failed') into n, on_, bad from public.channels c cross join lateral unnest(c.apps) a left join public.posts p on p.reel_id = r.id and p.platform = a where c.id = r.channel_id;
  if r.state = 'posting' and n > 0 and on_ = n then r.state := 'posted'; elsif r.state = 'posting' and on_ + bad = n and bad > 0 then r.state := 'failed'; end if;
  update public.reels set busy_till = null, state = r.state where id = r.id and (busy_till is not null or state <> r.state);
  if found and r.state in ('posted', 'failed') then
    select string_agg(p.platform || case when p.state = 'online' then ' is online' else ' failed: ' || coalesce(p.last_error, 'no reason') end, '; ' order by p.platform) into w from public.posts p where p.reel_id = r.id;
    insert into public.events (channel_id, kind, ok, detail) values (r.channel_id, 'post', r.state = 'posted', left(r.slug || ': ' || w, 500)); end if;
  return r.state;
end $$;

create function app.post_due(at timestamptz default now()) returns table (reel uuid, go boolean) language sql stable security definer set search_path = '' as $$
  select r.id, r.slot <= post_due.at from public.reels r join public.channels c on c.id = r.channel_id
  where not c.paused and cardinality(c.apps) > 0 and (r.slot at time zone c.timezone)::date >= c.starts_on and coalesce(r.busy_till, '-infinity') <= post_due.at and app.cleared(r.id)
    and ((r.state in ('approved', 'posting') and r.slot <= post_due.at and r.slot > post_due.at - interval '3 hours')
      or (r.state = 'approved' and r.slot > post_due.at and r.slot <= post_due.at + interval '25 minutes' and exists (select 1 from unnest(c.apps) a where not exists (select 1 from public.posts p where p.reel_id = r.id and p.platform = a and (p.state = 'online' or p.tries >= 3 or (p.film_sha = r.film_sha and case a when 'youtube' then p.remote_id is not null and p.cover = r.cover else p.box is not null and p.box_at > post_due.at - interval '20 hours' end))))))
  order by r.slot $$;

-- numbers: once after a day, once after three days
create function app.numbers_due(at timestamptz default now()) returns table (post uuid) language sql stable security definer set search_path = '' as $$
  select p.id from public.posts p, lateral (select extract(epoch from numbers_due.at - p.posted_at) / 3600 h) x where p.state = 'online' and p.remote_id is not null
    and ((x.h >= 24 and x.h < 48 and not exists (select 1 from public.numbers n where n.post_id = p.id)) or (x.h >= 72 and x.h < 120 and not exists (select 1 from public.numbers n where n.post_id = p.id and n.age_hours >= 72))) limit 6 $$;

-- a reel that still hangs three hours later has failed
create function app.sweep(at timestamptz default now()) returns void language plpgsql security definer set search_path = '' as $$
declare r record; begin
  for r in select x.id from public.reels x where x.state = 'posting' and x.slot <= sweep.at - interval '3 hours' and coalesce(x.busy_till, '-infinity') <= sweep.at loop
    update public.posts set state = 'failed', last_error = coalesce(last_error, 'it was not finished within three hours') where reel_id = r.id and state <> 'online'; perform public.release_reel(r.id); end loop; end $$;

create function app.call(f text, b jsonb) returns void language sql security definer set search_path = '' as
$$ select net.http_post(url := (select decrypted_secret from vault.decrypted_secrets where name = 'studio_url') || '/functions/v1/' || f, timeout_milliseconds := 60000,
   headers := jsonb_build_object('content-type', 'application/json', 'x-studio', (select decrypted_secret from vault.decrypted_secrets where name = 'studio_token')), body := b) $$;

do $$ declare f text; q text[]; begin
  foreach q slice 1 in array array[
    -- a reel that failed keeps its place: no backup jumps on top of a reel that is half online
    ['app.use_backup(text,timestamptz)', 'r.slot = s and r.state in (''approved'', ''posting'', ''posted'')', 'r.slot = s and r.state in (''approved'', ''posting'', ''posted'', ''failed'')'],
    -- emails: "time to post" only for what the studio does not post itself; "it is online" and "it did not work" are new
    ['app.due(timestamptz)', 'select c.id, c.night,', 'select c.id, c.apps, c.night,'],
    ['app.due(timestamptz)', 'where r.state = ''approved'' and r.slot <= due.at and r.slot > due.at - interval ''3 hours'')',
      'where not c.apps @> ''{instagram,youtube}'' and r.state in (''approved'', ''posting'', ''posted'') and r.slot <= due.at and r.slot > due.at - interval ''3 hours''
    union all select r.state, r.channel_id, r.id::text from public.reels r join c on c.id = r.channel_id where cardinality(c.apps) > 0 and r.state in (''posted'', ''failed'') and r.slot <= due.at and r.slot > due.at - interval ''6 hours''
    union all select ''key'', c.id, c.d::text from c where exists (select 1 from public.events e where e.channel_id = c.id and e.kind = ''key'' and not e.ok and e.at > due.at - interval ''1 hour'' and e.at <= due.at))'],
    ['app.tick()', 'for j in select * from app.due() loop', 'perform app.sweep();
  for j in select * from app.post_due() loop perform app.call(''post'', jsonb_build_object(''kind'', ''reel'', ''reel'', j.reel, ''go'', j.go)); n := n + 1; end loop;
  for j in select * from app.numbers_due() loop perform app.call(''post'', jsonb_build_object(''kind'', ''numbers'', ''post'', j.post)); n := n + 1; end loop;
  for j in select x.id from public.channels x where not x.paused and cardinality(x.apps) > 0 and (now() at time zone x.timezone)::time >= ''16:00'' and (now() at time zone x.timezone)::time < ''16:05'' loop perform app.call(''post'', jsonb_build_object(''kind'', ''keys'', ''channel'', j.id)); end loop;
  for j in select * from app.due() loop']] loop
    f := pg_get_functiondef(q[1]::regprocedure); if position(q[2] in f) = 0 then raise exception '% looks different than expected: %', q[1], q[2]; end if; execute replace(f, q[2], q[3]); end loop; end $$;

revoke execute on function public.studio_key(text), public.set_studio_key(text, jsonb), public.claim_reel(uuid, boolean, timestamptz), public.release_reel(uuid) from public, anon, authenticated;
grant execute on function public.studio_key(text), public.set_studio_key(text, jsonb), public.claim_reel(uuid, boolean, timestamptz), public.release_reel(uuid) to service_role;
revoke execute on function app.post_due(timestamptz), app.numbers_due(timestamptz), app.sweep(timestamptz), app.call(text, jsonb), app.due(timestamptz), app.use_backup(text, timestamptz), app.tick() from public, anon, authenticated;
