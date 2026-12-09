export interface User {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  role: "customer" | "guide" | "admin";
}

export interface TourSummary {
  id: number;
  slug: string;
  title: string;
  summary: string;
  province: string;
  duration_days: number;
  base_price_vnd: number;
  cover_image: string | null;
}

export interface Departure {
  id: number;
  start_date: string;
  price_vnd: number;
  capacity: number;
  seats_left: number;
  status: string;
}

export interface TourDetail extends TourSummary {
  description: string;
  images: string[];
  itinerary: { day_number: number; title: string; description: string }[];
  departures: Departure[];
}

export interface Quote {
  subtotal_vnd: number;
  discount_vnd: number;
  total_vnd: number;
  promo_code: string | null;
  promo_status: "none" | "applied" | "skipped";
  campaign_name: string | null;
  message: string | null;
}

export interface Booking {
  id: number;
  code: string;
  departure_id: number;
  travelers: number;
  subtotal_vnd: number;
  discount_vnd: number;
  total_vnd: number;
  promo_code: string | null;
  promo_status: string;
  status: "pending" | "confirmed" | "cancelled";
  contact_name: string;
  contact_phone: string;
  note: string;
  created_at: string;
  travelers_list: { full_name: string }[];
}
