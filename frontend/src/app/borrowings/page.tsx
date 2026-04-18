"use client";

import { useEffect, useState } from "react";
import { api, Borrowing, Book, Member } from "@/lib/api";
import ".././globals.css";

function StatusBadge({ status }: { status: string }) {
  const cls = status === "RETURNED" ? "badge-returned"
    : status === "OVERDUE" ? "badge-overdue"
    : "badge-borrowed";
  return <span className={`badge ${cls}`}>{status}</span>;
}

export default function BorrowingsPage() {
  const [borrowings, setBorrowings] = useState<Borrowing[]>([]);
  const [books, setBooks] = useState<Book[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [statusFilter, setStatusFilter] = useState("");
  const [form, setForm] = useState({ book_id: 0, member_id: 0 });

  const loadBorrowings = async () => {
    try {
      setError("");
      const data = await api.listBorrowings(
        statusFilter ? { status: statusFilter } : undefined
      );
      setBorrowings(data);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const loadDropdowns = async () => {
    try {
      const [b, m] = await Promise.all([api.listBooks(), api.listMembers()]);
      setBooks(b);
      setMembers(m);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => { loadBorrowings(); loadDropdowns(); }, []);
  useEffect(() => { loadBorrowings(); }, [statusFilter]);

  const handleBorrow = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setError("");
      setSuccess("");
      await api.borrowBook(form.book_id, form.member_id);
      setForm({ book_id: 0, member_id: 0 });
      setShowForm(false);
      setSuccess("Book borrowed successfully.");
      loadBorrowings();
      loadDropdowns();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleReturn = async (borrowingId: number) => {
    try {
      setError("");
      setSuccess("");
      await api.returnBook(borrowingId);
      setSuccess("Book returned successfully.");
      loadBorrowings();
      loadDropdowns();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const formatDate = (d: string) => new Date(d).toLocaleDateString();

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
        <h1 style={{ fontSize: "24px", margin: 0 }}>Borrowings</h1>
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "+ Borrow Book"}
        </button>
      </div>

      {error && <div className="error-msg">{error}</div>}
      {success && (
        <div style={{
          color: "#166534", background: "#dcfce7", padding: "8px 12px",
          borderRadius: "6px", fontSize: "14px", marginBottom: "12px",
        }}>{success}</div>
      )}

      {showForm && (
        <form onSubmit={handleBorrow} style={{
          background: "#fff", padding: "16px", borderRadius: "8px",
          marginBottom: "16px", boxShadow: "0 1px 3px rgba(0,0,0,0.1)",
          display: "flex", gap: "12px", alignItems: "end",
        }}>
          <div style={{ flex: 1 }}>
            <label style={{ fontSize: "12px", color: "#64748b", display: "block", marginBottom: "4px" }}>Book</label>
            <select
              value={form.book_id}
              onChange={(e) => setForm({ ...form, book_id: Number(e.target.value) })}
              required
              style={{ width: "100%" }}
            >
              <option value={0}>Select a book...</option>
              {books.filter(b => b.available_copies > 0).map((b) => (
                <option key={b.id} value={b.id}>
                  {b.title} — {b.author} ({b.available_copies} available)
                </option>
              ))}
            </select>
          </div>
          <div style={{ flex: 1 }}>
            <label style={{ fontSize: "12px", color: "#64748b", display: "block", marginBottom: "4px" }}>Member</label>
            <select
              value={form.member_id}
              onChange={(e) => setForm({ ...form, member_id: Number(e.target.value) })}
              required
              style={{ width: "100%" }}
            >
              <option value={0}>Select a member...</option>
              {members.filter(m => m.is_active).map((m) => (
                <option key={m.id} value={m.id}>{m.name} ({m.email})</option>
              ))}
            </select>
          </div>
          <button type="submit" className="btn-primary">Borrow</button>
        </form>
      )}

      <div style={{ marginBottom: "16px", display: "flex", gap: "8px", alignItems: "center" }}>
        <span style={{ fontSize: "14px", color: "#64748b" }}>Filter:</span>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All</option>
          <option value="BORROWED">Borrowed</option>
          <option value="RETURNED">Returned</option>
          <option value="OVERDUE">Overdue</option>
        </select>
      </div>

      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Book</th>
            <th>Member</th>
            <th>Status</th>
            <th>Borrowed</th>
            <th>Due</th>
            <th>Returned</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {borrowings.map((b) => (
            <tr key={b.id}>
              <td>{b.id}</td>
              <td>{b.book?.title || `Book #${b.book_id}`}</td>
              <td>{b.member?.name || `Member #${b.member_id}`}</td>
              <td><StatusBadge status={b.status} /></td>
              <td>{formatDate(b.borrowed_at)}</td>
              <td>{formatDate(b.due_date)}</td>
              <td>{b.returned_at ? formatDate(b.returned_at) : "—"}</td>
              <td>
                {b.status !== "RETURNED" && (
                  <button className="btn-success" onClick={() => handleReturn(b.id)}>
                    Return
                  </button>
                )}
              </td>
            </tr>
          ))}
          {borrowings.length === 0 && (
            <tr><td colSpan={8} style={{ textAlign: "center", color: "#94a3b8" }}>No borrowings found</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
