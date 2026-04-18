"use client";

import { useEffect, useState } from "react";
import { api, Member } from "@/lib/api";
import ".././globals.css";

export default function MembersPage() {
  const [members, setMembers] = useState<Member[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", phone: "" });

  const loadMembers = async () => {
    try {
      setError("");
      const data = await api.listMembers(search);
      setMembers(data);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => { loadMembers(); }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadMembers();
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setError("");
      await api.createMember(form);
      setForm({ name: "", email: "", phone: "" });
      setShowForm(false);
      loadMembers();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
        <h1 style={{ fontSize: "24px", margin: 0 }}>Members</h1>
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "+ Add Member"}
        </button>
      </div>

      {error && <div className="error-msg">{error}</div>}

      {showForm && (
        <form onSubmit={handleCreate} style={{
          background: "#fff", padding: "16px", borderRadius: "8px",
          marginBottom: "16px", boxShadow: "0 1px 3px rgba(0,0,0,0.1)",
          display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "12px",
        }}>
          <input
            placeholder="Name *"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            required
          />
          <input
            placeholder="Email *"
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            required
          />
          <input
            placeholder="Phone"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
          <button type="submit" className="btn-primary">Create Member</button>
        </form>
      )}

      <form onSubmit={handleSearch} style={{ marginBottom: "16px", display: "flex", gap: "8px" }}>
        <input
          placeholder="Search by name or email..."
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
            <th>Name</th>
            <th>Email</th>
            <th>Phone</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {members.map((m) => (
            <tr key={m.id}>
              <td>{m.id}</td>
              <td>{m.name}</td>
              <td>{m.email}</td>
              <td>{m.phone || "—"}</td>
              <td>
                <span className={`badge ${m.is_active ? "badge-returned" : "badge-overdue"}`}>
                  {m.is_active ? "Active" : "Inactive"}
                </span>
              </td>
            </tr>
          ))}
          {members.length === 0 && (
            <tr><td colSpan={5} style={{ textAlign: "center", color: "#94a3b8" }}>No members found</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
