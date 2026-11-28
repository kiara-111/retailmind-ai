-- Channels update (Microsoft Teams and WhatsApp): run this once in Supabase (SQL Editor > New query > paste > Run).
alter table subscriptions add column if not exists teams_webhook text;  -- Teams Workflows address of this person
alter table subscriptions add column if not exists wa_number text;      -- WhatsApp number with country code
