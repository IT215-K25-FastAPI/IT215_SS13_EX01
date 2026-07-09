from datetime import datetime, timezone

from fastapi import FastAPI, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database import engine, get_db, Base
import models
import schemas

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Catering Menu Management API")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_response(
    status_code: int, message: str, error, data, path: str
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "statusCode": status_code,
            "message": message,
            "error": error,
            "data": data,
            "path": path,
            "timestamp": now_iso(),
        },
    )


def get_menu_item_or_none(db: Session, item_id: int):
    return db.query(models.MenuItem).filter(models.MenuItem.id == item_id).first()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    detail = "; ".join(
        f"{'.'.join(str(x) for x in err['loc'] if x != 'body')}: {err['msg']}"
        for err in exc.errors()
    )
    return build_response(
        status_code=422,
        message="Dữ liệu đầu vào không hợp lệ",
        error=detail,
        data=None,
        path=str(request.url.path),
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return build_response(
        status_code=500,
        message="Đã xảy ra lỗi hệ thống",
        error="Internal Server Error",
        data=None,
        path=str(request.url.path),
    )


@app.post("/menu-items", status_code=201)
def create_menu_item(
    payload: schemas.MenuItemCreate, request: Request, db: Session = Depends(get_db)
):
    path = str(request.url.path)

    duplicate = (
        db.query(models.MenuItem)
        .filter(models.MenuItem.dish_code == payload.dish_code)
        .first()
    )
    if duplicate:
        return build_response(
            status_code=409,
            message="Mã món ăn (dish_code) đã tồn tại",
            error="Conflict",
            data=None,
            path=path,
        )

    try:
        new_item = models.MenuItem(**payload.model_dump())
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except SQLAlchemyError:
        db.rollback()
        return build_response(
            status_code=500,
            message="Không thể thêm món ăn do lỗi hệ thống",
            error="Internal Server Error",
            data=None,
            path=path,
        )

    return build_response(
        status_code=201,
        message="Thêm món ăn thành công",
        error=None,
        data=schemas.MenuItemResponse.model_validate(new_item).model_dump(),
        path=path,
    )


@app.get("/menu-items")
def get_all_menu_items(request: Request, db: Session = Depends(get_db)):
    items = db.query(models.MenuItem).all()
    data = [
        schemas.MenuItemResponse.model_validate(item).model_dump() for item in items
    ]

    return build_response(
        status_code=200,
        message="Lấy danh sách món ăn thành công",
        error=None,
        data=data,
        path=str(request.url.path),
    )


@app.get("/menu-items/{item_id}")
def get_menu_item(item_id: int, request: Request, db: Session = Depends(get_db)):
    path = str(request.url.path)
    item = get_menu_item_or_none(db, item_id)

    if not item:
        return build_response(
            status_code=404,
            message="Menu item not found",
            error="Not Found",
            data=None,
            path=path,
        )

    return build_response(
        status_code=200,
        message="Lấy thông tin món ăn thành công",
        error=None,
        data=schemas.MenuItemResponse.model_validate(item).model_dump(),
        path=path,
    )


@app.put("/menu-items/{item_id}")
def update_menu_item(
    item_id: int,
    payload: schemas.MenuItemUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    path = str(request.url.path)
    item = get_menu_item_or_none(db, item_id)

    if not item:
        return build_response(
            status_code=404,
            message="Menu item not found",
            error="Not Found",
            data=None,
            path=path,
        )

    update_data = payload.model_dump(exclude_unset=True)

    if "dish_code" in update_data and update_data["dish_code"] != item.dish_code:
        duplicate = (
            db.query(models.MenuItem)
            .filter(
                models.MenuItem.dish_code == update_data["dish_code"],
                models.MenuItem.id != item_id,
            )
            .first()
        )
        if duplicate:
            return build_response(
                status_code=409,
                message="Mã món ăn (dish_code) đã tồn tại",
                error="Conflict",
                data=None,
                path=path,
            )

    try:
        for key, value in update_data.items():
            setattr(item, key, value)
        db.commit()
        db.refresh(item)
    except SQLAlchemyError:
        db.rollback()
        return build_response(
            status_code=500,
            message="Không thể cập nhật món ăn do lỗi hệ thống",
            error="Internal Server Error",
            data=None,
            path=path,
        )

    return build_response(
        status_code=200,
        message="Cập nhật món ăn thành công",
        error=None,
        data=schemas.MenuItemResponse.model_validate(item).model_dump(),
        path=path,
    )


@app.delete("/menu-items/{item_id}")
def delete_menu_item(item_id: int, request: Request, db: Session = Depends(get_db)):
    path = str(request.url.path)
    item = get_menu_item_or_none(db, item_id)

    if not item:
        return build_response(
            status_code=404,
            message="Menu item not found",
            error="Not Found",
            data=None,
            path=path,
        )

    try:
        db.delete(item)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        return build_response(
            status_code=500,
            message="Không thể xóa món ăn do lỗi hệ thống",
            error="Internal Server Error",
            data=None,
            path=path,
        )

    return build_response(
        status_code=200,
        message="Xóa món ăn thành công",
        error=None,
        data=None,
        path=path,
    )
