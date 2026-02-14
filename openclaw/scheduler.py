"""Job scheduling for automated video generation and publishing."""

from __future__ import annotations

import logging
from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from openclaw.config import AppConfig, load_config
from openclaw.pipeline import Pipeline

logger = logging.getLogger(__name__)


class Scheduler:
    """Manages scheduled pipeline runs for automated content generation."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.pipeline = Pipeline(config)
        self.scheduler = BlockingScheduler()
        self._setup_jobs()

    def _setup_jobs(self) -> None:
        """Configure scheduled jobs from config."""
        parts = self.config.scheduler.cron_expression.split()
        if len(parts) != 5:
            logger.error("Invalid cron expression: %s", self.config.scheduler.cron_expression)
            return

        minute, hour, day, month, day_of_week = parts

        for i in range(self.config.scheduler.posts_per_day):
            job_id = f"openclaw_run_{i}"
            self.scheduler.add_job(
                self._run_pipeline,
                CronTrigger(
                    minute=minute,
                    hour=hour,
                    day=day,
                    month=month,
                    day_of_week=day_of_week,
                ),
                id=job_id,
                name=f"OpenClaw Pipeline Run #{i + 1}",
                replace_existing=True,
            )
            logger.info("Scheduled job %s: %s", job_id, self.config.scheduler.cron_expression)

    def _run_pipeline(self) -> None:
        """Execute a single pipeline run."""
        logger.info("Starting scheduled pipeline run at %s", datetime.now().isoformat())
        try:
            run = self.pipeline.run()
            if run.error:
                logger.error("Scheduled run failed: %s", run.error)
            else:
                logger.info("Scheduled run completed: %s", run.id)
                for result in run.publish_results:
                    if result.success:
                        logger.info("  Published to %s: %s", result.platform, result.url or result.video_id)
                    else:
                        logger.warning("  Failed on %s: %s", result.platform, result.error)
        except Exception as e:
            logger.error("Scheduled run crashed: %s", e, exc_info=True)

    def start(self) -> None:
        """Start the scheduler (blocking)."""
        if not self.config.scheduler.enabled:
            logger.warning("Scheduler is disabled in config. Set SCHEDULER_ENABLED=true to enable.")
            return

        logger.info("Starting OpenClaw scheduler...")
        logger.info("Schedule: %s", self.config.scheduler.cron_expression)
        logger.info("Posts per day: %d", self.config.scheduler.posts_per_day)

        try:
            self.scheduler.start()
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
            self.scheduler.shutdown()

    def run_once(self) -> None:
        """Run the pipeline once immediately (for testing)."""
        self._run_pipeline()
