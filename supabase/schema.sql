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

-- אותם כללים שהשרת אוכף: משתמש מחובר יכול לכתוב לטבלה גם ישירות, דרך ה-API של Supabase.
-- unique מונע הוספה כפולה של אותה קופה. אם כבר יש כפילויות בטבלה, הפקודה תיכשל ולא תמחק דבר.
create unique index if not exists user_products_unique_fund
  on public.user_products(user_id, dataset, fund_id);

alter table public.user_products drop constraint if exists user_products_valid;
alter table public.user_products add constraint user_products_valid check (
  dataset in ('gemel', 'pensia')
  and fund_id ~ '^[0-9]{1,10}$'
  and char_length(nickname) between 1 and 200
  and (join_date is null or join_date ~ '^(19|20)[0-9]{2}(0[1-9]|1[0-2])$')
);

-- עד 50 קופות למשתמש, גם בכתיבה ישירה דרך ה-API של Supabase. אותו מספר כמו MAX_FUNDS ב-backend/main.py.
-- קופות שכבר נשמרו לא נפגעות: הבדיקה רק בהוספה.
create or replace function public.user_products_limit() returns trigger
language plpgsql set search_path = '' as $$
begin
  -- נעילה לפי משתמש, אחרת הוספות במקביל היו עוברות את המכסה יחד
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(new.user_id::text, 0));
  if (select count(*) from public.user_products where user_id = new.user_id) >= 50 then
    raise exception 'user_products: limit of 50 funds per user' using errcode = 'check_violation';
  end if;
  return new;
end $$;
revoke execute on function public.user_products_limit() from public, anon, authenticated;

drop trigger if exists user_products_limit on public.user_products;
create trigger user_products_limit before insert on public.user_products
  for each row execute function public.user_products_limit();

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

-- מפתח אישי לאייג׳נט: אחד לכל משתמש. נשמר רק ה-hash (SHA-256), ולכן אי אפשר לשחזר ממנו את המפתח.
create table if not exists public.agent_keys (
  user_id      uuid primary key references auth.users(id) on delete cascade,
  key_hash     text not null unique check (key_hash ~ '^[0-9a-f]{64}$'),
  created_at   timestamptz not null,
  expires_at   timestamptz not null,
  last_used_at timestamptz
);

-- רק השרת ניגש לטבלה: אין policy ואין הרשאות, ולכן משתמש מחובר לא רואה אותה ולא כותב אליה.
alter table public.agent_keys enable row level security;
revoke all on public.agent_keys from anon, authenticated;
grant all on public.agent_keys to service_role;

-- הסכמה להודעות במייל. אין שורה = עוד לא נשאלה השאלה. מועד האישור והנוסח נשמרים גם אחרי הסרה.
create table if not exists public.email_prefs (
  user_id               uuid primary key references auth.users(id) on delete cascade,
  reminders             boolean not null default false,
  reminders_approved_at timestamptz,
  reminders_version     text,
  marketing             boolean not null default false,
  marketing_approved_at timestamptz,
  marketing_version     text,
  unsubscribe_token     text not null unique,
  updated_at            timestamptz not null,
  constraint email_prefs_consent check (
    (not reminders or (reminders_approved_at is not null and reminders_version is not null))
    and (not marketing or (marketing_approved_at is not null and marketing_version is not null))
  )
);

-- רק השרת ניגש לטבלה, כמו agent_keys.
alter table public.email_prefs enable row level security;
revoke all on public.email_prefs from anon, authenticated;
grant all on public.email_prefs to service_role;
