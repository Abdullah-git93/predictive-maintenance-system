import { BrowserRouter, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import MachineDetailPage from "./pages/MachineDetailPage";
import AlertsPage from "./pages/AlertsPage";
import AdminPage from "./pages/AdminPage";
import { LiveDataProvider } from "./context/LiveDataContext";
import { EquipmentMetaProvider } from "./context/EquipmentMetaContext";

export default function App() {
  return (
    <LiveDataProvider>
      <EquipmentMetaProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<Dashboard />} />
              <Route path="machines/:id" element={<MachineDetailPage />} />
              <Route path="alerts" element={<AlertsPage />} />
              <Route path="admin" element={<AdminPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </EquipmentMetaProvider>
    </LiveDataProvider>
  );
}
