-- Stage 5: legal hardening. Run once in the Supabase SQL Editor, after stage4.sql. Safe to run more than once.
--  * members can delete their own comments and dish photos
--  * every account records that it confirmed being 13 or older and agreed to the Terms and Privacy Policy
--  * one general "reports" table for anything that has no report link of its own (a dish's ratings, a listing, a member)
--  * deleting an account also clears the new rows
-- This script does not delete any content.

-- ---------- own comments and photos ----------
create or replace view dish_comments as
  select id, town, place_id, dish, name, body, created_at, (device = auth.uid()) as mine
  from comments where not hidden;

create or replace view dish_photos as
  select p.id, p.town, p.place_id, p.dish, p.path, p.created_at, p.featured,
         (select count(*) from photo_likes l where l.photo_id = p.id)::int as likes,
         (p.device = auth.uid()) as mine
  from photos p where not p.hidden;
-- Signed-in accounts read the same public lists as signed-out visitors (dish_scores was only granted to signed-out ones).
grant select on dish_scores, dish_comments, dish_photos to anon, authenticated;

create or replace function delete_comment(p_comment bigint) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in'; end if;
  delete from comments where id = p_comment and device = auth.uid();
end $$;

-- Returns the file path so the app can remove the file from storage (it is in the member's own folder).
create or replace function delete_photo(p_photo bigint) returns text language plpgsql security definer set search_path = public as $$
declare v text;
begin
  if auth.uid() is null then raise exception 'sign in'; end if;
  delete from photos where id = p_photo and device = auth.uid() returning path into v;
  return v;
end $$;

-- ---------- age and terms ----------
alter table profiles add column if not exists terms_accepted_at timestamptz;
alter table profiles add column if not exists age_confirmed boolean not null default false;
-- A member's school is no longer readable through the public key: nothing in the app needs it.
revoke all on profiles from anon, authenticated;
grant select (id, username, created_at) on profiles to anon, authenticated;

-- New accounts: the sign-up form sends age_ok and terms_at; they are copied onto the profile.
create or replace function handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
declare
  v text := btrim(left(regexp_replace(coalesce(new.raw_user_meta_data ->> 'username', ''), '[^A-Za-z0-9_ .-]', '', 'g'), 30));
  ok boolean := coalesce(new.raw_user_meta_data ->> 'age_ok', '') = 'true' and coalesce(new.raw_user_meta_data ->> 'terms_ok', '') = 'true';
begin
  if length(v) < 2 then v := 'Student ' || substr(new.id::text, 1, 6); end if;
  begin
    insert into profiles (id, username, age_confirmed, terms_accepted_at) values (new.id, v, ok, case when ok then now() end);
  exception when unique_violation then
    insert into profiles (id, username, age_confirmed, terms_accepted_at)
    values (new.id, left(v, 22) || ' ' || substr(new.id::text, 1, 6), ok, case when ok then now() end);
  end;
  return new;
end $$;

-- Accounts made before this change (or without the form) are asked once, the next time they open the app.
create or replace function accept_terms() returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in'; end if;
  update profiles set age_confirmed = true, terms_accepted_at = coalesce(terms_accepted_at, now()) where id = auth.uid();
end $$;

create or replace function my_profile() returns json language sql stable security definer set search_path = public as $$
  select json_build_object('id', id, 'username', username, 'town', town, 'is_admin', is_admin, 'rules', rules_accepted_at is not null,
                           'agreed', age_confirmed and terms_accepted_at is not null)
  from profiles where id = auth.uid();
$$;

-- ---------- general reports ----------
create table if not exists reports (
  id         bigint generated always as identity primary key,
  reporter   uuid not null,
  kind       text not null check (kind in ('ratings', 'listing', 'deal', 'member', 'copyright', 'other')),
  ref        text not null check (length(ref) between 1 and 300),      -- what is being reported, e.g. "place-id|dish"
  reason     text not null default '' check (length(reason) <= 500),
  resolved   boolean not null default false,
  created_at timestamptz not null default now()
);
create index if not exists reports_open on reports (resolved, created_at desc);
alter table reports enable row level security;      -- no policies: only the functions below touch it

create or replace function report_content(p_kind text, p_ref text, p_reason text)
returns void language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid();
begin
  if uid is null then raise exception 'sign in'; end if;
  if (select count(*) from reports where reporter = uid and created_at > now() - interval '1 day') >= 20 then raise exception 'slow down'; end if;
  insert into reports (reporter, kind, ref, reason) values (uid, p_kind, left(p_ref, 300), left(coalesce(p_reason, ''), 500));
end $$;

create or replace function admin_open_reports() returns table (id bigint, kind text, ref text, reason text, created_at timestamptz, by_name text)
language plpgsql stable security definer set search_path = public as $$
begin
  perform need_admin();
  return query select r.id, r.kind, r.ref, r.reason, r.created_at, p.username from reports r left join profiles p on p.id = r.reporter
    where not r.resolved order by r.created_at desc limit 100;
end $$;

create or replace function admin_resolve_report(p_id bigint) returns void language plpgsql security definer set search_path = public as $$
declare a uuid := need_admin();
begin
  update reports set resolved = true where id = p_id;
  insert into admin_log (admin_id, action, detail) values (a, 'resolve_report', to_jsonb(p_id));
end $$;

-- ---------- account deletion covers the new rows ----------
create or replace function delete_account()
returns void language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid();
begin
  if uid is null then raise exception 'sign in'; end if;
  if (select is_admin from profiles where id = uid) and (select count(*) from profiles where is_admin) <= 1 then raise exception 'last admin'; end if;
  delete from ratings where device = uid;
  delete from comments where device = uid;
  delete from comment_reports where device = uid;
  delete from photo_reports where device = uid;
  delete from photo_likes where device = uid;
  delete from photos where device = uid;
  delete from vote_log where user_id = uid;
  delete from post_reports where user_id = uid;
  delete from perk_unlocks where user_id = uid;
  delete from place_views where viewer = uid;
  delete from reports where reporter = uid;
  delete from auth.users where id = uid;     -- profile, posts, follows, blocks and notifications go with it
end $$;

revoke execute on function delete_comment(bigint), delete_photo(bigint), accept_terms(), my_profile(), report_content(text, text, text),
  admin_open_reports(), admin_resolve_report(bigint), delete_account() from public, anon;
grant execute on function delete_comment(bigint), delete_photo(bigint), accept_terms(), my_profile(), report_content(text, text, text),
  admin_open_reports(), admin_resolve_report(bigint), delete_account() to authenticated;
