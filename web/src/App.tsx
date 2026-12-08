import { useEffect, useState } from "react";

export default function App() {
  const [apiStatus, setApiStatus] = useState("đang kiểm tra...");

  useEffect(() => {
    fetch("/api/health")
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((data: { status: string }) => setApiStatus(data.status))
      .catch(() => setApiStatus("không kết nối được"));
  }, []);

  return (
    <main style={{ fontFamily: "system-ui", padding: 32 }}>
      <h1>TourHub</h1>
      <p>Travel Tour v2 — đang xây dựng.</p>
      <p>Trạng thái API: {apiStatus}</p>
    </main>
  );
}
