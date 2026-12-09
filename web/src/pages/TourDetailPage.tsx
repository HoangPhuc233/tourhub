import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { formatDate, formatVnd } from "../format";
import type { TourDetail } from "../types";

export default function TourDetailPage() {
  const { slug } = useParams();
  const [tour, setTour] = useState<TourDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<TourDetail>(`/tours/${slug}`)
      .then(setTour)
      .catch((e: Error) => setError(e.message));
  }, [slug]);

  if (error) return <p className="error">{error}</p>;
  if (!tour) return <p className="muted">Đang tải...</p>;

  return (
    <>
      <Link to="/" className="muted">
        ← Tất cả tour
      </Link>
      <div className="cover big">{tour.province}</div>
      <h1>{tour.title}</h1>
      <p className="muted">
        {tour.province} · {tour.duration_days} ngày
      </p>
      <p>{tour.description || tour.summary}</p>

      <h2>Lịch trình</h2>
      <ol className="itinerary">
        {tour.itinerary.map((d) => (
          <li key={d.day_number}>
            <strong>Ngày {d.day_number}:</strong> {d.title}
            {d.description && <p className="muted">{d.description}</p>}
          </li>
        ))}
      </ol>

      <h2>Ngày khởi hành</h2>
      {tour.departures.length === 0 ? (
        <p className="muted">Chưa có lịch khởi hành sắp tới.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Ngày đi</th>
              <th>Giá / người</th>
              <th>Còn chỗ</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {tour.departures.map((d) => (
              <tr key={d.id}>
                <td>{formatDate(d.start_date)}</td>
                <td>{formatVnd(d.price_vnd)}</td>
                <td>
                  {d.seats_left} / {d.capacity}
                </td>
                <td>
                  {d.seats_left > 0 ? (
                    <Link className="button" to={`/tours/${tour.slug}/book/${d.id}`}>
                      Đặt tour
                    </Link>
                  ) : (
                    <span className="muted">Hết chỗ</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
