-- The superadmin of Nightspool is one person, recognised by the email. Whoever invites this person to a channel, in any studio, gives them the switch for that channel:
-- off, one voter like every other admin; on, their yes alone is enough there. It opens no other channel, and gives no right over people, shares or rules.
-- The history of the channel says when a yes was given this way. The address itself does not stand here, only a slow fingerprint of it (bcrypt).
create function app.is_superadmin(p_email text) returns boolean language sql stable set search_path = '' as $$ select extensions.crypt(lower(trim(p_email)), f) = f from (values ('$2a$12$vtQt/KBS5nAnv.vaL/M1rOLVAscY9cq9sNgC1VjvwXaEdCB9XVPJi')) x(f) $$;
create function app.super(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from app.me() m join public.channel_people c on c.person_id = m.id and c.channel_id = ch and c.role in ('owner', 'approver') where m.is_owner and m.super_on) $$;

-- the switch no longer opens channels: seeing, deciding and owning come only from the place in the channel
create or replace function app.sees(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.channel_people c where c.channel_id = ch and c.person_id = (select id from app.me())) $$;
create or replace function app.approves(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.channel_people c where c.channel_id = ch and c.role in ('owner', 'approver') and c.person_id = (select id from app.me())) $$;
create or replace function app.owns(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.channel_people c where c.channel_id = ch and c.role = 'owner' and c.person_id = (select id from app.me())) $$;
drop policy see on public.channels; create policy see on public.channels for select to authenticated using (app.sees(id));
drop policy see on public.people; create policy see on public.people for select to authenticated using (id = (select id from app.me()));
drop policy see on public.channel_people; create policy see on public.channel_people for select to authenticated using (person_id = (select id from app.me()));
drop policy see on public.topics; create policy see on public.topics for select to authenticated using (app.sees(channel_id));
drop policy see on public.reels; create policy see on public.reels for select to authenticated using (app.sees(channel_id));
drop policy see on public.events; create policy see on public.events for select to authenticated using (channel_id is not null and app.approves(channel_id));

create or replace function public.set_super(p_on boolean) returns boolean language plpgsql security definer set search_path = '' as $$
declare me public.people := app.me(); begin
  if me.id is null or not me.is_owner then raise exception 'not found'; end if; update public.people set super_on = coalesce(p_on, false) where id = me.id; return coalesce(p_on, false); end $$;

do $$ declare f text; x text[]; begin
  foreach x slice 1 in array array[
    ['public.set_channel(text,jsonb)', 'if not (app.approves(p_channel) or app.is_owner()) then', 'if not app.approves(p_channel) then'],
    ['public.decide(uuid,text,text,text,integer,text,boolean,boolean)', 'if p_bypass and not app.is_owner() then raise exception ''not found''; end if; p_bypass := app.is_owner() and p_answer = ''yes'';', 'if p_bypass and not app.super(r.channel_id) then raise exception ''not found''; end if; p_bypass := app.super(r.channel_id) and p_answer = ''yes'';'],
    ['public.move_reel(uuid,timestamptz,text)', 'app.is_owner(), clock_timestamp()', 'app.super(r.channel_id), clock_timestamp()'],
    ['public.accept_invite(text,text)', 'insert into public.channel_people (channel_id, person_id, role, share) values', 'if not p.is_owner and app.is_superadmin(e) and not exists (select 1 from public.people where is_owner) then update public.people set is_owner = true where id = p.id; end if;
  insert into public.channel_people (channel_id, person_id, role, share) values']] loop
    f := pg_get_functiondef(x[1]::regprocedure); if position(x[2] in f) = 0 then raise exception '% looks different than expected: %', x[1], left(x[2], 90); end if; execute replace(f, x[2], x[3]); end loop; end $$;
drop function app.is_owner();
revoke execute on function app.super(text), app.is_superadmin(text) from public, anon, authenticated; grant execute on function app.super(text) to service_role; grant execute on function app.sees(text), app.approves(text), app.owns(text) to authenticated;
