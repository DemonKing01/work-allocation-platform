from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.core.security import get_current_user
from app.schemas.schemas import (
    HeatmapData,
    StaffLoadData,
    LiquidityRiskData,
    AnalyticsQueryRequest,
    AnalyticsQueryResponse,
)
from app.services.analytics_service import duckdb_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/heatmap", response_model=List[HeatmapData])
async def get_task_heatmap(
    days: int = Query(30, ge=1, le=365),
    current_user: dict = Depends(get_current_user),
):
    """Get task completion heatmap data"""
    data = duckdb_service.get_task_heatmap(days)
    return data


@router.get("/staff-load", response_model=List[StaffLoadData])
async def get_staff_load(
    current_user: dict = Depends(get_current_user),
):
    """Get staff workload distribution"""
    data = duckdb_service.get_staff_load()
    return data


@router.get("/liquidity-risk", response_model=List[LiquidityRiskData])
async def get_liquidity_risk(
    current_user: dict = Depends(get_current_user),
):
    """Get liquidity/risk data for upcoming penalties"""
    data = duckdb_service.get_liquidity_risk()
    return data


@router.post("/query", response_model=AnalyticsQueryResponse)
async def execute_query(
    query_request: AnalyticsQueryRequest,
    current_user: dict = Depends(get_current_user),
):
    """Execute a custom DuckDB query"""
    try:
        result = duckdb_service.execute_query(query_request.query)
        return result
    except ValueError as e:
        raise ValueError(str(e))
    except Exception as e:
        raise Exception(f"Query execution failed: {str(e)}")
