-- Removes the DEMO and TEST rows that were put in the database while the app was being built.
-- Run in the Supabase SQL Editor before real students rely on the scores. It deletes only rows made by the build tools:
--  * 5,157 demo ratings and 398 demo comments written by tools/demo_votes.py (their account id starts with dede0000;
--    the comments are posted under the name "Demo")
--  * rows for the made-up place "zz-test--setup-check"
--  * three hidden test photos uploaded during set-up
-- It does not touch anything a real account posted. Review the counts it prints before relying on it.

select 'demo ratings' as what, count(*) from ratings where device::text like 'dede0000%'
union all select 'demo comments', count(*) from comments where device::text like 'dede0000%'
union all select 'test rows (ratings)', count(*) from ratings where town = 'zz-test'
union all select 'test rows (comments)', count(*) from comments where town = 'zz-test'
union all select 'hidden test photos', count(*) from photos where hidden and device::text in
  ('00000000-0000-4000-8000-000000000001', '4d6c25b0-dcda-449d-9a29-2426b48f4c26');

delete from ratings  where device::text like 'dede0000%' or town = 'zz-test';
delete from comments where device::text like 'dede0000%' or town = 'zz-test';
delete from order_clicks where town = 'zz-test';
delete from place_views  where town = 'zz-test';
delete from photos where hidden and device::text in ('00000000-0000-4000-8000-000000000001', '4d6c25b0-dcda-449d-9a29-2426b48f4c26');
-- The three test image files stay in Storage > dish-photos (folders 00000000-0000-4000-8000-000000000001 and
-- 4d6c25b0-dcda-449d-9a29-2426b48f4c26). Delete those two folders in the dashboard.
