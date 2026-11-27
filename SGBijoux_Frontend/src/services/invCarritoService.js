// src/services/invCarritoService.js
import { apiRequest } from "./apiClient";

export const invCarritoService = {
  // E-020
  consultarInventario(productoId = null) {
    const query = productoId ? `?productoId=${encodeURIComponent(productoId)}` : "";
    return apiRequest(`/api/v1/inventario${query}`);
  },

  // E-021
  obtenerCarrito() {
    return apiRequest("/api/v1/carrito");
  },

  // E-022
  agregarItemCarrito(id_producto, cantidad = 1) {
    return apiRequest("/api/v1/carrito/items", {
      method: "POST",
      body: { id_producto, cantidad },
    });
  },

  // E-023
  actualizarItemCarrito(idItem, updates) {
    return apiRequest(`/api/v1/carrito/items/${idItem}`, {
      method: "PATCH",
      body: updates, // { cantidad?, seleccionado? }
    });
  },

  // E-024
  eliminarItemCarrito(idItem) {
    return apiRequest(`/api/v1/carrito/items/${idItem}`, {
      method: "DELETE",
    });
  },

  // E-025
  crearPedidoDesdeCarrito() {
    return apiRequest("/api/v1/pedidos", {
      method: "POST",
    });
  },

  // E-026
  guardarEnvioPedido(idPedido, datosEnvio) {
    return apiRequest(`/api/v1/pedidos/${idPedido}/envio`, {
      method: "PUT",
      body: datosEnvio, // { direccion, localidad, barrio, informacion_adicional }
    });
  },

  // E-027
  consultarEnvioPedido(idPedido) {
    return apiRequest(`/api/v1/pedidos/${idPedido}/envio`);
  },
};