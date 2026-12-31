-- partners: who belongs to a channel, with which share, who must say yes, and how somebody is invited. The site shows the shares; it moves no money
alter table public.channel_people drop constraint if exists channel_people_role_check;
alter table public.channel_people add constraint channel_people_role_check check (role in ('owner', 'approver', 'viewer'));      -- owner: one per channel, decides about people and shares. approver: shown as "admin"
alter table public.channel_people add column share numeric(5, 2) not null default 0 check (share between 0 and 100), add column since timestamptz not null default now();
update public.channel_people cp set role = 'owner', share = 100 from public.people p where p.id = cp.person_id and p.is_owner and cp.role = 'approver' and not exists (select 1 from public.channel_people o where o.channel_id = cp.channel_id and o.role = 'owner');
create unique index one_channel_owner on public.channel_people (channel_id) where role = 'owner';
alter table public.channels drop constraint if exists channels_approval_rule_check; alter table public.channels add constraint channels_approval_rule_check check (approval_rule in ('any', 'all', 'majority'));

create or replace function app.approves(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.channel_people c where c.channel_id = ch and c.role in ('owner', 'approver') and c.person_id = (select id from app.me())) $$;

-- a film that once had every yes it needed stays approved, also when the rule or the people change later. Written only by decide, never changed. A later no ends it
create table public.passes (id bigint generated always as identity primary key, reel_id uuid not null references public.reels on delete cascade, film_sha text not null, rule text not null, at timestamptz not null default clock_timestamp());
create index passes_reel on public.passes (reel_id, film_sha); alter table public.passes enable row level security; revoke all on public.passes from anon, authenticated, service_role; grant select on public.passes to service_role;
create trigger keep_history before update on public.passes for each row execute function app.keep_history();

create or replace function app.cleared(r_id uuid) returns boolean language sql stable security definer set search_path = '' as
$$ with r as (select r.*, c.approval_rule from public.reels r join public.channels c on c.id = r.channel_id where r.id = r_id),
   last as (select distinct on (d.person_id) d.* from public.decisions d join r on r.id = d.reel_id where d.film_sha = r.film_sha order by d.person_id, d.at desc, d.id desc),
   need as (select cp.person_id from public.channel_people cp join r on r.channel_id = cp.channel_id where cp.role in ('owner', 'approver')),
   yes as (select l.person_id from last l join need n using (person_id) where l.answer = 'yes')
   select exists (select 1 from r) and (
     exists (select 1 from last l join public.people p on p.id = l.person_id where l.bypass and l.answer = 'yes' and p.is_owner)
     or (not exists (select 1 from last l join need n using (person_id) where l.answer <> 'yes')
         and (exists (select 1 from public.passes p join r on r.id = p.reel_id and r.film_sha = p.film_sha where not exists (select 1 from public.decisions d join need n using (person_id) where d.reel_id = p.reel_id and d.film_sha = p.film_sha and d.answer <> 'yes' and d.at > p.at))
              or case (select approval_rule from r) when 'all' then exists (select 1 from need) and not exists (select 1 from need where person_id not in (select person_id from yes))
                   when 'majority' then (select count(*) from yes) * 2 > (select count(*) from need)
                   else exists (select 1 from yes) end))) $$;
create or replace function app.kept_back(r_id uuid) returns boolean language sql stable security definer set search_path = '' as
$$ with r as (select r.id, r.film_sha, c.approval_rule from public.reels r join public.channels c on c.id = r.channel_id where r.id = r_id),
   last as (select distinct on (d.person_id) d.* from public.decisions d join r on r.id = d.reel_id where d.film_sha = r.film_sha order by d.person_id, d.at desc, d.id desc), yes as (select * from last where answer = 'yes')
   select case when exists (select 1 from yes where bypass) then false when (select approval_rule from r) in ('all', 'majority') then exists (select 1 from yes where backup) else coalesce((select backup from yes order by at desc, id desc limit 1), false) end $$;
do $$ declare f text; a text := 'else if r.state <> ''approved'' then r.slot := app.next_slot_for(r.id);'; b text := 'elsif app.kept_back(r.id) then r.state := ''backup''; r.slot := null;'; begin
  f := pg_get_functiondef('public.decide(uuid,text,text,text,integer,text,boolean,boolean)'::regprocedure);
  if position(a in f) = 0 or position(b in f) = 0 or position('''published by owner''' in f) = 0 then raise exception 'decide looks different than expected'; end if;
  f := replace(f, 'update public.reels set state = r.state, slot = r.slot,', 'if p_answer = ''yes'' and r.state in (''approved'', ''backup'') then insert into public.passes (reel_id, film_sha, rule) select r.id, r.film_sha, c.approval_rule from public.channels c where c.id = r.channel_id; end if;
  update public.reels set state = r.state, slot = r.slot,'); execute f; end $$;
insert into public.passes (reel_id, film_sha, rule) select r.id, r.film_sha, c.approval_rule from public.reels r join public.channels c on c.id = r.channel_id where r.state in ('approved', 'backup') and app.cleared(r.id);      -- what is approved today stays approved

-- ------------------------------------------------------------------ invitations
create table public.invites (id uuid primary key default gen_random_uuid(), channel_id text not null references public.channels on delete cascade, email text not null check (email = lower(email)), share numeric(5, 2) not null check (share between 0 and 100),
  code_hash text not null, state text not null default 'open' check (state in ('open', 'accepted', 'cancelled')), tries int not null default 0, invited_by uuid references public.people on delete set null, created_at timestamptz not null default now(), expires_at timestamptz not null default now() + interval '14 days');
create unique index one_open_invite on public.invites (channel_id, email) where state = 'open';
alter table public.invites enable row level security; revoke all on public.invites from anon, authenticated; grant select, update on public.invites to service_role;
create function app.code_of(p_code text) returns text language sql immutable set search_path = '' as $$ select encode(sha256(convert_to(upper(regexp_replace(coalesce(p_code, ''), '[^A-Za-z0-9]', '', 'g')), 'UTF8')), 'hex') $$;

-- everybody of a channel, for everybody of the channel. Addresses only for the owner
create function public.team(p_channel text) returns jsonb language sql stable security definer set search_path = '' as $$
  select jsonb_build_object('rule', c.approval_rule, 'owns', app.owns(c.id),
    'people', (select coalesce(jsonb_agg(jsonb_build_object('id', p.id, 'name', p.name, 'role', cp.role, 'share', cp.share, 'me', p.id = (select id from app.me()), 'email', case when app.owns(c.id) or p.id = (select id from app.me()) then p.email end) order by cp.role = 'owner' desc, cp.since), '[]') from public.channel_people cp join public.people p on p.id = cp.person_id where cp.channel_id = c.id),
    'invites', case when app.owns(c.id) then (select coalesce(jsonb_agg(jsonb_build_object('id', i.id, 'email', i.email, 'share', i.share, 'until', i.expires_at) order by i.created_at), '[]') from public.invites i where i.channel_id = c.id and i.state = 'open' and i.expires_at > now()) else '[]' end)
  from public.channels c where c.id = p_channel and app.sees(c.id) $$;

create function public.invite(p_channel text, p_email text, p_share numeric) returns jsonb language plpgsql security definer set search_path = '' as $$
declare me public.people := app.me(); e text := lower(trim(coalesce(p_email, ''))); s numeric := round(p_share, 2); own numeric; code text := ''; b bytea := extensions.gen_random_bytes(10); i public.invites; abc constant text := 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
begin
  if me.id is null or not app.sees(p_channel) then raise exception 'not found'; end if; if not app.owns(p_channel) then raise exception 'only the owner of the channel can invite somebody'; end if;
  if e !~ '^[^@\s<>"]+@[^@\s<>"]+\.[a-z]{2,}$' or length(e) > 200 then raise exception 'please write a full email address'; end if;
  if s is null or s < 0 or s > 100 then raise exception 'the share is a number from 0 to 100'; end if;
  perform 1 from public.channels where id = p_channel for update;
  if exists (select 1 from public.channel_people cp join public.people p on p.id = cp.person_id where cp.channel_id = p_channel and p.email = e) then raise exception 'this person is already in the channel'; end if;
  update public.invites set state = 'cancelled' where channel_id = p_channel and state = 'open' and (email = e or expires_at <= now());
  select cp.share - coalesce((select sum(share) from public.invites where channel_id = p_channel and state = 'open'), 0) into own from public.channel_people cp where cp.channel_id = p_channel and cp.role = 'owner';
  if own is null then raise exception 'this channel has no owner yet'; end if; if s > own then raise exception 'only % %% are left to give', to_char(own, 'FM990.##'); end if;
  if (select count(*) from public.invites where channel_id = p_channel and created_at > now() - interval '1 day') >= 20 then raise exception 'too many invitations today, please go on tomorrow'; end if;
  for k in 0..9 loop code := code || substr(abc, 1 + get_byte(b, k) % 32, 1); end loop;                                 -- 50 random bits. Only its fingerprint is kept
  insert into public.invites (channel_id, email, share, code_hash, invited_by) values (p_channel, e, s, app.code_of(code), me.id) returning * into i;
  insert into public.events (channel_id, kind, detail) values (p_channel, 'people', me.name || ' invited somebody, with a share of ' || to_char(s, 'FM990.##') || ' %');
  perform app.call('mail', jsonb_build_object('kind', 'invite', 'channel', p_channel, 'ref', i.id, 'code', substr(code, 1, 5) || '-' || substr(code, 6)));
  return jsonb_build_object('id', i.id, 'email', i.email, 'share', i.share, 'until', i.expires_at);
end $$;
create function public.cancel_invite(p_invite uuid) returns void language plpgsql security definer set search_path = '' as $$
declare i public.invites; begin select * into i from public.invites where id = p_invite for update; if i.id is null or not app.owns(i.channel_id) then raise exception 'not found'; end if; if i.state <> 'open' then raise exception 'this invitation is already answered'; end if;
  update public.invites set state = 'cancelled' where id = i.id; end $$;

-- the only place where a code is compared. Five wrong tries close every open invitation of that address
create function app.open_invite(p_email text, p_code text) returns public.invites language plpgsql security definer set search_path = '' as $$
declare i public.invites; e text := lower(trim(coalesce(p_email, ''))); begin
  select * into i from public.invites where email = e and state = 'open' and expires_at > now() and tries < 5 and code_hash = app.code_of(p_code) for update; if i.id is not null then return i; end if;
  update public.invites set tries = tries + 1 where email = e and state = 'open'; return null; end $$;
create function public.check_invite(p_email text, p_code text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare i public.invites := app.open_invite(p_email, p_code); begin return case when i.id is null then null else jsonb_build_object('channel', i.channel_id, 'email', i.email) end; end $$;
create function public.accept_invite(p_code text, p_name text default null) returns jsonb language plpgsql security definer set search_path = '' as $$
declare e text := lower(coalesce(auth.jwt() ->> 'email', '')); i public.invites; p public.people; left_ numeric;
begin
  if e = '' then raise exception 'please log in first'; end if; i := app.open_invite(e, p_code);
  if i.id is null then return jsonb_build_object('ok', false, 'why', 'this code does not work. Look at the newest invitation, and log in with the address it was sent to'); end if;      -- returned, not raised: a wrong try has to be remembered
  perform 1 from public.channels where id = i.channel_id for update;
  select * into p from public.people where email = e; if p.id is null then insert into public.people (email, name) values (e, coalesce(nullif(left(trim(p_name), 40), ''), initcap(split_part(split_part(e, '@', 1), '.', 1)))) returning * into p; end if;
  select share - i.share into left_ from public.channel_people where channel_id = i.channel_id and role = 'owner'; if left_ is null or left_ < 0 then return jsonb_build_object('ok', false, 'why', 'the shares changed meanwhile. Please ask for a new invitation'); end if;
  insert into public.channel_people (channel_id, person_id, role, share) values (i.channel_id, p.id, 'approver', i.share) on conflict (channel_id, person_id) do nothing; if not found then return jsonb_build_object('ok', false, 'why', 'you are already in this channel'); end if;
  update public.channel_people set share = left_ where channel_id = i.channel_id and role = 'owner'; update public.invites set state = 'accepted' where id = i.id;
  insert into public.events (channel_id, kind, detail) values (i.channel_id, 'people', p.name || ' joined, with a share of ' || to_char(i.share, 'FM990.##') || ' %');
  return jsonb_build_object('ok', true, 'channel', i.channel_id);
end $$;

create function public.set_shares(p_channel text, p_shares jsonb) returns void language plpgsql security definer set search_path = '' as $$
declare me public.people := app.me(); begin
  if me.id is null or not app.sees(p_channel) then raise exception 'not found'; end if; if not app.owns(p_channel) then raise exception 'only the owner of the channel can change the shares'; end if;
  perform 1 from public.channels where id = p_channel for update;
  if exists (select 1 from public.channel_people cp where cp.channel_id = p_channel and not p_shares ? cp.person_id::text) or (select count(*) from jsonb_object_keys(p_shares)) <> (select count(*) from public.channel_people where channel_id = p_channel) then raise exception 'the people changed meanwhile, please look again'; end if;
  if exists (select 1 from jsonb_each_text(p_shares) x where x.value !~ '^\d{1,3}(\.\d{1,2})?$') then raise exception 'the share is a number from 0 to 100'; end if;
  if (select sum(x.value::numeric) from jsonb_each_text(p_shares) x) <> 100 then raise exception 'together the shares must be 100 %%'; end if;
  if (select x.value::numeric from jsonb_each_text(p_shares) x join public.channel_people cp on cp.person_id::text = x.key and cp.channel_id = p_channel and cp.role = 'owner') < coalesce((select sum(share) from public.invites where channel_id = p_channel and state = 'open' and expires_at > now()), 0) then raise exception 'an open invitation needs more than the owner keeps'; end if;
  update public.channel_people cp set share = x.value::numeric from jsonb_each_text(p_shares) x where cp.channel_id = p_channel and cp.person_id::text = x.key;
  insert into public.events (channel_id, kind, detail) select p_channel, 'people', me.name || ' set the shares: ' || string_agg(p.name || ' ' || to_char(cp.share, 'FM990.##') || ' %', ', ' order by cp.share desc, p.name) from public.channel_people cp join public.people p on p.id = cp.person_id where cp.channel_id = p_channel;
end $$;
-- the owner takes somebody out, or somebody leaves. The share goes back to the owner; what was said stays in the history
create function public.remove_person(p_channel text, p_person uuid) returns void language plpgsql security definer set search_path = '' as $$
declare me public.people := app.me(); t public.channel_people; begin
  select * into t from public.channel_people where channel_id = p_channel and person_id = p_person for update;
  if me.id is null or not app.sees(p_channel) or t.person_id is null then raise exception 'not found'; end if; if not (app.owns(p_channel) or p_person = me.id) then raise exception 'only the owner of the channel can take somebody out'; end if;
  if t.role = 'owner' then raise exception 'the owner cannot leave the channel'; end if;
  delete from public.channel_people where channel_id = p_channel and person_id = p_person; update public.channel_people set share = share + t.share where channel_id = p_channel and role = 'owner';
  insert into public.events (channel_id, kind, detail) select p_channel, 'people', case when p_person = me.id then p.name || ' left the channel' else me.name || ' took ' || p.name || ' out of the channel' end from public.people p where p.id = p_person;
end $$;

-- the diary of a channel is for its owner and its admins too
drop policy see on public.events; create policy see on public.events for select to authenticated using ((select app.is_owner()) or (channel_id is not null and app.approves(channel_id))); grant execute on function app.approves(text) to authenticated;
-- people and places in a channel are changed by the functions above, not directly
drop policy owner_adds on public.people; drop policy owner_edits on public.people; drop policy owner_removes on public.people; drop policy owner_adds on public.channel_people; drop policy owner_edits on public.channel_people; drop policy owner_removes on public.channel_people;
revoke insert, update, delete on public.people, public.channel_people from authenticated;

revoke execute on function public.team(text), public.invite(text, text, numeric), public.cancel_invite(uuid), public.accept_invite(text, text), public.set_shares(text, jsonb), public.remove_person(text, uuid) from public, anon;
grant execute on function public.team(text), public.invite(text, text, numeric), public.cancel_invite(uuid), public.accept_invite(text, text), public.set_shares(text, jsonb), public.remove_person(text, uuid) to authenticated;
revoke execute on function public.check_invite(text, text) from public, anon, authenticated; grant execute on function public.check_invite(text, text) to service_role;
revoke execute on function app.code_of(text), app.open_invite(text, text), app.cleared(uuid), app.kept_back(uuid) from public, anon, authenticated; grant execute on function app.code_of(text), app.open_invite(text, text), app.cleared(uuid), app.kept_back(uuid) to service_role;
do $$ begin if not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and tablename = 'channel_people') then alter publication supabase_realtime add table public.channel_people; end if; end $$;
