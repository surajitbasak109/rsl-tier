import { useEffect, useState } from "react";

export function useChampionData() {
  const [champions, setChampions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch("/data/champions.json", { signal: controller.signal });
        if (!response.ok) throw new Error(`Champion index request failed (${response.status})`);
        const entries = await response.json();
        if (!Array.isArray(entries)) throw new Error("Champion index must be a JSON array");
        const records = await Promise.all(entries.map(async (entry) => {
          const filePath = String(entry.file || "").split("/").map(encodeURIComponent).join("/");
          const result = await fetch(`/data/${filePath}`, { signal: controller.signal });
          if (!result.ok) throw new Error(`Could not load ${entry.file} (${result.status})`);
          return result.json();
        }));
        setChampions(records);
      } catch (loadError) {
        if (loadError.name !== "AbortError") setError(loadError.message);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    load();
    return () => controller.abort();
  }, []);

  return { champions, loading, error };
}
