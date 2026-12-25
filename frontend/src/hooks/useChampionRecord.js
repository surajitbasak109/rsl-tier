import { useEffect, useState } from "react";

const championRecordCache = new Map();

function loadChampionRecord(champion) {
  const file = champion.file || `characters/${champion.id}.json`;
  if (!championRecordCache.has(file)) {
    const request = fetch(`/data/${file.split("/").map(encodeURIComponent).join("/")}`)
      .then((response) => {
        if (!response.ok) throw new Error(`Champion request failed (${response.status})`);
        return response.json();
      })
      .catch((error) => {
        championRecordCache.delete(file);
        throw error;
      });
    championRecordCache.set(file, request);
  }
  return championRecordCache.get(file);
}

export function useChampionRecord(champion) {
  const [record, setRecord] = useState(null);
  const [loading, setLoading] = useState(Boolean(champion));
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setRecord(null);
    setError("");
    if (!champion) {
      setLoading(false);
      return () => { active = false; };
    }

    setLoading(true);
    loadChampionRecord(champion)
      .then((details) => {
        if (active) setRecord(details);
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [champion?.id, champion?.file]);

  return { record, loading, error };
}
