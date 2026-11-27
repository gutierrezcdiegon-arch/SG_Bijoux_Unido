"""Esquemas Pydantic de entrada y salida para el Módulo 3 (E-020 a E-027)."""

from decimal import Decimal
from pydantic import BaseModel, Field


class InventarioItemOut(BaseModel):
    id_producto: int
    codigo: str
    nombre: str
    color: str | None = None
    imagen_url: str | None = None
    precio_cop: Decimal
    activo: bool
    stock_actual: int
    stock_reservado: int
    stock_disponible: int
    disponible: bool


class CarritoItemCreate(BaseModel):
    id_producto: int = Field(..., gt=0)
    cantidad: int = Field(default=1, ge=1)


class CarritoItemUpdate(BaseModel):
    cantidad: int | None = Field(default=None, ge=1)
    seleccionado: bool | None = None


class CarritoItemOut(BaseModel):
    id_item: int
    id_producto: int
    nombre: str
    color: str | None = None
    imagen_url: str | None = None
    precio_unitario_cop: Decimal
    cantidad: int
    stock_disponible: int
    seleccionado: bool
    subtotal_item_cop: Decimal


class CarritoOut(BaseModel):
    id_carrito: int
    items: list[CarritoItemOut]
    productos_seleccionados: int
    cantidad_total_seleccionada: int
    subtotal_cop: Decimal


class PedidoItemOut(BaseModel):
    id_pedido_item: int
    id_producto: int
    nombre: str
    cantidad: int
    precio_unitario_cop: Decimal
    subtotal_item_cop: Decimal


class PedidoOut(BaseModel):
    id_pedido: int
    numero_pedido: str
    estado: str
    subtotal_cop: Decimal
    costo_envio_cop: Decimal
    total_cop: Decimal
    items: list[PedidoItemOut]


class EnvioUpsertIn(BaseModel):
    direccion: str = Field(..., min_length=4, max_length=180)
    localidad: str = Field(..., min_length=2, max_length=100)
    barrio: str = Field(..., min_length=2, max_length=100)
    informacion_adicional: str | None = Field(default=None, max_length=500)


class EnvioOut(BaseModel):
    id_envio: int
    id_pedido: int
    direccion: str
    localidad: str
    barrio: str
    informacion_adicional: str | None = None
    estado_envio: str