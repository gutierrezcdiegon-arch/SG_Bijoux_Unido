// src/modulos/Inventario&Carrito/InventarioAdminView.jsx
import { useEffect, useState } from "react";
import { invCarritoService } from "../../services/invCarritoService";
import "./InventarioCarrito.css";

export default function InventarioAdminView() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    invCarritoService
      .consultarInventario()
      .then((data) => {
        setItems(Array.isArray(data) ? data : [data]);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="page-container inv-carrito-page">
      <h1 className="cart-main-title">Control de Inventario</h1>

      {error && <div className="cart-alert-error">{error}</div>}

      <div className="card">
        {loading ? (
          <p>Cargando existencias...</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Código</th>
                <th>Accesorio</th>
                <th>Stock Total</th>
                <th>Reservado</th>
                <th>Disponible</th>
                <th>Estado</th>
              </tr>
            </thead>
            <tbody>
              {items.map((prod) => (
                <tr key={prod.id_producto}>
                  <td>{prod.codigo}</td>
                  <td>{prod.nombre}</td>
                  <td>{prod.stock_actual}</td>
                  <td>{prod.stock_reservado}</td>
                  <td>
                    <strong>{prod.stock_disponible}</strong>
                  </td>
                  <td>{prod.disponible ? "Disponible" : "Sin stock / Inactivo"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}