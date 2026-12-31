-- a trending song under the reel, only on Instagram. The owner's idea, 29 Dec 2026: the studio suggests one that fits, and it is used only after a tap. Off for every channel until the owner switches it on
alter table public.channels add column songs boolean not null default false;
alter table public.reels add column song jsonb, add column song_ok boolean not null default false;      -- song: {id, title, artist, why, link}, or {none, why, at} when nothing fits

create function public.choose_song(p_reel uuid, p_on boolean) returns public.reels language plpgsql security definer set search_path = '' as $$
declare r public.reels; me public.people := app.me(); begin
  select * into r from public.reels where id = p_reel for update;
  if me.id is null or r.id is null or not app.sees(r.channel_id) then raise exception 'not found'; end if;
  if not app.approves(r.channel_id) then raise exception 'you can watch this channel, but not choose its songs'; end if;
  if r.state in ('posting', 'posted') then raise exception 'this reel is already going out'; end if;
  if p_on and not (select songs from public.channels where id = r.channel_id) then raise exception 'songs are switched off'; end if;
  if p_on and r.song ->> 'id' is null then raise exception 'there is no song for this reel'; end if;
  update public.reels set song_ok = p_on where id = r.id returning * into r;
  insert into public.events (channel_id, kind, detail) values (r.channel_id, 'song', r.slug || ': ' || me.name || case when p_on then ' added the song ' || coalesce(r.song ->> 'title', '') else ' wants no song' end);
  return r; end $$;
revoke execute on function public.choose_song(uuid, boolean) from public, anon; grant execute on function public.choose_song(uuid, boolean) to authenticated;

do $$ declare f text; q text[]; begin
  foreach q slice 1 in array array[
    -- another film or another song: the old tap no longer counts
    ['app.new_film()', 'begin if new.film_sha is distinct from old.film_sha then', 'begin if new.film_sha is distinct from old.film_sha or new.song ->> ''id'' is distinct from old.song ->> ''id'' then new.song_ok := false; end if; if new.film_sha is distinct from old.film_sha then'],
    -- the poster gets the song only when the switch is on and the tap is there
    ['public.claim_reel(uuid,boolean,timestamptz)', '''songs'', (select coalesce(jsonb_agg(x.s), ''[]'') from (select p.song ->> ''id'' s from public.posts p join public.reels q on q.id = p.reel_id where q.channel_id = c.id and p.song is not null and p.reel_id <> r.id order by p.created_at desc limit 14) x)', '''song'', case when c.songs and r.song_ok and r.song ->> ''id'' is not null then r.song end']] loop
    f := pg_get_functiondef(q[1]::regprocedure); if position(q[2] in f) = 0 then raise exception '% looks different than expected: %', q[1], q[2]; end if; execute replace(f, q[2], q[3]); end loop; end $$;
