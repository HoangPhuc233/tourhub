import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { formatVnd } from "../format";
import type { TourSummary } from "../types";

export default function TourList() {
  const [tours, setTours] = useState<TourSummary[] | null>(null);
  const [province, setProvince] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api<TourSummary[]>("/tours")
      .then(setTours)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!tours) return <p className="muted">Đang tải tour...</p>;

  const provinces = [...new Set(tours.map((t) => t.province))].sort();
  const shown = province ? tours.filter((t) => t.province === province) : tours;

  return (
    <>
      <div className="row between">
        <h1>Khám phá tour</h1>
        <select value={province} onChange={(e) => setProvince(e.target.value)}>
          <option value="">Tất cả tỉnh</option>
          {provinces.map((p) => (
            <option key={p}>{p}</option>
          ))}
        </select>
      </div>
      {shown.length === 0 && <p className="muted">Chưa có tour nào.</p>}
      <div className="grid">
        {shown.map((t) => (
          <Link key={t.id} to={`/tours/${t.slug}`} className="card tour-card">
            <div className="cover">{t.province}</div>
            <div className="card-body">
              <h3>{t.title}</h3>
              <p className="muted">{t.summary}</p>
              <div className="row between">
                <span>{t.duration_days} ngày</span>
                <strong>từ {formatVnd(t.base_price_vnd)}</strong>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </>
  );
}
