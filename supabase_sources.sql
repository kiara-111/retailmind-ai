-- Sources added in the app (Knowledge base > Add a source): run this once in Supabase (SQL Editor > New query > Run).
create table if not exists articles (
  id text primary key,                         -- R40, R41, ... continues the numbering of knowledge_base.xlsx
  created_at timestamptz not null default now(),
  added_by text,
  data jsonb not null                          -- title, authors, year, journal, doi, topic, findings, ...
);
alter table articles enable row level security;
grant all on table articles to service_role;
