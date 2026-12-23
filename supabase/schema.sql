-- סכימת Supabase למעקב קרנות — טבלת המוצרים של המשתמש + Row-Level Security.
-- להרצה: Supabase Dashboard → SQL Editor → הדבק והרץ.
-- RLS מבטיח שכל משתמש רואה/משנה אך ורק את השורות שלו (user_id = auth.uid()).

create table if not exists public.user_products (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references auth.users(id) on delete cascade,
  dataset     text not null,                  -- "gemel" / "pensia"
  fund_id     text not null,                  -- FUND_ID מגמל-נט
  nickname    text not null,
  join_date   text,                           -- YYYYMM, אופציונלי
  created_at  timestamptz not null default now()
);

create index if not exists user_products_user_id_idx on public.user_products(user_id);

alter table public.user_products enable row level security;

-- מדיניות: כל פעולה מותרת רק על שורות של המשתמש המחובר.
drop policy if exists "select own" on public.user_products;
create policy "select own" on public.user_products
  for select using (auth.uid() = user_id);

drop policy if exists "insert own" on public.user_products;
create policy "insert own" on public.user_products
  for insert with check (auth.uid() = user_id);

drop policy if exists "update own" on public.user_products;
create policy "update own" on public.user_products
  for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "delete own" on public.user_products;
create policy "delete own" on public.user_products
  for delete using (auth.uid() = user_id);

-- הרשאות ברמת הטבלה (נפרד מ-RLS): service_role (backend) מקבל הכל;
-- authenticated מקבל גישה לשורות שלו דרך ה-RLS.
grant all on public.user_products to service_role;
grant select, insert, update, delete on public.user_products to authenticated;
