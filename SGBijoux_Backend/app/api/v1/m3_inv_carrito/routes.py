"""Endpoints del Módulo 3: Inventario y Carrito (E-020 a E-027)."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.dependencies import (
    bearer_scheme,
    get_current_session_and_user,
    get_current_user,
    require_roles,
)
from app.core.exceptions import AppError
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona
from app.schemas.m3_inv_carrito.schemas import (
    CarritoItemCreate,
    CarritoItemUpdate,
    CarritoOut,
    EnvioOut,
    EnvioUpsertIn,
    InventarioItemOut,
    PedidoOut,
)
from app.services.m3_inv_carrito.service import InvCarritoService

router = APIRouter(tags=["Módulo 3 - Inventario y Carrito"])


def _handle_app_error(exc: AppError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


def _optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Persona | None:
    if credentials is None or not credentials.credentials:
        return None
    _, persona = get_current_session_and_user(credentials=credentials, db=db)
    return persona


@router.get(
    "/api/v1/inventario",
    status_code=status.HTTP_200_OK,
    response_model=InventarioItemOut | list[InventarioItemOut],
    summary="E-020 Consultar inventario",
)
def get_inventory(
    productoId: int | None = None,
    current_user: Persona | None = Depends(_optional_current_user),
    db: Session = Depends(get_db),
) -> InventarioItemOut | list[InventarioItemOut]:
    """SYS-FR-013; SYS-FR-014 | Disponibilidad por producto o listado general."""
    try:
        return InvCarritoService(db).consultar_inventario(productoId, current_user)
    except AppError as exc:
        raise _handle_app_error(exc) from exc


@router.get(
    "/api/v1/carrito",
    status_code=status.HTTP_200_OK,
    response_model=CarritoOut,
    summary="E-021 Consultar carrito activo",
)
def get_cart(
    current_user: Persona = Depends(require_roles("Cliente")),
    db: Session = Depends(get_db),
) -> CarritoOut:
    """SYS-FR-016; SYS-FR-017 | Cliente | Consultar ítems, selección y subtotal en COP."""
    try:
        return InvCarritoService(db).obtener_carrito(current_user)
    except AppError as exc:
        raise _handle_app_error(exc) from exc


@router.post(
    "/api/v1/carrito/items",
    status_code=status.HTTP_201_CREATED,
    response_model=CarritoOut,
    summary="E-022 Agregar ítem al carrito",
)
def add_cart_item(
    payload: CarritoItemCreate,
    current_user: Persona = Depends(require_roles("Cliente")),
    db: Session = Depends(get_db),
) -> CarritoOut:
    """SYS-FR-016 | Cliente | Agregar unidad de producto activo con stock disponible."""
    try:
        return InvCarritoService(db).agregar_item_carrito(current_user, payload)
    except AppError as exc:
        raise _handle_app_error(exc) from exc


@router.patch(
    "/api/v1/carrito/items/{id}",
    status_code=status.HTTP_200_OK,
    response_model=CarritoOut,
    summary="E-023 Actualizar ítem del carrito",
)
def update_cart_item(
    id: int,
    payload: CarritoItemUpdate,
    current_user: Persona = Depends(require_roles("Cliente")),
    db: Session = Depends(get_db),
) -> CarritoOut:
    """SYS-FR-017 | Cliente | Modificar cantidad o selección de un ítem del carrito."""
    try:
        return InvCarritoService(db).actualizar_item_carrito(current_user, id, payload)
    except AppError as exc:
        raise _handle_app_error(exc) from exc


@router.delete(
    "/api/v1/carrito/items/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="E-024 Eliminar ítem del carrito",
)
def delete_cart_item(
    id: int,
    current_user: Persona = Depends(require_roles("Cliente")),
    db: Session = Depends(get_db),
) -> None:
    """SYS-FR-017 | Cliente | Eliminar un ítem del carrito activo del cliente."""
    try:
        InvCarritoService(db).eliminar_item_carrito(current_user, id)
    except AppError as exc:
        raise _handle_app_error(exc) from exc
    return None


@router.post(
    "/api/v1/pedidos",
    status_code=status.HTTP_201_CREATED,
    response_model=PedidoOut,
    summary="E-025 Crear pedido desde carrito",
)
def create_order_from_cart(
    current_user: Persona = Depends(require_roles("Cliente")),
    db: Session = Depends(get_db),
) -> PedidoOut:
    """SYS-FR-016; SYS-FR-017 | Cliente | Confirmar orden desde ítems marcados."""
    try:
        return InvCarritoService(db).crear_pedido_desde_carrito(current_user)
    except AppError as exc:
        raise _handle_app_error(exc) from exc


@router.put(
    "/api/v1/pedidos/{id}/envio",
    status_code=status.HTTP_200_OK,
    response_model=EnvioOut,
    summary="E-026 Registrar o confirmar envío",
)
def upsert_order_shipping(
    id: int,
    payload: EnvioUpsertIn,
    current_user: Persona = Depends(require_roles("Cliente")),
    db: Session = Depends(get_db),
) -> EnvioOut:
    """SYS-FR-015; SYS-FR-022 | Cliente propietario | Registrar dirección de envío."""
    try:
        return InvCarritoService(db).upsert_envio_pedido(current_user, id, payload)
    except AppError as exc:
        raise _handle_app_error(exc) from exc


@router.get(
    "/api/v1/pedidos/{id}/envio",
    status_code=status.HTTP_200_OK,
    response_model=EnvioOut,
    summary="E-027 Consultar envío del pedido",
)
def get_order_shipping(
    id: int,
    current_user: Persona = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EnvioOut:
    """SYS-FR-022 | Cliente propietario; Vendedor | Consultar envío del pedido."""
    try:
        return InvCarritoService(db).obtener_envio_pedido(current_user, id)
    except AppError as exc:
        raise _handle_app_error(exc) from exc