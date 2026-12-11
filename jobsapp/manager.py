from django.db import models
from django.utils import timezone


class JobManager(models.Manager):
    def filled(self, *args, **kwargs):
        return self.filter(filled=True, *args, **kwargs)

    def unfilled(self, *args, **kwargs):
        return self.filter(filled=False, *args, **kwargs)

    def live(self, *args, **kwargs):
        """Publicly visible and apply-able: published, not filled, deadline not passed."""
        return self.filter(
            status="published",
            filled=False,
            application_deadline__gt=timezone.now(),
            *args,
            **kwargs,
        )
