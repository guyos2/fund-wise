-- העדפות דיוור per-user לתזכורת החודשית.
-- RLS: כל משתמש קורא/כותב רק את השורה שלו; ה-backend עם service_role עוקף (לשליחה
-- ולהסרה דרך token). unsubscribe_token נפרד מ-user_id כדי שלינק ההסרה במייל לא יחשוף uid.

create table if not exists public.email_prefs (
  user_id           uuid primary key references auth.users (id) on delete cascade,
  monthly_reminder  boolean     not null default false,
  unsubscribe_token uuid        not null default gen_random_uuid(),
  last_sent_at      timestamptz,
  updated_at        timestamptz not null default now()
);

create unique index if not exists email_prefs_unsub_token_idx
  on public.email_prefs (unsubscribe_token);

-- אצווה יומית: "מגיע להם החודש ועוד לא נשלח" — אינדקס חלקי על המצטרפים בלבד.
create index if not exists email_prefs_due_idx
  on public.email_prefs (last_sent_at)
  where monthly_reminder = true;

alter table public.email_prefs enable row level security;

drop policy if exists email_prefs_select_own on public.email_prefs;
create policy email_prefs_select_own on public.email_prefs
  for select to authenticated using (auth.uid() = user_id);

drop policy if exists email_prefs_upsert_own on public.email_prefs;
create policy email_prefs_upsert_own on public.email_prefs
  for insert to authenticated with check (auth.uid() = user_id);

drop policy if exists email_prefs_update_own on public.email_prefs;
create policy email_prefs_update_own on public.email_prefs
  for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);

grant select, insert, update on public.email_prefs to authenticated;
grant all on public.email_prefs to service_role;
