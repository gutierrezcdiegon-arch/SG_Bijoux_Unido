"""Lógica de negocio del Módulo 3: Inventario y Carrito (E-020 a E-027)."""

from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.m1_auth_users.user import Persona
from app.models.m3_inv_carrito.models import (
    Carrito,
    CarritoItem,
    Envio,
    Pedido,
    PedidoItem,
    Producto,
)
from app.repositories.m3_inv_carrito.repository import InvCarritoRepository
from app.schemas.m3_inv_carrito.schemas import (
    CarritoItemCreate,
    CarritoItemOut,
    CarritoItemUpdate,
    CarritoOut,
    EnvioOut,
    EnvioUpsertIn,
    InventarioItemOut,
    PedidoItemOut,
    PedidoOut,
)


class InvCarritoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = InvCarritoRepository(db)

    def _stock_disponible(self, producto: Producto) -> int:
        if not producto.inventario:
            return 0
        return max(0, producto.inventario.stock_actual - producto.inventario.stock_reservado)

    def _to_inv_out(self, producto: Producto) -> InventarioItemOut:
        stock_actual = producto.inventario.stock_actual if producto.inventario else 0
        stock_reservado = producto.inventario.stock_reservado if producto.inventario else 0
        disponible_qty = max(0, stock_actual - stock_reservado)
        return InventarioItemOut(
            id_producto=producto.id_producto,
            codigo=producto.codigo,
            nombre=producto.nombre,
            color=producto.color,
            imagen_url=producto.imagen_url,
            precio_cop=producto.precio_cop,
            activo=producto.activo,
            stock_actual=stock_actual,
            stock_reservado=stock_reservado,
            stock_disponible=disponible_qty,
            disponible=bool(producto.activo and disponible_qty > 0),
        )

    def _build_carrito_out(self, carrito: Carrito) -> CarritoOut:
        items_out: list[CarritoItemOut] = []
        subtotal_cop = Decimal("0.00")
        seleccionados_count = 0
        cantidad_total_sel = 0

        for item in carrito.items:
            stock_disp = self._stock_disponible(item.producto)
            precio_unit = item.producto.precio_cop
            subtotal_item = precio_unit * item.cantidad

            if item.seleccionado:
                subtotal_cop += subtotal_item
                seleccionados_count += 1
                cantidad_total_sel += item.cantidad

            items_out.append(
                CarritoItemOut(
                    id_item=item.id_item,
                    id_producto=item.id_producto,
                    nombre=item.producto.nombre,
                    color=item.producto.color,
                    imagen_url=item.producto.imagen_url,
                    precio_unitario_cop=precio_unit,
                    cantidad=item.cantidad,
                    stock_disponible=stock_disp,
                    seleccionado=item.seleccionado,
                    subtotal_item_cop=subtotal_item,
                )
            )

        return CarritoOut(
            id_carrito=carrito.id_carrito,
            items=items_out,
            productos_seleccionados=seleccionados_count,
            cantidad_total_seleccionada=cantidad_total_sel,
            subtotal_cop=subtotal_cop,
        )

    # E-020: GET /api/v1/inventario
    def consultar_inventario(
        self, producto_id: int | None, current_user: Persona | None
    ) -> InventarioItemOut | list[InventarioItemOut]:
        if producto_id is not None:
            producto = self.repo.get_producto_with_inventory(producto_id)
            if not producto:
                raise NotFoundError("El producto solicitado no existe.")
            return self._to_inv_out(producto)

        # Listado general: restringido a Administrador / Vendedor
        role_name = (
            current_user.rol.nombre_rol
            if current_user and current_user.rol and current_user.rol.nombre_rol
            else ""
        )
        if role_name not in {"Administrador", "Vendedor"}:
            raise ForbiddenError(
                "Solo Administrador o Vendedor pueden consultar el inventario general."
            )

        productos = self.repo.list_productos_with_inventory()
        return [self._to_inv_out(p) for p in productos]

    # E-021: GET /api/v1/carrito
    def obtener_carrito(self, cliente: Persona) -> CarritoOut:
        carrito = self.repo.get_or_create_carrito(cliente.id_persona)
        self.db.commit()
        return self._build_carrito_out(carrito)

    # E-022: POST /api/v1/carrito/items
    def agregar_item_carrito(self, cliente: Persona, payload: CarritoItemCreate) -> CarritoOut:
        producto = self.repo.get_producto_with_inventory(payload.id_producto)
        if not producto:
            raise NotFoundError("El producto no existe.")
        if not producto.activo:
            raise ConflictError("El producto está inactivo y no se puede agregar al carrito.")

        stock_disp = self._stock_disponible(producto)
        carrito = self.repo.get_or_create_carrito(cliente.id_persona)

        existente = next(
            (i for i in carrito.items if i.id_producto == payload.id_producto), None
        )
        nueva_cantidad = payload.cantidad + (existente.cantidad if existente else 0)
        if nueva_cantidad > stock_disp:
            raise ConflictError(
                f"Stock insuficiente. Disponible: {stock_disp} unidad(es)."
            )

        if existente:
            existente.cantidad = nueva_cantidad
            existente.seleccionado = True
        else:
            nuevo_item = CarritoItem(
                id_carrito=carrito.id_carrito,
                id_producto=payload.id_producto,
                cantidad=payload.cantidad,
                seleccionado=True,
            )
            self.db.add(nuevo_item)

        self.db.commit()
        carrito_actualizado = self.repo.get_or_create_carrito(cliente.id_persona)
        return self._build_carrito_out(carrito_actualizado)

    # E-023: PATCH /api/v1/carrito/items/{id}
    def actualizar_item_carrito(
        self, cliente: Persona, id_item: int, payload: CarritoItemUpdate
    ) -> CarritoOut:
        item_global = self.repo.get_carrito_item_by_id(id_item)
        if not item_global:
            raise NotFoundError("El ítem del carrito no existe.")
        if item_global.carrito.id_cliente != cliente.id_persona:
            raise ForbiddenError("Este ítem no pertenece a tu carrito.")

        item = self.repo.get_carrito_item_for_client(id_item, cliente.id_persona)
        if payload.cantidad is not None:
            stock_disp = self._stock_disponible(item.producto)
            if payload.cantidad > stock_disp:
                raise ConflictError(
                    f"La cantidad supera el stock disponible ({stock_disp})."
                )
            item.cantidad = payload.cantidad

        if payload.seleccionado is not None:
            item.seleccionado = payload.seleccionado

        self.db.commit()
        carrito_actualizado = self.repo.get_or_create_carrito(cliente.id_persona)
        return self._build_carrito_out(carrito_actualizado)

    # E-024: DELETE /api/v1/carrito/items/{id}
    def eliminar_item_carrito(self, cliente: Persona, id_item: int) -> None:
        item_global = self.repo.get_carrito_item_by_id(id_item)
        if not item_global:
            raise NotFoundError("El ítem del carrito no existe.")
        if item_global.carrito.id_cliente != cliente.id_persona:
            raise ForbiddenError("Este ítem no pertenece a tu carrito.")

        self.db.delete(item_global)
        self.db.commit()

    # E-025: POST /api/v1/pedidos
    def crear_pedido_desde_carrito(self, cliente: Persona) -> PedidoOut:
        carrito = self.repo.get_or_create_carrito(cliente.id_persona)
        seleccionados = [i for i in carrito.items if i.seleccionado]
        if not seleccionados:
            raise ConflictError("Debes seleccionar al menos un producto en el carrito.")

        subtotal = Decimal("0.00")
        pedido_items: list[PedidoItem] = []

        for item in seleccionados:
            producto = self.repo.get_producto_with_inventory(item.id_producto)
            if not producto or not producto.activo:
                raise ConflictError(f"El producto '{item.producto.nombre}' ya no está activo.")
            stock_disp = self._stock_disponible(producto)
            if item.cantidad > stock_disp:
                raise ConflictError(
                    f"Stock insuficiente para '{producto.nombre}'. Disponible: {stock_disp}."
                )

            precio_unit = producto.precio_cop
            sub_item = precio_unit * item.cantidad
            subtotal += sub_item
            pedido_items.append(
                PedidoItem(
                    id_producto=producto.id_producto,
                    cantidad=item.cantidad,
                    precio_unitario_cop=precio_unit,
                    subtotal_item_cop=sub_item,
                )
            )

        ts = int(datetime.now(timezone.utc).timestamp())
        pedido = Pedido(
            numero_pedido=f"SGB-{cliente.id_persona}-{ts}",
            id_cliente=cliente.id_persona,
            estado="Pendiente",
            subtotal_cop=subtotal,
            costo_envio_cop=Decimal("0.00"),
            total_cop=subtotal,
            items=pedido_items,
        )
        self.db.add(pedido)

        # Remover del carrito los ítems confirmados en el pedido
        for item in seleccionados:
            self.db.delete(item)

        self.db.commit()
        pedido_creado = self.repo.get_pedido_by_id(pedido.id_pedido)
        return PedidoOut(
            id_pedido=pedido_creado.id_pedido,
            numero_pedido=pedido_creado.numero_pedido,
            estado=pedido_creado.estado,
            subtotal_cop=pedido_creado.subtotal_cop,
            costo_envio_cop=pedido_creado.costo_envio_cop,
            total_cop=pedido_creado.total_cop,
            items=[
                PedidoItemOut(
                    id_pedido_item=pi.id_pedido_item,
                    id_producto=pi.id_producto,
                    nombre=pi.producto.nombre,
                    cantidad=pi.cantidad,
                    precio_unitario_cop=pi.precio_unitario_cop,
                    subtotal_item_cop=pi.subtotal_item_cop,
                )
                for pi in pedido_creado.items
            ],
        )

    # E-026: PUT /api/v1/pedidos/{id}/envio
    def upsert_envio_pedido(
        self, cliente: Persona, id_pedido: int, payload: EnvioUpsertIn
    ) -> EnvioOut:
        pedido = self.repo.get_pedido_by_id(id_pedido)
        if not pedido:
            raise NotFoundError("El pedido no existe.")
        if pedido.id_cliente != cliente.id_persona:
            raise ForbiddenError("No tienes permiso sobre este pedido.")
        if pedido.estado != "Pendiente":
            raise ConflictError("El pedido ya no admite cambios de envío.")

        envio = self.repo.get_envio_by_pedido_id(id_pedido)
        if envio is None:
            envio = Envio(
                id_pedido=id_pedido,
                direccion=payload.direccion.strip(),
                localidad=payload.localidad.strip(),
                barrio=payload.barrio.strip(),
                informacion_adicional=payload.informacion_adicional,
                estado_envio="Pendiente",
            )
            self.db.add(envio)
        else:
            envio.direccion = payload.direccion.strip()
            envio.localidad = payload.localidad.strip()
            envio.barrio = payload.barrio.strip()
            envio.informacion_adicional = payload.informacion_adicional

        self.db.commit()
        self.db.refresh(envio)
        return EnvioOut(
            id_envio=envio.id_envio,
            id_pedido=envio.id_pedido,
            direccion=envio.direccion,
            localidad=envio.localidad,
            barrio=envio.barrio,
            informacion_adicional=envio.informacion_adicional,
            estado_envio=envio.estado_envio,
        )

    # E-027: GET /api/v1/pedidos/{id}/envio
    def obtener_envio_pedido(self, usuario: Persona, id_pedido: int) -> EnvioOut:
        pedido = self.repo.get_pedido_by_id(id_pedido)
        if not pedido:
            raise NotFoundError("El pedido no existe.")

        role_name = (
            usuario.rol.nombre_rol if usuario.rol and usuario.rol.nombre_rol else ""
        )
        if pedido.id_cliente != usuario.id_persona and role_name != "Vendedor":
            raise ForbiddenError("No tienes permiso para consultar este envío.")

        envio = self.repo.get_envio_by_pedido_id(id_pedido)
        if not envio:
            raise NotFoundError("El envío aún no ha sido registrado para este pedido.")

        return EnvioOut(
            id_envio=envio.id_envio,
            id_pedido=envio.id_pedido,
            direccion=envio.direccion,
            localidad=envio.localidad,
            barrio=envio.barrio,
            informacion_adicional=envio.informacion_adicional,
            estado_envio=envio.estado_envio,
        )