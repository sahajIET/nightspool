-- the calendar: an approver moves a reel to another posting time, up to 30 minutes before it goes out
alter table public.reels add column for_day date;                        -- the story belongs to this day (New Year, a festival); the website warns before it is moved away
alter table public.channels add column stock int not null default 6 check (stock between 1 and 14);      -- so many reels may be planned or waiting; then the night makes no new ones

create function public.move_reel(p_reel uuid, p_slot timestamptz, p_film_sha text) returns json language plpgsql security definer set search_path = '' as $$
declare r public.reels; o public.reels; c public.channels; me public.people := app.me(); soon timestamptz := now() + interval '30 minutes'; old_slot timestamptz; w text;
begin
  select * into r from public.reels where id = p_reel;
  if me.id is null or r.id is null or not app.sees(r.channel_id) then raise exception 'not found'; end if;
  if not app.approves(r.channel_id) then raise exception 'you can watch this channel, but not move its reels'; end if;
  select * into c from public.channels where id = r.channel_id for update;                                   -- one move at a time, and never at the same moment as the clock
  select * into r from public.reels where id = p_reel for update; old_slot := r.slot;
  if r.state in ('posting', 'posted') then raise exception 'this reel is already going out'; end if;
  if r.state not in ('approved', 'backup') then raise exception 'approve this reel first, then you can move it'; end if;
  if p_film_sha is distinct from r.film_sha then raise exception 'the film changed, please watch it again'; end if;
  if p_slot is null or not ((p_slot at time zone c.timezone)::time = any (c.post_times)) then raise exception 'reels only go out at the posting times'; end if;
  if (p_slot at time zone c.timezone)::date < c.starts_on then raise exception 'posting starts later than that'; end if;
  if p_slot > now() + interval '61 days' then raise exception 'that is too far away'; end if;
  if p_slot < soon then raise exception 'that time is too close, choose a later one'; end if;
  if r.state = 'approved' and r.slot < soon and r.slot > now() - interval '30 minutes' then raise exception 'it goes out in less than 30 minutes, so it cannot be moved any more'; end if;
  if r.slot = p_slot then return json_build_object('slot', r.slot, 'other', null); end if;
  select * into o from public.reels where channel_id = r.channel_id and slot = p_slot and state in ('approved', 'posting', 'posted') for update;
  if o.id is not null and (o.state <> 'approved' or r.state = 'backup' or old_slot < soon) then raise exception 'this place is taken, choose a free one'; end if;
  if r.state = 'backup' then                                                                                 -- giving a backup a date is a yes to that date, and it is written down as one
    insert into public.decisions (reel_id, person_id, answer, words, film_sha, at) values (r.id, me.id, 'yes', '', r.film_sha, clock_timestamp());
  end if;
  if not app.cleared(r.id) then raise exception 'not everybody has said yes to this reel'; end if;
  if o.id is not null then update public.reels set slot = null where id = o.id; end if;
  update public.reels set state = 'approved', slot = p_slot where id = r.id;
  if o.id is not null then update public.reels set slot = old_slot where id = o.id; end if;
  delete from public.mails where name in ('post:' || r.channel_id || ':' || r.id, 'post:' || r.channel_id || ':' || o.id);
  w := to_char(p_slot at time zone c.timezone, 'FMDD Mon, FMHH12:MI am');
  insert into public.events (channel_id, kind, detail) values (r.channel_id, 'moved', r.slug || ': ' || me.name || ' moved it to ' || w || case when o.id is not null then ', ' || o.slug || ' took its old place' else '' end);
  return json_build_object('slot', p_slot, 'other', case when o.id is not null then json_build_object('title', o.title, 'slot', old_slot) end);
end $$;
revoke execute on function public.move_reel(uuid, timestamptz, text) from public, anon; grant execute on function public.move_reel(uuid, timestamptz, text) to authenticated;
