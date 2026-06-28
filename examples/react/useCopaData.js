/**
 * Hook reutilizable para consumir los JSON de /web_data.
 * Sin dependencias externas (fetch nativo). Cachea por URL.
 *
 *   const { data, loading, error } = useCopaData("kpis_global.json");
 */
import { useState, useEffect } from "react";

// Cambia la base según dónde sirvas los JSON (CDN, /public, Supabase Storage…)
const BASE_URL = import.meta.env?.VITE_COPA_DATA_URL || "/web_data";
const cache = new Map();

export function useCopaData(file) {
  const [data, setData] = useState(() => cache.get(file) ?? null);
  const [loading, setLoading] = useState(!cache.has(file));
  const [error, setError] = useState(null);

  useEffect(() => {
    if (cache.has(file)) {
      setData(cache.get(file));
      setLoading(false);
      return;
    }
    let alive = true;
    setLoading(true);
    fetch(`${BASE_URL}/${file}`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status} al cargar ${file}`);
        return r.json();
      })
      .then((json) => {
        cache.set(file, json);
        if (alive) { setData(json); setError(null); }
      })
      .catch((e) => alive && setError(e))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, [file]);

  return { data, loading, error };
}
