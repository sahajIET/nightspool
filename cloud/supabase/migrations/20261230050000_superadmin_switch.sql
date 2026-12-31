-- only for this studio, not for the public version. The superadmin has a switch. Off: one voter like everybody else, with the rights of the own place in each channel. On: every channel is open, and one yes of the superadmin is all a reel needs, whatever the others say or have said
alter table public.people add column super_on boolean not null default false, add constraint super_only_owner check (is_owner or not super_on);

-- everything that asked "is this the owner of the studio?" now asks "and is the switch on?"
create or replace function app.is_owner() returns boolean language sql stable security definer set search_path = '' as $$ select coalesce((select is_owner and super_on from app.me()), false) $$;
create or replace function app.approves(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select app.is_owner() or exists (select 1 from public.channel_people c where c.channel_id = ch and c.role in ('owner', 'approver') and c.person_id = (select id from app.me())) $$;

create function public.set_super(p_on boolean) returns boolean language plpgsql security definer set search_path = '' as $$
declare me public.people := app.me(); begin
  if me.id is null or not me.is_owner then raise exception 'not found'; end if; if me.super_on is distinct from p_on then
    update public.people set super_on = coalesce(p_on, false) where id = me.id; insert into public.events (kind, detail) values ('people', me.name || ' switched superadmin ' || case when p_on then 'on' else 'off' end); end if;
  return coalesce(p_on, false); end $$;
revoke execute on function public.set_super(boolean) from public, anon; grant execute on function public.set_super(boolean) to authenticated;

-- the yes that needs nobody else: given while the switch was on, for exactly this film, and not taken back by the superadmin
create function app.super_yes(r_id uuid) returns bigint language sql stable security definer set search_path = '' as $$
  select d.id from public.decisions d join public.reels r on r.id = d.reel_id and r.film_sha = d.film_sha join public.people p on p.id = d.person_id and p.is_owner
  where d.reel_id = r_id and d.bypass and d.answer = 'yes' and not exists (select 1 from public.decisions n where n.reel_id = d.reel_id and n.film_sha = d.film_sha and n.person_id = d.person_id and n.answer <> 'yes' and (n.at, n.id) > (d.at, d.id)) order by d.at desc, d.id desc limit 1 $$;

do $$ declare f text; x text[]; begin
  foreach x slice 1 in array array[
    ['app.cleared(uuid)', 'exists (select 1 from last l join public.people p on p.id = l.person_id where l.bypass and l.answer = ''yes'' and p.is_owner)', 'app.super_yes(r_id) is not null'],
    ['app.kept_back(uuid)', 'when exists (select 1 from yes where bypass) then false', 'when app.super_yes(r_id) is not null then (select d.backup from public.decisions d where d.id = app.super_yes(r_id))'],
    -- the switch decides, not the button: with the switch on every yes is such a yes, with the switch off none is
    ['public.decide(uuid,text,text,text,integer,text,boolean,boolean)', 'if p_bypass and not me.is_owner then raise exception ''not found''; end if;', 'if p_bypass and not app.is_owner() then raise exception ''not found''; end if; p_bypass := app.is_owner() and p_answer = ''yes'';'],
    ['public.decide(uuid,text,text,text,integer,text,boolean,boolean)', '  if p_answer = ''change'' then r.state := ''change''; r.slot := null;', '  if p_answer <> ''yes'' and app.super_yes(r.id) is not null then                                            -- said and written down, but the superadmin has decided already
    insert into public.events (channel_id, kind, detail) values (r.channel_id, ''decision'', r.slug || '': '' || me.name || '' said '' || p_answer || '', but the superadmin has approved it'');
    select * into r from public.reels where id = r.id; return r;
  end if;
  if p_answer = ''change'' then r.state := ''change''; r.slot := null;'],
    ['public.decide(uuid,text,text,text,integer,text,boolean,boolean)', 'case when p_bypass then ''published by superadmin'' else', 'case when p_bypass then me.name || '' said yes as superadmin'' || case when p_backup then '', as a backup'' else '''' end else'],
    ['public.move_reel(uuid,timestamptz,text)', 'insert into public.decisions (reel_id, person_id, answer, words, film_sha, at) values (r.id, me.id, ''yes'', '''', r.film_sha, clock_timestamp());', 'insert into public.decisions (reel_id, person_id, answer, words, film_sha, bypass, at) values (r.id, me.id, ''yes'', '''', r.film_sha, app.is_owner(), clock_timestamp());'],
    ['public.choose_topic(uuid,boolean)', 'not (app.approves(t.channel_id) or me.is_owner)', 'not app.approves(t.channel_id)']] loop
    f := pg_get_functiondef(x[1]::regprocedure); if position(x[2] in f) = 0 then raise exception '% looks different than expected: %', x[1], left(x[2], 90); end if; execute replace(f, x[2], x[3]); end loop; end $$;
revoke execute on function app.super_yes(uuid) from public, anon, authenticated; grant execute on function app.super_yes(uuid) to service_role;
