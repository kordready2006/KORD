-- KORD stage 4: a cover photo for each restaurant, set by an admin from the app.
-- Run once in the Supabase SQL Editor, after stage3.sql. Safe to run more than once.

create table if not exists place_photos (
  place_id   text primary key,
  path       text not null,                 -- file in the dish-photos bucket, inside the admin's own folder
  set_by     uuid not null,
  updated_at timestamptz not null default now()
);
alter table place_photos enable row level security;
drop policy if exists "place photos are readable" on place_photos;
create policy "place photos are readable" on place_photos for select using (true);
grant select on place_photos to anon, authenticated;

create or replace function admin_set_place_photo(p_place text, p_path text)
returns void language plpgsql security definer set search_path = public as $$
declare a uuid := need_admin();
begin
  if length(p_place) not between 1 and 120 or p_path !~ ('^' || a::text || '/[0-9a-f-]{36}\.jpg$')
     or not exists (select 1 from storage.objects where bucket_id = 'dish-photos' and name = p_path) then
    raise exception 'bad input';
  end if;
  insert into place_photos (place_id, path, set_by) values (p_place, p_path, a)
  on conflict (place_id) do update set path = excluded.path, set_by = excluded.set_by, updated_at = now();
  insert into admin_log (admin_id, action, detail) values (a, 'set_place_photo', json_build_object('place', p_place)::jsonb);
end $$;

create or replace function admin_clear_place_photo(p_place text)
returns void language plpgsql security definer set search_path = public as $$
declare a uuid := need_admin();
begin
  delete from place_photos where place_id = p_place;
  insert into admin_log (admin_id, action, detail) values (a, 'clear_place_photo', json_build_object('place', p_place)::jsonb);
end $$;

revoke execute on function admin_set_place_photo(text, text), admin_clear_place_photo(text) from public, anon;
grant execute on function admin_set_place_photo(text, text), admin_clear_place_photo(text) to authenticated;
