"""Acceso a datos para Inventario, Carrito, Pedidos y Envíos."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.m3_inv_carrito.models import (
    Carrito,
    CarritoItem,
    Envio,
    Inventario,
    Pedido,
    PedidoItem,
    Producto,
)


class InvCarritoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_producto_with_inventory(self, id_producto: int) -> Producto | None:
        stmt = (
            select(Producto)
            .options(joinedload(Producto.inventario))
            .where(Producto.id_producto == id_producto)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_productos_with_inventory(self) -> list[Producto]:
        stmt = (
            select(Producto)
            .options(joinedload(Producto.inventario))
            .order_by(Producto.id_producto.asc())
        )
        return list(self.db.execute(stmt).scalars().unique().all())

    def get_or_create_carrito(self, id_cliente: int) -> Carrito:
        stmt = (
            select(Carrito)
            .options(
                joinedload(Carrito.items)
                .joinedload(CarritoItem.producto)
                .joinedload(Producto.inventario)
            )
            .where(Carrito.id_cliente == id_cliente)
        )
        carrito = self.db.execute(stmt).scalars().first()
        if carrito is None:
            carrito = Carrito(id_cliente=id_cliente)
            self.db.add(carrito)
            self.db.flush()
        return carrito

    def get_carrito_item_for_client(self, id_item: int, id_cliente: int) -> CarritoItem | None:
        stmt = (
            select(CarritoItem)
            .join(Carrito, Carrito.id_carrito == CarritoItem.id_carrito)
            .options(
                joinedload(CarritoItem.carrito),
                joinedload(CarritoItem.producto).joinedload(Producto.inventario),
            )
            .where(CarritoItem.id_item == id_item, Carrito.id_cliente == id_cliente)
        )
        return self.db.execute(stmt).scalars().first()

    def get_carrito_item_by_id(self, id_item: int) -> CarritoItem | None:
        stmt = (
            select(CarritoItem)
            .options(joinedload(CarritoItem.carrito))
            .where(CarritoItem.id_item == id_item)
        )
        return self.db.execute(stmt).scalars().first()

    def get_pedido_by_id(self, id_pedido: int) -> Pedido | None:
        stmt = (
            select(Pedido)
            .options(joinedload(Pedido.items).joinedload(PedidoItem.producto), joinedload(Pedido.envio))
            .where(Pedido.id_pedido == id_pedido)
        )
        return self.db.execute(stmt).scalars().first()

    def get_envio_by_pedido_id(self, id_pedido: int) -> Envio | None:
        stmt = select(Envio).where(Envio.id_pedido == id_pedido)
        return self.db.execute(stmt).scalar_one_or_none()