-- MANDI MITRA AI: non-destructive migration for persistent agent memory.
-- This adds one new table only. Existing tables and farmer data are not modified.

create table if not exists public.assistant_memory (
  user_id uuid primary key references auth.users(id) on delete cascade,
  memory jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

alter table public.assistant_memory enable row level security;

drop policy if exists "assistant_memory_owner_access" on public.assistant_memory;
create policy "assistant_memory_owner_access"
on public.assistant_memory
for all
to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

grant select, insert, update, delete on public.assistant_memory to authenticated;

create index if not exists assistant_memory_updated_at_idx
on public.assistant_memory (updated_at desc);

comment on table public.assistant_memory is
'Private per-user conversation state for MANDI MITRA AI multi-agent assistant. Protected by owner-only RLS.';
