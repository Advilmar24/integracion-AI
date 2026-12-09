"""Rutas de productos."""
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ProductCreate, ProductOut, ProductUpdate
from app.security import require_api_key
from app.services import products as product_service
from app.services.products import DuplicateProductName, ProductNotFound

router = APIRouter(
    prefix="/api/products", tags=["products"], dependencies=[Depends(require_api_key)]
)


@router.get("/low-stock", response_model=list[ProductOut])
def get_low_stock(db: Session = Depends(get_db)):
    return product_service.list_low_stock(db)


@router.get("", response_model=list[ProductOut])
def get_products(name: str | None = None, db: Session = Depends(get_db)):
    return product_service.list_products(db, name)


@router.post("", response_model=ProductOut, status_code=201)
def post_product(data: ProductCreate, db: Session = Depends(get_db)):
    try:
        return product_service.create_product(db, data)
    except DuplicateProductName as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.put("/{product_id}", response_model=ProductOut)
def put_product(product_id: int, data: ProductUpdate, db: Session = Depends(get_db)):
    try:
        return product_service.update_product(db, product_id, data)
    except ProductNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DuplicateProductName as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.delete("/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db)) -> Response:
    try:
        product_service.deactivate_product(db, product_id)
    except ProductNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    return Response(status_code=204)
