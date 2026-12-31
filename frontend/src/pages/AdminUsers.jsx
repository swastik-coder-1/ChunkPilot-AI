import { useEffect, useState } from "react";
import API from "../services/api";
import "./AdminUsers.css";

function AdminUsers() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updating, setUpdating] = useState(null);

  useEffect(() => {
    let cancelled = false;

    async function fetchUsers() {
      try {
        const response = await API.get("/admin/users");

        if (!cancelled) {
          setUsers(response.data.users);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            typeof err.response?.data?.detail === "string"
              ? err.response.data.detail
              : "Failed to load users."
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    fetchUsers();

    return () => {
      cancelled = true;
    };
  }, []);

  async function updateUserStatus(user) {
    const newStatus = !user.is_active;

    const confirmed = window.confirm(
      `${newStatus ? "Activate" : "Deactivate"} ${user.email}?`
    );

    if (!confirmed) return;

    setUpdating(user.id);
    setError("");

    try {
      const response = await API.patch(
        `/admin/users/${user.id}/status`,
        {
          is_active: newStatus,
        }
      );

      setUsers((previousUsers) =>
        previousUsers.map((item) =>
          item.id === user.id
            ? {
                ...item,
                is_active: response.data.is_active,
              }
            : item
        )
      );
    } catch (err) {
      setError(
        typeof err.response?.data?.detail === "string"
          ? err.response.data.detail
          : "Failed to update user status."
      );
    } finally {
      setUpdating(null);
    }
  }

  const activeUsers = users.filter(
    (user) => user.is_active
  ).length;

  const inactiveUsers = users.length - activeUsers;

  if (loading) {
    return <p>Loading users...</p>;
  }

  return (
    <div className="admin-page">
      <h1>User Management</h1>

      <p className="admin-subtitle">
        Manage registered ChunkPilot AI accounts.
      </p>

      {error && (
        <div className="admin-error" role="alert">
          {error}
        </div>
      )}

      <div className="admin-stats">
        <div className="admin-stat">
          <p>Total Users</p>
          <h2>{users.length}</h2>
        </div>

        <div className="admin-stat">
          <p>Active Users</p>
          <h2>{activeUsers}</h2>
        </div>

        <div className="admin-stat">
          <p>Inactive Users</p>
          <h2>{inactiveUsers}</h2>
        </div>
      </div>

      <div className="admin-table-container">
        <table className="admin-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Email</th>
              <th>Role</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>

          <tbody>
            {users.map((user) => (
              <tr key={user.id}>
                <td>{user.id}</td>

                <td>{user.email}</td>

                <td>
                  <span className="admin-role">
                    {user.role}
                  </span>
                </td>

                <td>
                  <span
                    className={
                      user.is_active
                        ? "admin-status active"
                        : "admin-status inactive"
                    }
                  >
                    {user.is_active
                      ? "Active"
                      : "Inactive"}
                  </span>
                </td>

                <td>
                  {user.role !== "member" ? (
                    <span className="admin-protected">
                      Protected
                    </span>
                  ) : (
                    <button
                      className={
                        user.is_active
                          ? "admin-btn deactivate"
                          : "admin-btn activate"
                      }
                      disabled={updating !== null}
                      onClick={() =>
                        updateUserStatus(user)
                      }
                    >
                      {updating === user.id
                        ? "Updating..."
                        : user.is_active
                        ? "Deactivate"
                        : "Activate"}
                    </button>
                  )}
                </td>
              </tr>
            ))}

            {users.length === 0 && (
              <tr>
                <td colSpan={5}>
                  No users available.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default AdminUsers;