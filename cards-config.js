// Where the e-paper cards page stores card pictures. Fill these in from your
// Supabase project: Project Settings > API (Data API) > Project URL and the
// "anon public" key. The anon key is meant to be public; it only allows what the
// policies in supabase/setup.sql allow (uploading card files to the "cards" bucket).
window.STIMKIT_STORAGE = {
  url: '',      // e.g. 'https://abcdefghijkl.supabase.co'
  anonKey: '',  // starts with 'eyJ' (or 'sb_publishable_')
};
