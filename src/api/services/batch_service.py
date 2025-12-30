"""
Pharma AI - Batch Service
"""
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.database import Batch, QualityMetric, Product


class BatchService:
    """Service for batch management and quality monitoring."""
    
    STATUS_OPTIONS = ["pending", "processing", "approved", "rejected", "quarantine"]
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_batch(
        self,
        batch_number: str,
        product_id: UUID,
        manufacturing_date,
        expiry_date,
        quantity: Optional[int] = None,
    ) -> Batch:
        """Create a new batch."""
        batch = Batch(
            batch_number=batch_number,
            product_id=product_id,
            manufacturing_date=manufacturing_date,
            expiry_date=expiry_date,
            quantity=quantity,
            status="pending",
        )
        self.db.add(batch)
        await self.db.commit()
        await self.db.refresh(batch)
        return batch
    
    async def get_batch_by_id(self, batch_id: UUID) -> Optional[Batch]:
        """Get batch by ID."""
        result = await self.db.execute(
            select(Batch).where(Batch.id == batch_id)
        )
        return result.scalar_one_or_none()
    
    async def get_batches(
        self,
        product_id: Optional[UUID] = None,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Batch]:
        """Get batches with filtering."""
        query = select(Batch).order_by(Batch.created_at.desc())
        
        if product_id:
            query = query.where(Batch.product_id == product_id)
        if status:
            query = query.where(Batch.status == status)
        
        query = query.limit(limit).offset(offset)
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def update_batch_status(
        self,
        batch_id: UUID,
        status: str,
        notes: Optional[str] = None,
    ) -> Optional[Batch]:
        """Update batch status."""
        batch = await self.get_batch_by_id(batch_id)
        if not batch:
            return None
        
        batch.status = status
        if notes:
            batch.notes = notes
        batch.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(batch)
        return batch
    
    async def add_quality_metric(
        self,
        batch_id: UUID,
        metric_name: str,
        value: float,
        unit: Optional[str] = None,
        threshold_min: Optional[float] = None,
        threshold_max: Optional[float] = None,
    ) -> QualityMetric:
        """Add quality metric to batch."""
        # Check if value is anomaly
        is_anomaly = False
        if threshold_min is not None and value < threshold_min:
            is_anomaly = True
        if threshold_max is not None and value > threshold_max:
            is_anomaly = True
        
        metric = QualityMetric(
            batch_id=batch_id,
            metric_name=metric_name,
            value=value,
            unit=unit,
            threshold_min=threshold_min,
            threshold_max=threshold_max,
            is_anomaly=is_anomaly,
            recorded_at=datetime.utcnow(),
        )
        self.db.add(metric)
        await self.db.commit()
        await self.db.refresh(metric)
        
        # Recalculate quality score
        await self._recalculate_quality_score(batch_id)
        
        return metric
    
    async def get_batch_metrics(self, batch_id: UUID) -> List[QualityMetric]:
        """Get all metrics for a batch."""
        result = await self.db.execute(
            select(QualityMetric)
            .where(QualityMetric.batch_id == batch_id)
            .order_by(QualityMetric.recorded_at.desc())
        )
        return result.scalars().all()
    
    async def _recalculate_quality_score(self, batch_id: UUID):
        """Recalculate batch quality score based on metrics."""
        metrics = await self.get_batch_metrics(batch_id)
        
        if not metrics:
            return
        
        # Simple scoring: 100 - (anomaly_percentage)
        anomaly_count = sum(1 for m in metrics if m.is_anomaly)
        score = 100.0 - (anomaly_count / len(metrics) * 100)
        
        batch = await self.get_batch_by_id(batch_id)
        if batch:
            batch.quality_score = round(score, 2)
            await self.db.commit()
