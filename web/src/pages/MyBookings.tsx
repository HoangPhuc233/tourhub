import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { api } from "../api";
import { BOOKING_STATUS, formatDate, formatVnd } from "../format";
import type { Booking } from "../types";

export default function MyBookings() {
  const location = useLocation();
  const created = (location.state as { created?: string } | null)?.created;
  const [bookings, setBookings] = useState<Booking[] | null>(null);
  const [error, setError] = useState("");

  const load = () =>
    api<Booking[]>("/bookings")
      .then(setBookings)
      .catch((e: Error) => setError(e.message));

  useEffect(() => {
    load();
  }, []);

  const cancel = async (b: Booking) => {
    if (!confirm(`Huỷ đơn ${b.code}? Chỗ sẽ được trả lại cho người khác.`)) return;
    try {
      await api<Booking>(`/bookings/${b.id}/cancel`, { method: "POST" });
      await load();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <>
      <h1>Đơn của tôi</h1>
      {created && <p className="success">Đặt tour thành công! Mã đơn của bạn: {created}</p>}
      {error && <p className="error">{error}</p>}
      {!bookings ? (
        <p className="muted">Đang tải...</p>
      ) : bookings.length === 0 ? (
        <p className="muted">Bạn chưa có đơn nào.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Mã đơn</th>
              <th>Ngày đặt</th>
              <th>Số khách</th>
              <th>Tổng tiền</th>
              <th>Trạng thái</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {bookings.map((b) => (
              <tr key={b.id}>
                <td>
                  <strong>{b.code}</strong>
                </td>
                <td>{formatDate(b.created_at)}</td>
                <td>{b.travelers}</td>
                <td>
                  {formatVnd(b.total_vnd)}
                  {b.discount_vnd > 0 && <div className="muted">đã giảm {formatVnd(b.discount_vnd)}</div>}
                </td>
                <td>
                  <span className={`badge ${b.status}`}>{BOOKING_STATUS[b.status]}</span>
                </td>
                <td>
                  {b.status !== "cancelled" && (
                    <button className="link danger" onClick={() => cancel(b)}>
                      Huỷ đơn
                    </button>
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
