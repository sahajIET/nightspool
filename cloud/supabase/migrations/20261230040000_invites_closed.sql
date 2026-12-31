-- invitations are born only in public.invite, which checks the owner and the shares. The system key may read them (for the email), nothing more
revoke insert, update, delete, truncate on public.invites from service_role; revoke truncate on public.decisions, public.passes, public.people, public.channel_people from service_role;
