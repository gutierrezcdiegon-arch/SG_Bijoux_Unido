// src/modulos/Inventario&Carrito/EnvioCheckoutView.jsx
import { useEffect, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { invCarritoService } from "../../services/invCarritoService";
import "./InventarioCarrito.css";

export default function EnvioCheckoutView() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const pedidoState = location.state?.pedido || null;

  const [form, setForm] = useState({
    direccion: "",
    localidad: "",
    barrio: "",
    informacion_adicional: "",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!id) return;
    invCarritoService
      .consultarEnvioPedido(id)
      .then((envio) => {
        setForm({
          direccion: envio.direccion || "",
          localidad: envio.localidad || "",
          barrio: envio.barrio || "",
          informacion_adicional: envio.informacion_adicional || "",
        });
      })
      .catch(() => {
        // Si aún no existe envío registrado para el pedido, se deja vacío
      });
  }, [id]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      const envio = await invCarritoService.guardarEnvioPedido(id, form);
      navigate("/pagos", { state: { pedido: pedidoState, envio, idPedido: Number(id) } });
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="page-container inv-carrito-page">
      <h1 className="cart-main-title">Datos de Envío</h1>

      <div className="card shipping-card">
        {pedidoState && (
          <p className="shipping-order-meta">
            Pedido <strong>#{pedidoState.numero_pedido}</strong> — Total:{" "}
            <strong>${Number(pedidoState.total_cop).toLocaleString("es-CO")}</strong>
          </p>
        )}

        {error && <div className="cart-alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="direccion">Dirección de entrega *</label>
            <input
              id="direccion"
              type="text"
              className="form-control"
              required
              placeholder="Ej: Cra 15 # 82-40 Apto 301"
              value={form.direccion}
              onChange={(e) => setForm({ ...form, direccion: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label htmlFor="localidad">Localidad *</label>
            <input
              id="localidad"
              type="text"
              className="form-control"
              required
              placeholder="Ej: Chapinero"
              value={form.localidad}
              onChange={(e) => setForm({ ...form, localidad: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label htmlFor="barrio">Barrio *</label>
            <input
              id="barrio"
              type="text"
              className="form-control"
              required
              placeholder="Ej: El Chicó"
              value={form.barrio}
              onChange={(e) => setForm({ ...form, barrio: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label htmlFor="info_adicional">Información adicional</label>
            <textarea
              id="info_adicional"
              rows={3}
              className="form-control"
              placeholder="Portería, conjunto, indicaciones para el mensajero..."
              value={form.informacion_adicional}
              onChange={(e) =>
                setForm({ ...form, informacion_adicional: e.target.value })
              }
            />
          </div>

          <button type="submit" className="btn-primary w-100" disabled={saving}>
            {saving ? "Guardando envío..." : "Confirmar Envío e Ir al Pago"}
          </button>
        </form>
      </div>
    </div>
  );
}