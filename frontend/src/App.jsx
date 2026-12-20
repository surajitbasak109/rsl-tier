import { BrowserRouter, Route, Routes } from "react-router-dom";
import { useChampionData } from "./hooks/useChampionData.js";
import { SiteLayout } from "./components/SiteLayout.jsx";
import { ChampionListPage } from "./pages/ChampionListPage.jsx";
import { ChampionPage } from "./pages/ChampionPage.jsx";
import { NotFoundPage } from "./pages/NotFoundPage.jsx";

function RoutedApp() {
  const { champions, loading, error } = useChampionData();
  return <SiteLayout>
    {loading ? <div className="page-message" role="status">Loading champion archive…</div> : error ? (
      <div className="page-message error-message" role="alert">Champion data could not be loaded: {error}</div>
    ) : <Routes>
      <Route path="/" element={<ChampionListPage champions={champions} />} />
      <Route path="/champions/:slug" element={<ChampionPage champions={champions} />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>}
  </SiteLayout>;
}

export default function App() {
  return <BrowserRouter><RoutedApp /></BrowserRouter>;
}
