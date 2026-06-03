from sqlalchemy.orm import Session
from app.models import VisitorSession
from app.schemas import FunnelResponse, FunnelStage
from app.logger import logger

def calculate_funnel_metrics(db: Session) -> FunnelResponse:
    """
    Computes retail conversion funnel metrics from customer session data.
    """
    # Total unique customer sessions
    total_visitors = db.query(VisitorSession).count()
    
    if total_visitors == 0:
        return FunnelResponse(
            stages=[
                FunnelStage(stage_name="1. Total Customers Seen", count=0, conversion_rate=0.0),
                FunnelStage(stage_name="2. Explored Store Room", count=0, conversion_rate=0.0),
                FunnelStage(stage_name="3. Visited Cash Counter", count=0, conversion_rate=0.0),
                FunnelStage(stage_name="4. Completed Purchase", count=0, conversion_rate=0.0),
            ],
            total_visitors=0,
            total_billed=0,
            overall_conversion_rate=0.0
        )

    # 1. Total Customers
    customers_count = total_visitors

    # 2. Explored Store Room (CAM4)
    explored_storeroom_count = db.query(VisitorSession).filter(VisitorSession.visited_storeroom == True).count()

    # 3. Visited Cash Counter (CAM5)
    visited_cash_count = db.query(VisitorSession).filter(VisitorSession.visited_cash_counter == True).count()

    # 4. Completed Purchase / Billed
    billed_count = db.query(VisitorSession).filter(VisitorSession.billed == True).count()

    # Calculate rates relative to initial stage (Total Customers)
    rate_1 = 100.0
    rate_2 = (explored_storeroom_count / customers_count) * 100.0 if customers_count > 0 else 0.0
    rate_3 = (visited_cash_count / customers_count) * 100.0 if customers_count > 0 else 0.0
    rate_4 = (billed_count / customers_count) * 100.0 if customers_count > 0 else 0.0

    stages = [
        FunnelStage(stage_name="1. Total Customers Seen", count=customers_count, conversion_rate=round(rate_1, 2)),
        FunnelStage(stage_name="2. Explored Store Room", count=explored_storeroom_count, conversion_rate=round(rate_2, 2)),
        FunnelStage(stage_name="3. Visited Cash Counter", count=visited_cash_count, conversion_rate=round(rate_3, 2)),
        FunnelStage(stage_name="4. Completed Purchase", count=billed_count, conversion_rate=round(rate_4, 2)),
    ]

    overall_conversion = (billed_count / total_visitors) * 100.0 if total_visitors > 0 else 0.0

    logger.info(
        f"Funnel stats computed - Total: {total_visitors}, Billed: {billed_count}, Conversion: {overall_conversion:.2f}%"
    )

    return FunnelResponse(
        stages=stages,
        total_visitors=total_visitors,
        total_billed=billed_count,
        overall_conversion_rate=round(overall_conversion, 2)
    )
