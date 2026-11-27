// src/context/CartContext.jsx
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { invCarritoService } from "../services/invCarritoService";

const CartContext = createContext(null);

export function CartProvider({ children }) {
  const [cart, setCart] = useState({
    id_carrito: null,
    items: [],
    productos_seleccionados: 0,
    cantidad_total_seleccionada: 0,
    subtotal_cop: 0,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const refrescarCarrito = useCallback(async () => {
    const token = localStorage.getItem("sg_bijoux_token");
    if (!token) return;

    setLoading(true);
    setError(null);
    try {
      const data = await invCarritoService.obtenerCarrito();
      setCart(data);
    } catch (err) {
      if (err.status !== 401 && err.status !== 403) {
        setError(err.message);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refrescarCarrito();
  }, [refrescarCarrito]);

  const agregarProducto = async (id_producto, cantidad = 1) => {
    setError(null);
    const data = await invCarritoService.agregarItemCarrito(id_producto, cantidad);
    setCart(data);
    return data;
  };

  const actualizarItem = async (idItem, updates) => {
    setError(null);
    const data = await invCarritoService.actualizarItemCarrito(idItem, updates);
    setCart(data);
    return data;
  };

  const eliminarItem = async (idItem) => {
    setError(null);
    await invCarritoService.eliminarItemCarrito(idItem);
    await refrescarCarrito();
  };

  const confirmarPedido = async () => {
    setError(null);
    const pedido = await invCarritoService.crearPedidoDesdeCarrito();
    await refrescarCarrito();
    return pedido;
  };

  const totalBadge = cart.items.reduce((acc, item) => acc + item.cantidad, 0);

  return (
    <CartContext.Provider
      value={{
        cart,
        totalBadge,
        loading,
        error,
        refrescarCarrito,
        agregarProducto,
        actualizarItem,
        eliminarItem,
        confirmarPedido,
      }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart() {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error("useCart debe usarse dentro de CartProvider");
  return ctx;
}