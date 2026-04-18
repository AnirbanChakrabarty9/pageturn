"use client";

import { useEffect, useState } from "react";
import { api, Book } from "@/lib/api";
import "./globals.css";

export default function BooksPage() {
  const [books, setBooks] = useState<Book[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    title: "", author: "", isbn: "", publisher: "", total_copies: 1,
  });

  const loadBooks = async () => {
    try {
      setError("");
      const data = await api.listBooks(search);
      setBooks(data);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => { loadBooks(); }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadBooks();
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setError("");
      await api.createBook({
        ...form,
        total_copies: Number(form.total_copies) || 1,
      });
      setForm({ title: "", author: "", isbn: "", publisher: "", total_copies: 1 });
      setShowForm(false);
      loadBooks();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
        <h1 style={{ fontSize: "24px", margin: 0 }}>Books</h1>
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "+ Add Book"}
        </button>
      </div>

      {error && <div className="error-msg">{error}</div>}

      {showForm && (
        <form onSubmit={handleCreate} style={{
          background: "#fff", padding: "16px", borderRadius: "8px",
          marginBottom: "16px", boxShadow: "0 1px 3px rgba(0,0,0,0.1)",
          display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px",
        }}>
          <input
            placeholder="Title *"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
          />
          <input
            placeholder="Author *"
            value={form.author}
            onChange={(e) => setForm({ ...form, author: e.target.value })}
            required
          />
          <input
            placeholder="ISBN"
            value={form.isbn}
            onChange={(e) => setForm({ ...form, isbn: e.target.value })}
          />
          <input
            placeholder="Publisher"
            value={form.publisher}
            onChange={(e) => setForm({ ...form, publisher: e.target.value })}
          />
          <input
            type="number" min="1" placeholder="Copies"
            value={form.total_copies}
            onChange={(e) => setForm({ ...form, total_copies: Number(e.target.value) })}
          />
          <button type="submit" className="btn-primary">Create Book</button>
        </form>
      )}

      <form onSubmit={handleSearch} style={{ marginBottom: "16px", display: "flex", gap: "8px" }}>
        <input
          placeholder="Search by title or author..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ flex: 1 }}
        />
        <button type="submit" className="btn-secondary">Search</button>
      </form>

      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Title</th>
            <th>Author</th>
            <th>ISBN</th>
            <th>Available</th>
          </tr>
        </thead>
        <tbody>
          {books.map((book) => (
            <tr key={book.id}>
              <td>{book.id}</td>
              <td>{book.title}</td>
              <td>{book.author}</td>
              <td>{book.isbn || "—"}</td>
              <td>{book.available_copies} / {book.total_copies}</td>
            </tr>
          ))}
          {books.length === 0 && (
            <tr><td colSpan={5} style={{ textAlign: "center", color: "#94a3b8" }}>No books found</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
