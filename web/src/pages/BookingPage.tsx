import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { formatDate, formatVnd } from "../format";
import type { Booking, Quote, TourDetail } from "../types";

export default function BookingPage() {
  const { slug, departureId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [tour, setTour] = useState<TourDetail | null>(null);
  const [names, setNames] = useState<string[]>([user?.full_name ?? ""]);
  const [contactName, setContactName] = useState(user?.full_name ?? "");
  const [contactPhone, setContactPhone] = useState(user?.phone ?? "");
  const [note, setNote] = useState("");
  const [promoCode, setPromoCode] = useState("");
  const [quote, setQuote] = useState<Quote | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  // Một key cho cả trang: bấm "Xác nhận" nhiều lần vẫn chỉ tạo một đơn.
  const idempotencyKey = useMemo(() => crypto.randomUUID(), []);

  useEffect(() => {
    api<TourDetail>(`/tours/${slug}`)
      .then(setTour)
      .catch((e: Error) => setError(e.message));
  }, [slug]);

  const departure = tour?.departures.find((d) => d.id === Number(departureId));
  const promo = promoCode.trim() || null;

  useEffect(() => {
    if (!departure) return;
    const timer = setTimeout(() => {
      api<Quote>("/bookings/quote", {
        method: "POST",
        body: { departure_id: departure.id, travelers: names.length, promo_code: promo },
      })
        .then((q) => {
          setQuote(q);
          setError("");
        })
        .catch((e: Error) => {
          setQuote(null);
          setError(e.message);
        });
    }, 400);
    return () => clearTimeout(timer);
  }, [departure, names.length, promo]);

  if (!tour) return <p className={error ? "error" : "muted"}>{error || "Đang tải..."}</p>;
  if (!departure) return <p className="error">Lịch khởi hành không còn nhận đặt.</p>;

  const setName = (i: number, value: string) => setNames(names.map((n, j) => (j === i ? value : n)));
  const canAdd = names.length < departure.seats_left;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const booking = await api<Booking>("/bookings", {
        method: "POST",
        headers: { "Idempotency-Key": idempotencyKey },
        body: {
          departure_id: departure.id,
          travelers: names.map((full_name) => ({ full_name })),
          contact_name: contactName,
          contact_phone: contactPhone,
          note,
          promo_code: promo,
        },
      });
      navigate("/my-bookings", { state: { created: booking.code } });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="booking" onSubmit={submit}>
      <Link to={`/tours/${tour.slug}`} className="muted">
        ← {tour.title}
      </Link>
      <h1>Đặt tour</h1>
      <p>
        <strong>{tour.title}</strong> · khởi hành {formatDate(departure.start_date)} · còn{" "}
        {departure.seats_left} chỗ
      </p>

      <section className="card">
        <h2>Hành khách ({names.length})</h2>
        {names.map((n, i) => (
          <div className="row" key={i}>
            <input
              value={n}
              placeholder={`Họ tên hành khách ${i + 1}`}
              onChange={(e) => setName(i, e.target.value)}
              required
            />
            {names.length > 1 && (
              <button type="button" className="link" onClick={() => setNames(names.filter((_, j) => j !== i))}>
                Bỏ
              </button>
            )}
          </div>
        ))}
        <button type="button" className="secondary" disabled={!canAdd} onClick={() => setNames([...names, ""])}>
          + Thêm hành khách
        </button>
      </section>

      <section className="card">
        <h2>Liên hệ</h2>
        <label>
          Người liên hệ
          <input value={contactName} onChange={(e) => setContactName(e.target.value)} required />
        </label>
        <label>
          Số điện thoại
          <input value={contactPhone} onChange={(e) => setContactPhone(e.target.value)} placeholder="0901234567" required />
        </label>
        <label>
          Ghi chú
          <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} />
        </label>
      </section>

      <section className="card">
        <h2>Thanh toán</h2>
        <label>
          Mã giảm giá
          <input value={promoCode} onChange={(e) => setPromoCode(e.target.value.toUpperCase())} placeholder="VD: SALE10" />
        </label>
        {quote && (
          <dl className="price">
            <dt>Tạm tính</dt>
            <dd>{formatVnd(quote.subtotal_vnd)}</dd>
            {quote.discount_vnd > 0 && (
              <>
                <dt>Giảm giá ({quote.campaign_name ?? quote.promo_code})</dt>
                <dd>-{formatVnd(quote.discount_vnd)}</dd>
              </>
            )}
            <dt>Tổng cộng</dt>
            <dd className="total">{formatVnd(quote.total_vnd)}</dd>
          </dl>
        )}
        {quote?.message && (
          <p className={quote.promo_status === "applied" ? "success" : "warn"}>{quote.message}</p>
        )}
      </section>

      {error && <p className="error">{error}</p>}
      <button disabled={busy || !quote}>{busy ? "Đang đặt..." : "Xác nhận đặt tour"}</button>
    </form>
  );
}
