from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.middleware.auth import get_current_user, require_admin
from app.services.coupon import create_coupon, validate_coupon

router = APIRouter(prefix="/api/v1/coupon", tags=["coupon"])


class CreateCouponRequest(BaseModel):
    code: str
    discount_type: str
    discount_value: float
    max_uses: Optional[int] = 1000
    expiry_days: Optional[int] = 90
    applicable_plans: Optional[list] = None


class ApplyCouponRequest(BaseModel):
    code: str
    plan: str
    amount: float
    billing_cycle: str


@router.post("/apply")
async def apply_coupon_endpoint(req: ApplyCouponRequest, user=Depends(get_current_user)):
    # Never trust an amount or discount submitted by the browser. Coupons may
    # only affect entitlements during a server-verified processor checkout.
    raise HTTPException(
        status_code=503,
        detail="Coupon redemption requires verified checkout and is not yet enabled",
    )


@router.post("/admin/create")
async def create_coupon_admin(req: CreateCouponRequest, admin=Depends(require_admin)):
    result = await create_coupon(
        code=req.code,
        discount_type=req.discount_type,
        discount_value=req.discount_value,
        max_uses=req.max_uses,
        expiry_date=None,
        applicable_plans=req.applicable_plans,
        active=True,
    )
    return result


@router.get("/validate/{code}")
async def validate_coupon_endpoint(code: str, plan: str = "pro"):
    return await validate_coupon(code, plan)