-- Seeded · boîte à idées des visiteurs (point 18)
-- À coller une seule fois dans Supabase > SQL Editor > New query, puis « Run ».
-- Comme pour le concours : le navigateur des visiteurs ne touche jamais aux tables directement, il passe par
-- des fonctions (submit_idea, list_ideas, vote_idea) qui vérifient tout côté serveur.
-- On peut relancer ce fichier sans risque : il ne détruit rien.
--
-- MODÉRATION (Cyrus) : Supabase > Table Editor > ideas. Chaque nouvelle idée arrive avec le statut « pending »
-- (invisible pour le public). Pour la publier, changer le statut en :
--   received = reçue (publiée, on y réfléchit) · planned = prévue · done = faite · declined = refusée (cachée)
-- La colonne « reply » (facultative) est une courte réponse de Seeded affichée sous l'idée.

-- 1) Idées
create table if not exists ideas (
  id          bigint generated always as identity primary key,
  author      uuid not null,                                   -- identifiant anonyme du navigateur (le même que le concours)
  body        text not null check (char_length(body) between 10 and 300),
  circuit     text not null default 'atp' check (circuit in ('atp', 'wta')),
  lang        text not null default 'fr' check (lang in ('fr', 'en')),
  status      text not null default 'pending' check (status in ('pending', 'received', 'planned', 'done', 'declined')),
  reply       text check (reply is null or char_length(reply) <= 300),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create index if not exists ideas_status on ideas (status);

-- 2) Votes (un par navigateur et par idée)
create table if not exists idea_votes (
  idea_id    bigint not null references ideas(id) on delete cascade,
  voter      uuid not null,
  created_at timestamptz not null default now(),
  primary key (idea_id, voter)
);

-- Personne n'accède aux tables directement depuis le navigateur
alter table ideas      enable row level security;
alter table idea_votes enable row level security;
-- le robot GitHub (clé secrète) peut compter les idées en attente pour le rappeler à Cyrus
grant select on ideas to service_role;

-- Proposer une idée : arrive « en attente », publiée seulement après validation.
-- Anti-spam : 3 idées max par navigateur et par 24 h, pas de liens, pas deux fois la même idée.
create or replace function submit_idea(p_author uuid, p_body text, p_circuit text, p_lang text) returns text
language plpgsql security definer set search_path = public as $$
declare b text := btrim(regexp_replace(coalesce(p_body, ''), '\s+', ' ', 'g'));
begin
  if char_length(b) < 10 then return 'short'; end if;
  if char_length(b) > 300 then return 'long'; end if;
  if b ~* '(https?://|www\.|\.com\b|\.fr\b)' then return 'link'; end if;
  if (select count(*) from ideas where author = p_author and created_at > now() - interval '24 hours') >= 3 then return 'limit'; end if;
  if exists (select 1 from ideas where lower(body) = lower(b)) then return 'dup'; end if;
  insert into ideas (author, body, circuit, lang)
  values (p_author, b, case when p_circuit = 'wta' then 'wta' else 'atp' end, case when p_lang = 'en' then 'en' else 'fr' end);
  return 'ok';
end $$;

-- Liste publique : idées validées (reçues, prévues, faites) avec le nombre de votes,
-- + les idées en attente de CE navigateur (pour qu'il voie « en attente de validation »).
create or replace function list_ideas(p_voter uuid) returns table (
  id bigint, body text, status text, reply text, created_at timestamptz, votes bigint, voted boolean, mine boolean)
language sql security definer set search_path = public stable as $$
  select i.id, i.body, i.status, i.reply, i.created_at,
         (select count(*) from idea_votes v where v.idea_id = i.id) as votes,
         exists (select 1 from idea_votes v where v.idea_id = i.id and v.voter = p_voter) as voted,
         (i.author = p_voter) as mine
  from ideas i
  where i.status in ('received', 'planned', 'done') or (i.status = 'pending' and i.author = p_voter)
  order by votes desc, i.created_at desc
  limit 300
$$;

-- Voter / retirer son vote (seulement sur une idée publiée)
create or replace function vote_idea(p_voter uuid, p_idea bigint) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from ideas where id = p_idea and status in ('received', 'planned', 'done')) then return null; end if;
  if exists (select 1 from idea_votes where idea_id = p_idea and voter = p_voter) then
    delete from idea_votes where idea_id = p_idea and voter = p_voter; return false;
  end if;
  insert into idea_votes (idea_id, voter) values (p_idea, p_voter); return true;
end $$;

revoke all on function submit_idea(uuid, text, text, text) from public;
revoke all on function list_ideas(uuid) from public;
revoke all on function vote_idea(uuid, bigint) from public;
grant execute on function submit_idea(uuid, text, text, text) to anon, authenticated;
grant execute on function list_ideas(uuid) to anon, authenticated;
grant execute on function vote_idea(uuid, bigint) to anon, authenticated;

-- Mise à jour automatique de updated_at quand Cyrus change un statut
create or replace function ideas_touch() returns trigger language plpgsql as $$
begin new.updated_at := now(); return new; end $$;
drop trigger if exists ideas_touch on ideas;
create trigger ideas_touch before update on ideas for each row execute function ideas_touch();
