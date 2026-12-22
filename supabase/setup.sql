-- E-paper cards: storage for card pictures. Run once in the Supabase SQL editor.
--
-- The web page uploads each card (a 120000-byte e-paper frame) to the "cards"
-- bucket as <pairing code>/<random name>.bin, then tells the loader the link
-- through ntfy.sh. The bucket is public-read so the loader can download without a
-- key; file names are random, so a link can't be guessed. Stimulus pictures only:
-- never photos of learners, their families or homes.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('cards', 'cards', true, 120000, array['application/octet-stream'])
on conflict (id) do update
  set public = excluded.public,
      file_size_limit = excluded.file_size_limit,
      allowed_mime_types = excluded.allowed_mime_types;

-- Anyone with the page may add a card file, but only with the expected name shape.
-- No one can list, overwrite or delete files through the public key.
drop policy if exists "cards: anyone can upload a card" on storage.objects;
create policy "cards: anyone can upload a card"
  on storage.objects for insert
  to anon, authenticated
  with check (
    bucket_id = 'cards'
    and name ~ '^[a-z0-9]{8}/[a-z0-9-]{8,40}\.bin$'
  );
