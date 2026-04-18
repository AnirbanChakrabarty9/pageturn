// Browser calls go directly to the backend via exposed port.
const API_BASE = "http://localhost:8000";

export interface Book {
  id: number;
  title: string;
  author: string;
  isbn: string | null;
  publisher: string | null;
  total_copies: number;
  available_copies: number;
  created_at: string;
  updated_at: string;
}

export interface Member {
  id: number;
  name: string;
  email: string;
  phone: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Borrowing {
  id: number;
  book_id: number;
  member_id: number;
  status: string;
  borrowed_at: string;
  due_date: string;
  returned_at: string | null;
  book?: Book;
  member?: Member;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    // FastAPI returns detail as string or array of validation error objects
    let message = `Request failed: ${res.status}`;
    if (typeof body.detail === "string") {
      message = body.detail;
    } else if (Array.isArray(body.detail)) {
      message = body.detail.map((e: any) => e.msg || JSON.stringify(e)).join("; ");
    }
    throw new Error(message);
  }

  return res.json();
}

// Books
export const api = {
  listBooks: (search = "") =>
    request<Book[]>(`/api/books?page_size=50&search=${encodeURIComponent(search)}`),

  getBook: (id: number) => request<Book>(`/api/books/${id}`),

  createBook: (data: { title: string; author: string; isbn?: string; publisher?: string; total_copies?: number }) =>
    request<Book>("/api/books", { method: "POST", body: JSON.stringify(data) }),

  updateBook: (id: number, data: Partial<Book>) =>
    request<Book>(`/api/books/${id}`, { method: "PUT", body: JSON.stringify(data) }),

  // Members
  listMembers: (search = "") =>
    request<Member[]>(`/api/members?page_size=50&search=${encodeURIComponent(search)}`),

  getMember: (id: number) => request<Member>(`/api/members/${id}`),

  createMember: (data: { name: string; email: string; phone?: string }) =>
    request<Member>("/api/members", { method: "POST", body: JSON.stringify(data) }),

  updateMember: (id: number, data: Partial<Member>) =>
    request<Member>(`/api/members/${id}`, { method: "PUT", body: JSON.stringify(data) }),

  // Borrowings
  listBorrowings: (filters?: { member_id?: number; book_id?: number; status?: string }) => {
    const params = new URLSearchParams({ page_size: "50" });
    if (filters?.member_id) params.set("member_id", String(filters.member_id));
    if (filters?.book_id) params.set("book_id", String(filters.book_id));
    if (filters?.status) params.set("status", String(filters.status));
    return request<Borrowing[]>(`/api/borrowings?${params}`);
  },

  borrowBook: (book_id: number, member_id: number) =>
    request<Borrowing>("/api/borrowings", {
      method: "POST",
      body: JSON.stringify({ book_id, member_id }),
    }),

  returnBook: (borrowing_id: number) =>
    request<Borrowing>("/api/borrowings/return", {
      method: "POST",
      body: JSON.stringify({ borrowing_id }),
    }),
};
