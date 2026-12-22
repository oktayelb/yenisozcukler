from django.conf import settings
from django.test.runner import DiscoverRunner


class ActivityLogDisabledRunner(DiscoverRunner):

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        settings.ACTIVITY_LOG_ENABLED = False
