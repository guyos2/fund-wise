-- ============================================================================
-- snapshot של נתוני data.gov.il בתוך Supabase.
-- נתוני שוק ציבוריים (זהים לכל המשתמשים) — נקראים ע"י כולם, נכתבים רק ע"י
-- משימת ה-GitHub Action החודשית (service_role).
--
-- fund_monthly  = שורה אחת לכל (dataset, fund_id, חודש דיווח). מכיל גם את
--                 שדות התצוגה (לחודש האחרון) וגם את MONTHLY_YIELD של כל חודש,
--                 כך שחישובי הטריילינג / "מאז הצטרפות" / deepdive רצים עליו
--                 בדיוק כמו על הנתונים החיים.
-- snapshot_meta = החודש האחרון + תאריך העדכון לכל dataset (לתווית הטריות).
-- ============================================================================

create table if not exists public.fund_monthly (
  dataset            text not null,              -- 'gemel' | 'pensia'
  fund_id            text not null,              -- FUND_ID
  period             text not null,              -- REPORT_PERIOD ('YYYYMM')
  -- שדות תצוגה / קבוצת-השוואה (רלוונטיים בעיקר לחודש האחרון, נשמרים לכל חודש):
  fund_name          text,                       -- FUND_NAME
  managing_corp      text,                       -- MANAGING_CORPORATION
  classification     text,                       -- FUND_CLASSIFICATION
  specialization     text,                       -- SPECIALIZATION       (peer key — gemel)
  sub_specialization text,                       -- SUB_SPECIALIZATION   (peer key — gemel)
  target_population  text,                       -- TARGET_POPULATION    (גמל: קופה סגורה לסקטור/מפעל)
  -- תשואות:
  monthly_yield      double precision,           -- MONTHLY_YIELD  *** מה שכל ההיסטוריה צורכת ***
  ytd_yield          double precision,           -- YEAR_TO_DATE_YIELD
  yield_3yr          double precision,           -- YIELD_TRAILING_3_YRS
  yield_5yr          double precision,           -- YIELD_TRAILING_5_YRS
  -- מדדים נוספים:
  mgmt_fee           double precision,           -- AVG_ANNUAL_MANAGEMENT_FEE
  sharpe             double precision,           -- SHARPE_RATIO
  std                double precision,           -- STANDARD_DEVIATION
  -- חשיפות (deepdive, חודש אחרון):
  stock_exposure     double precision,           -- STOCK_MARKET_EXPOSURE
  foreign_exposure   double precision,           -- FOREIGN_EXPOSURE
  fx_exposure        double precision,           -- FOREIGN_CURRENCY_EXPOSURE
  current_date_raw   text,                        -- CURRENT_DATE (טריות)
  primary key (dataset, fund_id, period)
);

-- לטבלה שנוצרה לפני שהעמודה נוספה. חובה לפני הרצת snapshot_build.
alter table public.fund_monthly add column if not exists target_population text;

create index if not exists fund_monthly_ds_period on public.fund_monthly (dataset, period);
create index if not exists fund_monthly_ds_fund   on public.fund_monthly (dataset, fund_id);

create table if not exists public.snapshot_meta (
  dataset       text primary key,                 -- 'gemel' | 'pensia'
  latest_period text not null,                     -- החודש האחרון בסנאפשוט
  updated_at    text,                              -- CURRENT_DATE של המקור (ISO)
  refreshed_at  timestamptz default now()          -- מתי המשימה רצה לאחרונה
);

-- נתוני שוק ציבוריים: קריאה לכולם, כתיבה רק ל-service_role (משימת הרענון).
alter table public.fund_monthly  enable row level security;
alter table public.snapshot_meta enable row level security;

drop policy if exists "read fund_monthly"  on public.fund_monthly;
drop policy if exists "read snapshot_meta" on public.snapshot_meta;
create policy "read fund_monthly"  on public.fund_monthly  for select to anon, authenticated using (true);
create policy "read snapshot_meta" on public.snapshot_meta for select to anon, authenticated using (true);

grant select on public.fund_monthly, public.snapshot_meta to anon, authenticated;
grant all    on public.fund_monthly, public.snapshot_meta to service_role;
