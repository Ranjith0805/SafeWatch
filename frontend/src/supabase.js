// Supabase = login + alarm history. The publishable key is meant to live in the browser;
// Row Level Security in the database makes sure each user only sees their own rows.
import { createClient } from '@supabase/supabase-js'

const URL = import.meta.env.VITE_SUPABASE_URL || 'https://jixojuvzogayqvhllrir.supabase.co'
const KEY = import.meta.env.VITE_SUPABASE_KEY || 'sb_publishable_wpX9QNd_--5zOlQwQr5YhA_83P3nANR'

export const supabase = createClient(URL, KEY)

export async function saveResult(result, fileName, source = 'upload') {
  const { data } = await supabase.auth.getSession()
  if (!data.session) return false
  const { error } = await supabase.from('incidents').insert({
    file_name: fileName,
    source,
    verdict: result.verdict,
    peak_visual: result.peak_visual,
    first_alarm: result.first_alarm,
    duration: result.duration,
    processing_sec: result.processing_sec,
    incidents: result.incidents,
  })
  if (error) throw error
  return true
}

export async function listResults() {
  const { data, error } = await supabase.from('incidents')
    .select('id, created_at, file_name, source, verdict, peak_visual, first_alarm, duration')
    .order('created_at', { ascending: false }).limit(100)
  if (error) throw error
  return data
}

export async function deleteResult(id) {
  const { error } = await supabase.from('incidents').delete().eq('id', id)
  if (error) throw error
}
