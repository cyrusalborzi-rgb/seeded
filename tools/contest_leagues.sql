-- Seeded · concours « Battez le modèle » — LIGUES PRIVÉES (point 3d, façon Mon Petit Prono)
-- À coller une seule fois dans Supabase > SQL Editor > New query, puis « Run ».
-- On peut relancer ce fichier sans risque : il ne détruit rien (il ne touche pas aux pronostics existants).
--
-- Principe : un joueur crée une ligue → il reçoit un code (ex. K7P2QX) → ses amis tapent le code pour la rejoindre
-- → chaque ligue a son classement, calculé comme le classement général (mêmes points), avec Seeded en « membre » si
-- le créateur le veut. Comme le reste du concours, le navigateur ne touche jamais aux tables : il passe par des fonctions.

-- 1) Ligues
create table if not exists contest_leagues (
  code       text primary key check (code ~ '^[A-Z2-9]{6}$'),          -- 6 caractères, sans 0/O/1/I pour éviter les confusions
  name       text not null check (char_length(name) between 3 and 30),
  owner      uuid not null references contest_players(player_id) on delete cascade,
  with_model boolean not null default true,                            -- Seeded apparaît dans le classement de la ligue
  created_at timestamptz not null default now()
);

-- 2) Membres
create table if not exists contest_league_members (
  code       text not null references contest_leagues(code) on delete cascade,
  player_id  uuid not null references contest_players(player_id) on delete cascade,
  joined_at  timestamptz not null default now(),
  primary key (code, player_id)
);

alter table contest_leagues        enable row level security;
alter table contest_league_members enable row level security;

-- Créer une ligue (10 ligues créées max par joueur) : renvoie le code ; le créateur en est membre d'office
create or replace function create_league(p_player uuid, p_name text, p_with_model boolean default true) returns text
language plpgsql security definer set search_path = public as $$
declare c text; abc text := 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; i int;
begin
  if not exists (select 1 from contest_players where player_id = p_player) then raise exception 'pas_de_pseudo'; end if;
  p_name := btrim(p_name);
  if char_length(p_name) not between 3 and 30 then raise exception 'nom_invalide'; end if;
  if (select count(*) from contest_leagues where owner = p_player) >= 10 then raise exception 'trop_de_ligues'; end if;
  loop
    c := '';
    for i in 1..6 loop c := c || substr(abc, 1 + floor(random() * length(abc))::int, 1); end loop;
    exit when not exists (select 1 from contest_leagues where code = c);
  end loop;
  insert into contest_leagues(code, name, owner, with_model) values (c, p_name, p_player, coalesce(p_with_model, true));
  insert into contest_league_members(code, player_id) values (c, p_player);
  return c;
end $$;

-- Rejoindre une ligue avec son code (200 membres max par ligue, 20 ligues max par joueur)
create or replace function join_league(p_player uuid, p_code text) returns text
language plpgsql security definer set search_path = public as $$
declare n text;
begin
  if not exists (select 1 from contest_players where player_id = p_player) then raise exception 'pas_de_pseudo'; end if;
  p_code := upper(btrim(p_code));
  select name into n from contest_leagues where code = p_code;
  if n is null then raise exception 'code_inconnu'; end if;
  if exists (select 1 from contest_league_members where code = p_code and player_id = p_player) then return n; end if;
  if (select count(*) from contest_league_members where code = p_code) >= 200 then raise exception 'ligue_pleine'; end if;
  if (select count(*) from contest_league_members where player_id = p_player) >= 20 then raise exception 'trop_de_ligues'; end if;
  insert into contest_league_members(code, player_id) values (p_code, p_player);
  return n;
end $$;

-- Quitter une ligue (si le créateur part, la ligue est supprimée pour tout le monde)
create or replace function leave_league(p_player uuid, p_code text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if exists (select 1 from contest_leagues where code = upper(p_code) and owner = p_player) then
    delete from contest_leagues where code = upper(p_code);
  else
    delete from contest_league_members where code = upper(p_code) and player_id = p_player;
  end if;
end $$;

-- Mes ligues
create or replace function my_leagues(p_player uuid)
returns table(code text, name text, members bigint, is_owner boolean, with_model boolean)
language sql stable security definer set search_path = public as $$
  select l.code, l.name, (select count(*) from contest_league_members x where x.code = l.code), l.owner = p_player, l.with_model
  from contest_leagues l join contest_league_members m on m.code = l.code and m.player_id = p_player
  order by l.created_at
$$;

-- Infos publiques d'une ligue à partir de son code (pour la page « rejoindre » d'un lien partagé)
create or replace function league_info(p_code text)
returns table(code text, name text, members bigint, owner_pseudo text)
language sql stable security definer set search_path = public as $$
  select l.code, l.name, (select count(*) from contest_league_members x where x.code = l.code), p.pseudo
  from contest_leagues l join contest_players p on p.player_id = l.owner
  where l.code = upper(btrim(p_code))
$$;

-- Classement d'une ligue : mêmes points que le classement général, sur tous les matchs terminés
-- (les membres qui n'ont encore rien de terminé apparaissent avec 0) ; Seeded en plus si la ligue le veut
create or replace function league_board(p_code text, p_circuit text default null)
returns table(pseudo text, n bigint, total real, is_model boolean)
language sql stable security definer set search_path = public as $$
  select pl.pseudo,
         count(m.id),
         coalesce(sum(contest_points(p.pa, m.winner, m.seeded_pa)), 0)::real,
         false
  from contest_league_members lm
  join contest_players pl on pl.player_id = lm.player_id
  left join contest_picks p on p.player_id = lm.player_id
  left join contest_matches m on m.id = p.match_id and m.winner is not null and not m.void and (p_circuit is null or m.circuit = p_circuit)
  where lm.code = upper(btrim(p_code))
  group by pl.pseudo
  union all
  select 'Seeded', count(*), coalesce(sum(contest_points(case when m.seeded_pa >= 0.5 then 1 else 0 end, m.winner, m.seeded_pa)), 0)::real, true
  from contest_matches m
  where exists (select 1 from contest_leagues l where l.code = upper(btrim(p_code)) and l.with_model)
    and m.winner is not null and not m.void and m.seeded_pa is not null and (p_circuit is null or m.circuit = p_circuit)
  having exists (select 1 from contest_leagues l where l.code = upper(btrim(p_code)) and l.with_model)
  order by 3 desc, 1
$$;

revoke all on function create_league(uuid, text, boolean), join_league(uuid, text), leave_league(uuid, text), my_leagues(uuid), league_info(text), league_board(text, text) from public;
grant execute on function create_league(uuid, text, boolean), join_league(uuid, text), leave_league(uuid, text), my_leagues(uuid), league_info(text), league_board(text, text) to anon, authenticated;
