create table firing (id integer primary key, kind text check (kind in ('bisque', 'glaze')), cone text, loads_at text, shelves integer default 6);
create table claim (member_id integer, firing_id integer references firing (id), half_shelves integer check (half_shelves > 0));
