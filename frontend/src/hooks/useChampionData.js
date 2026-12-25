import { useEffect, useState } from "react";

let championSummaryPromise;

function loadChampionSummaries() {
  if (!championSummaryPromise) {
    championSummaryPromise = fetch("/data/characters.json")
      .then((response) => {
        if (!response.ok) throw new Error(`Champion summary request failed (${response.status})`);
        return response.json();
      })
      .then((summaries) => {
        if (!Array.isArray(summaries)) throw new Error("Champion summary must be a JSON array");
        return summaries;
      })
      .catch((error) => {
        championSummaryPromise = undefined;
        throw error;
      });
  }
  return championSummaryPromise;
}

export function useChampionData() {
  const [champions, setChampions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    loadChampionSummaries()
      .then((summaries) => {
        if (active) setChampions(summaries);
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  return { champions, loading, error };
}
