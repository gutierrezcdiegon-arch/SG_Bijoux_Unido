// src/modulos/Inventario&Carrito/CarritoView.jsx
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useCart } from "../../context/CartContext";
import "./InventarioCarrito.css";

const formatCOP = (value) =>
  new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(Number(value || 0));

export default function CarritoView() {
  const navigate = useNavigate();
  const {
    cart,
    loading,
    error,
    actualizarItem,
    eliminarItem,
    confirmarPedido,
  } = useCart();

  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState("");
  const [confirmando, setConfirmando] = useState(false);

  const handleToggleSelect = async (item) => {
    setActionError("");
    setBusyId(item.id_item);
    try {
      await actualizarItem(item.id_item, { seleccionado: !item.seleccionado });
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleChangeCantidad = async (item, nuevaCantidad) => {
    if (nuevaCantidad < 1) return;
    setActionError("");
    setBusyId(item.id_item);
    try {
      await actualizarItem(item.id_item, { cantidad: nuevaCantidad });
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleDelete = async (idItem) => {
    setActionError("");
    setBusyId(idItem);
    try {
      await eliminarItem(idItem);
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleContinuarCompra = async () => {
    setActionError("");
    setConfirmando(true);
    try {
      const pedido = await confirmarPedido();
      navigate(`/envio/${pedido.id_pedido}`, { state: { pedido } });
    } catch (err) {
      setActionError(err.message);
    } finally {
      setConfirmando(false);
    }
  };

  if (loading && cart.items.length === 0) {
    return (
      <div className="page-container inv-carrito-page">
        <p className="text-center">Cargando tu carrito...</p>
      </div>
    );
  }

  // Estado 1: Carrito vacío (como la primera captura)
  if (!cart.items || cart.items.length === 0) {
    return (
      <div className="page-container cart-empty-state">
        <div className="cart-empty-icon">
          <i className="bi bi-bag"></i>
        </div>
        <h1 className="cart-empty-title">Tu carrito está vacío</h1>
        <p className="cart-empty-subtitle">
          Agrega productos a tu carrito para continuar con tu compra
        </p>
        <Link to="/catalogo" className="btn-primary cart-empty-btn">
          Explorar Productos
        </Link>
      </div>
    );
  }

  // Estado 2: Carrito con productos (como la segunda captura)
  return (
    <div className="page-container inv-carrito-page">
      <h1 className="cart-main-title">Carrito de Compras</h1>

      {(error || actionError) && (
        <div className="cart-alert-error">{actionError || error}</div>
      )}

      <div className="cart-layout">
        <div className="cart-items-column">
          {cart.items.map((item) => {
            const isBusy = busyId === item.id_item;
            return (
              <div key={item.id_item} className="cart-item-card">
                <input
                  type="checkbox"
                  className="cart-item-checkbox"
                  checked={Boolean(item.seleccionado)}
                  disabled={isBusy}
                  onChange={() => handleToggleSelect(item)}
                  aria-label={`Seleccionar ${item.nombre}`}
                />

                <img
                  src={item.imagen_url || "/img/elementos/productos.png"}
                  alt={item.nombre}
                  className="cart-item-img"
                />

                <div className="cart-item-info">
                  <h2 className="cart-item-name">{item.nombre}</h2>
                  {item.color && (
                    <span className="cart-item-color">Color: {item.color}</span>
                  )}
                  <strong className="cart-item-price">
                    {formatCOP(item.precio_unitario_cop)}
                  </strong>
                </div>

                <div className="cart-item-actions">
                  <div className="qty-control">
                    <button
                      type="button"
                      className="qty-btn"
                      disabled={isBusy || item.cantidad <= 1}
                      onClick={() => handleChangeCantidad(item, item.cantidad - 1)}
                      aria-label="Disminuir cantidad"
                    >
                      −
                    </button>
                    <span className="qty-value">{item.cantidad}</span>
                    <button
                      type="button"
                      className="qty-btn"
                      disabled={isBusy || item.cantidad >= item.stock_disponible}
                      onClick={() => handleChangeCantidad(item, item.cantidad + 1)}
                      aria-label="Aumentar cantidad"
                    >
                      +
                    </button>
                  </div>

                  <button
                    type="button"
                    className="delete-item-btn"
                    disabled={isBusy}
                    onClick={() => handleDelete(item.id_item)}
                    aria-label={`Eliminar ${item.nombre}`}
                  >
                    <i className="bi bi-trash3"></i>
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        <aside className="cart-summary-card">
          <h2 className="summary-title">Resumen del pedido</h2>

          <div className="summary-row">
            <span>Productos seleccionados:</span>
            <strong>{cart.productos_seleccionados}</strong>
          </div>

          <div className="summary-row">
            <span>Cantidad total:</span>
            <strong>{cart.cantidad_total_seleccionada}</strong>
          </div>

          <hr className="summary-divider" />

          <div className="summary-row">
            <span>Subtotal:</span>
            <span className="summary-subtotal">{formatCOP(cart.subtotal_cop)}</span>
          </div>

          <div className="summary-row summary-shipping-note">
            <span>Envío:</span>
            <span>Calculado al pagar según la dirección de entrega</span>
          </div>

          <div className="summary-total-box">
            <span>Total:</span>
            <strong className="summary-total-amount">
              {formatCOP(cart.subtotal_cop)}
            </strong>
          </div>

          <button
            type="button"
            className="btn-primary w-100 summary-checkout-btn"
            disabled={confirmando || cart.productos_seleccionados === 0}
            onClick={handleContinuarCompra}
          >
            {confirmando ? "Confirmando pedido..." : "Continuar Compra"}
          </button>

          <p className="summary-footnote">
            El pago se realiza inmediatamente al confirmar la compra.
          </p>
        </aside>
      </div>
    </div>
  );
}