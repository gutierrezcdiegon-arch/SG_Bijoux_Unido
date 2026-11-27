"""Modelos ORM del Módulo 3: Inventario, Carrito, Pedidos y Envíos."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base


def utc_now_naive() -> datetime:
    """Retorna fecha y hora UTC sin zona horaria para columnas DATETIME en MySQL."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Producto(Base):
    """Modelo de producto/accesorio artesanal para consultas de stock, precio y carrito."""

    __tablename__ = "productos"
    __table_args__ = {"extend_existing": True}

    id_producto: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    color: Mapped[str | None] = mapped_column(String(60), nullable=True)
    imagen_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    precio_cop: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    inventario: Mapped["Inventario | None"] = relationship(
        "Inventario", back_populates="producto", uselist=False
    )


class Inventario(Base):
    """Existencias y stock disponible en tiempo real por producto."""

    __tablename__ = "inventario"
    __table_args__ = {"extend_existing": True}

    id_inventario: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_producto: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id_producto", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    stock_actual: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stock_reservado: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now_naive, onupdate=utc_now_naive, nullable=False
    )

    producto: Mapped["Producto"] = relationship("Producto", back_populates="inventario")

    @property
    def stock_disponible(self) -> int:
        return max(0, self.stock_actual - self.stock_reservado)


class Carrito(Base):
    """Carrito activo por cliente."""

    __tablename__ = "carritos"
    __table_args__ = {"extend_existing": True}

    id_carrito: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_cliente: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("personas.id_persona", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now_naive, onupdate=utc_now_naive, nullable=False
    )

    items: Mapped[list["CarritoItem"]] = relationship(
        "CarritoItem",
        back_populates="carrito",
        cascade="all, delete-orphan",
    )


class CarritoItem(Base):
    """Ítem dentro del carrito de un cliente."""

    __tablename__ = "carrito_items"
    __table_args__ = {"extend_existing": True}

    id_item: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_carrito: Mapped[int] = mapped_column(
        Integer, ForeignKey("carritos.id_carrito", ondelete="CASCADE"), nullable=False
    )
    id_producto: Mapped[int] = mapped_column(
        Integer, ForeignKey("productos.id_producto", ondelete="RESTRICT"), nullable=False
    )
    cantidad: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    seleccionado: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    carrito: Mapped["Carrito"] = relationship("Carrito", back_populates="items")
    producto: Mapped["Producto"] = relationship("Producto")


class Pedido(Base):
    """Pedido generado a partir de los ítems seleccionados en el carrito."""

    __tablename__ = "pedidos"
    __table_args__ = {"extend_existing": True}

    id_pedido: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    numero_pedido: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    id_cliente: Mapped[int] = mapped_column(
        Integer, ForeignKey("personas.id_persona", ondelete="RESTRICT"), nullable=False
    )
    estado: Mapped[str] = mapped_column(String(30), default="Pendiente", nullable=False)
    subtotal_cop: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    costo_envio_cop: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total_cop: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    items: Mapped[list["PedidoItem"]] = relationship(
        "PedidoItem", back_populates="pedido", cascade="all, delete-orphan"
    )
    envio: Mapped["Envio | None"] = relationship(
        "Envio", back_populates="pedido", uselist=False, cascade="all, delete-orphan"
    )


class PedidoItem(Base):
    """Detalle de productos congelados al momento de crear el pedido."""

    __tablename__ = "pedido_items"
    __table_args__ = {"extend_existing": True}

    id_pedido_item: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_pedido: Mapped[int] = mapped_column(
        Integer, ForeignKey("pedidos.id_pedido", ondelete="CASCADE"), nullable=False
    )
    id_producto: Mapped[int] = mapped_column(
        Integer, ForeignKey("productos.id_producto", ondelete="RESTRICT"), nullable=False
    )
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario_cop: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    subtotal_item_cop: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    pedido: Mapped["Pedido"] = relationship("Pedido", back_populates="items")
    producto: Mapped["Producto"] = relationship("Producto")


class Envio(Base):
    """Información y estado de envío asociada a un pedido."""

    __tablename__ = "envios"
    __table_args__ = {"extend_existing": True}

    id_envio: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_pedido: Mapped[int] = mapped_column(
        Integer, ForeignKey("pedidos.id_pedido", ondelete="CASCADE"), unique=True, nullable=False
    )
    direccion: Mapped[str] = mapped_column(String(180), nullable=False)
    localidad: Mapped[str] = mapped_column(String(100), nullable=False)
    barrio: Mapped[str] = mapped_column(String(100), nullable=False)
    informacion_adicional: Mapped[str | None] = mapped_column(Text, nullable=True)
    estado_envio: Mapped[str] = mapped_column(String(40), default="Pendiente", nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now_naive, onupdate=utc_now_naive, nullable=False
    )

    pedido: Mapped["Pedido"] = relationship("Pedido", back_populates="envio")