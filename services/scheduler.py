"""
Scheduler Service for Pillora

APScheduler-based task scheduler for periodic pharmacy operations.
"""

import logging
from typing import Dict, Any
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

from config import config

logger = logging.getLogger(__name__)


class PilloraScheduler:
    """
    APScheduler-based scheduler for Pillora pharmacy tasks.
    
    Runs periodic jobs for adherence, inventory, appointments, etc.
    """

    def __init__(self, db, whatsapp):
        """Initialize scheduler with database and WhatsApp services."""
        self.db = db
        self.whatsapp = whatsapp
        self.scheduler = AsyncIOScheduler(timezone="Asia/Kathmandu")
        
        # Import agents
        from agents.adherence_agent import AdherenceAgent
        from agents.inventory_agent import InventoryAgent
        from agents.appointment_agent import AppointmentAgent
        from agents.verification_agent import VerificationAgent
        
        # Initialize agents
        self.adherence_agent = AdherenceAgent(db, whatsapp)
        self.inventory_agent = InventoryAgent(db, whatsapp)
        self.appointment_agent = AppointmentAgent(db, whatsapp)
        self.verification_agent = VerificationAgent(db, whatsapp)
        
        logger.info("PilloraScheduler initialized")

    def _setup_jobs(self):
        """Set up all scheduled jobs."""
        
        # JOB 1: Adherence reminders - every 15 minutes
        self.scheduler.add_job(
            self._run_adherence_reminders,
            trigger=IntervalTrigger(minutes=15),
            id="adherence_reminders",
            name="Adherence Reminders",
            replace_existing=True
        )
        
        # JOB 2: Low stock check - every 6 hours
        self.scheduler.add_job(
            self._run_low_stock_check,
            trigger=CronTrigger(hour="9,15,21,3", minute=0),
            id="low_stock_check",
            name="Low Stock Alert",
            replace_existing=True
        )
        
        # JOB 3: Appointment reminders - every 30 minutes
        self.scheduler.add_job(
            self._run_appointment_reminders,
            trigger=IntervalTrigger(minutes=30),
            id="appointment_reminders",
            name="Appointment Reminders",
            replace_existing=True
        )
        
        # JOB 4: Verification timeout check - every 30 minutes
        self.scheduler.add_job(
            self._run_verification_timeout,
            trigger=IntervalTrigger(minutes=30),
            id="verification_timeout_check",
            name="Verification Timeout",
            replace_existing=True
        )
        
        # JOB 5: Non-responder check - daily at 21:00
        self.scheduler.add_job(
            self._run_non_responder_check,
            trigger=CronTrigger(hour=21, minute=0),
            id="non_responder_check",
            name="Non-Responder Check",
            replace_existing=True
        )
        
        # JOB 6: Daily inventory report - daily at 08:00
        self.scheduler.add_job(
            self._run_daily_inventory_report,
            trigger=CronTrigger(hour=8, minute=0),
            id="daily_inventory_report",
            name="Daily Inventory Report",
            replace_existing=True
        )
        
        logger.info("All scheduled jobs registered")

    async def _run_adherence_reminders(self):
        """Job: Check and send due adherence reminders."""
        try:
            logger.info("Checking for due adherence reminders...")
            result = self.adherence_agent.send_due_reminders()
            logger.info(f"Adherence reminders: {result.get('reminders_sent', 0)} sent")
        except Exception as e:
            logger.error(f"Error in adherence reminders job: {e}")

    async def _run_low_stock_check(self):
        """Job: Check and alert for low stock medicines."""
        try:
            logger.info("Checking for low stock medicines...")
            result = self.inventory_agent.check_and_alert_low_stock()
            logger.info(f"Low stock: {result.get('low_stock_count', 0)} items")
        except Exception as e:
            logger.error(f"Error in low stock check job: {e}")

    async def _run_appointment_reminders(self):
        """Job: Send upcoming appointment reminders."""
        try:
            logger.info("Checking for appointment reminders...")
            result = self.appointment_agent.send_appointment_reminders()
            logger.info(f"Appointment reminders: {result.get('reminders_sent', 0)} sent")
        except Exception as e:
            logger.error(f"Error in appointment reminders job: {e}")

    async def _run_verification_timeout(self):
        """Job: Check for unverified orders timeout."""
        try:
            logger.info("Checking for unverified order timeouts...")
            self.verification_agent.handle_unverified_timeout()
        except Exception as e:
            logger.error(f"Error in verification timeout job: {e}")

    async def _run_non_responder_check(self):
        """Job: Check for non-responsive patients."""
        try:
            logger.info("Checking for non-responsive patients...")
            self.adherence_agent.handle_non_responders()
        except Exception as e:
            logger.error(f"Error in non-responder check job: {e}")

    async def _run_daily_inventory_report(self):
        """Job: Send daily inventory report to pharmacist."""
        try:
            logger.info("Generating daily inventory report...")
            
            # Get inventory stats
            medicines = self.db.get_all_medicines(active_only=False)
            total = len(medicines)
            low_stock = sum(1 for m in medicines if m.get("current_stock", 0) <= m.get("reorder_threshold", 20))
            out_of_stock = sum(1 for m in medicines if m.get("current_stock", 0) == 0)
            
            # Get low stock items list
            low_stock_meds = self.db.get_low_stock_medicines()
            low_stock_names = [m.get("name") for m in low_stock_meds[:10]]
            
            # Build message
            message = f"""Good morning! 🌅 Pillora Daily Report:

📦 Total medicines: {total}
⚠️ Low stock: {low_stock} items
🚨 Out of stock: {out_of_stock} items
"""
            
            if low_stock_names:
                message += "\nLow stock items:\n"
                for name in low_stock_names:
                    message += f"• {name}\n"
            
            if len(low_stock_meds) > 10:
                message += f"... and {len(low_stock_meds) - 10} more"
            
            # Send to pharmacist
            self.whatsapp.send_message(self.whatsapp.pharmacist_number, message)
            
            logger.info("Daily inventory report sent")
            
        except Exception as e:
            logger.error(f"Error in daily inventory report job: {e}")

    def start(self):
        """Start the scheduler and all jobs."""
        try:
            self._setup_jobs()
            self.scheduler.start()
            logger.info("PilloraScheduler started successfully")
        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
            raise

    def stop(self):
        """Gracefully stop the scheduler."""
        try:
            self.scheduler.shutdown(wait=True)
            logger.info("PilloraScheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")

    def get_job_status(self) -> Dict[str, Any]:
        """Get status of all scheduled jobs."""
        try:
            jobs = self.scheduler.get_jobs()
            
            job_status = []
            for job in jobs:
                job_status.append({
                    "id": job.id,
                    "name": job.name,
                    "next_run": str(job.next_run_time) if job.next_run_time else None,
                    "pending": job.pending
                })
            
            return {
                "scheduler_running": self.scheduler.running,
                "jobs": job_status
            }
            
        except Exception as e:
            logger.error(f"Error getting job status: {e}")
            return {"error": str(e)}

    def pause_job(self, job_id: str) -> bool:
        """Pause a specific job."""
        try:
            self.scheduler.pause_job(job_id)
            return True
        except Exception as e:
            logger.error(f"Error pausing job {job_id}: {e}")
            return False

    def resume_job(self, job_id: str) -> bool:
        """Resume a specific job."""
        try:
            self.scheduler.resume_job(job_id)
            return True
        except Exception as e:
            logger.error(f"Error resuming job {job_id}: {e}")
            return False

    def run_job_now(self, job_id: str) -> bool:
        """Trigger a job to run immediately."""
        try:
            job = self.scheduler.get_job(job_id)
            if job:
                job.modify(next_run_time=datetime.now())
                return True
            return False
        except Exception as e:
            logger.error(f"Error running job {job_id}: {e}")
            return False
