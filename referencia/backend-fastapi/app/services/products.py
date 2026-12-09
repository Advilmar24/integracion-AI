"""Reglas de negocio de productos."""
import unicodedata

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Product
from app.repositories import products as product_repo
from app.schemas import ProductCreate, ProductUpdate


class ProductNotFound(Exception):
    def __init__(self, product_id: int | None = None) -> None:
        if product_id is None:
            super().__init__("Producto no encontrado")
        else:
            super().__init__(f"Producto no encontrado (id {product_id})")


class DuplicateProductName(Exception):
    def __init__(self, existing_name: str, existing_active: bool) -> None:
        self.existing_name = existing_name
        self.existing_active = existing_active
        if existing_active:
            message = f"Ya existe un producto con el nombre «{existing_name}»"
        else:
            message = f"Ya existe un producto inactivo con el nombre «{existing_name}»"
        super().__init__(message)


def normalize_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(stripped.casefold().split())


def search_variants(term: str) -> list[str]:
    t = normalize_text(term)
    if t == "":
        return []
    variants = [t]
    if t.endswith("es") and len(t) - 2 >= 3:
        variants.append(t[:-2])
    if t.endswith("s") and len(t) - 1 >= 3:
        variants.append(t[:-1])
    return variants


def matches(name: str, variants: list[str]) -> bool:
    normalized = normalize_text(name)
    return any(variant in normalized for variant in variants)


def list_products(db: Session, name: str | None) -> list[Product]:
    products = product_repo.list_active(db)
    variants = search_variants(name or "")
    if not variants:
        return products
    return [p for p in products if matches(p.name, variants)]


def list_low_stock(db: Session) -> list[Product]:
    return product_repo.list_low_stock(db)


def _ensure_unique_name(db: Session, name: str, exclude_id: int | None) -> None:
    key = normalize_text(name)
    for p in product_repo.list_all(db):
        if p.id != exclude_id and normalize_text(p.name) == key:
            raise DuplicateProductName(p.name, p.active)


def _commit(db: Session, name: str) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DuplicateProductName(name, True)


def create_product(db: Session, data: ProductCreate) -> Product:
    _ensure_unique_name(db, data.name, None)
    product = product_repo.add(db, Product(**data.model_dump(), active=True))
    _commit(db, data.name)
    db.refresh(product)
    return product


def _get_active(db: Session, product_id: int) -> Product:
    product = product_repo.get_by_id(db, product_id)
    if product is None or not product.active:
        raise ProductNotFound()
    return product


def update_product(db: Session, product_id: int, data: ProductUpdate) -> Product:
    product = _get_active(db, product_id)
    _ensure_unique_name(db, data.name, product_id)
    product.name = data.name
    product.category = data.category
    product.price = data.price
    product.stock = data.stock
    product.min_stock = data.min_stock
    _commit(db, data.name)
    db.refresh(product)
    return product


def deactivate_product(db: Session, product_id: int) -> None:
    product = _get_active(db, product_id)
    product.active = False
    db.commit()
